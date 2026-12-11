"""Cierres por fecha que escriben su informe solos (T202).

Cada cierre de `CLOSINGS` tiene una fecha, un equipo y una función que compone su informe. El
orquestador (T205) lanza una pasada al día en cada equipo (fila `cierres_fecha`) y esa pasada:

1. Por cada cierre cuya fecha ya llegó y que no tiene informe, lo compone y lo guarda en
   `reports/cierres/<fecha>_<id>_<equipo>.{json,md}`. Un informe escrito **no se rehace nunca**: es
   lo que se vio en su fecha. El nombre lleva el equipo para que los dos no se pisen en git.
2. Deja el resumen en `data/operation/closings.json`: lo sirve la Biblioteca
   (`GET /v2/library/closings`) y es el efecto que comprueba el orquestador.
3. Late en el mapa como `operation.closings`: ámbar con una ◆ abierta, rojo si falta un informe.

Un cierre sin su dato **espera** `grace_h` horas y después **falla** (rojo): el silencio no vale.
Los que ya se cerraron a mano (`settled`) no exigen nada ni reabren la decisión. Los informes solo
leen: no activan reglas, no hacen miradas de un pre-registro y, si hace falta decidir, plantean
la ◆ y esperan. El usuario la cierra con `decidir`.

    python -m eim.operation.closings run                     # la pasada (la lanza el orquestador)
    python -m eim.operation.closings status                  # qué hay y qué falta
    python -m eim.operation.closings decidir ID "qué se decidió"
    python -m eim.operation.closings drill                   # simulacro de fallo, se ve en el mapa
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from eim.operation import orch_journal as J

ENTRY_ID = "cierres_fecha"                  # su fila en `orch_registry.REGISTRY`
COMPONENT = "operation.closings"            # su pieza en el mapa
RESULT = "operation/closings.json"          # relativo a data/
REPORTS = "reports/cierres"                 # relativo a v2/
HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS

# Estados de un cierre en una pasada
SCHEDULED, DONE, WAITING, FAILED, SETTLED, ELSEWHERE = (
    "programado", "informado", "espera", "fallo", "cerrado a mano", "otro equipo")


class NotReady(Exception):
    """Todavía no está el dato del que sale el informe."""


@dataclass(frozen=True)
class Report:
    headline: str                           # una frase: lo que se lee en la Biblioteca
    lines: tuple[str, ...] = ()             # cuerpo, en Markdown
    figures: dict = field(default_factory=dict)
    decision: str = ""                      # la ◆ que plantea; vacío = ninguna


@dataclass(frozen=True)
class Closing:
    id: str
    task: str
    title: str
    at: str                                 # AAAA-MM-DDTHH:MM:SSZ (UTC)
    host: str                               # laptop | juanpablo-cpu | todos
    build: Callable[[Path, int], Report]    # (carpeta v2/, ahora en ms) -> informe
    grace_h: int = 24                       # cuánto espera su dato antes de fallar
    settled: str = ""                       # nota con la que ya se cerró a mano


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path) -> dict:
    """El objeto JSON de un archivo, o `{}` si no está o no se entiende."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _write_json(path: Path, d: dict) -> None:
    _write(path, json.dumps(d, ensure_ascii=False, indent=1))


def report_path(root: Path, c: Closing, machine: str) -> Path:
    return Path(root) / REPORTS / f"{c.at[:10]}_{c.id}_{machine}.json"


def markdown(d: dict) -> str:
    out = [f"# Cierre: {d['title']} ({d['task']})", "",
           f"**Modo: SIMULADO.** Fecha del cierre {d['due']}; generado solo el {d['at']} en "
           f"`{d['machine']}` (T202).", "", f"> {d['headline']}", ""]
    if d["settled"]:
        out += [f"Este cierre ya se hizo a mano (`{d['settled']}`): el informe llega después y no "
                "reabre lo decidido.", ""]
    out += d["lines"]
    if d["decision"]:
        out += ["", "## ◆ Decisión del usuario", "", d["decision"]]
        if d.get("decided"):
            out += ["", f"**Decidido el {d['decided']['at']}:** {d['decided']['note']}"]
    return "\n".join(out + ["", "Este informe solo lee: no decide ni activa nada."]) + "\n"


