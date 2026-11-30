"""T228: la regla de datos del riesgo sigue vetando con dos degradaciones REALES.

Un corte largo de verdad (más del 30 % de los últimos 7 días sin flujo de órdenes y 8 de las
últimas 24 h con las tres bolsas de liquidaciones caídas) degrada a los dos agentes en 1 h y en
4 h, y con eso «datos» veta como antes. Los segundos de hueco de siempre no vetan.
"""
from __future__ import annotations

import pytest

from tests.agents.test_t228_gap_time import (
    END,
    VENUES,
    D,
    H,
    _run,
    _seconds_gaps,
    _usual_week,
)
from tests.risk.helpers import OK_AGENTS, account, engine, failed, market, plan


def _vetoed(*reports) -> bool:
    eng, *_ = engine()
    status = {**OK_AGENTS, **{r.agent_id: r.status for r in reports}}
    return "datos" in failed(eng.evaluate(plan(), account(), market(agent_status=status)))


@pytest.mark.parametrize("step", [H, 4 * H], ids=["1h", "4h"])
def test_two_real_degradations_still_veto(step):
    micro_gaps = _seconds_gaps() + [(END - 4 * D, END - 4 * D + 60 * H)]
    liq = {v: [(END - 10 * H, END - 2 * H)] for v in VENUES}
    m, li = _run(step, micro_gaps, liq)
    assert m.status == li.status == "degraded"
    assert _vetoed(m, li)


@pytest.mark.parametrize("step", [H, 4 * H], ids=["1h", "4h"])
def test_the_usual_capture_does_not_veto(step):
    assert not _vetoed(*_run(step, *_usual_week()))
