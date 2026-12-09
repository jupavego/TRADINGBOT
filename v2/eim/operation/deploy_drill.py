"""Simulacro de un despliegue que falla (T197): se ve en el mapa y en el icono, sin tocar nada.

Corre el despliegue de verdad (`deploy.run`) sobre una carpeta temporal con un equipo de mentira
cuya API no responde a la comprobación; el orquestador juzga el resultado con su código normal
(fila `despliegue`) y el ítem, marcado como simulacro, se suma a la foto del orquestador de este
equipo: el mapa (`operation.orchestrator`) se pone en rojo y el icono avisa. La pasada siguiente
del orquestador (≤ 5 min) lo quita sola. No escribe en el `deploy.json` real ni en su diario.

    python -m eim.operation.deploy drill
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from eim.operation import deploy_steps as S
from eim.operation import orch_journal as J


class DrillHost(S.Host):
    """Un equipo de mentira: un commit nuevo de Python, la API en marcha y sin responder."""

    def head(self) -> str:
        return "d" * 40

    def resolve(self, ref: str) -> str:
        return "c" * 40 if ref else ""

    def changed(self, old: str, new: str) -> list[str]:
        return ["v2/eim/api/simulacro.py"]

    def api_pids(self) -> list[int]:
        return [1]

    def stop(self, pid: int) -> bool:
        return True

    def http_ok(self, path: str) -> tuple[bool, str]:
        return False, "HTTP 503 (simulacro)"

    _t = 0.0

    def sleep(self, s: float) -> None:
        self._t += s                           # reloj de mentira: no espera de verdad

    def now(self) -> float:
        return self._t


def simulate(machine: str) -> tuple[dict, dict]:
    """(resultado del despliegue simulado, ítem del orquestador que lo juzga)."""
    from eim.operation import deploy, orchestrator
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "v2"
        data = root / "data"
        data.mkdir(parents=True)
        host = DrillHost(root)
        out = deploy.run(root, data, host, "laptop", machine, since="c" * 40, emit=False)
        st = orchestrator.evaluate(data, root, machine, J.now_ms(), (BY_ID["despliegue"],))
    item = dict(st["items"][0], simulacro=True, name="Simulacro: " + st["items"][0]["name"])
    item["id"] = "simulacro_despliegue"
    return out, item


def drill(data_dir: Path, root: Path, machine: str) -> dict:
    """Suma el ítem simulado a la foto real del orquestador y late en el mapa."""
    from eim.operation import orchestrator as orc
    out, item = simulate(machine)
    st = orc._read_json(data_dir / orc.STATE)
    if st.get("items"):
        st["items"] = [i for i in st["items"] if i.get("id") != item["id"]] + [item]
        st["level"], st["drill"] = orc.worst(st["items"]), True
        orc._write_json(data_dir / orc.STATE, st)
        try:
            orc.beat(st)
        except Exception:                      # noqa: BLE001 — el simulacro no tumba nada
            pass
    return {"at": J.now_ms(), "deploy_status": out["status"], "orchestrator_level":
            item["level"], "orchestrator_reason": item["reason_es"],
            "message": out["message"], "shown": bool(st.get("items"))}
