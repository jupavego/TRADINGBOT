"""T228: con la misma captura, `microstructure` y `liquidations` dicen lo mismo en 4 h que en 1 h.

`degraded` mide el TIEMPO reciente sin datos o en hueco (7 días y 24 h fijas), no las velas que un
segundo de hueco toca. Patrón de la semana medida (`PLAN/notas/T228_veto_4h.md`): segundos de hueco
varias veces al día y un corte de 15 min; un corte largo de verdad (≥ 30 % del tiempo reciente)
sigue degradando en los dos marcos, y la regla de datos del riesgo sigue vetando con dos.
"""
from __future__ import annotations

import math

import pytest

from eim.agents import data_time as dt
from eim.agents.liquidations import LiquidationsAgent
from eim.agents.microstructure import MicrostructureAgent
from eim.core import Candle, LiqBar, MarketSnapshot, MicroBar

H = 3_600_000
D = 24 * H
END = 1_795_910_400_000          # 2026-11-29 00:00 UTC: cierre común de 1 h y de 4 h
DAYS = 30
VENUES = ("binance", "bybit", "okx")


def _seconds_gaps() -> list[tuple[int, int]]:
    """Tres huecos de 5 s al día, a horas que caen en velas de 4 h distintas."""
    return [(END - k * D + h * H + 7 * 60_000, END - k * D + h * H + 7 * 60_000 + 5_000)
            for k in range(1, DAYS) for h in (2, 9, 17)]


OUTAGE_15M = [(END - 2 * D + 15 * H, END - 2 * D + 15 * H + 15 * 60_000)]
CUT_15M_TODAY = [(END - 10 * H, END - 10 * H + 15 * 60_000)]   # dentro de las últimas 24 h


def _touched(t: int, step: int, spans: list[tuple[int, int]]) -> bool:
    return any(a < t + step and b >= t for a, b in spans)


def _snap(step: int, micro_gaps, liq_gaps: dict[str, list] | None, *, with_gaps=True):
    n = DAYS * D // step
    t0 = END - n * step
    candles, bars, flow = [], [], []
    every = sorted(micro_gaps + [s for v in (liq_gaps or {}).values() for s in v])
    for i in range(n):
        t = t0 + i * step
        c = 100.0 + 0.5 * math.sin(i / 3)
        candles.append(Candle(t=t, o=c, h=c + 0.2, l=c - 0.2, c=c + 0.1, v=10))
        f = math.sin(i * 1.7)
        bars.append(MicroBar(t=t, ofi=10 * f, delta=5 * f, buy_v=10, sell_v=5, trades=50,
                             depth_imb=0.0, complete=not _touched(t, step, micro_gaps)))
        flow.append(LiqBar(t=t, long_usd=1e5, short_usd=1e5, count=4,
                           by_venue={"binance": 1e5, "bybit": 1e5},
                           complete=not _touched(t, step, every)))
    gaps = None
    if with_gaps:
        gaps = {"micro": micro_gaps} | {f"liq:{v}": s for v, s in (liq_gaps or {}).items()}
    return MarketSnapshot(symbol="BTCUSDT", timeframe="1h" if step == H else "4h",
                          candles=candles, micro=bars, liq_flow=flow, data_gaps=gaps, asof=END,
                          sources={"micro": "fixture", "liq_flow": "fixture"})


def _usual_week():
    """Segundos de hueco del flujo y de una bolsa (OKX), y un corte de 15 min en las tres."""
    micro_gaps = _seconds_gaps() + OUTAGE_15M
    liq = {v: list(CUT_15M_TODAY) for v in VENUES}
    liq["okx"] += _seconds_gaps()
    return micro_gaps, liq


def _run(step: int, micro_gaps, liq, **kw):
    s = _snap(step, micro_gaps, liq, **kw)
    return MicrostructureAgent().run(s), LiquidationsAgent().run(s)


