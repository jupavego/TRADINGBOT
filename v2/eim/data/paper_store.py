"""Persistencia del bróker simulado (T47): contextos por vela en `data/paper.duckdb`.

Base aparte de `reports.duckdb`: el laboratorio de papel se puede borrar o regenerar sin tocar
los reportes en vivo. Un contexto por (símbolo, marco, asof); `origin` dice si se decidió en
tiempo real (`vivo`) o se reconstruyó después (`backtest`). Lo reconstruido nunca sustituye a lo
decidido en vivo.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import duckdb

from eim.data.duck import tune

_DDL = """
CREATE TABLE IF NOT EXISTS paper_ctx (
    symbol VARCHAR, timeframe VARCHAR, asof_ms BIGINT, origin VARCHAR, version INTEGER,
    created_ms BIGINT, ctx VARCHAR, PRIMARY KEY (symbol, timeframe, asof_ms)
)
"""

# Un `backtest` no sustituye nunca a un `vivo` de la misma clave: lo vivido no se puede repetir y,
# al perderlo, sus operaciones salen de los libros (T182). La condición va en la propia sentencia
# y no en una consulta previa: quien guarda decidió qué velas faltaban minutos antes, y entretanto
# la experiencia compartida (T61) pudo importar esas mismas, vividas en el otro equipo.
_SAVE = """
INSERT INTO paper_ctx VALUES (?,?,?,?,?,?,?)
ON CONFLICT (symbol, timeframe, asof_ms) DO UPDATE SET
    origin = excluded.origin, version = excluded.version, created_ms = excluded.created_ms,
    ctx = excluded.ctx
WHERE paper_ctx.origin IS DISTINCT FROM 'vivo' OR excluded.origin = 'vivo'
RETURNING asof_ms
"""

LOAD_BATCH = 500        # contextos por llamada a `json` en `load`


class PaperStore:
    def __init__(self, path: str | Path) -> None:
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._con = duckdb.connect(self._path)
        tune(self._con)
        self._con.execute(_DDL)
        self._lock = threading.Lock()

    def save(self, symbol: str, timeframe: str, ctx: dict, origin: str, created_ms: int) -> bool:
        """Guarda el contexto de esa vela, en lugar del que hubiera. Devuelve False, sin tocar nada,
        si lo que hay se decidió en vivo y esto es una reconstrucción."""
        row = (symbol, timeframe, int(ctx["t"]), origin, int(ctx.get("v", 1)), created_ms,
               json.dumps(ctx, separators=(",", ":")))
        with self._lock:
            return bool(self._con.execute(_SAVE, row).fetchall())

    def asofs(self, symbol: str, timeframe: str) -> set[int]:
        with self._lock:
            rows = self._con.execute(
                "SELECT asof_ms FROM paper_ctx WHERE symbol = ? AND timeframe = ?",
                [symbol, timeframe]).fetchall()
        return {int(r[0]) for r in rows}

    def load(self, symbol: str, timeframe: str, start: int | None = None) -> list[dict]:
        """Contextos ascendentes; cada uno con su `origin`."""
        q = ("SELECT ctx, origin FROM paper_ctx WHERE symbol = ? AND timeframe = ?"
             + (" AND asof_ms >= ?" if start is not None else "") + " ORDER BY asof_ms")
        params: list = [symbol, timeframe] + ([start] if start is not None else [])
        with self._lock:
            rows = self._con.execute(q, params).fetchall()
        # Por lotes: `json` solo comparte los nombres de campo dentro de una misma llamada, y uno a
        # uno cada contexto guardaba su copia (−23 % de memoria, medido el 2026-12-26).
        out: list[dict] = []
        for i in range(0, len(rows), LOAD_BATCH):
            batch = rows[i:i + LOAD_BATCH]
            rows[i:i + LOAD_BATCH] = [None] * len(batch)       # suelta el texto ya leído
            parsed = json.loads("[" + ",".join(raw for raw, _ in batch) + "]")
            for d, (_, origin) in zip(parsed, batch, strict=True):
                d["origin"] = origin
            out += parsed
        return out

    def regimes(self, symbol: str, timeframe: str) -> list[tuple[int, str | None]]:
        """(asof, régimen) ascendentes sin parsear el contexto entero: es lo único que lee la
        puntuación de bots (T119; con `load` parseaba ~65 MB de JSON, +525 MB de pico)."""
        with self._lock:
            rows = self._con.execute(
                "SELECT asof_ms, json_extract_string(ctx, '$.regime') FROM paper_ctx "
                "WHERE symbol = ? AND timeframe = ? ORDER BY asof_ms",
                [symbol, timeframe]).fetchall()
        return [(int(t), r) for t, r in rows]

    def stamp(self, symbol: str, timeframe: str) -> tuple[int, int | None]:
        """(cantidad, último asof): cambia cuando hay contextos nuevos."""
        with self._lock:
            n, last = self._con.execute(
                "SELECT count(*), max(asof_ms) FROM paper_ctx WHERE symbol = ? AND timeframe = ?",
                [symbol, timeframe]).fetchone()
        return int(n), None if last is None else int(last)

    def counts(self, symbol: str, timeframe: str) -> dict[str, int]:
        with self._lock:
            rows = self._con.execute(
                "SELECT origin, count(*) FROM paper_ctx WHERE symbol = ? AND timeframe = ? "
                "GROUP BY origin", [symbol, timeframe]).fetchall()
        return {str(o): int(n) for o, n in rows}

    @property
    def connection(self):
        """(conexión, cerrojo) para la copia en caliente de T61 (`eim.api.share`)."""
        return self._con, self._lock

    def execute(self, sql: str, params: list | tuple = ()) -> list[tuple]:
        """SQL sobre la misma conexión (otras tablas del laboratorio, p. ej. la validación T49:
        DuckDB admite un solo proceso escritor, así que se comparte conexión y candado)."""
        with self._lock:
            return self._con.execute(sql, list(params)).fetchall()

    def executemany(self, sql: str, rows: list[tuple]) -> None:
        if rows:
            with self._lock:
                self._con.executemany(sql, rows)

    def close(self) -> None:
        with self._lock:
            self._con.close()
