"""Lo que el orquestador lanza él mismo a su hora (T201): las filas con `launched`.

Las demás filas del registro tienen quien las lance (el icono, una tarea de Windows, la API) y el
orquestador solo las vigila. Estas no: la pasada de cada 5 min las lanza **una vez por hora
programada**, mientras esté abierta su ventana (`Trigger.grace_s` desde `at`). Pasada la ventana
ya no las lanza: salen como «no corrió a su hora». No depende de `EIM_ORCH_ACT`, que gobierna los
reintentos y las vueltas atrás.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from eim.operation import orch_journal as J
from eim.operation.orch_registry import REGISTRY, Entry, Trigger
from eim.operation.orchestrator import Launcher, _at, default_launcher, role_of


def open_window(t: Trigger, now_ms: int) -> int | None:
    """La hora programada (ms) cuya ventana está abierta ahora; None si no toca. Solo `daily`."""
    if t.kind != "daily":
        return None
    now = datetime.fromtimestamp(now_ms / 1000, tz=UTC)
    today = _at(now, t.at)
    for due in (today, today - timedelta(days=1)):        # una ventana puede cruzar medianoche
        if due <= now < due + timedelta(seconds=t.grace_s):
            return int(due.timestamp() * 1000)
    return None


def launch_due(data_dir: Path, root: Path, machine: str, now_ms: int,
               entries: tuple[Entry, ...] = REGISTRY,
               launcher: Launcher = default_launcher) -> list[str]:
    """Lanza lo que toque y devuelve sus ids. La marca `launch` evita lanzarlo dos veces aunque
    el proceso muera antes de anotar su inicio."""
    marks, out = J.read_marks(data_dir), []
    for e in entries:
        if not e.launched or e.state != "activo" or e.host not in ("todos", role_of(machine)):
            continue
        due = open_window(e.trigger, now_ms)
        if due is None or any(m["at"] >= due for m in marks.get(e.id, [])):
            continue
        if J.mark(data_dir, e.id, "launch", note="a su hora", at_ms=now_ms) \
                and launcher(e, e.command, root):
            out.append(e.id)
    return out
