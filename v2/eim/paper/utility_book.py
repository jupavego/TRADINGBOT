"""El libro como UNA apuesta (T210): lado, correlación diaria entre perfiles y curva oficial.

Puro: filas que ya cuentan (`universe.result_rows`) → cifras. Lo usa `utility_read`; vive aparte
para que cada pieza quede por debajo de las 300 líneas.

- `sides`: el 91 % de las operaciones del 2026-11-23 eran cortas: los cuatro perfiles toman el
  mismo lado, así que no son cuatro muestras independientes.
- `daily_corr`: cuánto se mueven juntos sus resultados diarios y cuántas muestras independientes
  equivalen. El 2026-12-14 la media entre los tres perfiles activos daba ρ̄ ≈ 0,24 (≈ 2 de 3):
  comparten lado, pero no todo el resultado.
- `equity_curve`: la curva de capital OFICIAL de un perfil, para dibujarla y leer su drawdown al
  lado de la vista recalculada del bróker, sin crear una tercera contabilidad.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from itertools import combinations

MIN_ACTIVE_DAYS = 10        # días con cierres para entrar en la correlación media
CORR_NOTE = ("correlación de Pearson del PnL diario en USDT (día UTC del cierre; un día sin "
             "cierres vale 0) entre cada par de perfiles; la media y las muestras equivalentes "
             "(k / (1 + (k − 1)·ρ̄)) solo con los perfiles de al menos "
             f"{MIN_ACTIVE_DAYS} días con cierres")
EQ_BASE = ("curva de capital oficial: capital inicial del perfil + PnL acumulado de las "
           "operaciones que cuentan (T144), por cierre; descenso sobre el pico")


def _f(x: object) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


def sides(rows: Iterable[Mapping]) -> dict:
    """Reparto por lado: cuántas cortas y cuántas largas (el sesgo que hace de los cuatro uno)."""
    n = short = 0
    for r in rows:
        n += 1
        short += int(_f(r.get("side")) < 0)
    return {"n": n, "short": short, "long": n - short,
            "short_share": short / n if n else None, "long_share": (n - short) / n if n else None}


def _day(t: float) -> str:
    return datetime.fromtimestamp(t / 1000, tz=UTC).strftime("%Y-%m-%d")


def _pearson(x: Sequence[float], y: Sequence[float]) -> float | None:
    if len(x) < 3:
        return None
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    sxx, syy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def daily_corr(rows: Iterable[Mapping], profiles: Sequence[str]) -> dict:
    """Correlación de los resultados diarios entre perfiles y las muestras que equivalen."""
    by: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if r.get("exit_t") in (None, ""):
            continue
        by[str(r.get("profile"))][_day(_f(r.get("exit_t")))] += _f(r.get("pnl_usdt"))
    days = sorted({d for p in profiles for d in by.get(p, {})})
    series = {p: [by.get(p, {}).get(d, 0.0) for d in days] for p in profiles}
    active = {p: len(by.get(p, {})) for p in profiles}
    pairs = [{"a": a, "b": b, "rho": _pearson(series[a], series[b])}
             for a, b in combinations(profiles, 2)]
    elig = [p for p in profiles if active[p] >= MIN_ACTIVE_DAYS]
    rhos = [x["rho"] for x in pairs if x["a"] in elig and x["b"] in elig and x["rho"] is not None]
    rho = statistics.fmean(rhos) if rhos else None
    k = len(elig)
    n_eff = (k / (1 + (k - 1) * rho) if rho is not None and k >= 2 and 1 + (k - 1) * rho > 0
             else None)
    return {"n_days": len(days), "active_days": active, "pairs": pairs, "eligible": elig,
            "mean_rho": rho, "n_eff": n_eff, "note": CORR_NOTE}


def equity_curve(rows: Sequence[Mapping], initial: float) -> dict:
    """Curva de capital OFICIAL de un perfil (capital inicial + PnL acumulado de lo que cuenta, por
    cierre): su máximo descenso sobre el pico y un punto por día UTC para dibujarla al lado de la
    vista del bróker. Misma forma que el drawdown de la ficha, otra contabilidad declarada."""
    ordered = sorted(rows, key=lambda r: (_f(r.get("exit_t")), str(r.get("ledger_id") or "")))
    eq = peak = initial
    dd_usdt = dd_pct = 0.0
    daily: dict[str, tuple[int, float]] = {}
    for r in ordered:
        eq += _f(r.get("pnl_usdt"))
        peak = max(peak, eq)
        if peak - eq > dd_usdt:
            dd_usdt, dd_pct = peak - eq, (peak - eq) / peak if peak > 0 else 1.0
        t = int(_f(r.get("exit_t")))
        daily[_day(t)] = (t, eq)
    return {"dd": {"usdt": dd_usdt, "pct": dd_pct, "base": EQ_BASE},
            "curve": [[t, round(v, 2)] for t, v in sorted(daily.values())]}
