"""T187–T189 — la nulidad del IC por días sobre datos REALES anteriores a la medición (T216).

    python scripts/t187_nulidad_real.py --book <copia>/paper.duckdb --data data

El registro (`eim/analytics/nulls/cases_asym.py`) usa una base sintética. Aquí se comprueba con
operaciones e ideas de verdad, **todas anteriores al 2026-11-19**, que el pre-registro
`t187_asimetria_v1` deja fuera de la medición; de la ventana medida no se lee nada.

- **T189**: cada idea a mercado de los contextos guardados contra la misma idea como límite
  (`maker_ab.pair_up`, la función del vigía), aclaradas al ritmo de la ventana.
- **T187b, T187c**: las operaciones del libro de los perfiles. En T187c los pesos por encima de 1
  se reparten al azar con la proporción de la ventana, porque antes del 19-nov casi no los había.

A cada regla se le quita su media (sin señal) y se arman 84 días remuestreando los reales: T189
por semanas enteras, que conservan el fin de semana y las rachas de volatilidad, y otra vez por
días sueltos, que las rompen. El veredicto lo dan las funciones reales, en las tres miradas
(`cases_asym.settled`). Escribe `reports/t187_nulidad/nulidad_real.json` (solo formas y tasas).
Lee la copia en modo solo lectura; ≈ 10 min y < 1,5 GB, así que va con prioridad baja:

    python -m eim.operation.priority run batch -- python scripts/t187_nulidad_real.py …
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import numpy as np
from scipy import stats

from eim.analytics.nulls import NullResult
from eim.analytics.nulls import cases_asym as A
from eim.data.store import Store
from eim.data.timeframes import tf_ms
from eim.paper import ledger, universe
from eim.paper.asym import prereg as P
from eim.paper.asym.loss_side import day_of, num, one_bet
from eim.paper.asym.verdict import PASS
from eim.paper.catalog import generate_ideas
from eim.paper.engine import Path as PricePath
from eim.paper.maker_ab import pair_up
from eim.paper.params import ExecParams
from eim.paper.service import WARMUP_BARS
from eim.paper.trend import HtfTrend

SEED, SYMBOL, CHUNK = 216, "BTCUSDT", 45 * P.DAY_MS
WEEK = 7


# ── lo real, anterior al 19-nov ───────────────────────────────────────────────────────────────

def contexts(con, tf: str) -> Iterator[list[dict]]:
    """Los contextos guardados de un marco, por tramos: enteros no caben con holgura."""
    where = "symbol = ? AND timeframe = ? AND asof_ms >= ? AND asof_ms < ?"
    t, last = con.execute("SELECT min(asof_ms), max(asof_ms) FROM paper_ctx WHERE " + where,
                          [SYMBOL, tf, 0, P.START_MS]).fetchone()
    while t is not None and t <= last:
        rows = con.execute(f"SELECT ctx, origin FROM paper_ctx WHERE {where} ORDER BY asof_ms",
                           [SYMBOL, tf, t, min(t + CHUNK, P.START_MS)]).fetchall()
        if rows:
            yield [{**json.loads(c), "origin": o} for c, o in rows]
        t += CHUNK


def maker_bank(con, store: Store, tf: str) -> dict[str, np.ndarray]:
    """Día, Δ (límite − mercado) y ahorro de costo de cada idea a mercado de ese marco."""
    ep, bar, out = ExecParams(), tf_ms(tf), []
    h, fast, slow = ep.htf[tf]
    for ctxs in contexts(con, tf):
        t0, t1 = ctxs[0]["t"], ctxs[-1]["t"]
        htf = HtfTrend(store.read_candles(SYMBOL, h, start=t0 - 4 * slow * tf_ms(h),
                                          end=t1 + tf_ms(h)), tf_ms(h), fast, slow).at
        cs = store.read_candles(SYMBOL, tf, start=t0 - WARMUP_BARS * bar, end=t1 + bar)
        ideas = [i for i in generate_ideas(ctxs, cs, SYMBOL, bar, timeframe=tf, htf=htf,
                                           exec_params=ep)
                 if i.kind == "market" and i.family != "control"]
        path = PricePath(store.read_candles(SYMBOL, "15m", start=t0 - P.DAY_MS,
                                            end=t1 + 20 * P.DAY_MS),
                         store.read_series("funding", SYMBOL, start=t0 - P.DAY_MS))
        tk, mk, kept, _ = pair_up(ideas, path, ep, P.MAKER_BARS)
        out += [(ideas[k].t // P.DAY_MS, b.net_p - a.net_p, a.cost_p - b.cost_p)
                for k, a, b in zip(kept, tk, mk, strict=True)]
    x = np.array(out, dtype=float)
    return {"day": x[:, 0].astype(int), "delta": x[:, 1], "saving": x[:, 2]}


def book_rows(con) -> list[dict]:
    """El libro de los perfiles que cuenta como resultado (T144), antes del 19-nov."""
    cols = ", ".join(c for c in ledger.COLS if c != "payload")
    cur = con.execute(f"SELECT {cols} FROM paper_ledger WHERE scope = 'perfil' AND opened_t < ?",
                      [P.START_MS])
    names = [d[0] for d in cur.description]
    return list(universe.result_rows(dict(zip(names, r, strict=True)) for r in cur.fetchall()))


def book_bank(rows: list[dict], rng: np.random.Generator) -> dict[str, dict[str, np.ndarray]]:
    """T187b con las repetidas reales; T187c con el R real y pesos > 1 repartidos al azar."""
    day = np.array([day_of(r) for r in rows])
    r = np.array([num(x.get("r")) for x in rows])
    share = 1.0 - sum(s for _, s in A.BK_W)
    extra = np.where(rng.random(day.size) < share, rng.uniform(0.0, A.BK_HEAVY, day.size), 0.0)
    zero = np.zeros(day.size)
    return {"t187b": {"day": day, "delta": np.array([p.delta for p in one_bet(rows)]),
                      "saving": zero},
            "t187c": {"day": day, "delta": -r * extra, "saving": zero}}


# ── sin señal, y a la regla ───────────────────────────────────────────────────────────────────

def centred(d: np.ndarray) -> np.ndarray:
    """Sin su media; lo que la regla no toca (diferencia 0) sigue en 0."""
    hit = np.abs(d) > 1e-12
    return np.where(hit, d - d[hit].mean(), 0.0)


def shape(bank: dict[str, np.ndarray]) -> dict:
    """La forma con que está hecha la base sintética, sin la media de la regla."""
    d, (u, inv) = centred(bank["delta"]), np.unique(bank["day"], return_inverse=True)
    cnt, sums = np.bincount(inv), np.bincount(inv, weights=d)
    m = sums / cnt
    return {"n": int(d.size), "days": int(u.size), "zero": float(np.mean(d == 0.0)),
            "sd": float(d.std()), "skew": float(stats.skew(d)),
            "q05_q95": [float(x) for x in np.quantile(d, [0.05, 0.95])],
            "sd_day_means": float(m.std()),
            "autocorr_day_means": float(np.corrcoef(m[:-1], m[1:])[0, 1])}


def resampled(bank: dict[str, np.ndarray], block: int, keep: float,
              rng: np.random.Generator) -> list[A.Pair]:
    """84 días: bloques de `block` días reales seguidos, en círculo para que no falte ninguno."""
    days, start = np.unique(bank["day"], return_index=True)
    end = np.append(start[1:], bank["day"].size)
    seq: list[int] = []
    while len(seq) < A.DAYS:
        s = int(rng.integers(days.size))
        seq += [(s + j) % days.size for j in range(block)]
    out: list[A.Pair] = []
    for i, k in enumerate(seq[:A.DAYS]):
        idx = np.arange(start[k], end[k])
        idx = idx[rng.random(idx.size) < keep]
        out += [A.Pair(i, i, int(j), float(bank["null"][j]), float(bank["saving"][j]))
                for j in idx]
    return out


def fpr(rule: str, bank: dict[str, np.ndarray], block: int, reps: int, seed: int,
        keep: float = 1.0) -> dict:
    order = np.argsort(bank["day"], kind="stable")
    b = {k: v[order] for k, v in bank.items()} | {"null": centred(bank["delta"])[order]}
    rng = np.random.default_rng(seed)
    runs = [A.settled(rule, resampled(b, block, keep, rng)) for _ in range(reps)]
    hits = sum(s == PASS for s, _ in runs)
    return NullResult("ruido", reps, hits, A.LEVEL_RULE).as_dict() | {
        "block_days": block, "pass_by_look": [sum(v == (PASS, k) for v in runs)
                                              for k in range(len(A.LOOKS))]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--book", required=True, help="copia de paper.duckdb (solo lectura)")
    ap.add_argument("--data", default="data", help="almacén de velas")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--out", default="reports/t187_nulidad/nulidad_real.json")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    con = duckdb.connect(a.book, read_only=True)
    con.execute("SET memory_limit = '600MB'; SET threads = 1")
    store, rng = Store(a.data), np.random.default_rng(SEED)
    rules: dict[str, dict] = {}
    for rule, bank in book_bank(book_rows(con), rng).items():
        rules[rule] = {"shape": shape(bank), "days": fpr(rule, bank, 1, a.reps, SEED)}
    for tf in P.MAKER_TIMEFRAMES:
        bank = maker_bank(con, store, tf)
        keep = A.MAKER[tf].per_day / (bank["day"].size / np.unique(bank["day"]).size)
        rules[f"t189_{tf}"] = {
            "shape": shape(bank) | {"saving": float(bank["saving"].mean())},
            "weeks": fpr(f"t189_{tf}", bank, WEEK, a.reps, SEED, keep),
            "days": fpr(f"t189_{tf}", bank, 1, a.reps, SEED, keep)}
    out = {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "mode": "SIMULADO",
           "source": f"{Path(a.book).as_posix()} (antes de {P.START_ISO}) y velas de {a.data}",
           "prereg": P.VERSION, "looks": list(A.LOOKS), "seed": SEED, "rules": rules}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for rule, r in rules.items():
        for how in ("weeks", "days"):
            if how in r:
                x = r[how]
                print(f"{rule:9} {how:6} {x['hits']:4d}/{x['reps']} ({x['rate']:.1%}) "
                      f"≤ {x['max_hits']} {'pasa' if x['passed'] else 'NO PASA'}")
    print(f"INFORME: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
