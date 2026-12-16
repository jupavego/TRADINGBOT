"""¿Es una ventana tranquila para reiniciar servicios? (T198)

Tranquila = nada pesado en la cola (T127), ninguna copia de seguridad a medias, la captura HFT sana
y margen de RAM y CPU para que lo que se relance arranque a tiempo. Son los mismos umbrales con que
la cola admite un trabajo (`jobs_monitor`), leídos dos veces con `GAP_S` de por medio: los huecos y
los mensajes descartados solo se ven comparando dos lecturas, y entre dos trozos del gate la cola
queda vacía un instante.

Un equipo sin captura (sin latido, o parado hace más de un día) no tiene nada que proteger ahí.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from eim.data.backup import PARTIAL_STALE_S
from eim.data.collectors.health import STALE_S
from eim.operation.jobs_monitor import Monitor
from eim.operation.jobs_store import ACTIVE, Job, Store
from eim.operation.watchdog import instance_lock

GAP_S = 20.0
CAPTURE_GONE_S = 86_400.0


def lock_busy(path: Path) -> bool:
    """¿Hay un proceso vivo con este cerrojo de instancia? (gemela de `Ocupado` del lanzador)"""
    if not path.exists():
        return False
    try:
        lock = instance_lock(path)
    except OSError:
        return True
    if lock is None:
        return True
    lock.close()
    return False


def _queue(data_dir: Path) -> list[str]:
    """Trabajos en la cola con un ejecutor vivo; los que dejó uno que murió no cuentan."""
    store = Store(data_dir)
    if not lock_busy(store.root / "runner.lock"):
        return []
    jobs = [j.name for j in store.all() if j.state in ACTIVE]
    return [f"trabajo pesado en la cola ({', '.join(jobs[:2]) or 'entre dos trabajos'})"]


def _backup(backups: Path, now_s: float) -> list[str]:
    for p in backups.glob(".eim_*.partial") if backups.is_dir() else []:
        try:
            if now_s - p.stat().st_mtime < PARTIAL_STALE_S:
                return ["copia de seguridad en curso"]
        except OSError:
            continue
    return []


def _capture(data_dir: Path, now_s: float) -> list[str]:
    try:
        hb = json.loads((data_dir / "micro_hft" / "heartbeat.json").read_text(encoding="utf-8"))
        age = now_s - int(hb["last_heartbeat"]) / 1000
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return [f"la captura HFT lleva {age:.0f} s sin latir"] if STALE_S < age < CAPTURE_GONE_S else []


def reasons(data_dir: Path, *, sleep: Callable[[float], None] = time.sleep,
            now: Callable[[], float] = time.time, monitor: Monitor | None = None) -> list[str]:
    """Por qué ahora no; vacío = ventana tranquila. Con un motivo a la vista no espera más."""
    data_dir = Path(data_dir)

    def look() -> list[str]:
        return (_queue(data_dir) + _backup(data_dir.parent / "backups", now())
                + _capture(data_dir, now()))

    if out := look():
        return out
    mon = monitor or Monitor(data_dir)
    mon.pressure()                                    # primera lectura: la referencia
    sleep(GAP_S)
    return look() + mon.admission(Job("ventana", "ventana", [], ""))
