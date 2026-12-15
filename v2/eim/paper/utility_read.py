"""La utilidad por perfil, con su potencia (T210): camino, no ventaja. Puro: filas → cifras.

El diagnóstico del 2026-11-23 (`PLAN/notas/T210_utilidad_perfiles.md`) tuvo que calcular a mano lo
que las cifras publicadas no decían, y aquí queda en código para que salga con cada cifra:

1. **Potencia.** Con la varianza de la escalera (sd ≈ 0,46 R) dos semanas de ~230 operaciones solo
   distinguen ≈ 0,12 R/op: el «giro» W46 → W47 (+0,0485 ± 0,0845 R) no era medible y habría pedido
   1 388 operaciones por lado. Cada E[R] sale con su **diferencia mínima detectable** (dmd, 80 % de
   potencia, 5 % bilateral) y cada ΔE[R] con la suya; por debajo, la lectura dice «dentro del
   ruido» y no se convierte en hallazgo, ni al alza ni a la baja.
2. **Partición.** El signo de la utilidad lo ponen los **topes completos** (salida `SL`: toda la
   posición al stop inicial, ≈ −1,16 R), no la ventaja: un tope borra varias ganancias. Toda
   utilidad por perfil se publica partida en topes completos / el resto, con n y USDT.
3. **Correlación.** El 91 % de las operaciones eran cortas: los cuatro perfiles son una apuesta
   con cuatro tamaños. Se publica el reparto por lado y la correlación de los resultados diarios,
   con las muestras independientes que equivalen.

Recibe filas que YA cuentan (`universe.result_rows`, o la columna `counts_as_result` del CSV):
aquí no se decide qué cuenta, solo cómo se lee.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from statistics import NormalDist

from eim.paper.utility_book import daily_corr, equity_curve, sides
from eim.validation.power import mde

ALPHA = 0.05                # bilateral
POWER = 0.80
Z_CI = NormalDist().inv_cdf(1 - ALPHA / 2)
Z_MDE = Z_CI + NormalDist().inv_cdf(POWER)       # 2,80: dmd = 2,80 × error típico
FULL_STOP = "SL"            # salida por el stop inicial con toda la posición (`engine.py`)
DAY_MS = 86_400_000

BELOW = "dentro del ruido: por debajo de la diferencia mínima detectable"
BELOW_CI = ("dentro del ruido: por debajo de la diferencia mínima detectable, aunque su IC 95 % "
            "excluye el 0 (con varias lecturas a la vez eso pasa por azar)")
ABOVE = "por encima de la diferencia mínima detectable"
NO_SAMPLE = "sin muestra para leerla (menos de 2 operaciones)"
#: Lectura de un E[R] frente a 0 (no de un giro): una pérdida que se distingue no se esconde.
ER_ABOVE = "se distingue de 0: por encima de la diferencia mínima detectable"
ER_FRAGILE = ("su IC 95 % por días excluye el 0, pero está por debajo de la diferencia mínima "
              "detectable: cifra frágil, la muestra no tenía potencia para un efecto de ese tamaño")
ER_ZERO = "no se distingue de 0: por debajo de la diferencia mínima detectable"
POWER_NOTE = ("dmd = diferencia mínima detectable con 80 % de potencia y 5 % bilateral (2,80 "
              "× error típico). El error típico corrige la agrupación por día: las "
              "operaciones de un mismo día comparten el camino del BTC, así que valen menos "
              "que si fueran independientes (efecto de diseño 1 + (n̄ − 1)·ICC, con n̄ "
              "operaciones por día y la ICC de los resultados por día del libro). Una cifra "
              "por debajo de su dmd se lee «dentro del ruido»: no es un giro ni una ventaja, "
              "ni al alza ni a la baja (T210)")
STOP_DEF = ("tope completo = cierre `SL`: la posición entera al stop inicial (≈ −1,16 R); el resto "
            "son las salidas de la escalera (`SLD`), `TP`, `BE` y por tiempo")

def _f(x: object) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


def _verdict(est: float, dmd: float, ci: Sequence[float] | None = None) -> str:
    if abs(est) >= dmd:
        return ABOVE
    return BELOW_CI if ci is not None and (ci[0] > 0 or ci[1] < 0) else BELOW


def _day_of(r: Mapping) -> str:
    return datetime.fromtimestamp(_f(r.get("exit_t")) / 1000, tz=UTC).strftime("%Y-%m-%d")


def icc_by_day(rows: Iterable[Mapping]) -> dict:
    """Correlación intraclase de `r` entre las operaciones que cierran el mismo día UTC.

    Estimador de ANOVA de una vía, recortado a [0, 1]. En el libro oficial del 2026-12-14 da 0,091
    con ~24 operaciones por día: el error típico de la media es 1,70 veces el que supone
    operaciones independientes (agrupado por día), y una dmd sin corregir se queda corta.
    """
    g: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r.get("exit_t") not in (None, ""):
            g[_day_of(r)].append(_f(r.get("r")))
    n, k = sum(len(v) for v in g.values()), len(g)
    if k < 3 or n - k < 1:
        return {"icc": 0.0, "n": n, "days": k, "note": "menos de 3 días: sin corrección"}
    m = sum(x for v in g.values() for x in v) / n
    n0 = (n - sum(len(v) ** 2 for v in g.values()) / n) / (k - 1)
    msb = sum(len(v) * (statistics.fmean(v) - m) ** 2 for v in g.values()) / (k - 1)
    msw = sum((x - statistics.fmean(v)) ** 2 for v in g.values() for x in v) / (n - k)
    den = msb + (n0 - 1) * msw
    icc = min(1.0, max(0.0, (msb - msw) / den)) if den > 0 else 0.0
    return {"icc": icc, "n": n, "days": k, "per_day": n / k}


def design_effect(rows: Sequence[Mapping], icc: float) -> float:
    """1 + (n̄ − 1)·ICC, con n̄ = operaciones por día con cierres de ESTE grupo."""
    days = {_day_of(r) for r in rows if r.get("exit_t") not in (None, "")}
    nbar = len(rows) / len(days) if days else 1.0
    return max(1.0, 1 + (nbar - 1) * icc)


def mean_read(rs: Sequence[float], deff: float = 1.0) -> dict:
    """E[R] con su dmd frente a 0: el E[R] más pequeño que esta muestra distingue de nada.

    `deff` es el efecto de diseño de la agrupación por día (1 = operaciones independientes); con
    él sale también el IC 95 % por días (`ci95_day`). La lectura no es la de un giro: un E[R] que se
    distingue de 0 se dice, aunque sea por poco (`ER_FRAGILE`), para no esconder una pérdida.
    """
    n = len(rs)
    if n < 2:
        return {"n": n, "mean_r": rs[0] if n else None, "sd_r": None, "mde_r": None,
                "below_mde": None, "verdict": NO_SAMPLE, "deff": deff}
    m, sd = statistics.fmean(rs), statistics.stdev(rs)
    iid = mde(sd, n, ALPHA, POWER)
    if math.isinf(iid):         # sd = 0: todas iguales, no hay dispersión con que medir
        return {"n": n, "mean_r": m, "sd_r": sd, "mde_r": None, "below_mde": None,
                "verdict": NO_SAMPLE, "deff": deff}
    d = iid * math.sqrt(deff)
    ci = [m - Z_CI * d / Z_MDE, m + Z_CI * d / Z_MDE]
    excl = ci[0] > 0 or ci[1] < 0
    return {"n": n, "mean_r": m, "sd_r": sd, "mde_r": d, "mde_iid": iid, "deff": deff,
            "ci95_day": ci, "below_mde": abs(m) < d,
            "verdict": ER_ABOVE if abs(m) >= d else ER_FRAGILE if excl else ER_ZERO}


def diff_read(prev: Sequence[float], cur: Sequence[float], deff_prev: float = 1.0,
              deff_cur: float = 1.0) -> dict:
    """ΔE[R] = E[R](cur) − E[R](prev), con su IC 95 %, su dmd y cuánto haría falta para verlo.

    El error típico es el de Welch con cada varianza multiplicada por su efecto de diseño.
    `n_needed` es lo que pediría, por lado, detectar la diferencia observada con la dispersión
    conjunta; `periods_needed`, cuántos periodos como estos (los dos lados juntos) son. Con los
    datos del diagnóstico de T210 y operaciones independientes: dmd 0,121 R/op, 1 388 por lado,
    ≈ 12 semanas; con la agrupación por día, bastante más.
    """
    na, nb = len(prev), len(cur)
    if na < 2 or nb < 2:
        return {"n_prev": na, "n": nb, "diff": None, "mde": None, "below_mde": None,
                "verdict": NO_SAMPLE}
    ma, mb = statistics.fmean(prev), statistics.fmean(cur)
    sa, sb = statistics.stdev(prev), statistics.stdev(cur)
    va, vb = sa ** 2 * deff_prev / na, sb ** 2 * deff_cur / nb
    se, d = math.sqrt(va + vb), mb - ma
    if se <= 0:
        return {"n_prev": na, "n": nb, "prev_mean_r": ma, "mean_r": mb, "diff": d,
                "mde": None, "below_mde": None, "verdict": NO_SAMPLE}
    dmd, ci = Z_MDE * se, [d - Z_CI * se, d + Z_CI * se]
    pooled = (sa ** 2 * deff_prev + sb ** 2 * deff_cur) / 2
    need = 2 * Z_MDE ** 2 * pooled / d ** 2 if d else math.inf
    return {"n_prev": na, "n": nb, "prev_mean_r": ma, "mean_r": mb, "diff": d, "se": se,
            "ci95": ci, "mde": dmd, "deff": [deff_prev, deff_cur],
            "mde_iid": Z_MDE * math.sqrt(sa ** 2 / na + sb ** 2 / nb),
            "below_mde": abs(d) < dmd, "verdict": _verdict(d, dmd, ci),
            "n_needed": None if math.isinf(need) else math.ceil(need),
            "periods_needed": None if math.isinf(need) else 2 * need / ((na + nb) / 2)}


def cumulative_mde(sd: float, n_prev: int, n_cur: int, deff: float = 1.0) -> float | None:
    """dmd del cambio de un E[R] acumulado cuando la muestra pasa de `n_prev` a `n_cur`.

    Si la muestra anterior está contenida en la actual, el cambio es (n_nuevas / n_cur) × (media
    de las nuevas − media de las anteriores): su dmd es la de esas dos muestras, escalada.
    """
    new = n_cur - n_prev
    if n_prev < 2 or new < 2 or sd <= 0:
        return None
    return new / n_cur * Z_MDE * sd * math.sqrt(deff * (1 / new + 1 / n_prev))


def stops_split(rows: Iterable[Mapping]) -> dict:
    """Topes completos / el resto, con n y USDT de cada lado: la partición que explica el signo."""
    stops, rest, wins = [], [], []
    for r in rows:
        pnl = _f(r.get("pnl_usdt"))
        (stops if str(r.get("reason") or "") == FULL_STOP else rest).append(pnl)
        if _f(r.get("r")) > 0:
            wins.append(pnl)
    sm = statistics.fmean(stops) if stops else None
    wm = statistics.fmean(wins) if wins else None
    return {"stops": {"n": len(stops), "pnl_usdt": sum(stops)},
            "rest": {"n": len(rest), "pnl_usdt": sum(rest)},
            "stop_mean_usdt": sm, "win_mean_usdt": wm,
            "wins_per_stop": abs(sm) / wm if sm is not None and wm else None,
            "definition": STOP_DEF}


def profile_read(rows: Sequence[Mapping], initial: float | None, icc: float = 0.0) -> dict:
    """Lo que acompaña a la utilidad de UN perfil: E[R] con su dmd (corregida por la agrupación
    por día con la `icc` del libro), partición, rentabilidad y drawdown sobre su capital inicial,
    y su curva oficial."""
    rd = mean_read([_f(r.get("r")) for r in rows], design_effect(rows, icc))
    pnl = sum(_f(r.get("pnl_usdt")) for r in rows)
    out = {"sd_r": rd["sd_r"], "mde_r": rd["mde_r"], "mde_iid": rd.get("mde_iid"),
           "deff": rd["deff"], "ci95_day": rd.get("ci95_day"), "below_mde": rd["below_mde"],
           "verdict": rd["verdict"], "split": stops_split(rows),
           "return_pct": pnl / initial if initial else None,
           "return_base": "PnL de lo que cuenta sobre el capital inicial del perfil"}
    if initial:
        out.update(equity_curve(rows, initial))
    return out


def compare(kept: Iterable[Mapping], cur: tuple[int, int], prev: tuple[int, int],
            profiles: Sequence[str], unit: str = "periodos") -> dict:
    """ΔE[R] de un periodo frente al anterior, en total y por perfil, cada uno con su dmd.

    Lleva además, sobre TODO lo que recibe, el reparto por lado y la correlación de los resultados
    diarios: una semana tiene 7 días y con 7 puntos una correlación no se lee.
    """
    kept = list(kept)
    icc = icc_by_day(kept)

    def read(pid: str | None = None) -> dict:
        def sel(t0: int, t1: int) -> list[Mapping]:
            return [r for r in kept if t0 <= _f(r.get("exit_t")) < t1
                    and (pid is None or str(r.get("profile")) == pid)]
        a, b = sel(*prev), sel(*cur)
        return diff_read([_f(r.get("r")) for r in a], [_f(r.get("r")) for r in b],
                         design_effect(a, icc["icc"]), design_effect(b, icc["icc"]))

    span = [int(min((_f(r.get("exit_t")) for r in kept), default=0)),
            int(max((_f(r.get("exit_t")) for r in kept), default=0))]
    return {"window": list(cur), "prev_window": list(prev), "note": POWER_NOTE, "unit": unit,
            "icc": icc, "total": read(), "by_profile": {p: read(p) for p in profiles},
            "book": {"span": span, "sides": sides(kept), "daily_corr": daily_corr(kept, profiles)}}
