"""T135 · cierre: la nulidad del veredicto del A/B de M8 (T216).

El registro ya corre los dos casos en cada gate (`test_t216_nulls.py`). Aquí se fija lo que los
hace honestos: que la regla del caso es la congelada, que el panel conserva qué es M0 y qué es M8,
que el signo se baraja por días enteros y que la p exacta no se inventa señal.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eim.analytics.nulls import cases_salidas as S
from eim.analytics.nulls import permute
from eim.analytics.nulls import registry as R
from eim.paper.exits import ab_live

FROZEN = Path(__file__).resolve().parents[2] / "eim/paper/exits/versions/t135_ab_m8_v1.json"


def test_the_case_uses_the_frozen_rule():
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    for k in ("min_weeks", "required_n", "required_days", "reps", "level"):
        assert S.AB_FROZEN[k] == frozen[k], k
    assert S.AB_FROZEN["t134"]["delta"] == frozen["t134"]["delta"]


def test_the_panel_keeps_which_is_m0_and_which_is_m8():
    r0, r8, day = [0.1, -1.0, 0.3], [0.2, -0.5, 0.3], [7, 7, 9]
    p = S.real_panel(r0, r8, day)
    got = S._diffs(p, p.labels)
    assert [d for d, _ in got] == day
    assert np.allclose([x for _, x in got], np.subtract(r8, r0))


def test_a_day_flips_its_sign_whole():
    p = S.panel(R.SEED)
    lab = permute(p.labels, np.random.default_rng(1), p.blocks)
    flipped = (lab[0::2] == ab_live.CANDIDATE)
    for k in np.unique(p.day):
        assert len(set(flipped[p.day == k].tolist())) == 1
    assert 0 < flipped.mean() < 1


def test_the_synthetic_panel_has_the_measured_shape():
    p = S.panel(R.SEED)
    d = p.vals[1::2] - p.vals[0::2]
    assert len(set(p.day.tolist())) == S.AB_DAYS
    assert 0.15 < np.mean(d == 0) < 0.25 and 0.25 < d.std() < 0.4


def test_the_exact_p_sees_a_clear_effect_and_not_noise():
    day = np.repeat(np.arange(30), 20)
    rng = np.random.default_rng(3)
    r0 = rng.normal(-0.1, 0.5, day.size)
    shifted = S.real_panel(r0, r0 + 0.2 + rng.normal(0, 0.05, day.size), day)
    assert S.exact_p(shifted, 2000, 1) < 0.01
    null = [S.exact_p(S.real_panel(r0, r0 + np.random.default_rng(s).normal(0, 0.3, day.size),
                                   day), 500, s) for s in range(40)]
    assert 0.3 < float(np.mean(null)) < 0.7


def test_the_rule_that_passed_is_registered_as_not_passing_its_null():
    m = R.get("t135_veredicto")
    assert m is not None and not m.passes and "t135_ic_dias" in m.fix
    assert R.get("t135_ic_dias").passes
