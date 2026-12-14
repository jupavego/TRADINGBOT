"""El cierre de tareas y la auditoría leen el veredicto del gate (T217).

Una tarea no pasa a ☑ sin **un gate verde del código que se va a fusionar**: un veredicto
`kind: gate` (`python -m eim.operation.jobs gate`) en verde, con la firma de la cola de este equipo
y con la huella de `eim/`, `tests/`, `docs/` y `pyproject.toml` de la carpeta que se cierra
(`jobs_ident.code_tree`). Lo comprueban:

- `PLAN/build_roadmap.py`, que se corre al marcar la tarea: si hay tareas ☑ en la rama que no lo
  están en `origin/main` (las que se cierran aquí) y falta ese veredicto, no escribe nada y sale
  con 1;
- `python -m eim.operation.jobs verdict --cwd <v2>`: el gate que vale para ese código (0) o por qué
  no hay ninguno (1);
- `python -m eim.continuity check`, que avisa si el último veredicto del gate es de otro código.

Los veredictos están en la carpeta de datos del checkout principal (una cola por equipo).
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

from eim.operation import jobs_ident as ident
from eim.operation import jobs_verdict as V

MARKS = ("☐", "◐", "☑")
HOW = ("python -m eim.operation.jobs --data-dir {data} gate --cwd {cwd}  "
       "(su veredicto `data/jobs/verdict/gate-*.json` es el gate verde)")


def data_dir_for(v2: Path) -> Path:
    """Carpeta de datos con la cola de este equipo: la del checkout principal."""
    return ident.main_twin(Path(v2)) / "data"


def _age(iso: str | None) -> str:
    try:
        t = datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return "?"
    h = (time.time() - t) / 3600
    return f"{h:.0f} h" if h >= 1 else f"{h * 60:.0f} min"


def describe(v: dict) -> str:
    t = v.get("tests") or {}
    return (f"{v['id']} {v['status'].upper()} · commit {(v.get('commit') or '?')[:7]}"
            f"{' con cambios sin confirmar' if v.get('dirty') else ''} (rama "
            f"{v.get('branch') or '?'}) · {t.get('passed', 0)} pasan, {t.get('failed', 0)} fallan"
            f" · hace {_age(v.get('ended'))}"
            + ("" if v.get("valid") else " · FIRMA NO VÁLIDA"))


def usable(v: dict, tree: str) -> bool:
    return bool(tree) and v.get("valid") is True and v.get("kind") == "gate" and \
        v.get("status") == V.GREEN and v.get("tree") == tree and not v.get("code_changed")


def for_code(data_dir: Path, cwd: Path) -> tuple[dict | None, str, dict | None]:
    """(gate que vale para el código de `cwd`, su huella, el último gate que cuenta). Vale el
    **último** de ese código y solo si es verde: verde y luego rojo con el mismo código es una
    prueba inestable, no un gate verde."""
    tree = ident.code_tree(cwd)
    gates = V.all_verdicts(data_dir, "gate")
    same = [v for v in gates if tree and v.get("tree") == tree and v.get("valid")]
    if same:
        return (same[0] if usable(same[0], tree) else None), tree, same[0]
    return None, tree, (gates[0] if gates else None)


def why_not(tree: str, last: dict | None) -> str:
    if not tree:
        return "no se pudo calcular la huella del código (¿fuera de git?)"
    if last is None:
        return "este equipo no tiene ningún veredicto del gate"
    if not last.get("valid"):
        return f"el último veredicto no tiene una firma válida ({last['id']})"
    if last.get("tree") != tree:
        return f"el último es de otro código: {describe(last)}"
    return f"el último de este código no es verde: {describe(last)} — {last.get('why', '')}"


def closing_tasks(status_now: str, status_main: str) -> list[str]:
    """Tareas ☑ aquí que no lo están en `origin/main`: las que esta rama cierra."""
    def done(text: str) -> set[str]:
        out = set()
        for line in text.splitlines():
            cells = [c.strip() for c in line.split("|")]
            if len(cells) > 4 and cells[1][:1] == "T" and cells[1][1:].isdigit() \
                    and cells[4] == "☑":
                out.add(cells[1])
        return out
    return sorted(done(status_now) - done(status_main), key=lambda t: int(t[1:]))


def check_closing(v2: Path, data_dir: Path | None = None) -> tuple[bool, str]:
    """¿Puede esta rama marcar ☑ sus tareas? (sí/no, explicación para la consola)."""
    v2 = Path(v2).resolve()
    status = v2.parent / "PLAN" / "STATUS.md"
    main = ident._git(v2, "show", "origin/main:PLAN/STATUS.md")
    if not status.exists() or not main:
        return True, ""
    closing = closing_tasks(status.read_text(encoding="utf-8"), main)
    if not closing:
        return True, ""
    data_dir = Path(data_dir) if data_dir else data_dir_for(v2)
    match, tree, last = for_code(data_dir, v2)
    names = ", ".join(closing)
    if match is not None:
        return True, f"{names} pasa(n) a hecha con el gate verde de este código: {describe(match)}"
    return False, (f"ERROR (T217): {names} pasa(n) a hecha sin un gate verde del código que se "
                   f"va a fusionar (huella {tree or '?'}): {why_not(tree, last)}.\n  Corre: "
                   + HOW.format(data=data_dir, cwd=v2) + "\n  y repite. status.js no se toca.")


def audit(data_dir: Path, v2: Path) -> list[tuple[str, str, str]]:
    """Para `continuity check`: [(ok|warn, texto, acción)] del gate de este checkout."""
    match, tree, last = for_code(data_dir, v2)
    how = HOW.format(data=data_dir, cwd=v2)
    if match is not None:
        return [("ok", f"gate verde de este código: {describe(match)}", "")]
    if last is None:
        return [("warn", "sin veredicto del gate en este equipo (T217)", how)]
    return [("warn", f"sin gate verde del código de este checkout: {why_not(tree, last)}", how)]
