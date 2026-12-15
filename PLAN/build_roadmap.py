"""Genera PLAN/status.js a partir de PLAN/STATUS.md y de la cabecera de cada Txx.md.

Uso:  python PLAN/build_roadmap.py [--no-publish]
Las fases del tablero salen del plan (T121): cada tarea va a la fase que declara la segunda línea de
su Txx.md («Fase N · …»), en el orden de STATUS.md, y el nombre de la fase es el de su fila en la
tabla «Fases y orden» de 00_MASTER.md. Si una tarea no declara fase, falla (código 1) sin escribir.
Si el plan no cambió, no reescribe status.js (así `git pull` no se bloquea por la marca de hora).
Además publica roadmap.html y status.js en la carpeta viva que sirve el acceso directo del escritorio,
salvo desde una rama que no contiene `origin/main` (pisaría la hoja de ruta con estados viejos).
El archivo roadmap.html lo relee solo cada pocos segundos (funciona abierto con doble clic).
T217: si la rama marca ☑ tareas que no lo están en `origin/main`, exige el gate verde del código que
se va a fusionar (su veredicto firmado, `v2/eim/operation/jobs_close.py`); sin él falla (código 1)
sin escribir nada.
T203: un condicionante puede llevar su comprobación (5.ª columna de CONDICIONANTES.md); lo ya
cumplido (`v2/data/operation/conditions.json`) no sale en la carpeta viva. La pasada automática
`python -m eim.operation.roadmap run` usa este archivo para leer STATUS.md y CONDICIONANTES.md.
T220: publica el recuento de BACKLOG por estado y avisa (no bloquea) de las líneas sin estado, las
vencidas y las ◐ por encima del tope (`v2/eim/continuity/tasks.py`).
"""
import importlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PLAN = Path(__file__).resolve().parent
STATE = {"☐": "pending", "◐": "progress", "☑": "done"}
ROW = re.compile(r"^\|\s*(T\d+)\s*\|(.+?)\|(.*?)\|\s*([☐◐☑])\s*\|(.*)\|\s*$")
PHASE_ROW = re.compile(r"^\|\s*(\d+)\s+([^|]+?)\s*\|")      # «| 20 Estabilización … | T115… |»
# tarea · equipo · condicionante · fecha [· comprobación] (la quinta columna es opcional, T203)
COND_ROW = re.compile(r"^\|\s*(T\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|"
                      r"(?:\s*([^|]*?)\s*\|)?\s*$")
FULFILLED = Path("operation") / "conditions.json"            # relativo a v2/data/ (T203)
TRACK_ROW = re.compile(r"^\|\s*(T\d+)\s*\|" + r"\s*([^|]*?)\s*\|" * 7 + r"\s*$")
TRACK_KEYS = ("start", "end", "milestone", "progress", "requires", "machine", "needs")


def read_lines(name: str) -> list[str]:
    """Líneas de un archivo del plan (ninguna si no existe)."""
    f = PLAN / name
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def tracking() -> dict[str, dict]:
    """Seguimiento de cada tarea en curso (tabla «Seguimiento» de PLAN/CONDICIONANTES.md)."""
    out: dict[str, dict] = {}
    for ln in read_lines("CONDICIONANTES.md"):
        if m := TRACK_ROW.match(ln.strip()):
            vals = [None if v in ("", "—", "-") else v.replace("`", "") for v in m.groups()[1:]]
            row = dict(zip(TRACK_KEYS, vals, strict=True))
            row["requires"] = [x.strip() for x in (row["requires"] or "").split(",") if x.strip()]
            out[m.group(1)] = row
    return out


def cond_key(task: str, machine: str, check: str) -> str:
    """Identidad de un condicionante con comprobación (T203): tarea, equipo y comprobación."""
    return f"{task}|{machine.strip('` ')}|{' '.join(check.replace('`', '').split())}"


def conditions() -> dict[str, list[dict]]:
    """Condicionantes por tarea de CONDICIONANTES.md (qué y desde qué equipo; `check`, `key`)."""
    out: dict[str, list[dict]] = {}
    for ln in read_lines("CONDICIONANTES.md"):
        if m := COND_ROW.match(ln.strip()):
            tid, machine, text, when, check = m.groups()
            row = {"machine": machine.strip("` "), "text": text.replace("`", ""), "when": when}
            check = " ".join((check or "").replace("`", "").split())
            if check and check not in ("—", "-"):
                row.update(check=check, key=cond_key(tid, machine, check))
            out.setdefault(tid, []).append(row)
    return out


def read_fulfilled(path: Path) -> dict[str, dict]:
    """Condicionantes ya cumplidos que no se muestran (`hidden` de conditions.json, T203)."""
    try:
        hidden = dict(json.loads(path.read_text(encoding="utf-8")).get("hidden"))
    except (OSError, ValueError, TypeError, AttributeError):
        return {}
    return {k: v for k, v in hidden.items() if isinstance(v, dict)}


