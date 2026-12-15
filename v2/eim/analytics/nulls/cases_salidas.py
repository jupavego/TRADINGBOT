"""Casos de nulidad de T135: el veredicto del A/B de M8 y su IC por bloques de día.

Las dos medidas son las funciones reales del A/B (`eim.paper.exits.ab_live.verdict` y
`eim.paper.exits.stats.paired_ci`), sin copiarlas. La nulidad es la exacta de un A/B emparejado,
«M8 no cambia nada»: en cada par se intercambian las etiquetas M0/M8, es decir, se cambia el
signo de la diferencia. **Por bloques de día**, porque las ideas de un mismo día se parecen
(`PLAN/notas/T135_ab_m8.md`, «la unidad que manda es el día») y es esa dependencia la que el
bootstrap por días tiene que absorber: todos los pares de un día cambian de signo a la vez.

La base sintética tiene la forma del panel del veredicto (2026-12-07,
`reports/t135_ab/veredicto.json`), medida en `scripts/t135_nulidad_real.py`: 29 días con
operaciones, de 14 a 100 pares por día; R de la escalera menos su costo para M0 (`cases.ladder`)
y, para M8, la misma operación más una diferencia que es 0 cuando M8 no apartó el SL y, cuando sí,
de colas gruesas (t de Student de 4,7 gl) con un componente común a todo el día (ver `AB_*`).
Las mismas funciones corren sobre el panel real (`real_panel`) en ese script.

- `verdict_case`: la regla pre-registrada (ΔE[R] > 0 y el IC contiene +0,0493, la estimación de
  T134). No pide que el IC excluya el 0. **No pasa:** dice PASA a una M8 sin efecto el 10 % de
  las veces sobre el panel real (40 de 400) y el 23 % sobre el sintético (2026-12-09).
- `ci_case`: la lectura estricta, que el IC 95 % por días excluya el 0 por abajo (nivel 2,5 %).
  Pasa, algo estrecha: 3,75 % sobre el panel real y 3,25 % sobre el sintético.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from eim.analytics.nulls import NullResult, permutation_fpr
from eim.analytics.nulls.cases import COST_R, ladder
from eim.paper.exits import ab_live, stats

AB_DAYS = 29                 # días con operaciones en el veredicto
AB_PER_DAY = 49.2            # pares por día (1 426 / 29), muy desiguales: de 14 a 100 (sd 19)
AB_DAY_SHAPE = 7.5           # forma de la gamma de la intensidad de cada día (sd ≈ 19)
AB_MIN_DAY = 10
AB_SAME = 0.203              # pares en que M8 no apartó el SL (289 de 1 426): diferencia 0
AB_SD = 0.339                # sd propia de la diferencia cuando M8 apartó el SL (total 0,349)
AB_DF = 4.7                  # gl de la t de esa diferencia: curtosis en exceso ≈ 8,6 (8,9 real)
AB_DAY_SD = 0.084            # sd del componente común de un día: la sd de las medias por día
                             # es 0,080 frente a 0,043 si los pares fueran independientes
AB_WEEKS = 4.15625           # semanas del veredicto (inicio 08-nov, velas hasta 07-dic 02:15)
#: Lo congelado en `eim/paper/exits/versions/t135_ab_m8_v1.json` que usa la regla (una prueba
#: comprueba que coincide con el archivo).
AB_FROZEN = {"min_weeks": 4, "required_n": 315, "required_days": 21, "reps": 5000,
             "level": 0.95, "t134": {"delta": 0.04933457079479972}}


class Panel(NamedTuple):
    """Pares emparejados: R de M0 y de M8 intercalados, sus etiquetas y el día de cada par."""

    vals: np.ndarray         # [M0, M8] de cada par, en orden
    labels: np.ndarray
    blocks: list[int]        # el día de cada etiqueta: un día cambia de signo entero
    day: np.ndarray          # el día de cada par
    weeks: float = AB_WEEKS


def real_panel(r0, r8, day, weeks: float = AB_WEEKS) -> Panel:
    """El panel de unos pares dados (los reales, en `scripts/t135_nulidad_real.py`)."""
    r0, r8, day = (np.asarray(x, dtype=float) for x in (r0, r8, day))
    day = day.astype(np.int64)
    labels = np.array([ab_live.BASE, ab_live.CANDIDATE] * day.size)
    return Panel(np.column_stack([r0, r8]).ravel(), labels,
                 [int(x) for x in np.repeat(day, 2)], day, weeks)


def panel(seed: int) -> Panel:
    """La base sintética con la forma del panel del veredicto."""
    rng = np.random.default_rng(seed)
    lam = rng.gamma(AB_DAY_SHAPE, AB_PER_DAY / AB_DAY_SHAPE, AB_DAYS)
    per_day = np.maximum(AB_MIN_DAY, rng.poisson(lam))
    day = np.repeat(np.arange(AB_DAYS), per_day)
    n = day.size
    r0 = ladder(rng, n) - COST_R
    common = rng.normal(0.0, AB_DAY_SD, AB_DAYS)[day]
    own = rng.standard_t(AB_DF, n) * AB_SD * np.sqrt((AB_DF - 2.0) / AB_DF)
    d = np.where(rng.random(n) < AB_SAME, 0.0, common + own)
    return real_panel(r0, r0 + d, day)


def _diffs(p: Panel, lab: np.ndarray) -> list[tuple[int, float]]:
    """(día, M8 − M0) de cada par con las etiquetas que tocan."""
    first, second = p.vals[0::2], p.vals[1::2]
    d = np.where(lab[0::2] == ab_live.CANDIDATE, first - second, second - first)
    return list(zip(p.day.tolist(), d.tolist(), strict=True))


def _ci(diffs: list[tuple[int, float]]) -> tuple[float, float]:
    rng = np.random.default_rng(AB_FROZEN["reps"])
    return stats.paired_ci(diffs, AB_FROZEN["reps"], AB_FROZEN["level"], rng)


def says_pass(p: Panel, lab: np.ndarray) -> bool:
    """¿La regla congelada (`ab_live.verdict`) dice PASA con estas etiquetas?"""
    diffs = _diffs(p, lab)
    ev = {"n": len(diffs), "days": len(set(p.day.tolist())), "weeks": p.weeks,
          "mechanics_changed": False, "delta": float(np.mean([x for _, x in diffs])),
          "ci": list(_ci(diffs))}
    return ab_live.verdict(ev, AB_FROZEN)["state"] == ab_live.PASS


def excludes_zero(p: Panel, lab: np.ndarray) -> bool:
    """¿El IC 95 % por días (`stats.paired_ci`) excluye el 0 por abajo?"""
    return _ci(_diffs(p, lab))[0] > 0


def verdict_fpr(p: Panel, reps: int, seed: int, level: float = 0.05) -> NullResult:
    return permutation_fpr(p.labels, lambda lab: says_pass(p, lab), reps=reps, level=level,
                           seed=seed, blocks=p.blocks)


def ci_fpr(p: Panel, reps: int, seed: int, level: float = 0.025) -> NullResult:
    return permutation_fpr(p.labels, lambda lab: excludes_zero(p, lab), reps=reps, level=level,
                           seed=seed, blocks=p.blocks)


def exact_p(p: Panel, reps: int, seed: int) -> float:
    """p a una cola del ΔE[R] medio frente al signo de cada día barajado (la nulidad exacta):
    lo mismo que `permute` por bloques, con los días sumados una vez."""
    d = np.array([x for _, x in _diffs(p, p.labels)])
    _, inv = np.unique(p.day, return_inverse=True)
    sums = np.bincount(inv, weights=d)
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(reps, sums.size))
    null = signs @ sums / d.size
    return float((1 + np.sum(null >= d.mean())) / (1 + reps))


def verdict_case(reps: int, seed: int, level: float = 0.05) -> NullResult:
    """`ab_live.verdict` con el signo de cada día barajado: ¿cuántas veces dice PASA una M8 que
    no cambia nada?"""
    return verdict_fpr(panel(seed), reps, seed + 1, level)


def ci_case(reps: int, seed: int, level: float = 0.025) -> NullResult:
    """`stats.paired_ci` (bootstrap de días, 5 000 remuestreos) con el signo de cada día
    barajado: ¿su IC 95 % excluye el 0 por abajo más que el 2,5 % que promete?"""
    return ci_fpr(panel(seed), reps, seed + 1, level)
