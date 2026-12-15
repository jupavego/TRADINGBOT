"""Nulidades de T210: la utilidad por perfil leída con su dmd y la agrupación por día del libro.

Ruido con la forma de la escalera del libro oficial (acierto ≈ 80 %, ganadora ≈ +0,14 R, perdedora
≈ −1,1 R) y media cero, más un **choque común por día**: las operaciones que cierran el mismo día
comparten el camino del BTC. La intensidad sale de lo medido en el libro oficial el 2026-12-14
(ICC 0,091 con ~24 operaciones por día: el error típico agrupado por día era 1,70 veces el que
supone operaciones independientes). Sin ese choque la nulidad sería demasiado fácil: una dmd que
ignore la agrupación pasa sobre ruido independiente y falla sobre este (control en las pruebas).

Los dos casos corren la cadena de producción: `utility_read.compare` (la ICC se estima con todo
el «libro» sintético, como hace el informe con el libro real) y `utility_read.profile_read`.
"""

from __future__ import annotations

import numpy as np

from eim.analytics.nulls import NullResult, fpr
from eim.paper import utility_read as ur

DAY_MS = 86_400_000
WEEKS = 8                   # el «libro» del que se estima la ICC (≈ los 51 días del 2026-12-14)
PER_DAY_TOTAL = 33          # ~230 operaciones por semana, como W46–W47
PER_DAY_PROFILE = 10        # un perfil activo: 524 / 48 días en moderado
WIN_RATE = 0.80
DAY_SD = 0.16               # choque diario: ICC ≈ 0,09 con la varianza de la escalera (≈ 0,26)


def book(rng: np.random.Generator, per_day: int, day_sd: float = DAY_SD,
         weeks: int = WEEKS) -> list[dict]:
    """Un libro sin ventaja: escalera con media cero y un choque común por día."""
    rows: list[dict] = []
    for d in range(weeks * 7):
        n = int(rng.poisson(per_day))
        win = rng.random(n) < WIN_RATE
        r = np.where(win, rng.normal(0.14, 0.12, n), rng.normal(-1.10, 0.12, n))
        r = r - (WIN_RATE * 0.14 + (1 - WIN_RATE) * -1.10) + rng.normal(0.0, day_sd)
        rows += [{"r": float(x), "exit_t": d * DAY_MS + 3_600_000 * (1 + i % 20),
                  "profile": "p"} for i, x in enumerate(r)]
    return rows


def says_turn(rows: list[dict], clustered: bool = True) -> bool:
    """¿La lectura semanal publica un giro (ΔE[R] por encima de su dmd) entre las dos últimas
    semanas? `clustered=False` es el control: la dmd de operaciones independientes."""
    w = 7 * DAY_MS
    end = WEEKS * w
    if clustered:
        d = ur.compare(rows, (end - w, end), (end - 2 * w, end - w), ["p"])["total"]
    else:
        a = [x["r"] for x in rows if end - 2 * w <= x["exit_t"] < end - w]
        b = [x["r"] for x in rows if end - w <= x["exit_t"] < end]
        d = ur.diff_read(a, b)
    return d["verdict"] == ur.ABOVE


def says_nonzero(rows: list[dict], clustered: bool = True) -> bool:
    """¿El E[R] de un perfil se publica como distinto de 0 (IC 95 % por días que excluye el 0)?"""
    icc = ur.icc_by_day(rows)["icc"] if clustered else 0.0
    return ur.profile_read(rows, None, icc)["verdict"] in (ur.ER_ABOVE, ur.ER_FRAGILE)


def delta_case(reps: int, seed: int, *, clustered: bool = True,
               day_sd: float = DAY_SD) -> NullResult:
    return fpr("ruido", lambda rng: book(rng, PER_DAY_TOTAL, day_sd),
               lambda rows: says_turn(rows, clustered), reps, 0.05, seed)


def mean_case(reps: int, seed: int, *, clustered: bool = True,
              day_sd: float = DAY_SD) -> NullResult:
    return fpr("ruido", lambda rng: book(rng, PER_DAY_PROFILE, day_sd),
               lambda rows: says_nonzero(rows, clustered), reps, 0.05, seed)
