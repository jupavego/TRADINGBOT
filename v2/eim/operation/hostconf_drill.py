"""Simulacro de una configuración que falla (T199): se ve en el mapa y en el icono, sin tocar nada.

Corre la pasada de verdad (`hostconf.run`) sobre una carpeta temporal y un equipo de mentira en el
que la segunda variable de una migración no se queda puesta. Se comprueba que la primera vuelve a su
valor y que el orquestador lo juzga en rojo con su código normal (fila `config_equipo`). El ítem,
marcado como simulacro, se suma a la foto del orquestador de este equipo; su pasada siguiente
(≤ 5 min) lo quita sola. No escribe en el `config.json` real, ni en su diario, ni en Windows.

    python -m eim.operation.hostconf drill
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from eim.operation import hostconf as H
from eim.operation import hostconf_files as F
from eim.operation import orch_journal as J
from eim.operation.hostconf_win import Machine

MIGRATION = {"task": "T199", "host": "todos", "summary": "simulacro", "restart": [],
             "env": {"EIM_HEARTBEAT_S": "20", "EIM_SNAPSHOT_BARS": "400"}}


class DrillMachine(Machine):
    """Un equipo de mentira: sus variables y tareas viven en memoria. `deaf` no se deja poner."""

    def __init__(self, root: Path, env: dict[str, str] | None = None, *, deaf=(), tasks=()):
        super().__init__(root)
        self.vars, self.deaf, self.calls = dict(env or {}), set(deaf), []
        self.win = {F.WIN_TASKS[i].name: self._row(F.WIN_TASKS[i]) for i in tasks}

    def _row(self, t: F.WinTask) -> dict:
        return {"name": t.name, "state": "Ready", "args": str(self.root / "scripts" / t.runs)}

    def pc(self) -> str:
        return "simulacro"

    def env(self) -> dict[str, str]:
        return dict(self.vars)

    def set_env(self, name: str, value: str | None) -> None:
        if name in self.deaf:
            return
        self.calls.append(("env", name, value))
        self.vars.pop(name, None)
        if value is not None:
            self.vars[name] = value

    def announce(self) -> None:
        self.calls.append(("avisar",))

    def tasks(self) -> dict[str, dict] | None:
        return dict(self.win)

    def points_here(self, t: F.WinTask, row: dict) -> bool:
        return row["args"] == self._row(t)["args"]

    def script(self, name: str, *args: str) -> tuple[bool, str]:
        self.calls.append(("guion", name, *args))
        for t in F.WIN_TASKS.values():
            if (t.script, t.install) == (name, args):
                self.win[t.name] = self._row(t)
            elif (t.script, t.remove) == (name, args):
                self.win.pop(t.name, None)
        return True, "bien"

    def python(self, args: tuple[str, ...], timeout_s: int) -> tuple[bool, str]:
        self.calls.append(("python", *args))
        return True, "rc 0"


def simulate(machine: str) -> tuple[dict, dict, DrillMachine]:
    """(resultado de la pasada simulada, ítem del orquestador que la juzga, equipo de mentira)."""
    from eim.operation import orchestrator
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "v2"
        data = root / "data"
        data.mkdir(parents=True)
        (root / F.DIR).mkdir(parents=True)
        (root / F.DIR / "0001-simulacro.json").write_text(json.dumps(MIGRATION), encoding="utf-8")
        m = DrillMachine(root, {"EIM_HEARTBEAT_S": "15"}, deaf={"EIM_SNAPSHOT_BARS"})
        out = H.run(root, data, m, "laptop", machine, "d" * 40, emit=False)
        st = orchestrator.evaluate(data, root, machine, J.now_ms(), (BY_ID["config_equipo"],))
    item = dict(st["items"][0], simulacro=True, id="simulacro_config",
                name="Simulacro: " + st["items"][0]["name"])
    return out, item, m


def drill(data_dir: Path, machine: str) -> dict:
    """Suma el ítem simulado a la foto real del orquestador y late en el mapa."""
    from eim.operation.orch_cli import show_drill
    out, item, m = simulate(machine)
    undone = m.vars == {"EIM_HEARTBEAT_S": "15"}
    return {"status": out["status"], "undone": undone, "message": out["message"],
            "level": item["level"], "reason": item["reason_es"],
            "ok": undone and out["status"] == "error" and item["level"] == "rojo",
            "shown": show_drill(data_dir, item)}
