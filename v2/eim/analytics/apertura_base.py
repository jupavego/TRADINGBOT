"""Línea base y placebo temporal de `canal_ruptura` con el simulador honesto (T225).

    python -m eim.analytics.apertura_base <parquet de 1 m> [--out reports/apertura]

Rehace la línea base 2024–2026 de `prereg_apertura_v1` sobre las mismas velas: con `canal_op`
(el método congelado: debe reproducir las cifras del pre-registro) y con
`apertura_sim.ruptura_op` a varios deslizamientos. Después corre el **placebo temporal**: la misma
regla en las mismas fechas pero a otras horas del día (de −12 h a +12 h de cada apertura, cada
15 min, quitando las que caen a menos de 45 min de una apertura de cualquier plaza), para saber si
lo que da la apertura es propio de ella. Funciones puras, salvo `main`. Solo lee el parquet; no
toca el almacén, el registro de T211 ni el pre-registro. Pesado (≈ 1,5 M de velas): por la cola.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from eim.analytics import apertura as A
from eim.analytics import apertura_sim as S

DESLICES = (0.0, 0.5, 1.0, 2.0)
PASO_MIN, MARGEN_MIN, TOPE_H = 15, 45, 12
Sim = Callable[[A.Bars, int], dict | None]


def simuladores(k: int, deslices: tuple[float, ...] = DESLICES) -> dict[str, Sim]:
    """`v1` (el congelado), `orden_<d>` (el honesto con d pb por llenado de stop) y `peor_0`."""
    v, t = A.VENTANA_LLENADO, A.TOPE_MIN
    out: dict[str, Sim] = {"v1": lambda b, i: A.canal_op(b, i, k, "ruptura", v, t, 0.0)}
    for d in deslices:
        out[f"orden_{d:g}"] = lambda b, i, d=d: S.ruptura_op(b, i, k, v, t, 0.0, d, "orden")
    out["peor_0"] = lambda b, i: S.ruptura_op(b, i, k, v, t, 0.0, 0.0, "peor")
    return out


def medir(bars: A.Bars, idx: np.ndarray, k: int, sims: dict[str, Sim]) -> dict[str, dict]:
    """Bruto (bps, sin costo) y ancho de cada operación llena, por simulador.

    Misma selección que `apertura_report.medir`: la ventana debe caber entera y el tramo A existir.
    """
    out = {n: {"bruto": [], "ancho": [], "motivo": []} for n in sims}
    for i0 in (int(i) for i in idx):
        if i0 < 0 or not A.ventana_cerrada(bars, i0, k) or A.contra_a(bars, i0, k, 3, 0.0) is None:
            continue
        for n, f in sims.items():
            r = f(bars, i0)
            if r and r.get("lleno"):
                out[n]["bruto"].append(r["bruto_bps"])
                out[n]["ancho"].append(r["ancho_bps"])
                out[n]["motivo"].append(r["motivo"])
    return out


def resumen(m: dict) -> dict:
    """n, bruto medio y su t, sd, ancho medio y bruto en anchos (sin escala: R = bruto/ancho)."""
    b, w = np.asarray(m["bruto"], float), np.asarray(m["ancho"], float)
    s = A.resumen(b)
    if s["n"] == 0:
        return s
    stops = sum(x == "stop" for x in m["motivo"])
    return {"n": s["n"], "bruto_bps": s["media_bps"], "t": s["t"], "sd_bps": s["sd_bps"],
            "ancho_bps": float(w.mean()), "bruto_anchos": float((b / w).mean()),
            "stops_pct": 100.0 * stops / s["n"]}


def cerca_de_apertura(bars: A.Bars, todas: np.ndarray, margen: int = MARGEN_MIN) -> np.ndarray:
    """Máscara de los minutos a menos de `margen` de una apertura de cualquier plaza."""
    m = np.zeros(len(bars), dtype=bool)
    for i in todas:
        m[max(0, int(i) - margen):int(i) + margen + 1] = True
    return m


def desplazamientos(paso: int = PASO_MIN, tope_h: int = TOPE_H) -> list[int]:
    """Minutos de −tope_h a +tope_h cada `paso`, sin los de la primera hora a cada lado."""
    return [s for s in range(-60 * tope_h, 60 * tope_h + 1, paso) if abs(s) >= 60]


def placebo(bars: A.Bars, idx: np.ndarray, k: int, sims: dict[str, Sim],
            cerca: np.ndarray, offs: list[int]) -> dict[int, dict[str, dict]]:
    """La regla a `s` minutos de cada apertura, sin las que caen cerca de otra apertura."""
    out = {}
    for s in offs:
        sh = idx + s
        sh = sh[(sh >= 0) & (sh < len(bars))]
        sh = sh[~cerca[sh]]
        out[s] = {n: resumen(m) for n, m in medir(bars, sh, k, sims).items()}
    return out


def comparar(abre: dict, plac: dict[int, dict], nombre: str, umbral_t: float) -> dict:
    """Dónde cae la apertura dentro de su placebo, para un simulador."""
    xs = [p[nombre] for p in plac.values() if p[nombre].get("n", 0) > 1]
    if not xs or abre.get("n", 0) < 2:
        return {"n_placebo": len(xs)}
    br = np.array([x["bruto_bps"] for x in xs])
    ra = np.array([x["bruto_anchos"] for x in xs])
    pasan = sum(x["bruto_bps"] > 0 and x["t"] >= umbral_t for x in xs)
    return {"n_placebo": len(xs), "placebo_bruto_bps": float(br.mean()),
            "placebo_sd_bps": float(br.std(ddof=1)) if len(xs) > 1 else 0.0,
            "percentil": 100.0 * float((br < abre["bruto_bps"]).mean()),
            "percentil_anchos": 100.0 * float((ra < abre["bruto_anchos"]).mean()),
            "placebo_pasan": pasan, "placebo_pasan_pct": 100.0 * pasan / len(xs),
            "placebo_ancho_bps": float(np.mean([x["ancho_bps"] for x in xs]))}


def bars_desde_parquet(path: Path) -> A.Bars:
    """La rejilla de 1 m del parquet, sin un objeto por vela (huecos en NaN, sin rellenar)."""
    import duckdb

    a = duckdb.connect().execute(
        f"SELECT t, o, h, l, c FROM read_parquet('{Path(path).as_posix()}') ORDER BY t"
    ).fetchnumpy()
    t = np.asarray(a["t"], dtype=np.int64)
    grid = np.arange(t[0], t[-1] + A.MIN_MS, A.MIN_MS, dtype=np.int64)
    pos = ((t - t[0]) // A.MIN_MS).astype(np.int64)
    cols = {}
    for src, dst in (("o", "o"), ("h", "h"), ("l", "low"), ("c", "c")):
        x = np.full(grid.size, np.nan)
        x[pos] = np.asarray(a[src], dtype=float)
        cols[dst] = x
    return A.Bars(grid, cols["o"], cols["h"], cols["low"], cols["c"])


def correr(bars: A.Bars, pr: dict, offs: list[int] | None = None,
           zonas: set[str] | None = None) -> dict:
    """Línea base, placebo y comparación de las plazas pedidas (todas, por defecto)."""
    k, umbral = int(pr["k"]), float(pr["regla_de_veredicto"]["umbral_t"])
    sims = simuladores(k)
    idx = {z["id"]: A.opens(bars, z["tz"], int(z["hh"]), int(z["mm"])) for z in pr["zonas"]}
    cerca = cerca_de_apertura(bars, np.concatenate(list(idx.values())))
    offs = desplazamientos() if offs is None else offs
    base, plac, comp = {}, {}, {}
    for z, ix in idx.items():
        if zonas and z not in zonas:
            continue
        base[z] = {n: resumen(m) for n, m in medir(bars, ix, k, sims).items()}
        p = placebo(bars, ix, k, {n: sims[n] for n in ("v1", "orden_0", "orden_1")}, cerca, offs)
        plac[z] = {str(s): v for s, v in p.items()}
        comp[z] = {n: comparar(base[z][n], p, n, umbral) for n in ("v1", "orden_0", "orden_1")}
    return {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "k": k,
            "velas": int(np.isfinite(bars.c).sum()), "rejilla": len(bars),
            "desde": int(bars.t[0]), "hasta": int(bars.t[-1]),
            "prereg": pr["linea_base_2024_2026"]["canal_ruptura"], "linea_base": base,
            "placebo": plac, "comparacion": comp, "desplazamientos": offs}


def _f(x: float | None, nd: int = 2) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.{nd}f}"


def markdown(res: dict) -> str:
    ini = datetime.fromtimestamp(res["desde"] / 1000, UTC).strftime("%Y-%m-%d %H:%M")
    fin = datetime.fromtimestamp(res["hasta"] / 1000, UTC).strftime("%Y-%m-%d %H:%M")
    L = [f"# Línea base de `canal_ruptura` con el simulador honesto (T225) — {res['generated_at']}",
         "", f"**Modo: SIMULADO.** {res['velas']:,} velas de 1 m de BTCUSDT ({ini} → {fin} UTC, "
         f"{100 * res['velas'] / res['rejilla']:.3f} % de la rejilla), k = {res['k']}. Bruto en pb "
         "por operación, **sin costo**. `v1` = `canal_op` (método congelado de "
         "`prereg_apertura_v1`); `orden_d` = `apertura_sim.ruptura_op` con d pb de deslizamiento "
         "en cada llenado de stop; `peor_0` = cota pesimista del minuto de la ruptura.", "",
         "## 1. Línea base por plaza", "",
         "| Plaza | n | pre-registro | v1 | orden_0 | orden_0.5 | orden_1 | orden_2 | peor_0 "
         "| ancho | stops |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for z, b in res["linea_base"].items():
        pre = res["prereg"].get(z, {})
        L.append(f"| {z} | {b['v1'].get('n', 0)} | {_f(pre.get('bruto_bps'))} (n {pre.get('n')}) "
                 + " ".join(f"| {_f(b[n].get('bruto_bps'))} (t {_f(b[n].get('t'), 1)})"
                            for n in ("v1", "orden_0", "orden_0.5", "orden_1", "orden_2", "peor_0"))
                 + f" | {b['v1'].get('ancho_bps', 0):.1f} | {b['v1'].get('stops_pct', 0):.0f} % |")
    L += ["", "## 2. Placebo temporal: la misma regla a otras horas", "",
          f"{len(res['desplazamientos'])} desplazamientos (±1 h a ±12 h, cada 15 min; fuera las "
          "operaciones a menos de 45 min de una apertura). «Percentil» = puesto de la apertura "
          "entre sus placebos (en pb y en anchos del canal, que corrige la volatilidad de la hora). "
          "«Pasan» = placebos con bruto > 0 y t ≥ 2 **sin costo**.", "",
          "| Plaza | simulador | apertura | placebo (media ± sd) | ancho apertura / placebo "
          "| percentil pb | percentil anchos | pasan |", "|---|---|---|---|---|---|---|---|"]
    for z, c in res["comparacion"].items():
        for n, x in c.items():
            b = res["linea_base"][z][n]
            if "placebo_bruto_bps" not in x:
                continue
            L.append(f"| {z} | {n} | {_f(b['bruto_bps'])} | {_f(x['placebo_bruto_bps'])} ± "
                     f"{x['placebo_sd_bps']:.2f} | {b['ancho_bps']:.1f} / "
                     f"{x['placebo_ancho_bps']:.1f} | {x['percentil']:.0f} | "
                     f"{x['percentil_anchos']:.0f} | {x['placebo_pasan']}/{x['n_placebo']} |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.analytics.apertura_base")
    ap.add_argument("parquet", type=Path)
    ap.add_argument("--out", default="reports/apertura", type=Path)
    ap.add_argument("--prereg", default=A.DEFAULT_VERSION)
    ap.add_argument("--zonas", help="ids separados por comas; se suman a lo corrido ese día")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pr = A.load_prereg(a.prereg)
    zonas = set(a.zonas.split(",")) if a.zonas else None
    if zonas and zonas - {z["id"] for z in pr["zonas"]}:
        print(f"ERROR: plazas desconocidas: {sorted(zonas - {z['id'] for z in pr['zonas']})}")
        return 2
    res = correr(bars_desde_parquet(a.parquet), pr, zonas=zonas)
    res["parquet"] = a.parquet.name
    a.out.mkdir(parents=True, exist_ok=True)
    stem = a.out / f"linea_base_t225_{res['generated_at'][:10]}"
    prev = stem.with_suffix(".json")
    if zonas and prev.is_file():
        old = json.loads(prev.read_text(encoding="utf-8"))
        orden = [z["id"] for z in pr["zonas"]]
        for key in ("linea_base", "placebo", "comparacion"):
            junto = {**old[key], **res[key]}
            res[key] = {z: junto[z] for z in orden if z in junto}
    stem.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    stem.with_suffix(".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
