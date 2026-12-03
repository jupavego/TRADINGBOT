"""Estado del orquestador de lo automático (T205): `GET /v2/orchestrator`. Solo lectura.

Sirve la última pasada de este equipo (`data/operation/orchestrator/state.json`, la escribe
`python -m eim.operation.orchestrator tick`, que lanza el icono de la bandeja cada 5 min), las
fotos de los demás equipos (`peers.json`, espejo de T205) y si el propio orquestador late.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter

from eim.operation.orch_mirror import PEERS
from eim.operation.orchestrator import STALE_S, STATE


def _read(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def orchestrator_status(data_dir: Path | str, now_ms: int) -> dict:
    state = _read(Path(data_dir) / STATE)
    beat = state.get("beat_ms")
    age_s = None if beat is None else max(0, (now_ms - int(beat)) // 1000)
    return {"state": state or None, "beat_age_s": age_s,
            "alive": age_s is not None and age_s <= STALE_S,
            "peers": _read(Path(data_dir) / PEERS).get("peers", {}),
            "mirror": _read(Path(data_dir) / PEERS).get("mirror"),
            "source": "data/operation/orchestrator/state.json (pasada del icono, cada 5 min)"}


def build_orchestrator_router(data_dir: Path | str, clock: Callable[[], int] =
                              lambda: int(time.time() * 1000)) -> APIRouter:
    r = APIRouter(prefix="/v2", tags=["orchestrator"])

    @r.get("/orchestrator")
    def status() -> dict:
        return orchestrator_status(data_dir, clock())

    return r
