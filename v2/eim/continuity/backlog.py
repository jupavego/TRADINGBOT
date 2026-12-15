"""Estado de cada línea de `PLAN/BACKLOG.md` (T220): ninguna se queda en una lista suelta.

Cada ítem (una línea que empieza por «- ») lleva su estado delante del texto, sin corchetes dentro:

    - [→ T217 T216] texto…                             # lo recoge una tarea: ya no está pendiente
    - [caduca 2027-03-31 · reabre: otro corte] texto…  # espera ese hecho; sin él, se archiva
    - [caduca 2027-03-31 · ◆ archivar: motivo] texto…  # se archivaría, pero decide el usuario
    - [archivada 2026-12-15 · motivo] texto…           # solo en `PLAN/BACKLOG_ARCHIVO.md`

Las líneas con sangría son parte del ítem de arriba. Aquí solo se lee y se cuenta: sin red y sin
escribir. `python -m eim.continuity backlog` falla (1) si una línea no tiene estado y lista las
vencidas; `build_roadmap.py`, la hoja de ruta viva y `continuity check` usan la misma cuenta.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path

OPEN, ARCHIVE = "BACKLOG.md", "BACKLOG_ARCHIVO.md"
TASK, EXPIRES, ARCHIVED, NONE = "→", "caduca", "archivada", "sin estado"
ITEM = "- "
TAG = re.compile(r"^- \[(→|caduca|archivada)([^\]]*)\]\s*(.*)$")
TASKS = re.compile(r"^\s*T\d+(?:\s+T\d+)*\s*$")
DATED = re.compile(r"^\s+(\d{4}-\d{2}-\d{2})\s+·\s+(\S.*?)\s*$")
REOPENS, ASK = "reabre:", "◆ archivar:"
HOW = "ponle `[→ Txx]` o `[caduca AAAA-MM-DD · reabre: …]`, o muévela a " + ARCHIVE


@dataclass(frozen=True)
class Item:
    file: str
    line: int
    state: str
    text: str
    tasks: tuple[str, ...] = ()
    until: date | None = None
    why: str = ""
    error: str = ""

    @property
    def ask(self) -> bool:
        """Se archivaría, pero toca una decisión vinculante: la decide el usuario."""
        return self.state == EXPIRES and self.why.startswith(ASK)

    def short(self, width: int = 110) -> str:
        text = re.sub(r"[*`~]", "", self.text)
        return f"{self.file}:{self.line} {text[:width]}{'…' if len(text) > width else ''}"


@dataclass(frozen=True)
class Review:
    items: list[Item] = field(default_factory=list)      # los de BACKLOG.md
    archived: list[Item] = field(default_factory=list)   # los de BACKLOG_ARCHIVO.md

    def of(self, state: str) -> list[Item]:
        return [i for i in self.items if i.state == state]

    def bad(self) -> list[Item]:
        """Las que no tienen un estado válido, en cualquiera de los dos archivos."""
        return [i for i in self.items + self.archived if i.error]

    def expired(self, today: date) -> list[Item]:
        return [i for i in self.items if i.until and not i.error and i.until < today]

    def summary(self) -> dict:
        """Recuento para `status.js`. Sin «hoy» dentro: con el mismo plan sale lo mismo, y la
        página cuenta las vencidas con las fechas."""
        by_date = Counter(i.until.isoformat() for i in self.of(EXPIRES) if i.until and not i.error)
        return {"task": sum(not i.error for i in self.of(TASK)),
                "expires": dict(sorted(by_date.items())),
                "untagged": len(self.bad()), "archived": sum(not i.error for i in self.archived)}


def parse(line: str, n: int, file: str, known: Collection[str] = ()) -> Item:
    """Un ítem. `known`: las tareas de STATUS.md (vacío = no se comprueba que existan)."""
    if not (m := TAG.match(line)):
        return Item(file, n, NONE, line[len(ITEM):].strip(), error="no tiene estado")
    state, rest, text = m.groups()
    tasks, until, why, error = (), None, "", ""
    if state == TASK:
        tasks = tuple(re.findall(r"T\d+", rest))
        lost = [t for t in tasks if known and t not in known]
        if not TASKS.match(rest):
            error = "la forma es `[→ Txx Tyy]`"
        elif lost:
            error = f"{', '.join(lost)} no está en STATUS.md"
    elif d := DATED.match(rest):
        why = d.group(2)
        try:
            until = date.fromisoformat(d.group(1))
        except ValueError:
            error = f"la fecha {d.group(1)} no existe"
        if state == EXPIRES and not error and not why.startswith((REOPENS, ASK)):
            error = f"falta «{REOPENS} …» (qué la convertiría en tarea)"
    else:
        error = f"la forma es `[{state} AAAA-MM-DD · motivo]`"
    if not error and (state == ARCHIVED) != (file == ARCHIVE):
        error = f"una archivada va en {ARCHIVE}" if state == ARCHIVED else f"va en {OPEN}"
    if not error and not text:
        error = "no tiene texto"
    return Item(file, n, state, text, tasks, until if state == EXPIRES else None, why, error)


def review(plan: Path, known: Collection[str] = ()) -> Review | None:
    """Los dos archivos de `plan`; None si no hay BACKLOG.md."""
    if not (plan / OPEN).exists():
        return None

    def read(name: str) -> list[Item]:
        f = plan / name
        lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
        return [parse(ln, n, name, known) for n, ln in enumerate(lines, 1) if ln.startswith(ITEM)]

    return Review(read(OPEN), read(ARCHIVE))


def utc_today() -> date:
    return datetime.now(UTC).date()


def counts(r: Review, today: date) -> str:
    return (f"{len(r.items)} en BACKLOG: {len(r.of(TASK))} en una tarea (→ Txx) · "
            f"{len(r.of(EXPIRES))} con fecha ({len(r.expired(today))} vencidas) · "
            f"{len(r.bad())} sin estado válido; {len(r.archived)} archivadas")


def report(r: Review | None, today: date, task: str | None = None) -> tuple[str, int]:
    """Texto y código de salida de la orden: 1 si alguna línea no tiene un estado válido."""
    if r is None:
        return f"no encuentro PLAN/{OPEN}", 1
    if task:
        mine = [i for i in r.items if task in i.tasks]
        return "\n".join([f"{len(mine)} líneas de BACKLOG asignadas a {task}"]
                         + [f"- {i.file}:{i.line} {i.text}" for i in mine]), 0
    out = [counts(r, today)]
    if bad := r.bad():
        out += [f"\nSIN ESTADO VÁLIDO ({len(bad)}) → {HOW}:"]
        out += [f"  {i.error}: {i.short()}" for i in bad]
    if old := r.expired(today):
        out += [f"\nVENCIDAS ({len(old)}) → ¿pasó lo que la reabriría? A una tarea. Si no, "
                f"archívala (o renueva la fecha diciendo por qué):"]
        out += [f"  {i.until} · {i.why} — {i.short(70)}" for i in old]
    if ask := [i for i in r.items if i.ask and not i.error]:
        out += [f"\nESPERAN TU DECISIÓN ◆ ({len(ask)}): tocan una decisión vinculante"]
        out += [f"  {i.why.removeprefix(ASK).strip()} — {i.short(70)}" for i in ask]
    return "\n".join(out), 1 if bad else 0