def hide_fulfilled(tasks: list, hidden: dict[str, dict]) -> list:
    """Copia de las tareas con lo ya cumplido en `done_where` (con `at` ISO UTC y equipo `by`)."""
    out = []
    for t in tasks:
        where = t.get("where") or []
        if not (done := [c for c in where if c.get("key") in hidden]):
            out.append(t)
            continue
        t = {k: v for k, v in t.items() if k != "where"}
        if keep := [c for c in where if c.get("key") not in hidden]:
            t["where"] = keep
        t["done_where"] = [dict(c, at=hidden[c["key"]].get("at", ""),
                                by=hidden[c["key"]].get("by", "")) for c in done]
        out.append(t)
    return out


def head_info(task_id: str) -> dict:
    lines, info = read_lines(f"{task_id}.md"), {}
    if len(lines) > 1:
        if m := re.search(r"Esfuerzo:\s*([\wáéíóú-]+)", lines[1]):
            info["effort"] = m.group(1)
        if m := re.search(r"Fase\s+(\d+)", lines[1]):
            info["phase"] = int(m.group(1))
    for i, ln in enumerate(lines):
        if ln.startswith("## Objetivo"):
            info["goal"] = next((x.strip() for x in lines[i + 1:] if x.strip()), "")
            break
    return info


def phase_names() -> dict[int, str]:
    """Número → nombre, de la tabla «Fases y orden» de 00_MASTER.md (vacío si no existe)."""
    names, inside = {}, False
    for ln in read_lines("00_MASTER.md"):
        if ln.startswith("## "):
            inside = ln.startswith("## Fases y orden")
        elif inside and (m := PHASE_ROW.match(ln)):
            names.setdefault(int(m.group(1)), m.group(2).strip())
    return names


def build_phases(tasks: list) -> tuple[list, list[int]]:
    """Fases del tablero (por número; tareas en orden de STATUS.md) y las que no tienen nombre."""
    names, by_phase = phase_names(), {}
    for t in tasks:
        by_phase.setdefault(t["phase"], []).append(t["id"])
    phases = [{"n": n, "name": names.get(n, f"Fase {n}"), "ids": by_phase[n]}
              for n in sorted(by_phase)]
    return phases, [n for n in sorted(by_phase) if n not in names]


def orphans(tasks: list, phases: list) -> list[str]:
    """Red: tareas que el tablero no dibujaría. Si roadmap.html vuelve a traer una lista a mano
    (`var PHASES=`, p. ej. al resolver un conflicto con una rama vieja), la página dibuja esa."""
    drawn = {i for p in phases for i in p["ids"]}
    page = PLAN / "roadmap.html"
    if page.exists():
        html = page.read_text(encoding="utf-8")
        if "var PHASES=" in html:
            drawn = set(re.findall(r'"(T\d+)"', html[html.find("var PHASES="):
                                                     html.find("var GATES=")]))
    return [t["id"] for t in tasks if t["id"] not in drawn]


def live_dir() -> Path | None:
    """Carpeta viva `v2/data/roadmap_live/` del checkout principal (ignorada por git), la que sirve
    el acceso directo del escritorio: refleja cualquier worktree sin ensuciar `main`."""
    try:
        out = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             cwd=PLAN, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return Path(out).parent / "v2" / "data" / "roadmap_live"


def behind_main() -> bool:
    """True si esta rama no contiene `origin/main` (según el último `git fetch`): pisaría la carpeta
    viva, una para todas las sesiones, con estados viejos. Sin git u `origin/main`, False."""
    try:
        r = subprocess.run(["git", "merge-base", "--is-ancestor", "refs/remotes/origin/main",
                            "HEAD"], cwd=PLAN, capture_output=True, text=True)
    except OSError:
        return False
    return r.returncode == 1          # 0 = al día; 128 = sin repositorio u `origin/main`


def publish(tasks: list) -> None:
    """Copia roadmap.html y status.js (sin lo ya cumplido) a la carpeta viva, salvo plan viejo."""
    dest = live_dir()
    if dest is None:
        return
    if behind_main():
        print("roadmap vivo NO actualizado: esta rama no contiene origin/main (está atrasada); "
              "trae main (`git fetch origin && git merge origin/main`) y vuelve a ejecutarlo")
        return
    dest.mkdir(parents=True, exist_ok=True)
    cur = dest / "status.js"
    if cur.exists():
        n_live = len(re.findall(r'"id":\s*"T\d+"', cur.read_text(encoding="utf-8")))
        if n_live > len(tasks):
            print(f"roadmap vivo NO actualizado: tiene {n_live} tareas y esta rama {len(tasks)} (plan más viejo)")
            return
    shutil.copyfile(PLAN / "roadmap.html", dest / "roadmap.html")
    payload, hidden = read_payload(PLAN / "status.js"), read_fulfilled(dest.parent / FULFILLED)
    shown = hide_fulfilled(payload["tasks"], hidden) if payload and hidden else None
    if shown is not None and shown != payload["tasks"]:
        cur.write_text(render({**payload, "tasks": shown}), encoding="utf-8")
    else:
        shutil.copyfile(PLAN / "status.js", cur)
    print(f"roadmap vivo publicado en {dest}")


