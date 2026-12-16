"""Simulacro de un reinicio escalonado que falla (T198): se ve en el mapa y en el icono, sin tocar
nada.

Corre el reinicio de verdad (`restart.advance`) sobre una carpeta temporal con un equipo de mentira
cuyo vigilante no vuelve a latir con la versión nueva. Se comprueba que se deshace solo (versión
anterior, entorno anterior, servicios en marcha) y que el orquestador lo juzga en rojo con su código
normal (fila `reinicio_escalonado`). El ítem, marcado como simulacro, se suma a la foto del
orquestador de este equipo; su pasada siguiente (≤ 5 min) lo quita sola. No escribe en el
`restart.json` real ni en su diario.

    python -m eim.operation.restart drill
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from eim.operation import orch_journal as J
from eim.operation import restart as R
from eim.operation.restart_env import READY
from eim.operation.restart_host import Host
from eim.operation.restart_services import Service

GOOD, BAD = "c" * 40, "d" * 40


class DrillHost(Host):
    """Un equipo de mentira: con la versión nueva el vigilante arranca y no late."""

    def __init__(self, root: Path, data_dir: Path):
        super().__init__(root, data_dir)
        self.version, self.env, self.t = BAD, "anterior", 0.0
        self.on, self.calls = {"vigilante", "lideres"}, []

    def busy(self, s: Service) -> bool:
        return s.id in self.on

    def stop_services(self, ids: list[str]) -> tuple[bool, str]:
        self.calls.append(("parar", *ids))
        self.on -= set(ids)
        return True, ""

    def launch(self, ids: list[str]) -> tuple[bool, str]:
        self.calls.append(("lanzar", *ids))
        self.on |= set(ids)
        return True, ""

    def beat(self, rel: str) -> dict:
        ok = self.version == GOOD
        return {"last_heartbeat": J.now_ms(), "proc_started_at": J.now_ms()} if ok else {}

    def window(self) -> list[str]:
        return []

    def network_ok(self) -> bool:
        return True

    def http_ok(self, path: str) -> tuple[bool, str]:
        return True, "HTTP 200 (simulacro)"

    def back_to(self, good: str) -> tuple[bool, str]:
        self.version = good
        return True, f"main de vuelta en {good[:7]}"

    def env_state(self) -> tuple[str, str]:
        return READY, "simulacro"

    def swap_env(self) -> tuple[bool, str]:
        self.env = "nuevo"
        return True, "entorno nuevo puesto"

    def unswap_env(self) -> tuple[bool, str]:
        self.env = "anterior"
        return True, "entorno anterior puesto"

    def sleep(self, s: float) -> None:
        self.t += s                            # reloj de mentira: no espera de verdad

    def now(self) -> float:
        return self.t


def simulate(machine: str) -> tuple[dict, dict, DrillHost]:
    """(resultado del reinicio simulado, ítem del orquestador que lo juzga, equipo de mentira)."""
    from eim.operation import orchestrator
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "v2"
        data = root / "data"
        data.mkdir(parents=True)
        host = DrillHost(root, data)
        R.request(data, base=GOOD, head=BAD, services=["vigilante", "lideres"], deps=True)
        out = R.advance(data, host, machine, emit=False, forced=True)
        st = orchestrator.evaluate(data, root, machine, J.now_ms(), (BY_ID["reinicio_escalonado"],))
    item = dict(st["items"][0], simulacro=True, id="simulacro_reinicio",
                name="Simulacro: " + st["items"][0]["name"])
    return out, item, host


def drill(data_dir: Path, machine: str) -> dict:
    """Suma el ítem simulado a la foto real del orquestador y late en el mapa."""
    from eim.operation.orch_cli import show_drill
    out, item, host = simulate(machine)
    undone = host.version == GOOD and host.env == "anterior" and {"vigilante"} <= host.on
    return {"status": out["status"], "undone": undone, "message": out["message"],
            "level": item["level"], "reason": item["reason_es"],
            "ok": undone and out["status"] == "error" and item["level"] == "rojo",
            "shown": show_drill(data_dir, item)}
