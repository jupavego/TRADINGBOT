"""Estado de las tareas leído del repo (T125): `PLAN/STATUS.md`, `PLAN/BACKLOG.md` y la
bitácora de sesiones `PLAN/BITACORA.md`. Es git, así que en cualquier equipo dice lo mismo
que en los demás una vez traído `origin/main`; no depende de la memoria de ninguna sesión.
T220: también el contrapeso del plan, el estado de cada línea de BACKLOG (`backlog.py`) y el tope
de tareas en curso a la vez, que está escrito en `PLAN/CONDICIONANTES.md`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from eim.continuity import backlog

MARKS = {"☑": "hecha", "◐": "en curso", "☐": "pendiente"}
ENTRY = re.compile(r"^## (\d{4}-\d{2}-\d{2}.*)$")
CAP = re.compile(r"^\*\*Tope de tareas en curso \(◐\): (\d+)", re.M)


@dataclass
class Tasks:
    by_state: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    backlog: backlog.Review | None = None
    cap: int | None = None          # tope de ◐ a la vez; None = no está escrito
    last_session: str = ""
    next_step: str = ""

    def count(self, state: str) -> int:
        return len(self.by_state.get(state, []))


def read(plan: Path) -> Tasks:
    t = Tasks({v: [] for v in MARKS.values()})
    status = plan / "STATUS.md"
    for line in status.read_text(encoding="utf-8").splitlines() if status.exists() else []:
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 6 or not re.fullmatch(r"T\d+", cells[1]):
            continue
        state = MARKS.get(cells[4])
        if state is None:
            continue
        t.by_state[state].append((cells[1], cells[2]))
    t.backlog = backlog.review(plan, {i for rows in t.by_state.values() for i, _ in rows})
    cond = plan / "CONDICIONANTES.md"
    if cond.exists() and (m := CAP.search(cond.read_text(encoding="utf-8"))):
        t.cap = int(m.group(1))
    log = plan / "BITACORA.md"
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    heads = [(m.group(1), i) for i, ln in enumerate(lines) if (m := ENTRY.match(ln))]
    if heads:                       # la más reciente por fecha: tras una unión de git el orden
        t.last_session, i = max(heads)      # del archivo puede no ser cronológico
        for ln in lines[i + 1:]:
            if ln.startswith("## "):
                break
            if ln.lower().startswith("- **siguiente paso"):
                t.next_step = ln.split(":", 1)[-1].strip(" *")
    return t


def alerts(t: Tasks, today: date) -> list[tuple[str, str]]:
    """Lo que desequilibra el plan (aviso, qué hacer): demasiadas ◐ a la vez, líneas de BACKLOG
    sin estado y líneas vencidas. Avisa; no bloquea nada."""
    out, doing = [], [i for i, _ in t.by_state.get("en curso", [])]
    if t.cap is not None and len(doing) > t.cap:
        out.append((f"{len(doing)} tareas en curso (◐) y el tope es {t.cap}: {', '.join(doing)}",
                    "antes de abrir otra, cierra una o devuélvela a ☐ (PLAN/CONDICIONANTES.md)"))
    if t.backlog is None:
        return out
    if bad := t.backlog.bad():
        out.append((f"{len(bad)} líneas de BACKLOG sin estado válido: "
                    + ", ".join(f"{i.file}:{i.line}" for i in bad[:6])
                    + ("…" if len(bad) > 6 else ""), backlog.HOW))
    if old := t.backlog.expired(today):
        out.append((f"{len(old)} líneas de BACKLOG vencidas: "
                    + ", ".join(f"{i.file}:{i.line}" for i in old[:6])
                    + ("…" if len(old) > 6 else ""),
                    "conviértelas en tarea o archívalas: python -m eim.continuity backlog"))
    return out


def for_roadmap(plan: Path, today: date | None = None) -> tuple[dict | None, list[str]]:
    """Para `PLAN/build_roadmap.py`: recuento de BACKLOG por estado y los avisos en texto."""
    t = read(plan)
    return (t.backlog.summary() if t.backlog else None,
            [f"{text} → {action}" for text, action in alerts(t, today or backlog.utc_today())])
