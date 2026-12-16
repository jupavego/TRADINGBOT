"""La ficha de configuración del equipo (T199): qué debe tener puesto y si lo cumple.

`data/operation/config/ficha.json` guarda las `EIM_*` de usuario que debe tener este equipo, las
migraciones hechas (con el valor anterior de lo que cambiaron) y las tareas de Windows que deben
existir. La primera vez se levanta con lo que ya hay; si la carpeta de datos viene de otro equipo
(`pc`), se empieza de cero. De una clave solo se guarda si está puesta, nunca su valor.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from eim.operation import hostconf_files as F
from eim.operation import orch_journal as J
from eim.operation.deploy_steps import write_json
from eim.operation.hostconf_win import Machine

FICHA = "operation/config/ficha.json"
HISTORY = "operation/config/history.jsonl"
SET = "(puesta)"
EMPTY = {
    "version": 1, "pc": "", "since_ms": 0,
    "env": {},                         # variable → valor que debe tener
    "managed": {},                     # variable → número de la migración que la fijó
    "done": {},                        # número → qué hizo, cuándo y qué había antes
    "doing": {},                       # la que se está aplicando y qué había antes
    "ask": {},                         # reinicio que falta pedir a T198
    "tasks": [], "tasks_at": 0, "tasks_wrong": [],
    "accepted": [],                    # lo puesto a mano y anotado, con su porqué
}


def shown(name: str, value: str | None) -> str | None:
    """Lo que se puede escribir de una variable: de una clave, solo que está."""
    return SET if value is not None and F.is_secret(name) else value


def load(data_dir: Path) -> dict:
    """La ficha ({} si aún no hay o está rota). Un error de disco se lanza: no es «no hay»."""
    try:
        d = json.loads((data_dir / FICHA).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return {**EMPTY, **d} if isinstance(d, dict) and isinstance(d.get("env"), dict) else {}


def save(data_dir: Path, f: dict) -> None:
    write_json(data_dir / FICHA, f)


def baseline(m: Machine) -> dict:
    """Ficha nueva con lo que el equipo ya tiene puesto."""
    env = {k: shown(k, v) for k, v in sorted(m.env().items())}
    return json.loads(json.dumps({**EMPTY, "pc": m.pc(), "since_ms": J.now_ms(), "env": env}))


def log(data_dir: Path, **row) -> None:
    try:
        p = data_dir / HISTORY
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": J.now_ms(), **row}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def set_env(f: dict, values: dict[str, str | None]) -> None:
    """Anota en la ficha lo que el equipo debe tener (None = no debe estar)."""
    for name, value in values.items():
        f["env"].pop(name, None)
        if value is not None:
            f["env"][name] = value


def undone(f: dict) -> str:
    """Por qué se deshizo la última migración («» si sigue puesta)."""
    last = max(f["done"], key=int, default="")
    return f["done"][last].get("undone", "") if last else ""


# --- ¿la cumple? --------------------------------------------------------------------------------
def drift(f: dict, live: dict[str, str]) -> list[dict]:
    """Variables que no son las de la ficha: cambiadas, quitadas o puestas a mano."""
    out = []
    for name in sorted(set(f["env"]) | set(live)):
        want, got = f["env"].get(name), shown(name, live.get(name))
        if want != got:
            out.append({"name": name, "want": want, "got": got})
    return out


def drift_text(d: dict) -> str:
    if d["want"] is None:
        return f"{d['name']} = {d['got']} se puso sin migración"
    if d["got"] is None:
        return f"{d['name']} ya no está (la ficha dice {d['want']})"
    return f"{d['name']} = {d['got']} (la ficha dice {d['want']})"


def wrong_tasks(f: dict, m: Machine) -> list[str]:
    """Tareas de la ficha que faltan, están desactivadas o lanzan otra carpeta."""
    if not f["tasks"]:
        return []
    have, out = m.tasks(), []
    if have is None:
        return ["no se pudo leer el Programador de tareas"]
    for t in (F.WIN_TASKS[i] for i in f["tasks"] if i in F.WIN_TASKS):
        row = have.get(t.name)
        if row is None:
            out.append(f"falta la tarea «{t.name}»")
        elif row.get("state") == "Disabled":
            out.append(f"la tarea «{t.name}» está desactivada")
        elif not m.points_here(t, row):
            out.append(f"la tarea «{t.name}» lanza otra carpeta")
    return out


def accept(data_dir: Path, m: Machine, note: str) -> list[str]:
    """Anota en la ficha lo cambiado a mano, con su porqué. Devuelve lo anotado."""
    if not (f := load(data_dir)):
        return []
    rows = drift(f, m.env())
    for d in rows:
        set_env(f, {d["name"]: d["got"]})
        f["accepted"].append({**d, "at": J.now_ms(), "note": note[:300]})
        log(data_dir, accepted=d, note=note[:300])
    save(data_dir, f)
    return [drift_text(d) for d in rows]


def refresh_process(data_dir: Path, m: Machine | None = None) -> None:
    """Pone en este proceso el valor actual de lo que fijan las migraciones: quien lo lanzó (el
    icono) puede llevar abierto desde antes del cambio."""
    try:
        names = load(data_dir).get("managed") or {}
        live = (m or Machine(data_dir.parent)).env() if names else {}
    except OSError:
        return
    for name in names:
        if name in live:
            os.environ[name] = live[name]
        else:
            os.environ.pop(name, None)
