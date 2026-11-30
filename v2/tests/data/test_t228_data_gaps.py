"""T228: los huecos como tramos de tiempo (`eim/data/data_gaps`), sin red."""
from __future__ import annotations

from eim.data import data_gaps as dg

S = 1_795_000_000_000 // 3_600_000 * 3_600_000
M = 60_000


def _alive(v: str, a: int, b: int, every: int = dg.ALIVE_MS) -> list[tuple[int, str]]:
    return [(t, v) for t in range(a, b, every)]


def test_a_reconnection_lasts_until_the_next_alive_mark():
    alive = _alive("okx", S, S + 10 * M) + _alive("okx", S + 10 * M + 20_000, S + 60 * M)
    out = dg.downtime([(S + 10 * M + 5_000, "okx")], alive, S, S + 60 * M, venues=("okx",))
    assert out == {"liq:okx": [(S + 10 * M + 5_000, S + 10 * M + 20_000)]}


def test_a_silence_without_failures_is_downtime_and_so_is_a_stale_tail():
    """El proceso entero parado no apunta fallos: se ve en las marcas de vida."""
    alive = _alive("bybit", S, S + 10 * M) + _alive("bybit", S + 30 * M, S + 50 * M)
    (spans,) = dg.downtime([], alive, S, S + 60 * M, venues=("bybit",)).values()
    last = S + 50 * M - dg.ALIVE_MS
    assert spans == [(S + 10 * M, S + 30 * M), (last + dg.ALIVE_MS, S + 60 * M)]


def test_regular_marks_are_no_downtime_and_a_silent_venue_is_all_downtime():
    alive = _alive("binance", S, S + 60 * M + 1)
    out = dg.downtime([], alive, S, S + 60 * M, venues=("binance", "okx"))
    assert out == {"liq:binance": [], "liq:okx": [(S, S + 60 * M)]}


def test_a_failure_with_no_mark_after_it_lasts_until_the_end():
    out = dg.downtime([(S + 50 * M, "okx")], _alive("okx", S, S + 50 * M), S, S + 60 * M,
                      venues=("okx",))
    assert (S + 50 * M, S + 60 * M) in out["liq:okx"]


def test_venues_and_pulse_match_the_collector():
    from eim.data.collectors import liq_ws
    assert dg.VENUES == tuple(liq_ws.WS) and dg.ALIVE_MS == liq_ws.ALIVE_SECS * 1000


def test_liq_downtime_from_the_collector_files(tmp_path):
    from eim.data.collectors.liq_ws import LiqCollector
    col = LiqCollector(tmp_path, "BTCUSDT")
    col.connected.update(dg.VENUES)
    for t in range(S, S + 60 * M + 1, dg.ALIVE_MS):
        col.alive(t)
    col.gaps_w.add((S + 20 * M, "liq:okx", "corte"))
    col.flush()
    out = dg.read_liq_downtime(tmp_path, "BTCUSDT", S + 60 * M, span_ms=60 * M)
    assert set(out) == {f"liq:{v}" for v in dg.VENUES}
    assert out["liq:binance"] == [] and out["liq:okx"] == [(S + 20 * M, S + 20 * M + dg.ALIVE_MS)]
    assert dg.read_liq_downtime(tmp_path, "ETHUSDT", S + 60 * M) == {}


def test_micro_gaps_honour_the_t150_switch(tmp_path, monkeypatch):
    from eim.data.collectors.writer import HourlyWriter
    w = HourlyWriter(tmp_path, "gaps", "BTCUSDT")
    w.add((S + 5 * M, "liq:bybit", "ConnectionClosedError"))
    w.add((S + 7 * M, "ws", "ConnectionClosedError"))
    w.flush()
    monkeypatch.delenv("EIM_MICRO_IGNORE_LIQ_GAPS", raising=False)
    end = S + 60 * M
    assert dg.read_micro_gaps(tmp_path, "BTCUSDT", end) == [(S + 5 * M,) * 2, (S + 7 * M,) * 2]
    monkeypatch.setenv("EIM_MICRO_IGNORE_LIQ_GAPS", "1")
    assert dg.read_micro_gaps(tmp_path, "BTCUSDT", end) == [(S + 7 * M,) * 2]
    gaps = dg.read_data_gaps(tmp_path, "BTCUSDT", end, with_micro=True, with_liq=False)
    assert gaps == {"micro": [(S + 7 * M,) * 2]}
    assert dg.read_data_gaps(tmp_path, "BTCUSDT", end, with_micro=False, with_liq=False) is None
