"""Los pasos de un reinicio escalonado (T198): relanzar, comprobar, anotar y deshacer.

`restart.py` decide cuándo y en qué orden; aquí está cómo. `Pass` es una vuelta con sus pasos y su
resultado; `cycle` para y relanza un servicio y espera a que vuelva a latir; `give_back` deshace:
versión anterior del código y del entorno de Python, y relanzar lo tocado.
"""

from __future__ import annotations

import json
from pathlib import Path

from eim.operation import deploy_steps as S
from eim.operation import orch_journal as J
from eim.operation import restart_services as V
from eim.operation.deploy_steps import read_json, write_json
from eim.operation.restart_host import Host
from eim.operation.restart_services import Service

STATE = "operation/restart.json"
HOLD = "operation/restart/hold.json"
HISTORY = "operation/restart/history.jsonl"
JOURNAL_ID, COMPONENT = "reinicio_escalonado", "operation.restart"
LATE_S = 24 * 3_600                    # esperar más que esto ya es un fallo que hay que ver
STEP_S, SETTLE_S, GONE_TRIES = 5.0, 15.0, 6


class Pass:
    """Una vuelta: los pasos dados y cómo se anota el resultado."""

    def __init__(self, data_dir: Path, h: Host, machine: str, emit: bool):
        self.d, self.h, self.machine, self.emit = data_dir, h, machine, emit
        self.steps: list[dict] = []

    def add(self, name: str, ok: bool | None, text: str) -> None:
        level = "ok" if ok else "aviso" if ok is None else "fallo"
        self.steps.append({"step": name, "level": level, "text": text[:400]})

    def save(self, status: str, message: str, pending: dict | None, **extra) -> dict:
        out = {"version": 1, "at": J.now_ms(), "machine": self.machine, "status": status,
               "message": message[:600], "pending": pending, "steps": self.steps, **extra}
        write_json(self.d / STATE, out)
        if self.emit:
            beat(out)
        return out

    def wait(self, p: dict, why: str) -> dict:
        """Sigue pendiente. Pasado `LATE_S` es un fallo: el mapa y el icono lo enseñan."""
        waited = (J.now_ms() - p["since_ms"]) / 1000
        late = waited > LATE_S
        names = ", ".join(s.name for s in V.ordered(p["services"]))
        since = f" desde hace {waited / 3_600:.0f} h" if late else ""
        return self.save("error" if late else "espera",
                         f"reinicio pendiente de {names}{since}: {why}", p)

    def finish(self, out: dict) -> dict:
        """Al historial: una línea por reinicio hecho o deshecho."""
        keep = ("at", "status", "from", "to", "services", "duration_ms", "message", "steps")
        path = self.d / HISTORY
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({k: out[k] for k in keep if k in out}, ensure_ascii=False)
                         + "\n")
        except OSError:
            pass
        return out


def beat(out: dict, *, simulacro: bool = False) -> None:
    """Latido en el mapa: verde, ámbar mientras espera su ventana, rojo si falló."""
    from eim.observability import hooks_service
    status = {"ok": "ok", "espera": "degraded", "error": "error"}[out["status"]]
    hooks_service.beat(COMPONENT, status=status, detail={
        "state": out["message"], "machine": out.get("machine", ""),
        "pending": (out.get("pending") or {}).get("services", []),
        "steps": len(out.get("steps", [])), "simulacro": simulacro})


def capture_run(h: Host) -> int | None:
    """Identidad de la corrida de la captura HFT; None si no está en marcha."""
    s = V.BY_ID["captura"]
    return h.beat(s.beat).get("proc_started_at") if h.busy(s) else None


def came_back(h: Host, s: Service, since_ms: int) -> tuple[bool, str]:
    """¿Late otra vez, y es el proceso nuevo? El cerrojo solo dice que hay vigilante."""
    end = h.now() + s.timeout_s
    while True:
        if not h.busy(s):
            last = "no está en marcha"
        elif not s.beat:                               # sin latido: que siga vivo un rato después
            h.sleep(SETTLE_S)
            if h.busy(s):
                return True, "en marcha"
            last = "arrancó y se fue"
        else:
            hb = h.beat(s.beat)
            if (hb.get("last_heartbeat") or 0) < since_ms \
                    or (hb.get("proc_started_at") or since_ms) < since_ms:
                last = "con vigilante, pero sin latido nuevo"
            elif s.id == "vigilante" and not (got := h.http_ok("/v2/health"))[0]:
                last = f"late, pero /v2/health: {got[1]}"
            else:
                return True, "late de nuevo"
        if h.now() >= end:
            return False, f"{last} ({s.timeout_s} s)"
        h.sleep(STEP_S)


