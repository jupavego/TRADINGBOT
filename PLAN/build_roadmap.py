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
"""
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
COND_ROW = re.compile(r"^\|\s*(T\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*$")


TRACK_ROW = re.compile(r"^\|\s*(T\d+)\s*\|" + r"\s*([^|]*?)\s*\|" * 7 + r"\s*$")
TRACK_KEYS = ("start", "end", "milestone", "progress", "requires", "machine", "needs")


def tracking() -> dict[str, dict]:
    """Seguimiento de cada tarea en curso (tabla «Seguimiento» de PLAN/CONDICIONANTES.md)."""
    f = PLAN / "CONDICIONANTES.md"
    out: dict[str, dict] = {}
    if not f.exists():
        return out
    for ln in f.read_text(encoding="utf-8").splitlines():
        if m := TRACK_ROW.match(ln.strip()):
            vals = [None if v in ("", "—", "-") else v.replace("`", "") for v in m.groups()[1:]]
            row = dict(zip(TRACK_KEYS, vals, strict=True))
            row["requires"] = [x.strip() for x in (row["requires"] or "").split(",") if x.strip()]
            out[m.group(1)] = row
    return out


def conditions() -> dict[str, list[dict]]:
    """Condicionantes por tarea de PLAN/CONDICIONANTES.md: qué se hace desde qué equipo."""
    f = PLAN / "CONDICIONANTES.md"
    out: dict[str, list[dict]] = {}
    if not f.exists():
        return out
    for ln in f.read_text(encoding="utf-8").splitlines():
        if m := COND_ROW.match(ln.strip()):
            tid, machine, text, when = m.groups()
            out.setdefault(tid, []).append({"machine": machine.strip("` "), "text": text.replace("`", ""),
                                            "when": when})
    return out


def head_info(task_id: str) -> dict:
    f = PLAN / f"{task_id}.md"
    if not f.exists():
        return {}
    lines = f.read_text(encoding="utf-8").splitlines()
    info = {}
    if len(lines) > 1:
        m = re.search(r"Esfuerzo:\s*([\wáéíóú-]+)", lines[1])
        if m:
            info["effort"] = m.group(1)
        m = re.search(r"Fase\s+(\d+)", lines[1])
        if m:
            info["phase"] = int(m.group(1))
    for i, ln in enumerate(lines):
        if ln.startswith("## Objetivo"):
            info["goal"] = next((x.strip() for x in lines[i + 1:] if x.strip()), "")
            break
    return info


def phase_names() -> dict[int, str]:
    """Número → nombre, de la tabla «Fases y orden» de 00_MASTER.md (vacío si no existe)."""
    f = PLAN / "00_MASTER.md"
    if not f.exists():
        return {}
    text = f.read_text(encoding="utf-8")
    start = text.find("## Fases y orden")
    if start < 0:
        return {}
    end = text.find("\n## ", start + 1)
    names: dict[int, str] = {}
    for ln in text[start:end if end > 0 else None].splitlines():
        if m := PHASE_ROW.match(ln):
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
    """Red: tareas que el tablero no dibujaría.

    Las fases generadas cubren todas las tareas por construcción. Si roadmap.html vuelve a traer
    una lista a mano (`var PHASES=`, p. ej. al resolver un conflicto con una rama vieja), la página
    dibuja esa y no la de status.js: entonces se mira esa lista.
    """
    drawn = {i for p in phases for i in p["ids"]}
    page = PLAN / "roadmap.html"
    if page.exists():
        html = page.read_text(encoding="utf-8")
        if "var PHASES=" in html:
            drawn = set(re.findall(r'"(T\d+)"', html[html.find("var PHASES="):
                                                     html.find("var GATES=")]))
    return [t["id"] for t in tasks if t["id"] not in drawn]


def live_dir() -> Path | None:
    """Carpeta viva `v2/data/roadmap_live/` del checkout principal (ignorada por git).

    El acceso directo del escritorio sirve esa carpeta; así la hoja de ruta refleja el trabajo de
    cualquier worktree sin ensuciar `main` ni arrancar servidores nuevos.
    """
    try:
        out = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             cwd=PLAN, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return Path(out).parent / "v2" / "data" / "roadmap_live"


def behind_main() -> bool:
    """True si esta rama no contiene `origin/main` (según el último `git fetch`).

    La carpeta viva es una sola para todas las sesiones: una rama creada antes de la última
    fusión la pisaría con estados viejos (una tarea ya fusionada volvería a «pendiente»). Sin git
    o sin `origin/main` no se puede saber y se publica como siempre.
    """
    try:
        r = subprocess.run(["git", "merge-base", "--is-ancestor", "refs/remotes/origin/main",
                            "HEAD"], cwd=PLAN, capture_output=True, text=True)
    except OSError:
        return False
    return r.returncode == 1          # 0 = al día; 128 = sin repositorio u `origin/main`


def publish(tasks: list) -> None:
    """Copia roadmap.html y status.js a la carpeta viva, salvo que sea de un plan más viejo."""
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
    for name in ("roadmap.html", "status.js"):
        shutil.copyfile(PLAN / name, dest / name)
    print(f"roadmap vivo publicado en {dest}")


def previous_plan(path: Path) -> tuple[list, list] | None:
    """Tareas y fases del status.js actual (None si no existe, no se lee o es anterior a T121)."""
    try:
        text = path.read_text(encoding="utf-8")
        payload = json.loads(text.split("=", 1)[1].rstrip().removesuffix(";"))
        return payload["tasks"], payload["phases"]
    except (OSError, ValueError, KeyError, IndexError):
        return None


def verdict_ok() -> bool:
    """T217: una tarea no pasa a ☑ sin el gate verde del código que se va a fusionar. Fuera de un
    checkout del EIM (sin `v2/eim`) no hay nada que comprobar."""
    v2 = PLAN.parent / "v2"
    if not (v2 / "eim" / "operation" / "jobs_close.py").exists():
        return True
    sys.path.insert(0, str(v2))
    try:
        from eim.operation.jobs_close import check_closing
        ok, msg = check_closing(v2)
    finally:
        sys.path.remove(str(v2))
    if msg:
        print(msg, file=sys.stdout if ok else sys.stderr)
    return ok


def main() -> int:
    status = PLAN / "STATUS.md"
    conds = conditions()
    track = tracking()
    tasks = []
    for ln in status.read_text(encoding="utf-8").splitlines():
        m = ROW.match(ln.strip())
        if not m:
            continue
        tid, title, deps, st, notes = m.groups()
        t = {
            "id": tid,
            "title": re.sub(r"[*`]", "", title).strip(),
            "deps": re.findall(r"T\d+", deps),
            "state": STATE[st],
            "notes": notes.strip(),
        }
        t.update(head_info(tid))
        if tid in conds:
            t["where"] = conds[tid]
        if tid in track:
            t["track"] = track[tid]
        tasks.append(t)
    if undeclared := [t["id"] for t in tasks if "phase" not in t]:
        print("ERROR: " + ", ".join(undeclared) + " no declaran fase: la segunda línea de su "
              "PLAN/Txx.md debe empezar por «Fase N · …» (o falta el archivo). El tablero no "
              "sabría dónde dibujarlas; status.js no se toca", file=sys.stderr)
        return 1
    if not verdict_ok():
        return 1
    phases, unnamed = build_phases(tasks)
    out = PLAN / "status.js"
    done = sum(t["state"] == "done" for t in tasks)
    if previous_plan(out) == (tasks, phases):
        # Sin cambios en el plan: no se reescribe. La marca de hora cambiaría en cada ejecución,
        # dejaría el archivo versionado siempre «modificado» y bloquearía `git pull`.
        print(f"status.js sin cambios: {len(tasks)} tareas, {done} hechas")
    else:
        payload = {"generated": datetime.now().isoformat(timespec="seconds"), "phases": phases,
                   "tasks": tasks}
        out.write_text("window.EIM_STATUS = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
        print(f"status.js: {len(tasks)} tareas, {done} hechas, {len(phases)} fases")
    if unnamed:
        print("AVISO: sin nombre en la tabla «Fases y orden» de 00_MASTER.md la fase "
              + ", ".join(map(str, unnamed)) + " (se dibuja como «Fase N»; añade su fila)")
    if lost := orphans(tasks, phases):
        print("AVISO: el tablero no dibuja " + ", ".join(lost) + " (¿roadmap.html trae otra vez "
              "una lista `var PHASES` a mano? Quítala: las fases salen de status.js)")
    if "--no-publish" not in sys.argv:
        publish(tasks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
