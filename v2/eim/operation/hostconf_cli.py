"""Consola de la configuración por equipo (T199). Desde `v2/`:

    python -m eim.operation.hostconf status               # la ficha y si el equipo la cumple
    python -m eim.operation.hostconf accept --note "…"    # anota lo cambiado a mano, con su porqué
    python -m eim.operation.hostconf run                  # una vuelta ya (solo en la principal)
    python -m eim.operation.hostconf verify               # 0 = todo aplicado y el equipo cumple
    python -m eim.operation.hostconf drill                # simulacro de fallo

Lo normal es no usarla: la lanza el despliegue automático (`eim.operation.deploy run`) en cada
vuelta del icono. Las migraciones se validan con `python -m eim.operation.deploy check`.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from eim.operation import hostconf as H
from eim.operation import hostconf_ficha as C
from eim.operation import hostconf_files as F
from eim.operation import restart as R
from eim.operation.deploy_steps import Host, read_json
from eim.operation.hostconf_win import Machine


def _when(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%d %H:%M UTC")


def pending(root: Path, f: dict, role: str) -> list[str]:
    migs, bad = F.available(root)
    return bad + [m.name for m in migs
                  if m.host in ("todos", role) and str(m.id) not in f.get("done", {})]


def _status(root: Path, data: Path, m: Machine, role: str) -> int:
    st, f = read_json(data / H.STATE), C.load(data)
    if not f:
        print("Este equipo aún no tiene ficha de configuración: se levanta en la próxima vuelta.")
        return 0
    print(f"[{st.get('status', '?')}] {st.get('message', '')} · papel {role}")
    for i in sorted(f["done"], key=int):
        d = f["done"][i]
        tail = f" · DESHECHA: {d['undone']}" if d.get("undone") else ""
        print(f"  {d['name']} · {_when(d['at'])} · {d['text']}{tail}")
    for name in pending(root, f, role):
        print(f"  pendiente: {name}")
    print("Variables de la ficha:")
    for name, value in sorted(f["env"].items()):
        by = f["managed"].get(name)
        src = f"migración {by:04d}" if by else \
            next((f"a mano: {a['note']}" for a in reversed(f["accepted"]) if a["name"] == name),
                 f"ya estaba el {_when(f['since_ms'])}")
        print(f"  {name} = {value}  ({src})")
    off = [C.drift_text(d) for d in C.drift(f, m.env())] + C.wrong_tasks(f, m)
    for text in off:
        print(f"  NO CUMPLE: {text}")
    if f["tasks"]:
        print("Tareas de Windows de la ficha: " + ", ".join(f["tasks"]))
    if config := R.pending(data).get("config"):
        print(f"Esperan su reinicio (T198): {', '.join(f'{i:04d}' for i in config)}")
    return 0


def _verify(root: Path, data: Path, m: Machine, role: str) -> tuple[int, str]:
    if not (f := C.load(data)):
        return 1, "sin ficha todavía"
    if left := pending(root, f, role):
        return 1, f"falta aplicar: {', '.join(left)}"
    if why := C.undone(f):
        return 1, f"la última se deshizo: {why}"
    if config := R.pending(data).get("config"):
        return 1, f"esperan su reinicio: {config}"
    if off := [C.drift_text(d) for d in C.drift(f, m.env())] + C.wrong_tasks(f, m):
        return 1, "; ".join(off)
    return 0, f"{len(f['done'])} migraciones aplicadas y el equipo cumple su ficha"


def main(argv: list[str] | None = None, m: Machine | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "run", "verify", "drill"):
        sub.add_parser(name)
    sub.add_parser("accept").add_argument("--note", required=True, help="por qué se cambió a mano")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    data = Path(a.data_dir).resolve()
    root = Path(a.root).resolve() if a.root else data.parent
    from eim.operation.deploy_cli import _machine
    machine, role = _machine(data)
    m = m or Machine(root)
    if a.cmd == "status":
        return _status(root, data, m, role)
    if a.cmd == "verify":
        rc, text = _verify(root, data, m, role)
        print(text)
        return rc
    if a.cmd == "drill":
        from eim.operation.hostconf_drill import drill
        got = drill(data, machine)
        print(f"Simulacro: configuración «{got['status']}», "
              f"{'deshecha sola' if got['undone'] else 'SIN DESHACER'} → orquestador "
              f"{got['level']} ({got['reason']}). Mira el mapa y el icono: la pasada siguiente lo "
              "quita.")
        return 0 if got["ok"] else 1
    if a.cmd == "accept":
        if not a.note.strip():
            print("Falta el porqué (--note).")
            return 2
        got = C.accept(data, m, a.note.strip())
        print("\n".join(["Anotado en la ficha:", *got]) if got else "No había nada que anotar.")
    elif not (root.parent / ".git").is_dir():
        # Desde un worktree, las tareas de Windows quedarían apuntando a una carpeta de paso.
        print("`run` solo desde la carpeta principal: la configuración es del equipo.")
        return 2
    out = H.run(root, data, m, role, machine, Host(root).head())
    print(f"[{out.get('status_now') or out['status']}] {out['message']}")
    return 1 if out["status"] == "error" else 0
