"""Caso de nulidad de T221: el IC 95 % por bloques del ΔIC de los pesos por régimen.

La medida es `regime_weights.block_delta`: ΔIC de Spearman (síntesis por régimen − plana) contra
el log-retorno a 4 velas, con su IC 95 % por bootstrap emparejado en bloques de 30 días. Sostiene
las dos puertas de T221 (`PLAN/notas/T221_preregistro.md` §5): su error típico da la mejora mínima
detectable (MDE ≤ 0,01, puerta 1) y su IC tiene que excluir el 0 por abajo con ΔIC ≥ +0,01
(puerta 2). La nulidad juzga lo más débil de la segunda, **el IC por sí solo**: si con retornos
sin señal excluye el 0 por abajo más del 2,5 % de las veces, el bootstrap es demasiado estrecho
(y el MDE, demasiado optimista); si no, la puerta entera, que además pide +0,01, tampoco.

La base tiene la forma del panel de T221 (2026-11-29): un instante cada 4 h durante ≈ 690 días
(4 146, la mitad de prueba), dos agentes con sesgo persistente (AR(1), φ = 0,97: una opinión dura
días), el régimen como una cadena de Markov con el reparto medido (84 % rango, 14 % alta
volatilidad, 1–2 % cada tendencia; ≈ 8 días seguidos en cada uno), multiplicadores solo en alta
volatilidad (0,5 y 1,5, como el candidato de §4), y retornos de colas gruesas (t de Student de 4
gl) con el doble de volatilidad en alta volatilidad, sin relación con ningún sesgo.

Lo que mostró (2026-11-29, `PLAN/notas/T221_veredicto.md` §4): 5 de 100 por abajo, dentro de
los 7 admisibles; en 200 series más, el error típico del bootstrap es el 91 % de la sd real del
ΔIC y el IC excluye el 0 el 4 % por abajo y el 3 % por arriba. Algo estrecho con 24 bloques:
el MDE sale ≈ 9 % optimista y un «no se adopta» es conservador.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

from eim.analytics.nulls import NullResult, fpr
from eim.analytics.regime_weights import REGIMES, block_delta

REG_N = 4146                        # instantes de la mitad de prueba de T221
REG_STEP_MS = 4 * 3_600_000         # un instante cada 4 velas de 1 h
REG_PHI = 0.97                      # persistencia del sesgo de cada agente entre instantes
REG_STAY = 0.98                     # probabilidad de seguir en el mismo régimen 4 h después
REG_SHARE = np.array([0.014, 0.009, 0.839, 0.138])   # reparto de REGIMES en el panel de T221
REG_SIGMA = 0.01                    # volatilidad del log-retorno a 4 h (orden de BTC)
REG_VOL = np.array([1.0, 1.0, 1.0, 2.0])             # volatilidad relativa en cada régimen
# multiplicador de cada uno de los dos agentes en cada régimen: solo se mueve alta volatilidad
REG_M = np.array([[1.0, 1.0], [1.0, 1.0], [1.0, 1.0], [0.5, 1.5]])
assert REGIMES[-1] == "volatile"


def signals(seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(síntesis por régimen, plana, instantes en ms, régimen): fijos en todas las repeticiones."""
    rng = np.random.default_rng(seed)
    e = rng.normal(0.0, 1.0, (REG_N, 2))
    a = lfilter([np.sqrt(1 - REG_PHI ** 2)], [1.0, -REG_PHI], e, axis=0)
    stay = rng.random(REG_N) < REG_STAY
    jump = rng.choice(len(REG_SHARE), REG_N, p=REG_SHARE)
    g = np.empty(REG_N, dtype=int)
    g[0] = jump[0]
    for i in range(1, REG_N):
        g[i] = g[i - 1] if stay[i] else jump[i]
    w = REG_M[g]
    x = (w * a).sum(axis=1) / w.sum(axis=1)
    return x, a.mean(axis=1), np.arange(REG_N) * REG_STEP_MS, g


def returns(g: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Log-retornos a 4 h sin señal: t de Student de 4 gl, más volátiles en alta volatilidad."""
    return REG_VOL[g] * rng.standard_t(4, g.size) * REG_SIGMA / np.sqrt(2.0)


def regime_case(reps: int, seed: int, level: float = 0.025) -> NullResult:
    """`block_delta` (la función real, con sus 1 000 remuestreos) sobre retornos sin señal: ¿su
    IC 95 % excluye el 0 por abajo más que el 2,5 % que promete?"""
    x, x0, t, g = signals(seed)

    def detect(y: np.ndarray) -> bool:
        ci = block_delta(x, x0, y, t)["ci95"]
        return ci is not None and ci[0] > 0

    return fpr("ruido", lambda rng: returns(g, rng), detect, reps, level, seed + 1)