def test_the_old_rule_reproduces_the_4h_veto():
    """Con la regla de velas (sin tramos), el mismo patrón degrada en 4 h y no en 1 h."""
    (m1, l1), (m4, l4) = (_run(st, *_usual_week(), with_gaps=False) for st in (H, 4 * H))
    assert m1.status == "ok" and l1.status == "ok"
    assert m4.status == "degraded" and l4.status == "degraded"
    assert m4.metrics["degraded_rule"] == "velas" and l4.metrics["coverage_rule"] == "velas"


@pytest.mark.parametrize("step", [H, 4 * H], ids=["1h", "4h"])
def test_seconds_and_a_15_minute_cut_do_not_degrade(step):
    m, liq = _run(step, *_usual_week())
    assert m.status == "ok" and liq.status == "ok"
    assert m.metrics["degraded_rule"] == "tiempo" and liq.metrics["coverage_rule"] == "tiempo"
    assert 0 < m.metrics["missing_time_fraction"] < 0.01
    assert m.metrics["missing_time_hours"] == pytest.approx(7 * 24)
    assert liq.metrics["coverage"] == pytest.approx(1 - 15 / 1440, abs=1e-3)
    assert any("del tiempo de las últimas 168 h" in w for w in m.warnings)


def test_same_gaps_same_measure_in_1h_and_4h():
    (m1, l1), (m4, l4) = (_run(st, *_usual_week()) for st in (H, 4 * H))
    assert m1.metrics["missing_time_fraction"] == pytest.approx(m4.metrics["missing_time_fraction"])
    assert l1.metrics["coverage"] == pytest.approx(l4.metrics["coverage"], abs=1e-3)
    assert m1.status == m4.status == "ok" and l1.status == l4.status == "ok"
    # la confianza de microstructure ya no se parte por la mitad en 4 h por la granularidad
    assert m4.confidence == pytest.approx(MicrostructureAgent().run(
        _snap(4 * H, [], {v: [] for v in VENUES})).confidence)


@pytest.mark.parametrize("step", [H, 4 * H], ids=["1h", "4h"])
def test_a_long_real_cut_still_degrades_in_both(step):
    """2,5 días de 7 (36 %) sin flujo; 8 h de 24 (33 %) con las tres bolsas caídas."""
    micro_gaps = _seconds_gaps() + [(END - 4 * D, END - 4 * D + 60 * H)]
    liq = {v: [(END - 10 * H, END - 2 * H)] for v in VENUES}
    m, li = _run(step, micro_gaps, liq)
    assert m.status == "degraded" and m.metrics["missing_time_fraction"] > 0.3
    assert li.status == "degraded" and li.metrics["coverage"] == pytest.approx(2 / 3, abs=1e-3)
    assert li.bias == 0 and "cobertura en tiempo de las últimas 24 h" in li.warnings[0]
    ok = MicrostructureAgent().run(_snap(step, _seconds_gaps(), liq))
    assert m.confidence == pytest.approx(ok.confidence / 2)   # degradado: la mitad, como antes


def test_one_venue_down_weighs_a_third():
    """Una bolsa caída 12 h de 24 quita la mitad de su tercio: cobertura 5/6."""
    liq = {v: [] for v in VENUES} | {"okx": [(END - 12 * H, END)]}
    li = LiquidationsAgent().run(_snap(H, [], liq))
    assert li.metrics["coverage"] == pytest.approx(5 / 6, abs=1e-3) and li.status == "ok"


def test_empty_bars_count_as_missing_time():
    """Velas sin ningún dato (el recolector parado) son tiempo sin datos, no tiempo ignorado."""
    s = _snap(4 * H, [], {v: [] for v in VENUES})
    cut, stop = END - 3 * D, END - 12 * H
    s = s.model_copy(update={"micro": [b for b in s.micro if not cut <= b.t < stop]})
    m = MicrostructureAgent().run(s)
    assert m.metrics["missing_time_fraction"] == pytest.approx(2.5 / 7)
    assert m.status == "degraded"


def test_instants_without_duration_count_one_second():
    assert dt.missing_fraction([(0, 0), (10_000, 10_000)], [], 0, 100_000, 1000) == 0.02
    assert dt.merge([(5, 9), (0, 6), (20, 30), (30, 31)]) == [(0, 9), (20, 31)]
    assert dt.missing_fraction([], [], 5, 5, 1000) is None
