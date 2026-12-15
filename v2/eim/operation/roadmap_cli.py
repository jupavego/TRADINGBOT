"""Consola de la hoja de ruta que se mantiene sola (T203). Desde `v2/`:

    python -m eim.operation.roadmap run [--port 8000]   # la pasada (la lanza sincronizar_main.ps1)
    python -m eim.operation.roadmap status              # qué se comprueba y qué está cumplido
    python -m eim.operation.roadmap drill               # simulacro de fallo, se ve en el mapa
    python -m eim.operation.roadmap plegar              # en una rama: lo cumplido a los .md

La última línea de `run` es `[publicada|al día|aviso|error] mensaje` (la lee la sincronización).
`drill` corre la pasada de verdad sobre un plan de mentira que no se puede rehacer y se lo enseña
al orquestador con su código normal: el mapa y el icono se ponen en rojo y la pasada siguiente
(≤ 5 min) lo quita. No escribe nada real salvo ese ítem de simulacro en la foto del orquestador.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from eim.operation import conditions as C
from eim.operation import orch_journal as J
from eim.operation import roadmap as R

ICON = {C.DONE: "✔", C.PENDING: "…", C.SCHEDULED: "·", C.ELSEWHERE: " ", C.BROKEN: "✖"}


def drill(data_dir: Path, plan_src: Path) -> dict:
    from eim.operation import orchestrator as orc
    from eim.operation.orch_cli import show_drill
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        plan = Path(tmp) / "PLAN"
        plan.mkdir()
        shutil.copy(Path(plan_src) / "build_roadmap.py", plan)
        # Una tarea sin su PLAN/T1.md no declara fase: la hoja de ruta no se puede rehacer.
        (plan / "STATUS.md").write_text("| T1 | Simulacro | — | ☐ | |\n", encoding="utf-8")
        root = Path(tmp) / "v2"
        data = root / "data"
        data.mkdir(parents=True)
        R.run(root, data, "simulacro", J.now_ms(), C.Env(root), emit=False)
        st = orc.evaluate(data, root, "simulacro", J.now_ms(), (BY_ID[R.ENTRY_ID],))
    item = dict(st["items"][0], id="simulacro_hoja_ruta", simulacro=True,
                name="Simulacro: " + st["items"][0]["name"])
    return {**item, "shown": show_drill(Path(data_dir), item)}


def tag(doc: dict) -> str:
    if doc["status"] != "ok":
        return doc["status"]
    return "publicada" if doc.get("changed") else "al día"


def _print(doc: dict) -> None:
    for i in doc.get("items") or []:
        if not i["check"] or i["state"] == C.ELSEWHERE:
            continue
        extra = f" (desde {i['when']})" if i["state"] == C.SCHEDULED else \
            f" — {i['detail']}" if i["detail"] else ""
        print(f"  {ICON.get(i['state'], '?')} {i['task']} {i['machine']}: {i['state']}{extra}")
    if doc.get("postcheck"):
        print(f"  comprobación posterior: {doc['postcheck']}")
    print(f"[{tag(doc)}] {doc['message']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.operation.roadmap")
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    ap.add_argument("--port", type=int, default=8000, help="puerto de la API local")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "status", "drill", "plegar"):
        sub.add_parser(name)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = Path(a.data_dir)
    root = Path(a.root).resolve() if a.root else data.resolve().parent
    if a.cmd == "drill":
        got = drill(data, root.parent / "PLAN")
        print(f"{got['name']}: {got['level']}, {got['reason_es']}"
              + ("" if got["shown"] else " (sin pasada del orquestador a la que sumarlo)"))
        return 0 if got["shown"] else 1
    if a.cmd == "status":
        doc = C.read_json(data / R.RESULT)
        if not doc:
            print("La hoja de ruta automática aún no ha corrido en este equipo.")
            return 1
        _print(doc)
        log = C.read_log(data)
        for rec in log[-5:]:
            print(f"  bitácora: {rec.get('at', '')[:16]} {rec.get('task')} cumplido en "
                  f"{rec.get('by')}: {rec.get('detail')}")
        return 0
    from eim.data.machine import machine_id
    machine = machine_id(data)
    if a.cmd == "plegar":
        from eim.operation import roadmap_fold
        rc, text = roadmap_fold.run(root, datetime.now(UTC).strftime("%Y-%m-%d"), machine)
        print(text)
        return rc
    doc = R.run(root, data, machine, J.now_ms(), C.Env(root, a.port))
    _print(doc)
    return 1 if doc["status"] == "error" else 0
