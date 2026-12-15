"""T187–T189: la nulidad del IC por días con que el vigía de asimetría da sus veredictos (T216).

El registro corre los dos casos en cada gate (`test_t216_nulls.py`). Aquí se fija lo que los hace
honestos: que juzgan con las fechas, mínimos y corte del pre-registro congelado, que los datos no
llevan señal y tienen la forma medida, que el veredicto es el de las funciones reales y que el
fallo se reduce al romper el parecido entre días.
"""

from __future__ import annotations

import numpy as np
import pytest

from eim.analytics.nulls import NullResult
from eim.analytics.nulls import cases_asym as A
from eim.analytics.nulls import registry as R
from eim.paper.asym import prereg as P
from eim.paper.asym.verdict import FAIL, PASS

MODULE, FUNCTION = "eim.paper.asym.verdict", "day_block_ci"


@pytest.fixture(scope="module")
def panels() -> list[dict[str, list[A.Pair]]]:
    rng = np.random.default_rng(R.SEED)
    return [A.panel(rng) for _ in range(40)]


def test_the_levels_come_from_the_frozen_prereg():
    assert P.fingerprint() == P.FINGERPRINT
    assert A.LOOKS == P.CHECKPOINT_DAYS == (28, 56, 84)
    # tres miradas al 98,33 % de dos colas: la de arriba es la que adopta
    assert A.LEVEL_RULE == pytest.approx(0.05 / 2)
    assert A.LEVEL_FAMILY == pytest.approx(len(P.AUTO_RULES) * 0.05 / 2) == pytest.approx(0.125)
    # el primer día de la medición es el que fija qué días son fin de semana
    assert (P.START_MS // P.DAY_MS + 3) % 7 == A.FIRST_DOW


def test_every_rule_with_a_verdict_is_judged(panels):
    assert all(set(p) == set(P.VERDICT_RULES) for p in panels)
    hits = A.false_passes(2, 1)
    assert set(hits) == {*P.VERDICT_RULES, "alguna"}


def test_the_rules_have_no_effect_on_average(panels):
    """Sin señal: la media de cada regla cabe en 3 errores típicos, medidos entre paneles."""
    for rule in P.VERDICT_RULES:
        m = np.array([np.mean([x.delta for x in p[rule]]) for p in panels])
        assert abs(m.mean()) < 3.0 * m.std(ddof=1) / np.sqrt(m.size), rule


def test_the_panels_have_the_size_and_shape_measured(panels):
    def mean(f, rule):
        return float(np.mean([f(p[rule]) for p in panels]))

    def first_look(ps):
        return sum(x.day < A.LOOKS[0] for x in ps)

    def zeros(ps):
        return np.mean([x.delta == 0.0 for x in ps])

    # los mínimos del pre-registro se cumplen en la 1.ª mirada, como en la ventana
    for rule in ("t187b", "t187c", "t188"):
        assert 750 < mean(first_look, rule) < 950 and P.MIN_N_BOOK < 750
    assert 1250 < mean(first_look, "t189_15m") < 1550
    assert 500 < mean(first_look, "t189_1h") < 650
    assert 180 < mean(first_look, "t189_4h") < 230          # justo en el mínimo de 200
    # T187b toca ≈ 1 de cada 5 operaciones (131 de 666) y T187c, otro tanto (147)
    assert 0.68 < mean(zeros, "t187b") < 0.84 and 0.73 < mean(zeros, "t187c") < 0.83
    # el ahorro de costo del banco real: 4 h no llega nunca a los 0,04 R que pide T189
    for tf, saving in (("15m", 0.094), ("1h", 0.039), ("4h", 0.019)):
        assert mean(lambda ps: np.mean([x.saving for x in ps]), f"t189_{tf}") == pytest.approx(
            saving, rel=0.1)
    assert A.MAKER["4h"].saving < P.MAKER_MIN_COST_DROP_R


def test_the_first_verdict_is_final_and_comes_from_the_real_judges():
    def pairs(shift: float, per_day: int = 10) -> list[A.Pair]:
        rng = np.random.default_rng(5)
        return [A.Pair(d, d, i, float(rng.normal(shift, 0.1)), 0.05)
                for d in range(A.DAYS) for i in range(per_day)]

    assert A.settled("t187b", pairs(0.2)) == (PASS, 0)
    assert A.settled("t189_15m", pairs(0.2)) == (PASS, 0)
    assert A.settled("t187b", pairs(-0.2)) == (FAIL, 0)
    assert A.settled("t187c", pairs(0.0)) == (FAIL, 2)      # sin efecto: la tercera cierra
    # cada mirada solo ve los días de antes de su fecha: el efecto llega el día 40
    late = [x._replace(delta=x.delta if x.day >= 40 else -x.delta) for x in pairs(0.2)]
    assert A.judge("t187b", late, 0)["state"] == FAIL
    # sin el ahorro de costo, T189 no pasa por mucho que mejore
    cheap = [x._replace(saving=0.01) for x in pairs(0.2)]
    assert A.settled("t189_4h", cheap) == (FAIL, 2)


def test_with_shuffled_days_the_false_passes_fall_within_tolerance():
    """El control: los mismos pares de T189 a 1 h con los días barajados —ninguno se parece ya al
    siguiente— caben en la tolerancia. No bajan del todo al nivel (quedan las pocas velas raras),
    pero la mitad del exceso viene de tratar como sueltos días que no lo son."""
    rng, reps, hits = np.random.default_rng(11), 100, 0
    for _ in range(reps):
        order = rng.permutation(A.DAYS)
        ps = A.maker(rng, "1h", A._ar1(rng, 1.0, A.MAKER_PHI))
        ps = [x._replace(day=int(order[x.day]), t=int(order[x.day])) for x in ps]
        hits += A.settled("t189_1h", ps)[0] == PASS
    assert NullResult("ruido", reps, hits, A.LEVEL_RULE).passed


def test_the_family_is_never_below_its_worst_rule():
    hits = A.false_passes(20, 3)
    worst = max(hits[r] for r in P.AUTO_RULES)
    assert A.rule_case(20, 3).hits == worst <= hits["alguna"]
    assert hits["alguna"] <= sum(hits[r] for r in P.AUTO_RULES)


def test_the_measure_is_registered_once_for_its_module():
    """Quien cita el sello por su módulo (el informe de cada mirada, T202) toma el primero que
    encuentra: que no haya dos."""
    ms = [m for m in R.REGISTRY if m.module == MODULE]
    assert [(m.id, m.function) for m in ms] == [("t187_veredicto", FUNCTION)]
    assert R.problems(ms[0]) == [] and ms[0].level == A.LEVEL_RULE == 0.025
