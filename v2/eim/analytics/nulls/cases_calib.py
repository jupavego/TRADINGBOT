"""Los casos de nulidad de la calibración (T216): Brier skill, ECE y muestra efectiva.

La base es un pronosticador **perfectamente calibrado**: una caminata con una deriva diaria que
él conoce, así que sus probabilidades de escenario varían como en vivo (≈ 0,15–0,45 para «bull»)
y aciertan en frecuencia por construcción. Los resultados se solapan como los reales: 750
pronósticos a 25 velas son una muestra efectiva de 30, la de las auditorías de noviembre
(29,5). Las tres medidas se corren con sus funciones reales (`calibration.summarize`,
`calib_watch.assess`, `levers.calibration_opps`).
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np

from eim.analytics.audit import levers
from eim.analytics.nulls import NullResult, noise_fpr, permutation_fpr
from eim.forecast.calib_watch import WatchParams, assess
from eim.forecast.calibration import IDS, Outcome, summarize

CAL_H = WatchParams().horizon      # 25: el horizonte que publica el panel
CAL_N = 750                        # pronósticos evaluados → muestra efectiva 30
CAL_SIGMA = 0.005                  # volatilidad por vela
CAL_K = 0.524                      # semiancho del neutral en σ·√h: 40 % neutral, 30 % a cada lado
CAL_DRIFT = 0.0004                 # sd de la deriva por vela de cada día (la conoce el pronóstico)
DAY = 24
_ND = NormalDist()


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


def drift(seed: int) -> np.ndarray:
    """La deriva por vela: constante dentro de cada día, distinta entre días."""
    days = (CAL_N + CAL_H + 1) // DAY + 1
    d = np.random.default_rng(seed).normal(0.0, CAL_DRIFT, days)
    return np.repeat(d, DAY)[:CAL_N + CAL_H + 1]


def forecasts(mu: np.ndarray) -> list[dict[str, float]]:
    """Las probabilidades calibradas de cada origen, dada la deriva de su horizonte."""
    s = CAL_SIGMA * np.sqrt(CAL_H)
    band = CAL_K * s
    out = []
    for i in range(CAL_N):
        m = float(mu[i + 1:i + 1 + CAL_H].sum())
        bull, bear = 1 - _ND.cdf((band - m) / s), _ND.cdf((-band - m) / s)
        out.append({"bull": bull, "neutral": 1 - bull - bear, "bear": bear})
    return out


def outcomes(shocks, mu: np.ndarray, probs: list[dict[str, float]]) -> list[Outcome]:
    """Lo ocurrido en cada horizonte y su Brier frente a la caminata sin deriva."""
    lr = np.cumsum(mu + np.asarray(shocks, dtype=float))
    band = CAL_K * CAL_SIGMA * np.sqrt(CAL_H)
    rw = {"bull": 1 - _ND.cdf(CAL_K), "neutral": _ND.cdf(CAL_K) - _ND.cdf(-CAL_K),
          "bear": _ND.cdf(-CAL_K)}
    out = []
    for i, p in enumerate(probs):
        ret = float(lr[i + CAL_H] - lr[i])
        real = "neutral" if abs(ret) < band else ("bull" if ret > 0 else "bear")
        out.append(Outcome(
            made_at=i * 3_600_000, realized=real, ret=ret, probs=p,
            top=max(IDS, key=lambda k: p[k]), brier=sum((p[k] - (k == real)) ** 2 for k in IDS),
            brier_rw=sum((rw[k] - (k == real)) ** 2 for k in IDS), pinball=None,
            pinball_rw=None, dir_pred=_sign(p["bull"] - p["bear"]), dir_real=_sign(ret)))
    return out


def _report(shocks, mu, probs) -> dict:
    return summarize(outcomes(shocks, mu, probs), CAL_H)


def _base(seed: int) -> tuple[np.ndarray, np.ndarray, list[dict[str, float]]]:
    mu = drift(seed)
    shocks = np.random.default_rng(seed + 7).normal(0.0, CAL_SIGMA, mu.size)
    return shocks, mu, forecasts(mu)


def bias_detect(rep: dict) -> bool:
    """¿La auditoría señala un escenario descalibrado (`calib_sesgo_*`, con su n efectiva)?"""
    return any(o["id"].startswith("calib_sesgo_") for o in levers.calibration_opps(rep))


def ece_detect(rep: dict) -> bool:
    """¿El vigía pide vigilar por el error de calibración? (Desde T224, contra su nulidad.)"""
    return any(r.startswith("error de calibración") for r in assess(rep, WatchParams())["reasons"])


def bias_case(reps: int, seed: int) -> NullResult:
    """Muestra efectiva: el sesgo de escenario de la auditoría sobre un pronóstico calibrado."""
    shocks, mu, probs = _base(seed)
    return noise_fpr(shocks, lambda z: bias_detect(_report(z, mu, probs)), reps=reps,
                     seed=seed + 1, prices=False)


def ece_case(reps: int, seed: int) -> NullResult:
    """ECE: el umbral del vigía sobre un pronóstico calibrado, con la muestra efectiva de 30."""
    shocks, mu, probs = _base(seed)
    return noise_fpr(shocks, lambda z: ece_detect(_report(z, mu, probs)), reps=reps,
                     seed=seed + 1, prices=False)


def skill_case(reps: int, seed: int) -> NullResult:
    """Brier skill: los días de pronóstico barajados frente a los de resultado. Nivel 2,5 %: el
    de que un IC 95 % excluya el 0 por arriba.

    Barajar los días quita toda la información del pronóstico y conserva lo demás (cuánto varían
    sus probabilidades y cuánto persisten), así que «mejoran a la caminata aleatoria» es aquí
    siempre un falso positivo. Se lee la frase que publica `calibration.verdict` (desde T224, con
    el IC del skill por bloques).
    """
    shocks, mu, probs = _base(seed)
    days = CAL_N // DAY + 1

    def detect(perm) -> bool:
        moved = []
        for i in range(CAL_N):
            j = int(perm[i // DAY]) * DAY + i % DAY
            moved.append(probs[j] if j < CAL_N else probs[i])
        rep = _report(shocks, mu, moved)
        return any(v.startswith("Las probabilidades mejoran") for v in rep.get("verdict", []))

    return permutation_fpr(np.arange(days), detect, reps=reps, level=0.025, seed=seed + 1)
