"""Consola de los cierres por fecha (T202). Desde `v2/`:

    python -m eim.operation.closings run [--data-dir data]
    python -m eim.operation.closings status
    python -m eim.operation.closings decidir ID "qué se decidió"
    python -m eim.operation.closings drill

`drill` corre un cierre de mentira cuyo informe se rompe y se lo enseña al orquestador con el
código de verdad: el mapa y el icono se ponen en rojo y la pasada siguiente (≤ 5 min) lo quita.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from eim.operation import closings as C
from eim.operation import orch_journal as J

ICON = {C.DONE: "✔", C.SCHEDULED: "·", C.WAITING: "…", C.FAILED: "✖", C.SETTLED: "✔",
        C.ELSEWHERE: " "}


def _broken(root: Path, now: int) -> C.Report:
    raise RuntimeError("fallo de simulacro")


DRILL = C.Closing("simulacro", "T202", "Simulacro", "2026-01-01T00:00:00Z", "todos", _broken)


def drill(data_dir: Path) -> dict:
    from eim.operation import orchestrator as orc
    from eim.operation.orch_cli import show_drill
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "v2" / "data"
        C.run(data, data.parent, "simulacro", J.now_ms(), (DRILL,), emit=False)
        st = orc.evaluate(data, data.parent, "simulacro", J.now_ms(), (BY_ID[C.ENTRY_ID],))
    item = dict(st["items"][0], id="simulacro_cierres", simulacro=True,
                name="Simulacro: " + st["items"][0]["name"])
    return {**item, "shown": show_drill(Path(data_dir), item)}


def _print(doc: dict) -> None:
    print(f"Cierres por fecha en {doc['machine']} · {doc['message']}")
    for i in doc["items"]:
        if i["state"] == C.ELSEWHERE:
            continue
        print(f"  {ICON[i['state']]} {i['due'][:10]} {i['id']}: {i['state']}"
              + (f" — {i['headline']}" if i["headline"] else ""))
        if i["decision"] and not i["decided"]:
            print(f"      ◆ {i['decision']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.operation.closings")
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "status", "drill"):
        sub.add_parser(name)
    d = sub.add_parser("decidir")
    d.add_argument("id")
    d.add_argument("note")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = Path(a.data_dir)
    root = Path(a.root) if a.root else data.parent
    if a.cmd == "drill":
        got = drill(data)
        print(f"{got['name']}: {got['level']}, {got['reason_es']}"
              + ("" if got["shown"] else " (sin pasada del orquestador a la que sumarlo)"))
        return 0 if got["shown"] else 1
    if a.cmd == "status":
        doc = C.read_json(data / C.RESULT)
        if not doc:
            print("Los cierres por fecha aún no han corrido en este equipo.")
            return 1
        _print(doc)
        return 0

    from eim.data.machine import machine_id
    from eim.operation.closings_build import CLOSINGS
    machine, now = machine_id(data), J.now_ms()
    if a.cmd == "decidir":
        c = next((x for x in CLOSINGS if x.id == a.id), None)
        if c is None or not C.decide(root, c, machine, a.note, now):
            print(f"{a.id}: no hay ninguna ◆ que cerrar en este equipo (o falta la nota).")
            return 1
    doc = C.run(data, root, machine, now, CLOSINGS)
    _print(doc)
    return 0 if doc["status"] == "ok" else 1
