"""Reinicio completo y escalonado, en ventana tranquila y con vuelta atrás (T198).

El despliegue (T197) reinicia la API con cada cambio de Python. Lo demás (el vigilante, los
líderes, los recolectores y las dependencias) seguía con el código viejo hasta «Parar» + «Arrancar
servicio». Ahora el despliegue deja aquí un **pendiente** (`request`) con los servicios cuyo código
propio cambió, y cada vuelta del icono (5 min) intenta aplicarlo (`advance`):

1. **Dependencias**, si cambió el lock: entorno nuevo aparte y humo, por la cola (`restart_env`).
2. **Ventana tranquila** (`restart_window`): si no lo es, espera y dice por qué.
3. **Uno a uno y en orden** (vigilante con su API → líderes → consumo → video → liquidaciones →
   captura): se para, se relanza y se comprueba que vuelve a latir antes de pasar al siguiente. Lo
   que no estaba en marcha no se arranca.
4. **Si algo no vuelve** (`restart_pass.give_back`; si es la API tras un despliegue, `undo_api`),
   `main` regresa en este equipo a la última
   versión buena, el entorno de Python también, se relanza lo tocado y se avisa. `hold.json` hace
   que `sincronizar_main.ps1` no vuelva a traer ese mismo commit: avanza con el siguiente.

Sin red no se culpa a la versión: se espera a que vuelva. Estado en `data/operation/restart.json`
(fila `reinicio_escalonado` del orquestador), historial en `data/operation/restart/` y latido
`operation.restart` en el mapa. `EIM_RESTART=0` lo deja en «solo avisa».
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from eim.operation import deploy_steps as S
from eim.operation import orch_journal as J
from eim.operation import restart_services as V
from eim.operation.deploy_steps import read_json, write_json
from eim.operation.restart_env import BUILDING, FAILED, MISSING
from eim.operation.restart_host import Host
from eim.operation.restart_pass import (
    HISTORY,
    HOLD,
    JOURNAL_ID,
    STATE,
    Pass,
    capture_run,
    cycle,
    give_back,
    undo_api,
)

__all__ = ["HISTORY", "HOLD", "STATE", "advance", "after_deploy", "enabled", "held", "last_ok",
           "pending", "release", "request"]
LOCK = "operation/restart/run.lock"    # uno a la vez, también entre sesiones de Windows
MAX_BLOCKED = 3                        # vueltas si un servicio no se deja parar
SLOW_S = 300                           # de más a una API que no respondió: ¿lenta o rota?


def enabled() -> bool:
    return os.environ.get("EIM_RESTART", "1") != "0"


def pending(data_dir: Path) -> dict:
    """Lo que espera su ventana ({} si nada)."""
    return read_json(data_dir / STATE).get("pending") or {}


def held(data_dir: Path, head: str) -> bool:
    """¿Es el commit con el que algo no volvió en este equipo, y que se deshizo?"""
    return bool(head) and read_json(data_dir / HOLD).get("bad") == head


def request(data_dir: Path, *, base: str, head: str, services: list[str],
            deps: bool = False, config: list[int] | tuple[int, ...] = ()) -> dict:
    """Apunta lo que falta por reiniciar. Se suma a lo que ya esperaba, que conserva su versión
    buena (`from`): la última en la que todo estaba en marcha. `config`: las migraciones de
    configuración (T199) que estrena este reinicio. Un commit ya deshecho en este equipo no se
    vuelve a pedir."""
    if held(data_dir, head):
        return {}
    st, p = read_json(data_dir / STATE), pending(data_dir)
    p = p or {"from": base, "since_ms": J.now_ms(), "services": []}
    ids = V.ALL if deps else (*p["services"], *services)
    new = {**p, "to": head, "services": [s.id for s in V.ordered(ids)],
           "deps": deps or bool(p.get("deps")), "blocked": 0,
           "config": sorted({*p.get("config", []), *config})}
    write_json(data_dir / STATE, {"version": 1, "status": "espera", "at": J.now_ms(),
                                  "message": "reinicio pendiente", **st, "pending": new})
    return new


def last_ok(data_dir: Path) -> dict:
    """El último reinicio terminado bien que incluyó al vigilante ({} si ninguno)."""
    try:
        rows = (data_dir / HISTORY).read_text(encoding="utf-8").splitlines()
        ok = [d for d in map(json.loads, rows)
              if d.get("status") == "ok" and "vigilante" in d.get("services", [])]
    except (OSError, ValueError):
        return {}
    return ok[-1] if ok else {}


def release(data_dir: Path) -> bool:
    """Quita la retención a mano: la próxima sincronización vuelve a traer ese commit."""
    had = (data_dir / HOLD).exists()
    (data_dir / HOLD).unlink(missing_ok=True)
    return had


def advance(data_dir: Path, h: Host, machine: str, *, emit: bool = True,
            forced: bool = False) -> dict:
    """Intenta aplicar lo pendiente. `status_now` = «nada» si no hay qué hacer en esta vuelta.
    `forced`: sin mirar `EIM_RESTART` (el simulacro)."""
    idle = {**read_json(data_dir / STATE), "status_now": "nada"}
    if not pending(data_dir):
        return idle
    from eim.operation.watchdog import instance_lock
    if (lock := instance_lock(data_dir / LOCK)) is None:
        return idle                                    # otro lo está aplicando ahora mismo
    try:
        p = pending(data_dir)                          # ya con el cerrojo: pudo cambiar
        if not p or p["blocked"] >= MAX_BLOCKED:
            return idle
        return _advance(Pass(data_dir, h, machine, emit), p, forced or enabled())
    finally:
        lock.close()


def after_deploy(data_dir: Path, h: Host, machine: str, out: dict, *, emit: bool = True) -> dict:
    """Lo que sigue a una vuelta del despliegue (`out`): el reinicio pendiente o, si la API no
    volvió a responder con lo nuevo, la versión anterior."""
    if (out.get("status_now") or out.get("status")) != "error":
        return advance(data_dir, h, machine, emit=emit)
    dead = any(s["step"] == "comprobar /v2/health" and s["level"] == "fallo"
               for s in out.get("steps", []))
    if not dead or not enabled() or not h.network_ok() or S.wait_http(h, "/v2/health", SLOW_S)[0]:
        return {"status_now": "nada"}
    return undo_api(Pass(data_dir, h, machine, emit), out["from"], out["to"],
                    "la API no volvió a responder", pending(data_dir) or None)


def _advance(r: Pass, p: dict, act: bool) -> dict:
    h = r.h
    if not act:
        return r.wait(p, "EIM_RESTART=0, solo avisa («Parar» + «Arrancar servicio»)")
    if p["deps"]:
        got, text = h.env_state()
        if got == MISSING:
            h.build_env(p["from"])
            return r.wait(p, "preparando aparte el entorno con las dependencias nuevas")
        if got == BUILDING:
            return r.wait(p, f"entorno nuevo: {text}")
        if got == FAILED:
            return give_back(r, p, [], False, f"las dependencias nuevas no sirven ({text})")
    # Algo que este reinicio dejó parado se levanta ya: con la captura caída nunca habría ventana.
    left = [i for i in p.get("live", []) if i in p["services"] and not h.busy(V.BY_ID[i])]
    if not left and (why := h.window()):
        return r.wait(p, "sin ventana tranquila: " + "; ".join(why))
    return _execute(r, p)


def _execute(r: Pass, p: dict) -> dict:
    from eim.observability import hooks_service  # noqa: F401 — cargado antes de tocar el entorno
    h, started = r.h, J.now_ms()
    J.mark(r.d, JOURNAL_ID, "start", note=f"{p['from'][:7]} -> {p['to'][:7]}", at_ms=started)
    todo = V.ordered(p["services"])
    # Lo que corría al empezar queda escrito antes de parar nada: si esto se corta a la mitad (un
    # apagón), la vuelta siguiente levanta lo que quedó parado en vez de darlo por «no corría».
    live = [s for s in todo if h.busy(s) or s.id in p.get("live", [])]
    p = {**p, "live": [s.id for s in live]}
    r.save("espera", "reinicio en curso", p)
    for s in todo:
        if s not in live:
            r.add(s.name, True, "no estaba en marcha: tomará el código nuevo al arrancar")
    kept = None if "captura" in p["services"] else capture_run(h)
    swapped, done = bool(p.get("swapped")), V.ordered(p.get("done", []))
    if p["deps"]:
        swapped, text = h.swap_env()
        r.add("cambiar el entorno de Python", swapped or None, text)
        if not swapped:                                # nada tocado: otra vuelta lo intenta
            J.mark(r.d, JOURNAL_ID, "end", "ok", text)
            return r.wait(p, text)
        p = {**p, "deps": False, "swapped": True}
        r.save("espera", "reinicio en curso, con el entorno nuevo", p)

    def rest(s: V.Service, **kw) -> dict:
        """Lo que queda desde `s`, recordando lo ya hecho por si luego hay que deshacerlo."""
        return {**p, "done": [x.id for x in done],
                "services": [x.id for x in live[live.index(s):]], **kw}

    for s in live:
        ok, text = cycle(h, s)
        r.add(s.name, ok, text)
        if ok is None:
            J.mark(r.d, JOURNAL_ID, "end", "fail", f"{s.name}: {text}")
            return r.save("error", f"{s.name}: {text}", rest(s, blocked=p["blocked"] + 1))
        if not ok and not h.network_ok():
            J.mark(r.d, JOURNAL_ID, "end", "ok", "sin red: se repite al volver")
            return r.wait(rest(s), f"{s.name} no volvió, pero este equipo está sin red")
        if not ok:
            touched = [*(x for x in done if x != s), s]
            return give_back(r, p, touched, swapped, f"{s.name} no volvió: {text}")
        done = [*(x for x in done if x != s), s]
    if kept:
        same = capture_run(h) == kept
        r.add("captura HFT", same or None, "sin cortes: sigue la misma corrida" if same else
              "cambió de corrida durante el reinicio (este no la tocó)")
    names = ", ".join(s.name for s in done) or "nada en marcha que reiniciar"
    msg = (f"reinicio escalonado {p['from'][:7]}→{p['to'][:7]}: {names}"
           + (", con las dependencias nuevas" if swapped else ""))
    J.mark(r.d, JOURNAL_ID, "end", "ok", msg)
    return r.finish(r.save("ok", msg, None, duration_ms=J.now_ms() - started,
                           services=[s.id for s in done], **{"from": p["from"], "to": p["to"]}))


if __name__ == "__main__":
    from eim.operation.restart_cli import main
    sys.exit(main())
