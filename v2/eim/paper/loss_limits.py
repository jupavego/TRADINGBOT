"""T233: desde cuándo valen los límites de pérdida diaria y semanal de los perfiles de papel.

◆ del usuario 2026-12-22: encenderlos ya, solo para decisiones posteriores. El instante se fija una
vez por equipo, la primera vez que arranca la API con este código: las 00:00 UTC siguientes. Queda
en `data/paper/loss_limits.json` y no se mueve, porque el libro se recalcula sobre lo vivido y un
instante anterior a una decisión ya tomada la reescribiría. Los valores (2 R y 5 R) están en
`caps.LOSS_LIMIT_R`, no en el archivo: cambiarlos es un cambio de código revisado.

Apagarlo en un equipo: `"since_ms": null` en ese archivo y reiniciar la API. Un archivo ilegible se
aparta (`loss_limits.corrupto-<fecha>`) y se fija un instante nuevo, como el kill-switch: la API
arranca siempre y con los límites puestos.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

from eim.paper.caps import DAY_MS, LOSS_LIMIT_R

FILE = Path("paper") / "loss_limits.json"


def instant(data_dir: Path, now_ms: int | None = None) -> int | None:
    """Instante (UTC, ms) desde el que valen los límites; None si se apagaron a mano."""
    path = Path(data_dir) / FILE
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or "since_ms" not in d:
            raise ValueError("sin «since_ms»")
        return None if d["since_ms"] is None else int(d["since_ms"])
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError):
        try:
            path.replace(path.with_suffix(f".corrupto-{time.strftime('%Y%m%d-%H%M%S')}"))
        except OSError:
            pass
    now = int(time.time() * 1000) if now_ms is None else now_ms
    since = (now // DAY_MS + 1) * DAY_MS
    _write(path, {"since_ms": since,
                  "since": datetime.fromtimestamp(since / 1000, UTC).isoformat(),
                  "fijado": datetime.fromtimestamp(now / 1000, UTC).isoformat(),
                  "regla": f"T233: {LOSS_LIMIT_R[0]:g} R al día y {LOSS_LIMIT_R[1]:g} R a la "
                           "semana al riesgo base de cada perfil (◆ del usuario 2026-12-22)"})
    return since


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    tmp.replace(path)
