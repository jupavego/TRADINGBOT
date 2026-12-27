"""Cómo acaba un trabajo de la cola (T217): su veredicto, su código de salida y los huérfanos.

- **Veredicto.** Todo trabajo que llega a un estado final deja `data/jobs/verdict/<id>.json`
  (`jobs_verdict.py`), aunque quien lo encoló ya no esté esperando.
- **`interrumpido` ≠ `fallido`.** Un trabajo cuyo ejecutor muere (la sesión que lo lanzó se
  cierra) muere con él: queda `interrumpido`, con la causa (qué ejecutor, o qué lo detuvo), y se
  reencola con `jobs requeue <id>`. Lo marca el siguiente ejecutor o, sin esperar a otro trabajo,
  `jobs list`, `jobs requeue` y `jobs verdict` (`reap`).
- **Código de salida de `submit`:** el rc del trabajo si terminó solo; si no terminó, distinto de 0
  y diciendo por qué: 3 no terminó (interrumpido, no arrancó, se perdió), 130 cancelado, 2 encolado
  rechazado (sin intérprete del proyecto). El que manda es el veredicto, no este código.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path

from eim.operation import jobs_ident as ident
from eim.operation import jobs_verdict as V
from eim.operation.jobs_store import CANCELLED, INTERRUPTED, PAUSED, RUNNING, Job, Store
from eim.operation.watchdog import instance_lock

REJECTED, UNFINISHED, CANCELLED_RC = 2, 3, 130
RUNNER = "runner.json"                    # quién es el ejecutor (para nombrarlo si muere)
NO_CODE = {"commit": "", "branch": "", "tree": "", "dirty": False}


def exit_code(job: Job | None) -> int:
    if job is None:
        return UNFINISHED
    if job.rc is not None:
        return job.rc
    return CANCELLED_RC if job.state == CANCELLED else UNFINISHED


def write_verdict(store: Store, job: Job, before: dict | None = None,
                  say: Callable[[str], None] | None = None) -> Path | None:
    """Deja el veredicto firmado de `job`; `before` es la huella del código al arrancar."""
    data = store.root.parent
    try:
        now = ident.identity(Path(job.cwd)) if Path(job.cwd).is_dir() else dict(NO_CODE)
        before = before or now
        changed = bool(before["tree"]) and now["tree"] != before["tree"]
        out = store.out / f"{job.id}.log"
        v = V.of_job(job, V.read_tail(out), before, changed, ident.machine(data), out)
        return V.save(data, v)
    except OSError as e:
        (say or (lambda s: print(s, file=sys.stderr)))(
            f"{job.name}: no se pudo escribir su veredicto ({e})")
        return None


def claim(store: Store) -> dict | None:
    """Anota este proceso como ejecutor y devuelve el anterior (None si no lo había)."""
    path = store.root / RUNNER
    try:
        prev = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        prev = None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"pid": os.getpid(), "since": V.iso(time.time()),
                                "cmd": " ".join(sys.argv)[:300]}, ensure_ascii=False),
                    encoding="utf-8")
    return prev if isinstance(prev, dict) and prev.get("pid") != os.getpid() else None


def orphans(store: Store, log: Callable[[Job, str], None], prev: dict | None,
            spare: Callable[[Job], bool] = lambda j: False) -> int:
    """Lo que dejó en marcha un ejecutor que ya no existe: `interrumpido`, con su causa."""
    n = 0
    for j in store.all():
        if j.state not in (RUNNING, PAUSED) or spare(j):
            continue
        who = (f" (pid {prev.get('pid')}, desde {prev.get('since')}: {prev.get('cmd', '')[:120]})"
               if prev else "")
        j.state, j.ended = INTERRUPTED, time.time()
        j.note = (f"murió su ejecutor{who} sin cerrarlo, y el trabajo con él (el objeto de "
                  f"Windows lo mata); reencolar: jobs requeue {j.id}")
        log(j, "interrumpido")
        write_verdict(store, j)
        n += 1
    return n


def _of_live_lane(store: Store) -> Callable[[Job], bool]:
    """Los del carril ligero no son huérfanos mientras su ejecutor siga vivo."""
    alive = store.lane_alive()
    return lambda j: alive and j.lane == "ligero"


def reap(store: Store) -> int:
    """Si no hay ejecutor vivo, marca los huérfanos del último; 0 si hay uno (no es asunto suyo)."""
    if not store.root.exists() or (lock := instance_lock(store.root / "runner.lock")) is None:
        return 0
    try:
        path = store.root / RUNNER
        try:
            prev = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prev = None

        def quiet(j: Job, what: str) -> None:
            store.save(j)
            store.event(j, what, causa=j.note)
        return orphans(store, quiet, prev if isinstance(prev, dict) else None, _of_live_lane(store))
    finally:
        lock.close()