def read_payload(path: Path) -> dict | None:
    """El objeto de un status.js (None si no existe, no se lee o es anterior a T121)."""
    try:
        text = path.read_text(encoding="utf-8")
        payload = json.loads(text.split("=", 1)[1].rstrip().removesuffix(";"))
        return payload if isinstance(payload.get("tasks"), list) \
            and isinstance(payload.get("phases"), list) else None
    except (OSError, ValueError, AttributeError, IndexError):
        return None


def render(payload: dict) -> str:
    """Texto de status.js para un objeto `{generated, phases, tasks, backlog}`."""
    return "window.EIM_STATUS = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n"


def from_v2(module: str, name: str, *args, default=None):
    """`eim.<module>.<name>(*args)` de este checkout; `default` fuera de uno (sin `v2/eim`)."""
    v2 = PLAN.parent / "v2"
    if not (v2 / "eim" / (module.replace(".", "/") + ".py")).exists():
        return default
    sys.path.insert(0, str(v2))
    try:
        return getattr(importlib.import_module(f"eim.{module}"), name)(*args)
    finally:
        sys.path.remove(str(v2))


def backlog() -> tuple[dict | None, list[str]]:
    """T220: recuento de BACKLOG por estado y avisos del contrapeso del plan."""
    return from_v2("continuity.tasks", "for_roadmap", PLAN, default=(None, []))


def verdict_ok() -> bool:
    """T217: una tarea no pasa a ☑ sin el gate verde del código que se va a fusionar."""
    ok, msg = from_v2("operation.jobs_close", "check_closing", PLAN.parent / "v2",
                      default=(True, ""))
    if msg:
        print(msg, file=sys.stdout if ok else sys.stderr)
    return ok


def collect() -> tuple[list, list, list[int], list[str]]:
    """El plan, sin escribir nada: (tareas, fases, fases sin nombre, tareas sin fase); con alguna
    tarea sin fase, las fases salen vacías (el tablero no sabría dónde dibujarla)."""
    conds, track, tasks = conditions(), tracking(), []
    for ln in (PLAN / "STATUS.md").read_text(encoding="utf-8").splitlines():
        if not (m := ROW.match(ln.strip())):
            continue
        tid, title, deps, st, notes = m.groups()
        t = {"id": tid, "title": re.sub(r"[*`]", "", title).strip(),
             "deps": re.findall(r"T\d+", deps), "state": STATE[st], "notes": notes.strip(),
             **head_info(tid)}
        if tid in conds:
            t["where"] = conds[tid]
        if tid in track:
            t["track"] = track[tid]
        tasks.append(t)
    if undeclared := [t["id"] for t in tasks if "phase" not in t]:
        return tasks, [], [], undeclared
    phases, unnamed = build_phases(tasks)
    return tasks, phases, unnamed, []


def main() -> int:
    tasks, phases, unnamed, undeclared = collect()
    if undeclared:
        print("ERROR: " + ", ".join(undeclared) + " no declaran fase: la segunda línea de su "
              "PLAN/Txx.md debe empezar por «Fase N · …» (o falta el archivo). El tablero no "
              "sabría dónde dibujarlas; status.js no se toca", file=sys.stderr)
        return 1
    if not verdict_ok():
        return 1
    out, (lines, notices) = PLAN / "status.js", backlog()
    done = sum(t["state"] == "done" for t in tasks)
    if (p := read_payload(out)) and (p["tasks"], p["phases"], p.get("backlog")) == (
            tasks, phases, lines):
        print(f"status.js sin cambios: {len(tasks)} tareas, {done} hechas")
    else:
        payload = {"generated": datetime.now().isoformat(timespec="seconds"), "phases": phases,
                   "tasks": tasks, "backlog": lines}
        out.write_text(render(payload), encoding="utf-8")
        print(f"status.js: {len(tasks)} tareas, {done} hechas, {len(phases)} fases")
    if unnamed:
        print("AVISO: sin nombre en la tabla «Fases y orden» de 00_MASTER.md la fase "
              + ", ".join(map(str, unnamed)) + " (se dibuja como «Fase N»; añade su fila)")
    if lost := orphans(tasks, phases):
        print("AVISO: el tablero no dibuja " + ", ".join(lost) + " (¿roadmap.html trae otra vez "
              "una lista `var PHASES` a mano? Quítala: las fases salen de status.js)")
    for text in notices:
        print("AVISO: " + text)
    if "--no-publish" not in sys.argv:
        publish(tasks)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")      # redirigida en Windows (cp1252) no hay «→» ni «◐»
    sys.exit(main())
