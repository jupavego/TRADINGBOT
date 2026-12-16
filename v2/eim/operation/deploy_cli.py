"""Consola del despliegue automático (T197). Desde `v2/`:

    python -m eim.operation.deploy run [--since SHA] [--no-restart]   # lo lanza sincronizar_main
    python -m eim.operation.deploy status                             # último despliegue
    python -m eim.operation.deploy check                              # valida v2/deploy/*.json
    python -m eim.operation.deploy drill                              # simulacro de fallo

`run` aplica después las migraciones de configuración de este equipo (T199, `hostconf.py`) y el
reinicio escalonado que esté pendiente (T198, `restart.py`). `check` valida también las migraciones.
Imprime una línea (la recoge `sincronizar_main.ps1` en su mensaje) y sale con 1 si algo falló, 0 en
lo demás.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from eim.operation import deploy as D
from eim.operation import deploy_manifest as M
from eim.operation import deploy_steps as S
from eim.operation import hostconf as H
from eim.operation import hostconf_files as F
from eim.operation import restart as R
from eim.operation.hostconf_ficha import refresh_process
from eim.operation.hostconf_win import Machine
from eim.operation.restart_host import Host


def _machine(data: Path) -> tuple[str, str]:
    from eim.data.machine import machine_id
    from eim.operation.orchestrator import role_of
    try:
        m = machine_id(data)
    except ValueError:
        m = "desconocido"
    return m, role_of(m)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--root", default=None, help="carpeta v2/ (por defecto, la madre de data)")
    ap.add_argument("--port", type=int, default=8000)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--since", default="", help="commit de partida si este equipo no tiene estado")
    r.add_argument("--no-restart", action="store_true")
    for name in ("status", "check", "drill"):
        sub.add_parser(name)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    data = Path(a.data_dir).resolve()
    root = Path(a.root).resolve() if a.root else data.parent
    if a.cmd == "check":
        bad = 0
        for p in M.available(root):
            try:
                m = M.load(p)
                print(f"  bien  {p.name}: {m.task} · {len(m.steps)} pasos · {len(m.checks)} "
                      "comprobaciones")
            except M.ManifestError as exc:
                bad += 1
                print(f"  MAL   {exc}")
        migs, wrong = F.available(root)
        for g in migs:
            print(f"  bien  {g.name}: {g.task} · {g.host}")
        for text in wrong:
            print(f"  MAL   {text}")
        return 1 if bad or wrong else 0
    if a.cmd == "status":
        st = S.read_json(data / D.STATE)
        if not st:
            print("Este equipo aún no ha desplegado nada con T197.")
            return 1
        print(f"[{st['status']}] {st['message']} · desplegado {st['deployed'][:7]}")
        for s in st.get("steps", []):
            print(f"  {s['level']:<6} {s['step']}: {s['text'][:120]}")
        return 0
    machine, role = _machine(data)
    if a.cmd == "drill":
        from eim.operation.deploy_drill import drill
        got = drill(data, root, machine)
        print(f"Simulacro: despliegue «{got['deploy_status']}» → orquestador "
              f"{got['orchestrator_level']} ({got['orchestrator_reason']}). Mira el mapa y el "
              "icono: la pasada siguiente lo quita.")
        return 0
    h = Host(root, data, a.port)
    refresh_process(data)                              # el icono puede traer variables viejas
    out = D.run(root, data, h, role, machine, since=a.since, no_restart=a.no_restart)
    word, text = out.get("status_now") or out.get("status"), out.get("message", "")
    if word in ("ok", "aviso", "nada") and sys.platform == "win32":
        conf = H.run(root, data, Machine(root), role, machine, h.head())
        refresh_process(data)
        if not conf.get("status_now"):                 # hubo algo que aplicar o que avisar
            said = f"configuración: {conf['message']}"
            text = said if word == "nada" else f"{text}; {said}"
            word = conf["status"] if word == "nada" or conf["status"] == "error" else word
    if not a.no_restart:
        again = R.after_deploy(data, h, machine, out)
        if not again.get("status_now"):                # hubo algo pendiente en esta vuelta
            text = again["message"] if word == "nada" else f"{text}; {again['message']}"
            word = again["status"] if word == "nada" or again["status"] == "error" else word
    print(f"[{word}] {text}")
    return 1 if word == "error" else 0
