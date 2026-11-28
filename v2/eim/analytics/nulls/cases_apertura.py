"""Caso de nulidad del simulador honesto de `canal_ruptura` (T225).

Mismo mercado que el caso de `canal_op` (`cases.apertura_case`): caminata pura cuyo precio salta
`SUBSTEPS` veces por minuto, con las velas sacadas de ese camino. En ese mercado una orden de
tipo stop se llena de verdad al primer salto más allá de su nivel, que lo rebasa de media
≈ 0,5826 veces el paso (constante de Siegmund para una caminata gaussiana): `DESLIZ_NULO` ≈ 1,1 pb.
Con ese deslizamiento declarado, `apertura_sim.ruptura_op` tiene que dar bruto nulo, y la regla
congelada no debe pasar con ruido más que su nivel. `canal_op`, que llena al nivel, sí pasa.
"""

from __future__ import annotations

import math

from eim.analytics import apertura as A
from eim.analytics import apertura_sim as S
from eim.analytics.nulls import NullResult, fpr
from eim.analytics.nulls.cases import OPEN_AT, OPEN_N, SIGMA_1M, SUBSTEPS, opening_window

SIEGMUND = 0.5826
DESLIZ_NULO = SIEGMUND * 1e4 * SIGMA_1M / math.sqrt(SUBSTEPS)


def honesta_case(reps: int, seed: int, level: float = 0.025) -> NullResult:
    """La regla congelada (t ≥ 2,0 con la n mínima agrupada, sin costo) con el simulador honesto,
    sobre las mismas aperturas sin patrón que el caso de `canal_op` (misma semilla)."""
    pr = A.load_prereg()
    rule, k = pr["regla_de_veredicto"], int(pr["k"])

    def detect(windows: list[A.Bars]) -> bool:
        xs = []
        for b in windows:
            op = S.ruptura_op(b, OPEN_AT, k, A.VENTANA_LLENADO, A.TOPE_MIN, 0.0, DESLIZ_NULO,
                              "orden")
            if op and op.get("lleno"):
                xs.append(op["neto_bps"])
        v = A.veredicto(A.resumen(xs), {"n_minima": rule["n_minima_agrupada"]},
                        float(rule["umbral_t"]))
        return v.startswith("PASA")

    return fpr("ruido", lambda rng: [opening_window(rng) for _ in range(OPEN_N)], detect, reps,
               level, seed + 1)