# --- una pasada -------------------------------------------------------------------------------
def _one(c: Closing, root: Path, machine: str, role: str, now: int) -> dict:
    due = J.parse_ts(c.at) or 0
    item = {"id": c.id, "task": c.task, "title": c.title, "due": c.at, "host": c.host,
            "settled": c.settled, "state": ELSEWHERE, "headline": "", "lines": [],
            "decision": "", "decided": None, "report": "", "new": False}
    if c.host not in ("todos", role):
        return item
    path = report_path(root, c, machine)
    if path.exists():
        d = read_json(path)
        if not d.get("headline"):
            return {**item, "state": FAILED, "headline": f"informe ilegible: {path.name}"}
        return {**item, **{k: d.get(k) for k in ("headline", "lines", "decision", "decided", "at")},
                "state": DONE, "report": f"{REPORTS}/{path.stem}.md"}
    if now < due:
        return {**item, "state": SCHEDULED}
    try:
        rep = c.build(Path(root), now)
        doc = {"version": 1, "mode": "SIMULADO", "id": c.id, "task": c.task, "title": c.title,
               "due": c.at, "at": iso(now), "machine": machine, "settled": c.settled,
               "headline": rep.headline, "lines": list(rep.lines), "figures": rep.figures,
               "decision": rep.decision, "decided": None}
        _write(path.with_suffix(".md"), markdown(doc))
        _write_json(path, doc)                   # el último: es lo que lo da por hecho
    except NotReady as exc:
        late = now - due > c.grace_h * HOUR_MS
        return {**item, "headline": str(exc),
                "state": SETTLED if c.settled else FAILED if late else WAITING}
    except Exception as exc:                     # noqa: BLE001 — uno roto no calla a los demás
        return {**item, "state": FAILED, "headline": f"{type(exc).__name__}: {exc}"[:300]}
    return {**item, "state": DONE, "new": True, "report": f"{REPORTS}/{path.stem}.md",
            **{k: doc[k] for k in ("headline", "lines", "decision", "at")}}


def open_decisions(items: Iterable[dict]) -> list[dict]:
    return [i for i in items if i["state"] == DONE and i["decision"] and not i["decided"]]


def message(items: list[dict]) -> str:
    """Lo que enseñan el orquestador y el icono: primero lo que falla, luego lo nuevo y las ◆."""
    bits = [f"{i['task']} sin informe ({i['headline']})" for i in items if i["state"] == FAILED]
    bits += [f"informe nuevo de {i['task']}" for i in items if i["new"]]
    bits += [f"◆ abierta de {i['task']}" for i in open_decisions(items)]
    bits += [f"{i['task']} espera su dato" for i in items if i["state"] == WAITING]
    if not bits:
        nxt = min((i["due"] for i in items if i["state"] == SCHEDULED), default="")
        bits = [f"al día; el próximo, el {nxt[:10]}" if nxt else "al día; ninguno por delante"]
    return "; ".join(bits)


def run_pass(data_dir: Path, root: Path, machine: str, now: int,
             closings: tuple[Closing, ...]) -> dict:
    """Compone los informes que tocan y deja el resumen. Nunca lanza por un cierre roto."""
    from eim.operation.orchestrator import role_of
    items = [_one(c, root, machine, role_of(machine), now) for c in closings]
    doc = {"version": 1, "mode": "SIMULADO", "at": iso(now), "machine": machine,
           "status": "error" if any(i["state"] == FAILED for i in items) else "ok",
           "message": message(items), "items": items}
    _write_json(Path(data_dir) / RESULT, doc)
    return doc


def beat(doc: dict) -> None:
    """Latido en el mapa: rojo si falta un informe, ámbar con una ◆ abierta."""
    from eim.core import Mode
    from eim.observability import hooks_service
    pending = open_decisions(doc["items"])
    status = "error" if doc["status"] == "error" else "degraded" if pending else "ok"
    hooks_service.beat(COMPONENT, status=status, mode=Mode.SIMULADO, detail={
        "state": doc["message"], "machine": doc["machine"], "decisiones": len(pending),
        "cierres": {i["id"]: i["state"] for i in doc["items"] if i["state"] != ELSEWHERE}})


def run(data_dir: Path, root: Path, machine: str, now: int, closings: tuple[Closing, ...],
        emit: bool = True) -> dict:
    """La pasada diaria, con su inicio y su fin en el diario del orquestador."""
    J.mark(data_dir, ENTRY_ID, "start", at_ms=now)
    doc = None
    try:
        doc = run_pass(data_dir, root, machine, now, closings)
    finally:
        ok = doc is not None and doc["status"] == "ok"
        J.mark(data_dir, ENTRY_ID, "end", "ok" if ok else "fail",
               doc["message"] if doc else "la pasada se interrumpió", at_ms=max(now, J.now_ms()))
    if emit:
        beat(doc)
    return doc


def decide(root: Path, c: Closing, machine: str, note: str, now: int) -> bool:
    """Anota lo que decidió el usuario sobre la ◆ de un informe. False si no hay ◆ que cerrar."""
    path = report_path(root, c, machine)
    doc = read_json(path)
    if not doc.get("decision") or not note.strip():
        return False
    doc["decided"] = {"at": iso(now), "note": note.strip()}
    _write(path.with_suffix(".md"), markdown(doc))
    _write_json(path, doc)
    return True


if __name__ == "__main__":
    from eim.operation.closings_cli import main
    sys.exit(main())
