"""Humo de un entorno de Python recién instalado (T198): ¿arrancaría el EIM con él?

Lo corre `restart_env.build` con el Python de `.venv-nuevo`, antes de cambiar nada. Importa el
arranque de cada servicio, crea la API entera sobre una carpeta de datos temporal (con sus bases
DuckDB) y le pide `/v2/health`. Sin red ni puertos: la API no llega a lanzar sus tareas de fondo.
Nada del equipo entra en la prueba: se quitan las variables `EIM_*`.

    python -m eim.operation.restart_smoke      # 0 = bien
"""

from __future__ import annotations

import contextlib
import importlib
import io
import os
import sys
import tempfile
import warnings


def _load(module: str) -> None:
    """Importa un arranque. `eim.leaders.__main__` ejecuta su consola al importarse: se le pide la
    ayuda, que termina con código 0."""
    sys.argv = [module, "--help"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            importlib.import_module(module)
    except SystemExit as exc:
        if exc.code not in (0, None):
            raise


def main() -> int:
    for k in [k for k in os.environ if k.startswith("EIM_")]:
        del os.environ[k]
    os.environ["EIM_OBS"] = "off"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:   # DuckDB sigue abierta
        os.environ["EIM_DATA_DIR"] = tmp
        from eim.operation.restart_services import SERVICES
        for s in SERVICES:
            for module in s.entries:
                _load(module)
        warnings.simplefilter("ignore")                # avisos de retirada de starlette
        from fastapi.testclient import TestClient

        from eim.api import main as api
        r = TestClient(api.app, base_url="http://127.0.0.1:8000",
                       client=("127.0.0.1", 50000)).get("/v2/health")
        ok = r.status_code == 200
        print(f"humo {'en verde' if ok else 'FALLIDO'}: {sys.version.split()[0]}, "
              f"{len(SERVICES)} servicios importados, /v2/health {r.status_code}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    # `os._exit`: las bases y los hilos que abrió la API no deben retener el veredicto.
    rc = main()
    sys.stdout.flush()
    os._exit(rc)
