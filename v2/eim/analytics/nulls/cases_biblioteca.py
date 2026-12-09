"""Casos de nulidad de las medidas de la biblioteca (T232): `(reps, semilla) -> NullResult`.

Cada caso llama a la **función real** de la medida (`eim.library.learn.measures`) sobre datos sin
señal con la forma de los reales: R por operación con la forma de la escalera (muchas ganancias
pequeñas, pocas pérdidas de casi 1 R; `cases.ladder`) y pronósticos espaciados un horizonte. Los
tamaños son los de la primera mirada del pre-registro (`PLAN/notas/T232_preregistro.md` §2).
"""

from __future__ import annotations

import numpy as np

from eim.analytics.nulls import NullResult, fpr, noise, permutation_fpr
from eim.analytics.nulls.cases import COST_R, ladder
from eim.library.learn import measures as M

# M1: en la primera mirada el grupo menor (contradichas, hoy 0) llega a 30; las respaldadas son
# la mayoría (T155: 250 de 250).
BACKED_N, CONTRA_N = 120, 30
# M2: las 9 versiones de la familia `literatura`, cada una con la muestra mínima de su mirada.
RULE_N, RULES = 30, M.MIN_VERSIONS
# M3: la primera mirada (T1 de `lit_tilt_v1`): 300 pronósticos sin solape, ~ 1/3 con neto ≠ 0.
TILT_N, TILT_ACTIVE = 300, 0.35
H25_MS = 25 * 3_600_000


def respaldo_case(reps: int, seed: int) -> NullResult:
    """M1 · permutación: la postura (respaldada/contradicha) barajada entre ideas."""
    rng = np.random.default_rng(seed)
    vals = ladder(rng, BACKED_N + CONTRA_N) - COST_R
    labels = np.array([1] * BACKED_N + [-1] * CONTRA_N)

    def detect(lab) -> bool:
        res = M.backed_vs_contra(vals[lab == 1].tolist(), vals[lab == -1].tolist())
        return res["excludes_zero"] != 0

    return permutation_fpr(labels, detect, reps=reps, level=M.ALPHA_LOOK, seed=seed + 1)


def regla_case(reps: int, seed: int) -> NullResult:
    """M2 · ruido: R de media cero con las colas de la escalera para las 9 versiones; «ve señal»
    si el IC Bonferroni de alguna excluye el 0."""
    base = ladder(np.random.default_rng(seed), RULE_N * RULES)

    def make(rng: np.random.Generator) -> dict[str, list[float]]:
        x = noise(base, rng, prices=False, fat_tails=True)
        return {f"v{i}": x[i * RULE_N:(i + 1) * RULE_N].tolist() for i in range(RULES)}

    return fpr("ruido", make, lambda g: M.rule_net(g)["any_excludes"], reps, M.ALPHA_LOOK,
               seed + 1)


def _outcomes(rng: np.random.Generator):
    from eim.forecast.calibration import Outcome

    outs = []
    for i in range(TILT_N):
        p = rng.dirichlet([6.0, 5.0, 6.0])
        probs = {"bull": float(p[0]), "neutral": float(p[1]), "bear": float(p[2])}
        real = str(rng.choice(["bull", "neutral", "bear"], p=p))
        outs.append(Outcome(made_at=1_790_000_000_000 + i * H25_MS, realized=real, ret=0.0,
                            probs=probs, top=max(probs, key=probs.get), brier=0.0, brier_rw=0.0,
                            pinball=None, pinball_rw=None, dir_pred=0, dir_real=0))
    return outs


def ajuste_case(reps: int, seed: int) -> NullResult:
    """M3 · permutación: el neto de `literature` de cada pronóstico barajado entre pronósticos
    (sin información sobre el resultado); «ve señal» si los criterios dan `ACEPTA`."""
    from eim.forecast.lit_tilt import load_config
    from eim.literature.tilt_eval import Row

    rng = np.random.default_rng(seed)
    outs = _outcomes(rng)
    nets = []
    for _ in range(TILT_N):
        if rng.random() < TILT_ACTIVE:
            b = float(rng.uniform(-1, 1))
            nets.append({"bull": b, "neutral": 0.0, "bear": -b})
        else:
            nets.append({"bull": 0.0, "neutral": 0.0, "bear": 0.0})
    cfg = load_config()

    def detect(perm) -> bool:
        rows = [Row(o, nets[int(j)]) for o, j in zip(outs, perm, strict=True)]
        return M.tilt_forward(rows, cfg)["accepts"]

    return permutation_fpr(np.arange(TILT_N), detect, reps=reps, level=0.025, seed=seed + 1)