def start(h: Host, s: Service) -> tuple[bool, str]:
    since = J.now_ms()
    h.launch([s.id])                                   # su código de salida no prueba nada (T173)
    return came_back(h, s, since)


def cycle(h: Host, s: Service) -> tuple[bool | None, str]:
    """Para y relanza un servicio. None = no se deja parar (no es culpa de la versión)."""
    stopped, _ = h.stop_services([s.id])
    for _ in range(GONE_TRIES if stopped else 0):      # el cerrojo se suelta al morir el proceso
        if not h.busy(s):
            return start(h, s)
        h.sleep(STEP_S)
    h.launch([s.id])                                   # por si cayó solo una parte
    return None, "no se deja parar desde esta sesión de Windows: toma el código al reiniciar el " \
                 "equipo"


def _previous(r: Pass, good: str, bad: str, why: str) -> bool:
    """`main` a la versión buena, con la mala retenida y el despliegue partiendo de la buena."""
    if good == bad:
        r.add("versión anterior", None, "el código no cambió: no hay versión a la que volver")
        return False
    back, text = r.h.back_to(good)
    r.add("versión anterior", back, text)
    try:
        if back:
            write_json(r.d / HOLD, {"bad": bad, "good": good, "at": J.now_ms(), "why": why[:300]})
            write_json(r.d / S.STATE, {**read_json(r.d / S.STATE), "deployed": good,
                                       "failed_head": "", "attempts": 0})
    except OSError as exc:                             # nada de esto impide relanzar
        r.add("anotar la vuelta atrás", None, f"no se pudo escribir: {exc}")
    return back


def _api_back(r: Pass) -> bool | None:
    """Reinicia la API con lo que haya en el disco; None = no corría. Una que muere al arrancar no
    escucha en su puerto: la relanza su vigilante, y entonces solo hay que esperarla."""
    ok, text = S.restart_api(r.h)
    if ok or (ok is None and r.h.busy(V.BY_ID["vigilante"])):
        r.h.sleep(STEP_S)
        ok, text = S.wait_http(r.h, "/v2/health", V.BY_ID["vigilante"].timeout_s)
    r.add("API (de vuelta)", ok, text)
    return ok


def give_back(r: Pass, p: dict, touched: list[Service], swapped: bool, why: str) -> dict:
    """Vuelve a la versión anterior: código, entorno, configuración (T199) y servicios tocados.
    Nunca lanza."""
    ids = [s.id for s in touched]
    if ids:
        r.h.stop_services(ids)                         # antes de cambiar el código de los guiones
    if swapped:
        r.add("entorno anterior de Python", *r.h.unswap_env())
    config = False
    if ids and p.get("config"):
        config, text = r.h.undo_config(p["config"], why)
        r.add("configuración anterior del equipo", config, text)
    back = _previous(r, p["from"], p["to"], why)
    down = []
    for s in touched:
        ok, text = start(r.h, s)
        r.add(f"{s.name} (de vuelta)", ok, text)
        if not ok:
            down.append(s.name)
    if back and ids and "vigilante" not in ids and _api_back(r) is False:
        down.append("API")                             # T197 ya la había reiniciado con lo nuevo
    return _undone(r, p["from"], p["to"], why, back, ids, down, config=config)


def undo_api(r: Pass, good: str, bad: str, why: str, pending: dict | None) -> dict:
    """Un cambio que el despliegue (T197) ya había puesto en la API y la dejó sin responder."""
    back = _previous(r, good, bad, why)
    down = [] if back and _api_back(r) is not False else ["API"]
    return _undone(r, good, bad, why, back, ["api"], down, pending)


def _undone(r: Pass, good: str, bad: str, why: str, back: bool, ids: list[str], down: list[str],
            pending: dict | None = None, config: bool = False) -> dict:
    where = " y ".join([f"de vuelta en {good[:7]}"] * back
                       + ["con la configuración anterior"] * config) \
        or "no se pudo volver de versión"
    tail = f"; SIGUE CAÍDO: {', '.join(down)}" if down else \
        "; todo en marcha" if ids else "; no se tocó ningún servicio"
    msg = f"{why}. Se deshizo: {where}{tail}"
    J.mark(r.d, JOURNAL_ID, "rollback", "fail" if down else "ok", msg)
    J.mark(r.d, JOURNAL_ID, "end", "fail", msg)
    return r.finish(r.save("error", msg, pending, rolled_back=back, down=down, services=ids,
                           **{"from": good, "to": bad}))
