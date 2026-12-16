"""Consola del orquestador (T205). Desde `v2/`:

    python -m eim.operation.orchestrator tick [--publish]      # una pasada (la lanza el icono);
                                                               # lanza además lo que toque ya
    python -m eim.operation.orchestrator status                # estado por automatismo
    python -m eim.operation.orchestrator registry              # el registro, legible
    python -m eim.operation.orchestrator mark ID start|end [--result ok|fail] [--note …]
    python -m eim.operation.orchestrator drill                 # simulacro: tres fallos de mentira

`drill` hace una pasada normal y le suma tres automatismos de simulacro juzgados con el mismo
código (uno que no corrió, uno que falló y uno sin efecto): el mapa se pone en ámbar y el icono
avisa. La pasada siguiente (≤ 5 min) los quita sola.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation.hostconf_ficha import refresh_process
from eim.operation.orch_registry import REGISTRY, Entry, Probe, Trigger
from eim.operation.orch_schedule import launch_due

ICON = {"verde": "✔", "aviso": "▲", "rojo": "✖", "gris": "·"}
DRILL = (
    Entry("simulacro_no_corrio", "Simulacro: no corrió a su hora", "T205", "todos",
          Trigger("interval", every_s=300, grace_s=60), Probe("log", "logs/a.log"),
          check="simulacro"),
    Entry("simulacro_fallo", "Simulacro: falló", "T205", "todos",
          Trigger("interval", every_s=300, grace_s=60), Probe("log", "logs/b.log"),
          check="simulacro"),
    Entry("simulacro_sin_efecto", "Simulacro: sin efecto", "T205", "todos",
          Trigger("interval", every_s=300, grace_s=60), Probe("log", "logs/c.log"),
          Probe("newest", "out/c.json", max_age_s=600), check="simulacro"),
)


def drill_items(machine: str, now_ms: int) -> list[dict]:
    """Los tres casos de fallo, juzgados por `evaluate` sobre una carpeta temporal."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "logs").mkdir()

        def iso(ago_s: int) -> str:
            return datetime.fromtimestamp(now_ms / 1000 - ago_s, tz=UTC) \
                .strftime("%Y-%m-%dT%H:%M:%SZ")
        ts, old = iso(60), iso(3600)
        (root / "logs/a.log").write_text(f"{old} bien: hace una hora\n", encoding="utf-8")
        (root / "logs/b.log").write_text(f"{ts} FALLO: error simulado\n", encoding="utf-8")
        (root / "logs/c.log").write_text(f"{ts} bien: sin escribir su salida\n", encoding="utf-8")
        data = root / "data"
        orc._write_json(data / orc.SEEN, {e.id: 0 for e in DRILL})
        st = orc.evaluate(data, root, machine, now_ms, DRILL)
    for it in st["items"]:
        it["simulacro"] = True
    return st["items"]


def show_drill(data_dir: Path, item: dict) -> bool:
    """Suma un automatismo de simulacro a la foto real y late en el mapa. False si aún no hay foto.
    La pasada siguiente lo quita sola."""
    st = orc._read_json(data_dir / orc.STATE)
    if not st.get("items"):
        return False
    st["items"] = [i for i in st["items"] if i.get("id") != item["id"]] + [item]
    st["level"], st["drill"] = orc.worst(st["items"]), True
    orc._write_json(data_dir / orc.STATE, st)
    try:
        orc.beat(st)
    except Exception:                          # noqa: BLE001 — el simulacro no tumba nada
        pass
    return True


def _print(state: dict) -> None:
    print(f"Orquestador en {state['machine']} · {orc.summary_text(state)}"
          f"{' · responde (EIM_ORCH_ACT=1)' if state.get('act') else ' · solo avisa'}")
    for i in state["items"]:
        if i["reason"] == "otro_equipo":
            continue
        print(f"  {ICON[i['level']]} {i['task']:<5} {i['name']}: {i['reason_es']}"
              f"{' — ' + i['held'] if i.get('held') else ''}")
    for a in state.get("actions", []):
        print(f"  → {a['action']} de {a['id']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick")
    t.add_argument("--publish", action="store_true", help="comparte la foto con el otro equipo")
    sub.add_parser("status")
    sub.add_parser("registry")
    sub.add_parser("drill")
    m = sub.add_parser("mark")
    m.add_argument("id")
    m.add_argument("phase", choices=("start", "end"))
    m.add_argument("--result", choices=("ok", "fail"), default="ok")
    m.add_argument("--note", default="")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    data = Path(a.data_dir)
    if a.cmd == "mark":
        return 0 if J.mark(data, a.id, a.phase, a.result, a.note) else 1
    if a.cmd == "registry":
        print(json.dumps([e.to_json() for e in REGISTRY], ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "status":
        st = orc._read_json(data / orc.STATE)
        if not st:
            print("El orquestador aún no ha hecho ninguna pasada en este equipo.")
            return 1
        _print(st)
        return 0
    refresh_process(data.resolve())            # T199: el icono puede traer variables viejas
    st = orc.tick(data, a.root, emit=a.cmd != "drill")
    if a.cmd == "tick":
        launch_due(data, Path(a.root) if a.root else data.parent, st["machine"], st["beat_ms"])
    if a.cmd == "drill":
        st["items"] += drill_items(st["machine"], st["beat_ms"])
        st["level"], st["drill"] = orc.worst(st["items"]), True
        orc._write_json(data / orc.STATE, st)
        orc.beat(st)
    elif a.publish:
        from eim.operation.orch_mirror import sync
        peers = sync(data, st, st["beat_ms"])
        if (peers.get("mirror") or {}).get("error"):
            print(f"espejo: {peers['mirror']['error']}")
    _print(st)
    return 0
