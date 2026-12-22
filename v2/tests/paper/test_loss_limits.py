"""T233: límites de pérdida diaria y semanal de los perfiles de papel (◆ del usuario 2026-12-22)."""

from __future__ import annotations

import json

import pytest

from eim.core.authority import params_fingerprint
from eim.paper import loss_limits
from eim.paper.asym.adoption import profiles_with
from eim.paper.book import run_profile
from eim.paper.caps import DAY_MS, Brake, CapParams, week_start, with_loss_limits
from eim.paper.feedback import Learner
from eim.paper.params import PROFILES, FeedbackParams
from tests.paper.helpers import H1, T0
from tests.paper.test_feedback_book import MOD, closed

MON = week_start(T0) + 7 * DAY_MS          # un lunes 00:00 UTC
WED = MON + 2 * DAY_MS
LIM = with_loss_limits(CapParams(), 0.01, MON)      # Moderado: 1 % de riesgo base


def test_limits_are_k_full_losses_with_compounding():
    assert LIM.daily_loss == pytest.approx(1 - 0.99 ** 2)       # 1,99 %
    assert LIM.weekly_loss == pytest.approx(1 - 0.99 ** 5)      # 4,90 %
    agg = with_loss_limits(CapParams(), 0.02, MON)
    assert (agg.daily_loss, agg.weekly_loss) == pytest.approx((1 - 0.98 ** 2, 1 - 0.98 ** 5))


def test_two_full_losses_stop_the_day_until_midnight():
    b, t = Brake(), WED + 10 * H1
    assert b.losses(LIM, 10_000, 9_900, t) is None              # una pérdida: sigue
    why = b.losses(LIM, 9_900, 9_801, t + H1)                   # dos pérdidas completas
    assert why and "día" in why and b.loss_halts == 1
    assert b.loss_veto(WED + DAY_MS - 1) and b.loss_veto(WED + DAY_MS) is None
    assert b.veto(t + 2 * H1) is None                           # el freno por drawdown, aparte


def test_a_gain_earlier_in_the_day_is_not_a_cushion_beyond_the_day_start():
    b, t = Brake(), WED + H1
    b.losses(LIM, 10_000, 10_200, t)
    assert b.losses(LIM, 10_200, 10_098, t + H1) is None
    assert b.losses(LIM, 10_098, 9_997, t + 2 * H1) is None     # −0,03 % frente al inicio del día


def test_five_losing_days_stop_the_week_until_monday():
    b, eq = Brake(), 10_000.0
    for day in range(5):                                        # una pérdida al día, lun–vie
        why = b.losses(LIM, eq, eq * 0.99, MON + day * DAY_MS + 12 * H1)
        eq *= 0.99
    assert why and "semana" in why
    assert b.loss_veto(MON + 7 * DAY_MS - 1) and b.loss_veto(MON + 7 * DAY_MS) is None


def test_switched_on_mid_week_the_earlier_losses_do_not_count():
    b, eq, off = Brake(), 10_000.0, CapParams()
    for day in range(2):                                        # lunes y martes, aún apagado
        for h in (9, 10, 11):
            assert b.losses(off, eq, eq * 0.99, MON + day * DAY_MS + h * H1) is None
            eq *= 0.99
    on = with_loss_limits(CapParams(), 0.01, WED)
    assert b.losses(on, eq, eq * 0.99, WED + 9 * H1) is None    # −6 % en la semana, pero contó 1
    assert b.week_eq == pytest.approx(eq) and b.loss_until == 0


def test_caps_at_adds_the_limits_only_from_the_instant_and_keeps_the_fingerprints():
    p = next(x for x in PROFILES if x.id == "moderado")
    q = p.model_copy(update={"loss_limits_from_ms": WED, "phase2_from_ms": MON})
    assert q.caps_at(WED - 1).daily_loss is None and q.caps_at(WED - 1).dd_steps   # fase 2 sola
    on = q.caps_at(WED)
    assert on.daily_loss == pytest.approx(1 - 0.99 ** 2) and on.loss_from_ms == WED and on.dd_steps
    for x in PROFILES:                                          # la frontera es el instante
        assert params_fingerprint(x) == params_fingerprint(
            x.model_copy(update={"loss_limits_from_ms": WED}))
        dump = x.model_dump_json()
        assert not any(f'"{k}"' in dump for k in ("daily_loss", "weekly_loss", "loss_from_ms",
                                                   "loss_limits_from_ms"))
    assert profiles_with(PROFILES, {}, None, None) == PROFILES
    assert {x.loss_limits_from_ms for x in profiles_with(PROFILES, {}, None, WED)} == {WED}


def test_the_instant_is_fixed_once_at_the_next_midnight(tmp_path):
    now = WED + 15 * H1
    since = loss_limits.instant(tmp_path, now_ms=now)
    assert since == WED + DAY_MS
    assert loss_limits.instant(tmp_path, now_ms=now + 9 * DAY_MS) == since        # no se mueve
    f = tmp_path / "paper" / "loss_limits.json"
    f.write_text(json.dumps({"since_ms": None}), encoding="utf-8")
    assert loss_limits.instant(tmp_path, now_ms=now) is None                       # apagado a mano
    f.write_bytes(b"\x00" * 40)                                                    # ilegible
    assert loss_limits.instant(tmp_path, now_ms=now) == WED + DAY_MS
    assert list((tmp_path / "paper").glob("loss_limits.corrupto-*"))


def test_the_book_vetoes_entries_after_the_limit_and_resumes_next_day():
    day0 = T0 // DAY_MS * DAY_MS
    flat = MOD.model_copy(update={"caps": CapParams(), "feedback": FeedbackParams(
        gain=0.0, w_min=1.0, w_max=1.0, n_min=8, z_pause=0.0, observe_w=1.0)})
    outs = [closed(-1.0, k, strategy=f"s{k}") for k in (0, 2, 4)]
    nxt = (day0 + DAY_MS - T0) // H1 + 1                        # 01:00 UTC del día siguiente
    outs += [closed(1.0, 6, strategy="s6"), closed(1.0, nxt, strategy="sn")]
    base = run_profile(flat, outs, Learner(outs), 0.005)
    assert {t["strategy"] for t in base.trades} == {"s0", "s2", "s4", "s6", "sn"}
    lim = flat.model_copy(update={"loss_limits_from_ms": day0})
    st = run_profile(lim, outs, Learner(outs), 0.005)
    took = {t["strategy"] for t in st.trades}
    assert "s6" not in took and "sn" in took
    assert st.brake.loss_halts == 1
    assert any(e["cat"] == "rechazada" and "límite de pérdida" in e["text"] for e in st.events)
    later = flat.model_copy(update={"loss_limits_from_ms": day0 + DAY_MS})       # aún no encendido
    assert len(run_profile(later, outs, Learner(outs), 0.005).trades) == 5
