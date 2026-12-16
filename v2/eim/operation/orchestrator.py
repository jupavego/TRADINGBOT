"""Orquestador y vigía de la automatización (T205): que todo lo automático funcione de verdad.

Una pasada (`tick`, la lanza el icono de la bandeja cada 5 min en cada equipo):
1. Vuelca el registro (`orch_registry.REGISTRY`) en `data/operation/orchestrator.json`.
2. Para cada automatismo de este equipo lee su latido (diario + sonda) y lo juzga: **no corrió**
   a su hora (p. ej. el equipo estaba apagado), **falló**, **corrió sin dejar su efecto**,
   **colgado** (inicio sin fin), en curso o en verde. Lo que solo late por el diario y se dio de
   alta después de su última hora no se exige hasta la siguiente (sin falsas alarmas al estrenar).
   De lo que falló o no dejó su efecto, `reason_es` lleva también lo que dijo la propia pasada.
3. Responde: con `EIM_ORCH_ACT=1`, reintento acotado (`retries`) y vuelta atrás si la hay, un
   movimiento pesado a la vez (por la cola de T126/T127), solo si sus dependencias están en verde
   y nunca uno que reinicie servicios antes del cierre de T31. Sin esa variable, **solo avisa**.
   Nunca toma decisiones ◆.
4. Deja `data/operation/orchestrator/state.json` (lo lee el icono: avisos y «vigía del vigía»),
   late en el mapa como `operation.orchestrator` (verde / ámbar / rojo, con el estado de cada
   automatismo) y, con `--publish`, comparte su foto con el otro equipo (`orch_mirror`).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path

from eim.operation import orch_journal as J
from eim.operation.orch_registry import REGISTRY, Entry, Probe, Trigger

COMPONENT = "operation.orchestrator"
STATE = "operation/orchestrator/state.json"
SEEN = "operation/orchestrator/seen.json"
REGISTRY_FILE = "operation/orchestrator.json"
FREEZE_UNTIL_MS = J.parse_ts("2026-11-28T00:00:00Z")      # freno común de la fase 32 (T31)
STALE_S = 15 * 60                                         # el icono avisa con un latido más viejo
EFFECT_SLACK_MS = 6 * 3_600_000
LEVEL = {"verde": 0, "gris": 0, "aviso": 1, "rojo": 2}
REASON_ES = {"ok": "en verde", "en_curso": "en curso", "no_corrio": "no corrió a su hora",
             "fallo": "falló", "sin_efecto": "corrió pero no dejó su efecto",
             "colgado": "empezó y no terminó", "planeado": "planeado (aún no existe)",
             "otro_equipo": "corre en otro equipo", "pendiente": "aún sin pasada que exigir",
             "programado": "programado",
             "previo": "su fecha pasó antes del alta (ver la comprobación)"}
WHY_CHARS = 140                                           # cabe en un aviso de Windows

Launcher = Callable[[Entry, tuple[str, ...], Path], bool]


def acting(env: Mapping[str, str] | None = None) -> bool:
    return (os.environ if env is None else env).get("EIM_ORCH_ACT", "0") == "1"


def role_of(machine: str, env: Mapping[str, str] | None = None) -> str:
    """Papel del equipo en el registro: solo cuentan dos (`juanpablo-cpu` y la portátil, cuyo id
    es del estilo `laptop-…`). `EIM_ORCH_HOST` lo fija a mano."""
    forced = (os.environ if env is None else env).get("EIM_ORCH_HOST", "")
    if forced in ("laptop", "juanpablo-cpu"):
        return forced
    return "juanpablo-cpu" if machine == "juanpablo-cpu" else "laptop"


# --- horario --------------------------------------------------------------------------------
def _at(day: datetime, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return day.replace(hour=h, minute=m, second=0, microsecond=0)


def required_since(t: Trigger, now_ms: int) -> int | None:
    """Desde cuándo (ms) debe existir una pasada terminada; None = hoy no se le exige ninguna."""
    now = datetime.fromtimestamp(now_ms / 1000, tz=UTC)
    grace = timedelta(seconds=t.grace_s)
    if t.kind == "interval":
        return now_ms - (t.every_s + t.grace_s) * 1000
    if t.kind == "daily":
        due = _at(now, t.at)
        while due + grace > now:
            due -= timedelta(days=1)
        return int(due.timestamp() * 1000)
    if t.kind == "weekly":
        due = _at(now, t.at) - timedelta(days=(now.weekday() - t.weekday) % 7)
        while due + grace > now:
            due -= timedelta(days=7)
        return int(due.timestamp() * 1000)
    if t.kind == "date":
        due = J.parse_ts(t.date)
        return due if due is not None and now_ms >= due + t.grace_s * 1000 else None
    return None                                           # event: sin hora


def effect_ok(effect: Probe, got: J.Seen | None, beat: J.Seen, now_ms: int) -> bool:
    if got is None:
        return False
    if effect.max_age_s:
        return now_ms - got.at_ms <= effect.max_age_s * 1000
    return got.at_ms >= beat.at_ms - EFFECT_SLACK_MS


# --- juicio ---------------------------------------------------------------------------------
_KEYS = re.compile(r"(?i)(\w*(?:_key|secret|token|passw)\w*)\s*[=:]\s*\S+")
_HOME = re.compile(r"(?i)\b[a-z]:[\\/]+users[\\/]+[^\\/\s\"']+")


def why(e: Entry, seen: J.Seen) -> str:
    """Lo que dijo la propia pasada, en una línea. Sale de este equipo (espejo): sin claves ni la
    carpeta del usuario."""
    from eim.observability.redact import MASK, redact_text
    if e.beat.kind == "newest":                           # su texto es la ruta, no un motivo
        return ""
    text = _KEYS.sub(rf"\1={MASK}", redact_text(" ".join(seen.text.split())))
    text = re.sub(r"^\S+T\d\d:\d\d\S*\s+", "", _HOME.sub("~", text))      # sin la hora del registro
    return text if len(text) <= WHY_CHARS else text[:WHY_CHARS - 1].rstrip() + "…"


def assess(e: Entry, seen: J.Seen | None, effect: J.Seen | None, now_ms: int, first_ms: int,
           machine: str, *, retries_left: int = 0) -> dict:
    """Estado de un automatismo: `level` (verde/aviso/rojo/gris) y `reason` (REASON_ES)."""
    def out(level: str, reason: str) -> dict:
        said = why(e, seen) if seen and reason in ("fallo", "sin_efecto") else ""
        return {"id": e.id, "name": e.name, "task": e.task, "host": e.host, "level": level,
                "reason": reason, "trigger": e.trigger.text(),
                "reason_es": REASON_ES[reason] + (f": {said}" if said else ""),
                "check": e.check, "last_ms": seen.at_ms if seen else None,
                "last_text": seen.text if seen else "", "state": e.state}
    if e.state == "planeado":
        return out("gris", "planeado")
    if e.host not in ("todos", role_of(machine)):
        return out("gris", "otro_equipo")
    if seen is not None and seen.running:
        return out("rojo" if now_ms - seen.at_ms > e.timeout_s * 1000 else "verde",
                   "colgado" if now_ms - seen.at_ms > e.timeout_s * 1000 else "en_curso")
    req = required_since(e.trigger, now_ms)
    # Lo que solo se ve por el diario no tiene historia anterior al alta: no se le exige la hora
    # que ya pasó. Lo que deja su propio registro sí la tiene (p. ej. el escáner de la portátil,
    # parado desde el 2026-11-30, salía como «sin efecto» en vez de «no corrió»).
    if req is not None and (e.beat.kind != "journal" or req >= first_ms) \
            and (seen is None or seen.at_ms < req):
        return out("aviso", "no_corrio")
    if seen is None:
        if e.trigger.kind == "date":
            return out("gris", "previo" if req is not None else "programado")
        return out("gris", "pendiente")
    if not seen.ok:
        return out("aviso" if retries_left > 0 else "rojo", "fallo")
    if e.effect is not None and not effect_ok(e.effect, effect, seen, now_ms):
        return out("aviso", "sin_efecto")
    return out("verde", "ok")


def worst(items: list[dict]) -> str:
    lv = max((LEVEL[i["level"]] for i in items), default=0)
    return {0: "verde", 1: "aviso", 2: "rojo"}[lv]


# --- respuesta ------------------------------------------------------------------------------
def default_launcher(e: Entry, cmd: tuple[str, ...], root: Path) -> bool:
    """Lanza sin esperar: lo pesado por la cola de trabajos (IDLE, de uno en uno); resto en lote."""
    if e.queued:                                          # encola ella misma sus trabajos
        argv = list(cmd)
    elif e.heavy:
        argv = [sys.executable, "-m", "eim.operation.jobs", "--data-dir", "data", "submit",
                "--name", f"orq-{e.id}", "--cwd", str(root), "--", *cmd]
    else:
        argv = [sys.executable, "-m", "eim.operation.priority", "run", "batch", "--", *cmd]
    # Consola propia oculta (no DETACHED_PROCESS): sus hijos (git, python, powershell) la heredan y
    # no abre cada uno una pestaña de Terminal que aparece y desaparece (2026-12-09).
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen(argv, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags)
        return True
    except OSError:
        return False


def respond(items: list[dict], entries: dict[str, Entry], marks: dict[str, list[dict]],
            seen: dict[str, J.Seen | None], data_dir: Path, root: Path, now_ms: int,
            launcher: Launcher) -> list[dict]:
    """Reintentos y vueltas atrás de esta pasada (solo se llama con EIM_ORCH_ACT=1)."""
    done: list[dict] = []
    green = {i["id"] for i in items if i["level"] == "verde"}
    heavy_busy = any(entries[i].heavy and s is not None and s.running
                     for i, s in seen.items() if i in entries)
    for it in items:
        e = entries.get(it["id"])
        if e is None or it["reason"] not in ("no_corrio", "fallo") or e.state != "activo":
            continue
        if e.restarts and now_ms < (FREEZE_UNTIL_MS or 0):
            it["held"] = "freno de T31: solo avisa"
            continue
        if any(a not in green for a in e.after):
            it["held"] = "espera a " + ", ".join(a for a in e.after if a not in green)
            continue
        since = required_since(e.trigger, now_ms) or now_ms - 86_400_000
        tries = J.count_since(marks.get(e.id, []), "retry", since)
        what, cmd = ("retry", e.command) if tries < e.retries else ("rollback", e.rollback_command)
        if not cmd or (what == "rollback" and J.count_since(marks.get(e.id, []), what, since)):
            continue
        if e.heavy and heavy_busy:
            it["held"] = "otro movimiento pesado en curso"
            continue
        if launcher(e, cmd, root):
            J.mark(data_dir, e.id, what, note=f"lanzado por el orquestador ({it['reason']})",
                   at_ms=now_ms)
            done.append({"id": e.id, "action": what})
            heavy_busy = heavy_busy or e.heavy
    return done


# --- una pasada -----------------------------------------------------------------------------
def _read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def evaluate(data_dir: Path, root: Path, machine: str, now_ms: int,
             entries: tuple[Entry, ...] = REGISTRY, act: bool = False,
             launcher: Launcher = default_launcher) -> dict:
    """Juzga todos los automatismos y, si `act`, responde. Devuelve la foto del estado."""
    first = _read_json(data_dir / SEEN)
    # Lo planeado cuenta desde que deja de serlo: al estrenarse no se le exige la hora pasada.
    first.update({e.id: now_ms for e in entries if e.id not in first or e.state == "planeado"})
    _write_json(data_dir / SEEN, first)
    marks = J.read_marks(data_dir)
    by_id = {e.id: e for e in entries}
    seen = {e.id: J.latest(J.from_marks(marks.get(e.id, [])), J.probe(e.beat.kind, root,
                                                                      e.beat.path))
            for e in entries}
    items = []
    for e in entries:
        eff = J.probe(e.effect.kind, root, e.effect.path) if e.effect else None
        since = required_since(e.trigger, now_ms) or now_ms - 86_400_000
        left = (e.retries - J.count_since(marks.get(e.id, []), "retry", since)
                if act and e.command else 0)
        items.append(assess(e, seen[e.id], eff, now_ms, int(first[e.id]), machine,
                            retries_left=left))
    actions = respond(items, by_id, marks, seen, data_dir, root, now_ms, launcher) if act else []
    return {"version": 1, "machine": machine, "beat_ms": now_ms, "act": act,
            "level": worst(items), "items": items, "actions": actions,
            "counts": {lv: sum(1 for i in items if i["level"] == lv) for lv in LEVEL}}


def summary_text(state: dict) -> str:
    bad = [i for i in state["items"] if i["level"] in ("aviso", "rojo")]
    if not bad:
        return "todo lo automático en verde"
    return f"{len(bad)} con aviso: " + "; ".join(f"{i['name']} ({i['reason_es']})"
                                                 for i in bad[:4])


def beat(state: dict) -> None:
    """Latido en el mapa: ámbar con avisos, rojo con un fallo sin reintento o un colgado."""
    from eim.observability import hooks_service
    status = {"verde": "ok", "aviso": "degraded", "rojo": "error"}[state["level"]]
    hooks_service.beat(COMPONENT, status=status, detail={
        "state": summary_text(state), "machine": state["machine"],
        "automatismos": {i["name"]: i["level"] for i in state["items"] if i["level"] != "gris"
                         or i["reason"] != "otro_equipo"},
        "simulacro": bool(state.get("drill"))})


def tick(data_dir: str | Path, root: str | Path | None = None, *, machine: str | None = None,
         now_ms: int | None = None, env: Mapping[str, str] | None = None,
         entries: tuple[Entry, ...] = REGISTRY, launcher: Launcher = default_launcher,
         emit: bool = True) -> dict:
    data_dir = Path(data_dir)
    root = Path(root) if root is not None else data_dir.parent
    if machine is None:
        from eim.data.machine import machine_id
        try:
            machine = machine_id(data_dir, env)
        except ValueError:
            machine = "desconocido"
    now = J.now_ms() if now_ms is None else now_ms
    _write_json(data_dir / REGISTRY_FILE, {"version": 1, "entries":
                                           [e.to_json() for e in entries]})
    state = evaluate(data_dir, root, machine, now, entries, acting(env), launcher)
    _write_json(data_dir / STATE, state)
    if emit:
        beat(state)
    return state


if __name__ == "__main__":
    from eim.operation.orch_cli import main
    sys.exit(main())
