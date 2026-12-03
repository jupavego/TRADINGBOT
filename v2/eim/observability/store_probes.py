"""Salud de los almacenes fijos del mapa (T231): se juzgan por si cargan, no por actividad.

Un almacén versionado (como las fichas de la biblioteca) no corre ni emite eventos: decir de él
«Último evento: nunca» o «En espera» confunde. Cada sonda es de SOLO LECTURA, nunca lanza y
devuelve si carga, cuánto tiene y cuándo cambió por última vez, en lenguaje llano. El resultado
se guarda un rato para no releer los archivos en cada consulta del mapa.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TTL_S = 60.0
Probe = Callable[[], dict[str, Any]]
_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def _day(ms: int | None) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d") if ms else "—"


def library_cards(cards_dir: Path | None = None) -> dict[str, Any]:
    """Fichas de la biblioteca (T52): archivos, fichas que pasan las guardas y última
    modificación."""
    from eim.data.library import CARDS_DIR, load_cards
    folder = cards_dir or CARDS_DIR
    files = sorted(folder.glob("*.json")) if folder.is_dir() else []
    updated = max((int(f.stat().st_mtime * 1000) for f in files), default=None)
    try:
        n = len(load_cards(folder))
    except Exception as e:  # noqa: BLE001 - fichas rotas o carpeta ausente: avería, no excepción
        return {"ok": False, "files": len(files), "items": 0, "updated_ms": updated,
                "summary_es": f"Avería: las fichas no cargan ({type(e).__name__}: "
                              f"{str(e).splitlines()[0][:140]}). Nadie puede citarlas."}
    if not n:
        return {"ok": False, "files": len(files), "items": 0, "updated_ms": updated,
                "summary_es": "Avería: no hay ninguna ficha que cargar."}
    return {"ok": True, "files": len(files), "items": n, "updated_ms": updated,
            "summary_es": f"Fuente fija: {n} fichas en {len(files)} archivos, cargan bien; "
                          f"actualizada el {_day(updated)}. No corre ni emite eventos: se usa al "
                          "consultarla y las reglas del agente de los libros salieron de aquí."}


PROBES: dict[str, Probe] = {"library.cards": library_cards}


def probe(component_id: str, now: float | None = None) -> dict[str, Any] | None:
    """Salud del almacén fijo `component_id`, o None si no es uno. Nunca lanza."""
    fn = PROBES.get(component_id)
    if fn is None:
        return None
    t = time.monotonic() if now is None else now
    hit = _cache.get(component_id)
    if hit and t - hit[0] < TTL_S:
        return hit[1]
    try:
        out = fn()
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "files": 0, "items": 0, "updated_ms": None,
               "summary_es": f"Avería: la comprobación falló ({type(e).__name__})."}
    _cache[component_id] = (t, out)
    return out
