"""Reparación de `obs.duckdb` con un índice dañado, sin tumbar la API (incidente 2026-12-10).

Un índice inconsistente hace que DuckDB aborte el proceso ENTERO (`0xC0000409`) al confirmar una
pasada del indexador: no es una excepción, Python no puede atraparla, y como el indexador vive
dentro de la API el vigilante la relanzaba para morir en la misma pasada (72 reinicios en un día).

- `PassGuard` cuenta en disco (`obs.duckdb.guarda`) las pasadas que empezaron y no terminaron.
  Tres seguidas, o un error FATAL de DuckDB, y el arranque siguiente repara antes de abrir.
- `rebuild` copia TODAS las filas a una base nueva con índices nuevos: leer las tablas no pasa por
  los índices, así que no se pierde nada. Corre en un subproceso: si también aborta, no arrastra
  a la API. Entonces la base empieza vacía y se reindexa lo que quede en el spool (es derivada).
- La base dañada nunca se borra: queda al lado como `obs.duckdb.corrupto-<sello>`.

A mano, con la API parada: `python -m eim.observability.repair data/obs/obs.duckdb`.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import duckdb

from eim.observability.store import ObsStore
from eim.operation.nowindow import flags as no_window_flags

log = logging.getLogger(__name__)
STRIKES = 3            # pasadas seguidas sin terminar que ya no son un corte casual
TIMEOUT_S = 600        # menor que los 900 s del latido: reparar nunca parece un proceso colgado
OK, FAILED, IN_USE = 0, 1, 3


def _beside(db: Path, suffix: str) -> Path:
    return db.with_name(db.name + suffix)


class PassGuard:
    """Rastro en disco de las pasadas a medias: lo único que sobrevive a un aborto nativo."""

    def __init__(self, db: str | Path) -> None:
        self.db = Path(db)
        self.path = _beside(self.db, ".guarda")

    def _read(self) -> tuple[int, bool]:
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return int(d["pending"]), bool(d["fatal"])
        except FileNotFoundError:
            return 0, False
        except (OSError, ValueError, KeyError, TypeError):
            return 1, False                    # a medio escribir: también fue un corte

    def _write(self, pending: int, fatal: bool) -> None:
        try:
            if pending or fatal:
                self.path.write_text(json.dumps({"pending": pending, "fatal": fatal}),
                                     encoding="utf-8")
            else:
                self.path.unlink(missing_ok=True)
        except OSError as e:                   # el guarda nunca frena al indexador
            log.warning("observatorio: no se pudo anotar el guarda: %s", e)

    def enter(self) -> None:
        pending, fatal = self._read()
        self._write(pending + 1, fatal)

    def leave(self) -> None:
        """La pasada terminó (bien o con un error de Python). Un FATAL sigue anotado: con el
        índice dañado las pasadas que no tocan esas filas van bien y no prueban nada."""
        self._write(0, self._read()[1])

    def mark_fatal(self) -> None:
        self._write(self._read()[0], True)

    def needs_repair(self) -> bool:
        pending, fatal = self._read()
        return fatal or pending >= STRIKES

    def clear(self) -> None:
        self._write(0, False)

    def repair_if_needed(self) -> str | None:
        """Antes de abrir la base. Nunca lanza: si no se puede reparar, se arranca igual."""
        if not self.db.exists() or not self.needs_repair():
            return None
        try:
            result = repair(self.db)
        except Exception:  # noqa: BLE001 - reparar el observatorio no puede tumbar a la API
            log.exception("observatorio: no se pudo reparar %s", self.db.name)
            return None
        if result != "en uso":
            self.clear()
        log.warning("observatorio: %s con el índice dañado: %s", self.db.name, result)
        return result


def rebuild(src: str | Path, dst: str | Path) -> dict[str, int]:
    """Copia todas las filas de `src` (solo lectura) a `dst`, nueva. Devuelve filas por tabla."""
    st = ObsStore(dst)
    try:
        con, out = st.con, {}
        con.execute("SET memory_limit='1500MB'")
        con.execute("DELETE FROM meta")        # la siembra ObsStore; manda la del origen
        con.execute(f"ATTACH '{str(src).replace(chr(39), chr(39) * 2)}' AS src (READ_ONLY)")
        for (table,) in con.execute("SELECT table_name FROM duckdb_tables() "
                                    "WHERE database_name = 'src' ORDER BY 1").fetchall():
            cols = ",".join(r[0] for r in con.execute(
                "SELECT column_name FROM duckdb_columns() WHERE database_name = 'src' "
                "AND table_name = ? ORDER BY column_index", [table]).fetchall())
            con.execute(f"INSERT INTO main.{table} ({cols}) SELECT {cols} FROM src.main.{table}")
            n, want = (con.execute(f"SELECT count(*) FROM {d}.{table}").fetchone()[0]
                       for d in ("main", "src.main"))
            if n != want:
                raise RuntimeError(f"{table}: {n} filas copiadas de {want}")
            out[table] = n
        con.execute("DETACH src")
        con.execute("CHECKPOINT")
        return out
    finally:
        st.close()


def _rebuild_apart(src: Path, dst: Path) -> int:
    """`rebuild` en un proceso aparte: un aborto nativo suyo es solo un código de salida."""
    try:
        return subprocess.run(  # noqa: S603
            [sys.executable, "-m", "eim.observability.repair", str(src), "--to", str(dst)],
            cwd=Path(__file__).resolve().parents[2], timeout=TIMEOUT_S,
            creationflags=no_window_flags()).returncode
    except subprocess.TimeoutExpired:
        return FAILED


def repair(db: str | Path, run: Callable[[Path, Path], int] = _rebuild_apart) -> str:
    """Rehace `db` y aparta la dañada: «rehecha», «vacía» (ilegible: se reindexa el spool) o
    «en uso» (otro proceso la tiene abierta: no se toca nada)."""
    db = Path(db).resolve()
    new, wal = _beside(db, ".nueva"), _beside(db, ".wal")
    for leftover in (new, _beside(new, ".wal")):
        leftover.unlink(missing_ok=True)
    rc = run(db, new)
    if rc == IN_USE:
        new.unlink(missing_ok=True)
        return "en uso"
    tag = time.strftime(".corrupto-%Y%m%d-%H%M%S")
    moved: list[Path] = []
    try:
        for f in (wal, db):                    # primero el WAL: nunca sobre la base nueva
            if f.exists():
                f.rename(_beside(f, tag))
                moved.append(f)
    except OSError:                            # todo o nada: una base sin su WAL pierde datos
        for f in moved:
            _beside(f, tag).rename(f)
        raise
    if rc == OK and new.exists():
        new.replace(db)
        return "rehecha"
    for leftover in (new, _beside(new, ".wal")):
        leftover.unlink(missing_ok=True)
    return "vacía"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 1 and not args[0].startswith("-"):
        print(f"{args[0]}: {repair(args[0])}")
        return OK
    if len(args) != 3 or args[1] != "--to":
        print("uso: python -m eim.observability.repair <obs.duckdb>", file=sys.stderr)
        return 2
    try:
        rows = rebuild(args[0], args[2])
    except duckdb.IOException as e:
        print(f"en uso o ilegible: {e}", file=sys.stderr)
        return IN_USE if _open_elsewhere(str(e)) else FAILED
    print(json.dumps(rows))
    return OK


def _open_elsewhere(msg: str) -> bool:
    """DuckDB dice quién la tiene abierta en inglés, sea cual sea el idioma de Windows."""
    return "already open" in msg or "Could not set lock" in msg


if __name__ == "__main__":
    raise SystemExit(main())
