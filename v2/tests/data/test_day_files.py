"""T234: solo se abren los días que toca la ventana, con el mismo resultado que leerlo todo."""

from __future__ import annotations

import duckdb

from eim.data import liq_flow
from eim.data.day_files import day_glob

DAY = 86_400_000
T0 = 1_760_054_400_000          # 2025-10-10 00:00 UTC


def _part(root, day: str, hour: int, rows: list[tuple], kind: str = "liqs") -> None:
    d = root / "micro" / kind / "symbol=BTCUSDT" / f"date={day}" / f"hour={hour:02d}"
    d.mkdir(parents=True)
    vals = ", ".join(f"({t}::BIGINT, '{v}', {lp}, {usd}::DOUBLE)" for t, v, lp, usd in rows)
    duckdb.sql(f"SELECT * FROM (VALUES {vals}) x(t, venue, long_pos, usd)").write_parquet(
        (d / "part-1.parquet").as_posix())


def test_only_days_of_the_window(tmp_path):
    for k, day in enumerate(("2025-10-09", "2025-10-10", "2025-10-11")):
        _part(tmp_path, day, 23 if k == 0 else 0, [(T0 + (k - 1) * DAY, "okx", True, 1.0)])
    g = day_glob(tmp_path, "liqs", "BTCUSDT", T0, T0 + DAY)
    assert "2025-10-10" in g and "2025-10-09" not in g and "2025-10-11" not in g
    assert "2025-10-11" in day_glob(tmp_path, "liqs", "BTCUSDT", T0, T0 + DAY + 1)
    assert day_glob(tmp_path, "liqs", "BTCUSDT", T0 + 5 * DAY, T0 + 6 * DAY) is None
    assert day_glob(tmp_path, "liqs", "BTCUSDT", T0, T0) is None
    assert day_glob(tmp_path, "gaps", "BTCUSDT", T0, T0 + DAY) is None


def test_rows_across_midnight_are_all_read(tmp_path):
    _part(tmp_path, "2025-10-09", 23,
          [(T0 - 1, "okx", True, 1.0), (T0 - DAY // 2, "okx", True, 9.0)])
    _part(tmp_path, "2025-10-10", 0, [(T0, "bybit", False, 2.0)])
    rows = liq_flow._read(tmp_path, "liqs", "BTCUSDT", "t, usd", "true", T0 - 10, T0 + 10)
    assert rows == [(T0 - 1, 1.0), (T0, 2.0)]
