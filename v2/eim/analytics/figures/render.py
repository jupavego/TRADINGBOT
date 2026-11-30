"""`PLAN/CIFRAS.md`, el índice legible del inventario (T218), y la comprobación de §0 de la skill.

El índice se **genera** del inventario (`python -m eim.analytics.figures render`): no se edita a
mano, y una prueba falla si no está al día. §0 de la skill `eim-auditoria` lleva una columna
«Cifra (T218)» por decisión; `section0_problems` comprueba que cada fila tiene su decisión en el
inventario y que toda cifra «sin fuente» o «artefacto» sale marcada así en la skill.
"""

from __future__ import annotations

import re

from eim.analytics.figures import ARTIFACT, RULE, STALE_DAYS, STATUS_TEXT, UNCITABLE
from eim.analytics.figures import inventory as I

HEADER = "<!-- Generado por `python -m eim.analytics.figures render` (T218). No editar a mano. -->"


def _v(x) -> str:
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:g}".replace(".", ",")
    return str(x)


def _cell(s) -> str:
    return str(s or "").replace("|", "/").replace("\n", " ")


def decision_cell(inv: dict, did: str) -> str:
    """Lo que dice la columna «Cifra (T218)» de §0 para una decisión."""
    figs = I.figures_of(inv, did)
    if not figs:
        held = next((d["held_by"] for d in I.decisions(inv) if d["id"] == did), "")
        return f"sin cifra: la sostiene {held}" if held else "sin cifra"
    parts = []
    for f in figs:
        parts.append(f"`{f['id']}` {STATUS_TEXT[f['status']]}")
    return " · ".join(parts)


def markdown(inv: dict) -> str:
    L = [HEADER, "", "# Las cifras que cierran decisiones (T218)", "",
         "**Modo: SIMULADO.** Índice legible de `v2/reports/cifras/inventario.json`. Cada decisión "
         "vinculante de §0 de la skill `eim-auditoria` y cada cifra que la sostiene, con el comando "
         "exacto que la reproduce. Re-derivar: `python -m eim.analytics.figures verify` (desde "
         "`v2/`; informe en `v2/reports/cifras/verificacion_<fecha>.md`). Añadir una cifra: se "
         "edita el inventario, `python -m eim.analytics.figures check` y `render`.", "",
         f"> {RULE}", "",
         f"`eim.continuity check` avisa de toda cifra citable que lleve más de {STALE_DAYS} días "
         "sin re-derivarse. Estados: **re-derivable** (`verify` la recalcula con los datos del "
         "disco) · **re-derivable con coste** (rehacerla exige un banco o un backtest: `verify` "
         "comprueba que su informe dice lo mismo, y rehacerla se programa aparte) · **viva** (cambia "
         "con el tiempo: la re-deriva cada auditoría y `verify` mira su condición) · **sin fuente** "
         "y **artefacto** (no se citan para nada).", "",
         "## 1. Decisiones", "",
         "| Tema | Decisión vigente | Tarea | La sostiene | Cifras (T218) |", "|---|---|---|---|---|"]
    for d in I.decisions(inv):
        cell = decision_cell(inv, d["id"]) if I.figures_of(inv, d["id"]) else "—"
        L.append(f"| {_cell(d['topic'])} | {_cell(d['decision'])} | {d['task']} "
                 f"| {_cell(d['held_by'])} | {cell} |")
    L += ["", "## 2. Cifras", "",
          "| Cifra | Valor | Fecha · commit | Comando que la reproduce | Datos (equipo) | "
          "Nulidad (T216) | Estado |", "|---|---|---|---|---|---|---|"]
    for f in I.figures(inv):
        null = f["null"]
        nt = f"`{null['t216']}` · {null['how']}" if null.get("t216") else null["how"]
        state = STATUS_TEXT[f["status"]]
        if f["status"] == "con_coste":
            state += f": {f['cost']}"
        L.append(f"| `{f['id']}` ({f['task']}) {_cell(f['label'])} | **{_v(f['value'])}** "
                 f"{_cell(f['unit'])} | {f['date']} · `{f.get('commit') or '—'}` "
                 f"| `{_cell(f.get('command') or '—')}` | {_cell(f['data'])} ({f['machine']}) "
                 f"| {_cell(nt)} | {_cell(state)} |")
    arts = [f for f in I.figures(inv) if f["status"] == ARTIFACT]
    if arts:
        L += ["", "## 3. Artefactos detectados", ""]
        for f in arts:
            a = f["artifact"]
            L.append(f"- `{f['id']}` ({f['task']}): **{_v(f['value'])}** {f['unit']}. Detectado "
                     f"el {a['detected']}: {a.get('why', '')} Versión buena: "
                     f"`{a['superseded_by']}`. Ver {', '.join(a['links'])}.")
    return "\n".join(L) + "\n"


_ROW = re.compile(r"^\|(.+)\|\s*$")


def section0_rows(skill: str) -> list[list[str]]:
    """Las filas de la tabla de §0 de la skill (sin cabecera ni separador)."""
    m = re.search(r"^## 0\..*?$(.*?)^## 1\.", skill, flags=re.S | re.M)
    if not m:
        return []
    rows = []
    for line in m.group(1).splitlines():
        mm = _ROW.match(line.strip())
        if not mm:
            continue
        cells = [c.strip() for c in mm.group(1).split("|")]
        if cells and set("".join(cells)) <= {"-", ":", " "}:     # separador: lo anterior era
            rows = rows[:-1]                                      # la cabecera
        elif cells and cells[0]:
            rows.append(cells)
    return rows


def section0_problems(skill: str, inv: dict) -> list[str]:
    """§0 y el inventario dicen lo mismo: una fila por decisión, y lo no citable, marcado."""
    rows = section0_rows(skill)
    out = []
    if not rows:
        return ["§0 de la skill sin tabla de decisiones"]
    if any(len(r) < 4 for r in rows):
        out.append("§0 de la skill sin la columna «Cifra (T218)»")
        return out
    topics = {d["topic"]: d for d in I.decisions(inv)}
    for r in rows:
        d = topics.get(r[0])
        if d is None:
            out.append(f"§0: la fila «{r[0]}» no tiene decisión en el inventario")
            continue
        cell = r[3]
        for f in I.figures_of(inv, d["id"]):
            if f"`{f['id']}`" not in cell:
                out.append(f"§0 «{r[0]}»: no cita la cifra `{f['id']}`")
            elif f["status"] in UNCITABLE and STATUS_TEXT[f["status"]] not in cell:
                out.append(f"§0 «{r[0]}»: `{f['id']}` debe salir marcada "
                           f"{STATUS_TEXT[f['status']]}")
    missing = set(topics) - {r[0] for r in rows}
    out += [f"§0: falta la fila de la decisión «{t}» del inventario" for t in sorted(missing)]
    return out
