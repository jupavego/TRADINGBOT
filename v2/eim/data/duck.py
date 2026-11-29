"""Ajuste común de las conexiones DuckDB persistentes (memoria acotada).

Por defecto DuckDB toma hasta el 80 % de la RAM *total*; en un equipo con poca RAM libre eso
no protege nada y las consultas grandes mueren con `Out of Memory Error` en vez de derramar a
disco. Aquí se fija un tope (por defecto 1 GB, `EIM_DUCKDB_MEMORY`) y 2 hilos
(`EIM_DUCKDB_THREADS`); lo que no quepa se derrama al directorio temporal de DuckDB.
"""

from __future__ import annotations

import os

DEFAULT_MEMORY = "1GB"
DEFAULT_THREADS = 2
STORAGE_COMPAT = "v1.5.0"


def connect_compat(path: str):
    """Conexión de escritura cuyo archivo NUEVO puede leer DuckDB 1.5 (T65).

    Las bases que escribe el entorno de motores (`%EIM_LOCALAI_DIR%\\venv`, con DuckDB 2.x) las
    lee el entorno principal (DuckDB 1.5): sin esto, DuckDB 2 las crea con un formato (69) que
    1.5 no abre. Un archivo que ya existe conserva su formato. `EIM_DUCKDB_STORAGE` lo cambia.
    """
    import duckdb

    if path == ":memory:":
        return duckdb.connect(path)
    version = os.environ.get("EIM_DUCKDB_STORAGE", STORAGE_COMPAT)
    return duckdb.connect(path, config={"storage_compatibility_version": version})


def tune(con) -> None:
    con.execute("SET memory_limit = ?", [os.environ.get("EIM_DUCKDB_MEMORY", DEFAULT_MEMORY)])
    con.execute("SET threads = ?", [int(os.environ.get("EIM_DUCKDB_THREADS", DEFAULT_THREADS))])
