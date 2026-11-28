"""La calibración juzgada con su muestra (T224). Puro.

T216 encontró que los dos umbrales fijos de la calibración ven señal en el ruido: un pronóstico
**perfecto** con muestra efectiva 30 pasa el ECE de 0,05 en el 35 % de las muestras, y uno sin
información «mejora a la caminata» (skill > 0,02) en el 7,6 %. Con poca muestra, el ECE tiene
sesgo al alza y el skill tiene un error típico grande. Aquí se juzgan contra su propia nulidad:

- `ece_null`: lo que daría de ECE un pronóstico **perfecto con estas mismas probabilidades y esta
  misma muestra**. Se remuestrean los resultados desde las probabilidades del propio pronóstico.
  Como los horizontes se solapan, el resultado de cada origen sale de la suma móvil de un horizonte
  de una caminata latente (los orígenes vecinos comparten casi todo su camino, como en vivo). Los
  escenarios van en su orden natural (bear < neutral < bull), con la misma regla de tramos que
  `calibration.calibration_curve`.
- `skill_ci`: el IC del Brier skill por bloques móviles de un horizonte (bootstrap), con el valor
  crítico de una t de Student con tantos grados de libertad como bloques menos uno.

Semilla fija: la misma muestra da siempre el mismo umbral.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
from scipy.special import ndtr
from scipy.stats import t as student

if TYPE_CHECKING:
    from eim.forecast.calibration import Outcome

ORDER = ("bear", "neutral", "bull")
BINS = 10
SEED = 224
ECE_REPS = 400
SKILL_REPS = 2000
TOL = 1e-9   # con todas las probabilidades en un mismo tramo, el ECE es 0 por construcción


def exceeds(ece: float | None, null: dict | None, key: str = "p95") -> bool:
    """¿El ECE pasa del cuantil `key` de su nulidad, más allá del redondeo?"""
    lim = (null or {}).get(key)
    return ece is not None and lim is not None and ece > lim + TOL


def _order(outs: Sequence[Outcome]) -> list[Outcome]:
    return sorted(outs, key=lambda o: o.made_at)


def _ece(p: np.ndarray, y: np.ndarray, bins: np.ndarray, n: int) -> np.ndarray:
    """ECE de `calibration.summarize` para cada fila de `y` (reps × n × 3), vectorizado."""
    r = (p[None, :, :] - y).reshape(y.shape[0], -1)               # p − acierto, por casilla
    reps = y.shape[0]
    idx = bins.reshape(-1)[None, :] + BINS * np.arange(reps)[:, None]
    sums = np.bincount(idx.reshape(-1), weights=r.reshape(-1), minlength=BINS * reps)
    return np.abs(sums.reshape(reps, BINS)).sum(axis=1) / (3 * n)


def ece_null(outs: Sequence[Outcome], horizon: int, reps: int = ECE_REPS, seed: int = SEED,
             qs: tuple[float, ...] = (0.95, 0.99)) -> dict | None:
    """Cuantiles del ECE de un pronóstico perfecto con estas probabilidades y esta muestra."""
    xs = _order(outs)
    n = len(xs)
    if n < 2 or horizon < 1:
        return None
    p = np.array([[o.probs[k] for k in ORDER] for o in xs], dtype=float)
    bins = np.minimum((p * BINS).astype(int), BINS - 1)
    rng = np.random.default_rng(seed)
    z = np.cumsum(rng.standard_normal((reps, n + horizon)), axis=1)
    z = np.concatenate([np.zeros((reps, 1)), z], axis=1)
    s = (z[:, horizon:horizon + n] - z[:, :n]) / math.sqrt(horizon)   # suma móvil, N(0, 1)
    u = ndtr(s)
    cum = np.cumsum(p, axis=1)
    cat = (u[:, :, None] > cum[None, :, :2]).sum(axis=2)               # 0 bear, 1 neutral, 2 bull
    y = np.zeros((reps, n, 3))
    np.put_along_axis(y, cat[:, :, None], 1.0, axis=2)
    e = _ece(p, y, bins, n)
    return {"reps": reps, "seed": seed, "horizon": horizon, "mean": float(e.mean()),
            **{f"p{round(100 * q)}": float(np.quantile(e, q)) for q in qs},
            "method": "resultados remuestreados desde las propias probabilidades, con el solape "
                      "de un horizonte (T224)"}


def skill_ci(outs: Sequence[Outcome], horizon: int, reps: int = SKILL_REPS,
             seed: int = SEED) -> dict | None:
    """Brier skill frente a la caminata con su IC 95 % por bloques móviles de un horizonte."""
    xs = _order(outs)
    n = len(xs)
    h = max(1, min(horizon, n))
    b = np.array([o.brier for o in xs], dtype=float)
    rw = np.array([o.brier_rw for o in xs], dtype=float)
    if n < 2 or rw.sum() <= 0:
        return None
    k = math.ceil(n / h)
    if k < 2:
        return None
    cb, crw = np.concatenate([[0.0], np.cumsum(b)]), np.concatenate([[0.0], np.cumsum(rw)])
    starts = np.random.default_rng(seed).integers(0, n - h + 1, size=(reps, k))
    sb = (cb[starts + h] - cb[starts]).sum(axis=1)
    srw = (crw[starts + h] - crw[starts]).sum(axis=1)
    boot = 1.0 - sb / srw
    skill = 1.0 - b.sum() / rw.sum()
    se = float(boot.std(ddof=1))
    crit = float(student.ppf(0.975, k - 1))
    lo, hi = skill - crit * se, skill + crit * se
    return {"skill": float(skill), "se": se, "lo": float(lo), "hi": float(hi), "blocks": k,
            "reps": reps, "seed": seed,
            "verdict": "mejora" if lo > 0 else ("peor" if hi < 0 else "no se distingue"),
            "method": f"bootstrap por bloques de {h} (un horizonte), t con {k - 1} gl (T224)"}
