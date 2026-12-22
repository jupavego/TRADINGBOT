"""Unir la experiencia de otra máquina en una base EN USO: de una vez o poco a poco (T61).

`unite` es lo que corre `ShareAgent.import_now` por cada base:
- **De una vez** (API): una transacción con el cerrojo de la base tomado de principio a fin.
- **Poco a poco** (`Live.gradual`, líderes): se lee y se compara SIN el cerrojo, en un cursor
  propio y `READ_ROWS` filas cada vez; se escribe en tandas cortas, cada una en su transacción y
  con el cerrojo solo ese rato (`TARGET_S`), y entre tandas se descansa lo mismo.

Por qué (2026-12-11): una exportación de líderes son 6 M de filas. De una vez, la unión retenía
el cerrojo entre 4 y 11 min; el bucle de eventos del servicio lo pide para guardar cada
cotización, así que se paraba entero (captura y latido) y el vigilante lo mataba a los 900 s. Y
sin confirmar nada hasta el final, la transacción agotaba el tope de memoria de DuckDB.

Poco a poco no es atómico: si se corta, lo ya unido se queda y la vez siguiente sale «ya
presente» (la identidad es la clave natural). Lo demás, igual que `share_merge.merge_table`, salvo
la bitácora (`counter`): su `seq` lo lleva en memoria el motor de copia, que está en marcha, y
numerar tras el máximo local le pisaría los números siguientes (`INSERT OR IGNORE`: los perdería
en silencio). Lo ajeno se numera hacia atrás, por debajo del mínimo local.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import contextmanager

from eim.data.share_import import _merge_db
from eim.data.share_merge import Result, _key_str, lit, local_columns, q
from eim.data.share_spec import LOG_DDL, Spec

TEMP_TABLES = ("inc", "newj", "newj2", "near", "clash", "fresh")
READ_ROWS = 50_000               # filas del Parquet que se comparan a la vez (memoria acotada)
WRITE_ROWS = (500, 20_000)       # mínimo y máximo de filas por tanda de escritura
TARGET_S = 0.5                   # lo que se busca retener el cerrojo en cada tanda
PAUSE_S = (0.05, 2.0)            # descanso entre tandas: lo que duró, entre estos topes


def unite(live, db: str, exports: list, import_id: str, now_ms: int, by: str) -> list[Result]:
    """Une en `live` (conexión y cerrojo de la base `db`) lo que traen `exports`."""
    if getattr(live, "gradual", False):
        return _little_by_little(live, db, exports, import_id, now_ms, by)
    with live.lock:                             # los escritores esperan; todo en una transacción
        live.con.execute("BEGIN")
        try:
            for ddl in LOG_DDL:
                live.con.execute(ddl)
            out = _merge_db(live.con, db, exports, import_id, now_ms, by)
            live.con.execute("COMMIT")
        except BaseException:
            live.con.execute("ROLLBACK")
            raise
        finally:
            _drop_temp(live.con)
    return out


def _little_by_little(live, db: str, exports: list, import_id: str, now_ms: int, by: str
                      ) -> list[Result]:
    with live.lock:
        cur = live.con.cursor()
        try:
            for ddl in LOG_DDL:
                cur.execute(ddl)
        except BaseException:
            cur.close()
            raise
    try:
        return _merge_db(cur, db, exports, import_id, now_ms, by, merge=Gradual(live.lock))
    finally:
        cur.close()                             # con él se van sus tablas temporales


def _drop_temp(con) -> None:
    for t in TEMP_TABLES:
        con.execute(f"DROP TABLE IF EXISTS {t}")


class Gradual:
    """`merge_table` por tandas: se llama igual y devuelve el mismo `Result`."""

    def __init__(self, lock, *, read_rows: int = READ_ROWS, write_rows: tuple = WRITE_ROWS,
                 clock: Callable[[], float] = time.perf_counter,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.lock, self.read_rows = lock, read_rows
        self.min_rows, self.max_rows = write_rows
        self.rows = self.min_rows                # se ajusta sola a lo rápido que sea el disco
        self.clock, self.sleep = clock, sleep
        self.held: list[float] = []              # cuánto retuvo el cerrojo cada tanda

    def __call__(self, con, sp: Spec, files, columns: list[list], src: str, import_id: str
                 ) -> Result:
        res = Result(sp.name, src)
        have = local_columns(con, sp.name)
        same = [(c, t) for c, t in columns] == have
        for f in files:
            n = con.execute(f"SELECT count(*) FROM read_parquet({lit(f)})").fetchone()[0]
            if not same:
                res.incompatible += int(n)
                res.note = "columnas distintas de las locales"
                continue
            for lo in range(0, n, self.read_rows):
                self._slice(con, sp, res, f, lo, [c for c, _ in have], import_id)
        _drop_temp(con)
        return res

    # --- comparar (sin cerrojo) -----------------------------------------------------------
    def _slice(self, con, sp: Spec, res: Result, file, lo: int, names: list[str],
               import_id: str) -> None:
        """Compara con lo local las filas [lo, lo + read_rows) del Parquet y escribe lo nuevo.
        Una clave repetida en otra tanda ya se encuentra entre lo local."""
        tbl, cols = q(sp.name), ", ".join(q(c) for c in names)
        km = " AND ".join(f"t.{q(k)} IS NOT DISTINCT FROM i.{q(k)}" for k in sp.key)
        con.execute(
            f"CREATE OR REPLACE TEMP TABLE inc AS SELECT {cols} FROM read_parquet({lit(file)}, "
            f"file_row_number = true) WHERE file_row_number >= {lo} AND file_row_number < "
            f"{lo + self.read_rows} QUALIFY row_number() OVER (PARTITION BY "
            f"{', '.join(q(k) for k in sp.key)} ORDER BY {cols}) = 1")
        # Solo las filas locales con esas claves: lo demás se compara con esto y no con la tabla.
        con.execute(f"CREATE OR REPLACE TEMP TABLE near AS SELECT t.* FROM {tbl} t "
                    f"WHERE EXISTS (SELECT 1 FROM inc i WHERE {km})")
        con.execute(f"CREATE OR REPLACE TEMP TABLE fresh AS SELECT row_number() OVER () AS _n, "
                    f"{self._columns(sp, names, tbl)} FROM inc i WHERE NOT EXISTS "
                    f"(SELECT 1 FROM near t WHERE {km})")
        new = int(con.execute("SELECT count(*) FROM fresh").fetchone()[0])
        total = int(con.execute("SELECT count(*) FROM inc").fetchone()[0])
        conf = self._clashes(con, sp, res.src, names, km, import_id)
        res.new, res.conflict = res.new + new, res.conflict + conf
        res.dup += total - new - conf
        self._write(con, sp, res.src, cols, new, import_id)

    @staticmethod
    def _columns(sp: Spec, names: list[str], tbl: str) -> str:
        seq = (f"least(coalesce((SELECT min(x.seq) FROM {tbl} x WHERE x.leader_id = "
               "i.leader_id), 1), 1) - row_number() OVER (PARTITION BY i.leader_id "
               "ORDER BY i.t DESC, i.seq DESC)")
        return ", ".join(f"{seq} AS seq" if sp.kind == "counter" and c == "seq" else f"i.{q(c)}"
                         for c in names)

    @staticmethod
    def _clashes(con, sp: Spec, src: str, names: list[str], km: str, import_id: str) -> int:
        """Misma clave y contenido distinto: cuántas hay. Se apuntan en `share_conflicts` una
        sola vez (la misma versión ajena no se repite en cada importación)."""
        cmp_cols = [c for c in names if c not in sp.key and c not in sp.volatile]
        if sp.kind == "counter" or not cmp_cols:
            return 0
        eq = " AND ".join(f"t.{q(c)} IS NOT DISTINCT FROM i.{q(c)}" for c in cmp_cols)
        differs = " || ".join(
            f"CASE WHEN t.{q(c)} IS DISTINCT FROM i.{q(c)} THEN '{c} ' ELSE '' END"
            for c in cmp_cols)
        key = _key_str(sp, "i")
        con.execute(
            f"CREATE OR REPLACE TEMP TABLE clash AS SELECT {key} AS key, {differs} AS differs, "
            f"CAST(to_json(i) AS VARCHAR) AS remote_row FROM inc i JOIN near t ON {km} "
            f"WHERE NOT EXISTS (SELECT 1 FROM near t WHERE {km} AND {eq}) "
            f"QUALIFY row_number() OVER (PARTITION BY {key}) = 1")
        n = int(con.execute("SELECT count(*) FROM clash").fetchone()[0])
        if n:
            con.execute(
                "INSERT INTO share_conflicts SELECT ?, ?, k.key, ?, k.differs, k.remote_row "
                "FROM clash k WHERE NOT EXISTS (SELECT 1 FROM share_conflicts c WHERE c.tbl = ? "
                "AND c.src_machine = ? AND c.key = k.key AND c.remote_row = k.remote_row)",
                [import_id, sp.name, src, sp.name, src])
        return n

    # --- escribir (por tandas, con el cerrojo) ----------------------------------------------
    def _write(self, con, sp: Spec, src: str, cols: str, new: int, import_id: str) -> None:
        # Entre comparar y escribir, la captura pudo guardar la misma fila: la suya manda.
        pk = con.execute("SELECT count(*) FROM duckdb_constraints() WHERE database_name = "
                         "current_database() AND table_name = ? AND constraint_type = "
                         "'PRIMARY KEY'", [sp.name]).fetchone()[0]
        skip = " ON CONFLICT DO NOTHING" if pk else ""
        key = ("i.leader_id || '|' || CAST(i.seq AS VARCHAR)" if sp.kind == "counter"
               else _key_str(sp, "i"))
        done = 0
        while done < new:
            upto = min(done + self.rows, new)
            part = f"FROM fresh i WHERE i._n > {done} AND i._n <= {upto}"
            with self._turn():
                con.execute("BEGIN")
                try:
                    con.execute(f"INSERT INTO share_origin SELECT ?, {key}, ?, ? {part} "
                                "ON CONFLICT DO NOTHING", [sp.name, src, import_id])
                    con.execute(f"INSERT INTO {q(sp.name)} ({cols}) SELECT {cols} {part}{skip}")
                    con.execute("COMMIT")
                except BaseException:
                    con.execute("ROLLBACK")
                    raise
            done = upto

    @contextmanager
    def _turn(self):
        """El cerrojo durante una tanda; después descansa (un `Lock` no respeta turnos: soltarlo
        y volver a pedirlo dejaría fuera a la captura) y ajusta cuántas filas lleva la próxima."""
        with self.lock:
            t0 = self.clock()
            yield
            held = self.clock() - t0
        self.held.append(held)
        want = self.rows * TARGET_S / max(held, 1e-3)
        want = min(max(want, self.rows / 2), self.rows * 2)
        self.rows = int(min(max(want, self.min_rows), self.max_rows))
        self.sleep(min(max(held, PAUSE_S[0]), PAUSE_S[1]))
