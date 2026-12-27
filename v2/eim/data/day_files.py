"""Archivos de `micro/<kind>` de los días que toca una ventana (T234).

El recolector guarda cada fila en la carpeta `date=` de su propio `t` (UTC, `collectors/writer.py`).
Leer siempre `date=*` abría el pie de los ~11 000 archivos de toda la historia para usar uno o dos
días: 6–14 s por lectura el 2026-12-26, y crecía cada día. El filtro por `t` de la consulta no
cambia: aquí solo se descartan días que no pueden aportar filas.
"""

from __future__ import annotations

import time
from pathlib import Path

PARTS = "hour=*/part-*.parquet"


def day_glob(root: Path, kind: str, symbol: str, start: int, end: int) -> str | None:
    """Lista SQL de patrones, uno por día con archivos en `[start, end)` (ms); None si ninguno."""
    base = root / "micro" / kind / f"symbol={symbol}"
    if end <= start:
        return None
    lo, hi = (time.strftime("date=%Y-%m-%d", time.gmtime(t // 1000)) for t in (start, end - 1))
    days = sorted(d for d in base.glob("date=*") if lo <= d.name <= hi and any(d.glob(PARTS)))
    if not days:
        return None
    return "[" + ", ".join("'" + (d / PARTS).as_posix().replace("'", "''") + "'"
                           for d in days) + "]"
