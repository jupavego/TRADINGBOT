"""T228 — Recuento retro del filtro de datos en los cierres de 1 h y 4 h (no cambia nada).

    python scripts/t228_recuento.py --data data [--days 30] [--out reports/t228_recuento.json]
    python scripts/t228_recuento.py --data data --ahora     # estado de los dos agentes ahora

Para cada cierre de los últimos `--days` días repite lo que hace el ciclo con la ventana de 500
velas: construye el snapshot de ese instante con los datos guardados y corre los agentes
`microstructure` y `liquidations` tal cual, con cuatro variantes (`PLAN/notas/T228_veto_4h.md` §6):

- `vieja_sin_interruptor`: velas tocadas, `EIM_MICRO_IGNORE_LIQ_GAPS` apagado (lo que vetaba).
- `vieja_con_interruptor`: velas tocadas, interruptor encendido (opción B).
- `nueva_con_interruptor`: tiempo reciente, interruptor encendido (opción A, lo desplegado).
- `nueva_sin_interruptor`: tiempo reciente, interruptor apagado (cuánto pesa el interruptor ahí).

«Vetado» = los dos agentes degradados a la vez (la regla de datos veta con más de uno). Son
recuentos descriptivos de calidad de datos, sin afirmar ninguna señal. La lectura de la micro puede
tardar la primera vez con el interruptor encendido (calcula y guarda la caché de esas velas): mejor
por la cola, `python -m eim.operation.jobs submit --name t228 -- python scripts/t228_recuento.py`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eim.agents.data_time import clip  # noqa: E402
from eim.agents.liquidations import LiquidationsAgent  # noqa: E402
from eim.agents.microstructure import MicrostructureAgent  # noqa: E402
from eim.core import MarketSnapshot  # noqa: E402
from eim.data import data_gaps as dg  # noqa: E402
from eim.data import liq_flow, micro  # noqa: E402
from eim.data.store import Store  # noqa: E402
from eim.data.timeframes import tf_ms  # noqa: E402

BARS = 500                       # `OperationParams.snapshot_bars`
DAY = 86_400_000
VARIANTS = ("vieja_sin_interruptor", "vieja_con_interruptor", "nueva_con_interruptor",
            "nueva_sin_interruptor")


def _switch(on: bool) -> None:
    if on:
        os.environ[micro.IGNORE_LIQ_ENV] = "1"
    else:
        os.environ.pop(micro.IGNORE_LIQ_ENV, None)


def _liq_downtime(root: Path, symbol: str, start: int, end: int) -> dict:
    gaps = [(t, s.split(":", 1)[1]) for t, s in liq_flow._read(
        root, "gaps", symbol, "t, stream", "stream LIKE 'liq:%'", start, end)]
    alive = [(t, v.split(":", 1)[1]) for t, v in liq_flow._read(
        root, "liqs", symbol, "t, venue", "venue LIKE 'alive:%'", start, end)]
    return dg.downtime(gaps, alive, start, end) if gaps or alive else {}


def count(root: Path, symbol: str, tf: str, days: int, now: int) -> dict:
    step = tf_ms(tf)
    last_end = now // step * step
    ends = [last_end - k * step for k in range(days * DAY // step)][::-1]
    candles = Store(root).read_candles(symbol, tf, end=last_end - step + 1,
                                       last=len(ends) + BARS)
    if len(candles) < BARS:
        return {"error": f"solo {len(candles)} velas de {tf}"}
    t0, n = candles[0].t, (candles[-1].t - candles[0].t) // step + 1
    flow = liq_flow.read_liq_flow(root, symbol, t0, step, n)
    liq_down = _liq_downtime(root, symbol, ends[0] - dg.LIQ_SPAN_MS, last_end)
    reads = {}
    for on in (False, True):
        _switch(on)
        bars, _ = micro.read_micro(root, symbol, t0, step, n)
        spans = micro._read_gaps(root, symbol, ends[0] - dg.MICRO_SPAN_MS, last_end)
        reads[on] = (bars, spans)
    _switch(False)
    out = {v: {"micro": 0, "liq": 0, "vetados": 0, "pasan": 0, "micro_tiempo": [],
               "liq_cobertura": []} for v in VARIANTS}
    for end in ends:
        cs = [c for c in candles if c.t + step <= end][-BARS:]
        if len(cs) < BARS // 2:
            continue
        lf = [b for b in flow if cs[0].t <= b.t < end] or None
        for v in VARIANTS:
            on, new = "con_" in v, v.startswith("nueva")
            bars, spans = reads[on]
            mb = [b for b in bars if cs[0].t <= b.t < end] or None
            gaps = None
            if new:
                gaps = {"micro": clip(spans, end - dg.MICRO_SPAN_MS, end)}
                gaps |= {k: clip(s, end - dg.LIQ_SPAN_MS, end) for k, s in liq_down.items()}
            snap = MarketSnapshot(symbol=symbol, timeframe=tf, candles=cs, micro=mb, liq_flow=lf,
                                  data_gaps=gaps, asof=end)
            m, li = MicrostructureAgent().run(snap), LiquidationsAgent().run(snap)
            r = out[v]
            r["micro"] += m.status == "degraded"
            r["liq"] += li.status == "degraded"
            both = m.status == "degraded" and li.status == "degraded"
            r["vetados" if both else "pasan"] += 1
            if m.metrics.get("missing_time_fraction") is not None:
                r["micro_tiempo"].append(m.metrics["missing_time_fraction"])
            if li.metrics.get("coverage") is not None:
                r["liq_cobertura"].append(li.metrics["coverage"])
    for r in out.values():
        xs, ys = r.pop("micro_tiempo"), r.pop("liq_cobertura")
        r["micro_tiempo_mediana"] = round(median(xs), 4) if xs else None
        r["micro_tiempo_max"] = round(max(xs), 4) if xs else None
        r["liq_cobertura_mediana"] = round(median(ys), 4) if ys else None
        r["liq_cobertura_min"] = round(min(ys), 4) if ys else None
    return {"cierres": len(ends), "desde": ends[0], "hasta": last_end, **out}


def now_status(root: Path, symbol: str) -> dict:
    """Lo que dirán los dos agentes en el próximo ciclo: el snapshot de ahora, como el ciclo."""
    from eim.data.snapshot import build_snapshot
    out = {}
    for tf in ("1h", "4h"):
        snap = build_snapshot(Store(root), symbol, tf, BARS)
        m, li = MicrostructureAgent().run(snap), LiquidationsAgent().run(snap)
        keys_m = ("incomplete_fraction", "missing_time_fraction", "missing_time_hours",
                  "degraded_rule")
        out[tf] = {"interruptor": os.environ.get(micro.IGNORE_LIQ_ENV) == "1",
                   "data_gaps": sorted(snap.data_gaps or {}),
                   "microstructure": {"status": m.status, **{k: m.metrics.get(k) for k in keys_m}},
                   "liquidations": {"status": li.status, **{k: li.metrics.get(k) for k in (
                       "coverage", "coverage_bars", "coverage_rule")}}}
    return out


def _md(res: dict) -> str:
    lines = ["| Marco | Variante | Cierres | `microstructure` degr. | `liquidations` degr. | "
             "Vetados (los dos) | Pasan |", "|---|---|--:|--:|--:|--:|--:|"]
    for tf, r in res["marcos"].items():
        if "error" in r:
            lines.append(f"| {tf} | — | {r['error']} | | | | |")
            continue
        for v in VARIANTS:
            x = r[v]
            lines.append(f"| {tf} | {v} | {r['cierres']} | {x['micro']} | {x['liq']} | "
                         f"{x['vetados']} | {x['pasan']} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=os.environ.get("EIM_DATA_DIR", "data"))
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--out", default="reports/t228_recuento.json")
    ap.add_argument("--ahora", action="store_true", help="solo el estado de ahora (sin recuento)")
    a = ap.parse_args()
    root, now = Path(a.data), int(time.time() * 1000)
    if a.ahora:
        print(json.dumps(now_status(root, a.symbol), ensure_ascii=False, indent=1))
        return 0
    before = os.environ.get(micro.IGNORE_LIQ_ENV)
    try:
        res = {"symbol": a.symbol, "dias": a.days, "medido": now,
               "interruptor_en_el_entorno": before == "1",
               "marcos": {tf: count(root, a.symbol, tf, a.days, now) for tf in ("1h", "4h")}}
    finally:
        _switch(before == "1")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    out.with_suffix(".md").write_text(_md(res) + "\n", encoding="utf-8")
    print(_md(res))
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
