"""Consola de la cola de trabajos (T127, T201, T217). Desde `v2/`:

    python -m eim.operation.jobs submit --name N [--cwd C] -- <orden>   # encola y espera
    python -m eim.operation.jobs gate [--cwd C]                          # el gate, un veredicto
    python -m eim.operation.jobs list | cancel <id>
    python -m eim.operation.jobs requeue <id>        # la misma orden otra vez, sin reescribirla
    python -m eim.operation.jobs verdict [<id>] [--cwd C]

Sin `--data-dir`, la cola es la del checkout principal aunque se lance desde un worktree: una
por equipo, y ahí buscan los veredictos el cierre de tareas y `continuity check`.

`verdict <id>` enseña el veredicto de un trabajo y sale con 0 verde, 1 rojo, 3 incompleto y 4 si
no existe o su firma no vale. Sin id, dice si hay un **gate verde del código de `--cwd`** (0) o
por qué no (1): es la comprobación del cierre de una tarea.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from eim.operation import jobs, jobs_gate
from eim.operation import jobs_close as close
from eim.operation import jobs_end as end
from eim.operation import jobs_ident as ident
from eim.operation import jobs_verdict as V
from eim.operation.jobs_store import FINAL, Store

VERDICT_RC = {V.GREEN: 0, V.RED: 1, V.INCOMPLETE: 3}


def requeue(data_dir: Path, job_id: str, **kw) -> int:
    """Encola otra vez la orden de `job_id` (con su carpeta, nivel y RAM) y espera, como
    `submit`. Solo trabajos ya terminados: los interrumpidos son el caso para el que existe."""
    store = Store(data_dir)
    end.reap(store)
    say = kw.get("say", jobs._say)
    if (j := store.get(job_id)) is None:
        say(f"No hay ningún trabajo {job_id} en la cola (se conservan 14 días).")
        return end.REJECTED
    if j.state not in FINAL:
        say(f"{job_id} sigue «{j.state}»: no se reencola lo que no ha terminado.")
        return end.REJECTED
    say(f"Reencolo {j.name} ({j.state}{': ' + j.note if j.note else ''}): {' '.join(j.cmd)}")
    return jobs.submit(data_dir, j.name, j.cmd, Path(j.cwd), j.tier, j.min_ram_mb, **kw)


def show_verdict(data_dir: Path, job_id: str | None, cwd: Path) -> int:
    end.reap(Store(data_dir))
    if job_id is None:
        match, tree, last = close.for_code(data_dir, cwd)
        if match is not None:
            print(f"Gate verde de este código (huella {tree}): {close.describe(match)}")
            return 0
        print(f"Sin gate verde del código de {cwd} (huella {tree or '?'}): "
              f"{close.why_not(tree, last)}.\nCorre: "
              + close.HOW.format(data=data_dir, cwd=cwd))
        return 1
    path = Path(data_dir) / V.DIR / f"{job_id}.json"
    if (v := V.read(data_dir, path)) is None:
        print(f"{job_id} no tiene veredicto ({path}).")
        return 4
    print(V.line(v, path))
    for k in ("commit", "branch", "tree", "dirty", "host", "machine", "python", "cwd", "started",
              "ended", "dur_s", "pauses"):
        print(f"  {k}: {v.get(k)}")
    print(f"  orden: {' '.join(map(str, v.get('cmd') or []))}")
    return 4 if not v["valid"] else VERDICT_RC.get(v["status"], 3)


def list_jobs(data_dir: Path) -> int:
    store = Store(data_dir)
    end.reap(store)
    for j in store.all()[-30:]:
        dur = "" if j.started is None else f"{(j.ended or time.time()) - j.started:7.0f} s"
        v = V.get(data_dir, j.id)
        mark = "" if v is None else v["status"] + ("" if v["valid"] else " (firma no válida)")
        print(f"{j.id:40} {j.state:17} {dur:>9} pausas={j.pauses} rc={j.rc} {mark}".rstrip())
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eim.operation.jobs", description=jobs.__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default=None,
                    help="carpeta de datos con la cola (por defecto, la del checkout principal)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit", help="encola una orden y espera a que termine")
    s.add_argument("--name", required=True)
    s.add_argument("--tier", choices=("batch", "service"), default="batch")
    s.add_argument("--cwd", default=".")
    s.add_argument("--min-ram-mb", type=int, default=0)
    s.add_argument("--retry-paused", type=int, default=0,
                   help="repite hasta N veces si falla tras una pausa (el gate: 1)")
    s.add_argument("command", nargs=argparse.REMAINDER, help="-- orden y argumentos")
    jobs_gate.add_arguments(sub.add_parser("gate", help="el gate entero, con un veredicto"))
    sub.add_parser("list", help="trabajos recientes, con su veredicto")
    c = sub.add_parser("cancel", help="cancela un trabajo en cola o en marcha")
    c.add_argument("id")
    r = sub.add_parser("requeue", help="encola otra vez la orden de un trabajo terminado")
    r.add_argument("id")
    v = sub.add_parser("verdict", help="veredicto de un trabajo, o el gate de este código")
    v.add_argument("id", nargs="?")
    v.add_argument("--cwd", default=".", help="carpeta v2/ cuyo código se cierra")
    a = ap.parse_args(argv)
    a.data_dir = a.data_dir or str(ident.main_twin(Path.cwd()) / "data")
    data = Path(a.data_dir)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if a.cmd == "gate":
        return jobs_gate.run_cli(a)
    if a.cmd == "submit":
        cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
        if not cmd:
            ap.error("falta la orden: submit --name N -- <orden> [args]")
        return jobs.submit(data, a.name, cmd, Path(a.cwd), a.tier, a.min_ram_mb,
                           retry_paused=a.retry_paused)
    if a.cmd == "cancel":
        ok = Store(data).cancel(a.id)
        print("cancelación pedida" if ok else "no está en cola ni en marcha")
        return 0 if ok else 1
    if a.cmd == "requeue":
        return requeue(data, a.id)
    if a.cmd == "verdict":
        return show_verdict(data, a.id, Path(a.cwd).resolve())
    return list_jobs(data)
