"""Consola del reinicio escalonado (T198). Desde `v2/`:

    python -m eim.operation.restart status        # qué espera, por qué, y el último reinicio
    python -m eim.operation.restart run           # lo intenta ya (respeta la ventana tranquila)
    python -m eim.operation.restart release       # vuelve a aceptar el commit que se deshizo
    python -m eim.operation.restart build --from SHA   # prepara el entorno nuevo (va por la cola)
    python -m eim.operation.restart drill         # simulacro de fallo
    python -m eim.operation.restart verify        # 0 = este equipo ya hizo uno entero y bien

Lo normal es no usarla: lo lanza el despliegue automático (`eim.operation.deploy run`) en cada
vuelta del icono.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from eim.operation import restart as R
from eim.operation import restart_env as E
from eim.operation import restart_services as V
from eim.operation.deploy_steps import read_json
from eim.operation.restart_host import Host


def _when(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%d %H:%M UTC")


def _status(data: Path) -> int:
    st, hold, env = read_json(data / R.STATE), read_json(data / R.HOLD), read_json(data / E.RESULT)
    if not st:
        print("Este equipo aún no ha necesitado ningún reinicio escalonado.")
        return 0
    print(f"[{st['status']}] {_when(st['at'])} · {st['message']}")
    for s in st.get("steps", []):
        print(f"  {s['level']:<6} {s['step']}: {s['text'][:120]}")
    if p := st.get("pending"):
        names = ", ".join(s.name for s in V.ordered(p["services"]))
        print(f"Pendiente desde {_when(p['since_ms'])}: {names}"
              f"{' + dependencias' if p.get('deps') else ''} ({p['from'][:7]} → {p['to'][:7]})")
    if hold:
        print(f"Retenido {hold.get('bad', '')[:7]}: {hold.get('why', '')} (`release` lo libera)")
    if env:
        print(f"Entorno nuevo: {env.get('status')} · {str(env.get('message', ''))[:160]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    ap.add_argument("--port", type=int, default=8000)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "run", "release", "drill", "verify"):
        sub.add_parser(name)
    b = sub.add_parser("build")
    b.add_argument("--from", dest="since", default="", help="commit del entorno que corre")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    data = Path(a.data_dir).resolve()
    root = Path(a.root).resolve() if a.root else data.parent
    if a.cmd == "status":
        return _status(data)
    if a.cmd == "verify":
        last = R.last_ok(data)
        print(f"{_when(last['at'])} · {last['message']}" if last else
              "Este equipo aún no ha terminado bien ningún reinicio escalonado.")
        return 0 if last else 1
    if a.cmd == "release":
        print("Liberado: la próxima sincronización trae ese commit." if R.release(data) else
              "No había ningún commit retenido.")
        return 0
    h = Host(root, data, a.port)
    if a.cmd == "build":
        old = h.show(a.since, f"v2/{E.LOCK}") if a.since else ""
        return 0 if E.build(root, data, old) else 1
    from eim.operation.deploy_cli import _machine
    machine = _machine(data)[0]
    if a.cmd == "drill":
        from eim.operation.restart_drill import drill
        got = drill(data, machine)
        undone = "deshecho solo" if got["undone"] else "SIN DESHACER"
        print(f"Simulacro: reinicio «{got['status']}», {undone} → orquestador {got['level']} "
              f"({got['reason']}). Mira el mapa y el icono: la pasada siguiente lo quita.")
        return 0 if got["ok"] else 1
    out = R.advance(data, h, machine)
    print(f"[{out.get('status_now') or out.get('status')}] {out.get('message', 'nada pendiente')}")
    return 1 if out.get("status_now") is None and out["status"] == "error" else 0
