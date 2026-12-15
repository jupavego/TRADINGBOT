"""Gate completo por la cola, en trozos y con un único veredicto (T201). Desde `v2/`:

    python -m eim.operation.jobs gate                  # ruff + toda la suite, y un veredicto
    python -m eim.operation.jobs gate --scheduled      # la corrida nocturna (orquestador)
    python -m eim.operation.jobs gate --drill          # simulacro: un gate rojo en el mapa

En un worktree, con la cola del checkout principal (una sola por equipo):

    python -m eim.operation.jobs --data-dir <principal>/v2/data gate --cwd <worktree>/v2

Encola `ruff` y luego todas las pruebas de `tests/` en `--parts` trozos, uno detrás de otro: una
pausa de la cola solo obliga a repetir su trozo, y entre trozo y trozo pasan los trabajos de
otros. Un trozo se repite una vez si falló tras una pausa (T116) o si murió su ejecutor. Corre
con el Python del `.venv` del proyecto (`jobs_ident.py`, T217), nunca con el del sistema: si no lo
encuentra, no encola nada y sale con 2.

**El gate verde es su veredicto firmado** `data/jobs/verdict/gate-<corrida>.json` (T217,
`jobs_verdict.py`), con la huella del código probado: es lo que leen el cierre de tareas y
`continuity check` (`jobs_close.py`).

Veredicto (`data/jobs/gate/<corrida>.json`) y código de salida:
- **verde** (0): todos los trozos terminaron bien y cada uno dejó el recuento de sus pruebas.
- **rojo** (1): falló alguna prueba, o `ruff`.
- **incompleto** (3): no hay veredicto: un trozo se canceló, murió o no llegó a correr pruebas,
  o el código cambió durante la corrida. Nunca cuenta como verde.
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

from eim.operation import jobs_ident as ident
from eim.operation import jobs_verdict as V
from eim.operation import orch_journal as J
from eim.operation.jobs_ident import _git
from eim.operation.jobs_store import CANCELLED, INTERRUPTED, Job

GREEN, RED, INCOMPLETE = "verde", "rojo", "incompleto"
EXIT = {GREEN: 0, RED: 1, INCOMPLETE: 3}
REJECTED = 2                                # sin Python del proyecto: no se encola (T217)
PARTS, TRIES, KEEP_RUNS = 5, 2, 30
ENTRY_ID = "gate_nocturno"                  # su fila en el orquestador (T205)
RESULT = "operation/gate.json"              # último veredicto de la corrida programada
CODE = ident.CODE                           # lo que no puede cambiar a mitad de corrida

Submit = Callable[[str, list[str]], tuple[int, Job | None]]


# --- qué corre --------------------------------------------------------------------------------
def suite_files(cwd: Path) -> list[Path]:
    found = {p for pat in ("test_*.py", "*_test.py") for p in (cwd / "tests").rglob(pat)}
    return sorted(found)


def split(files: list[Path], parts: int, cwd: Path) -> list[list[str]]:
    """Trozos seguidos, en el orden de la suite y de tamaño parecido: cada archivo, en uno."""
    sizes = [max(1, f.stat().st_size) for f in files]
    total, done = sum(sizes), 0
    out: list[list[str]] = [[] for _ in range(max(1, parts))]
    for f, size in zip(files, sizes, strict=True):
        out[(2 * done + size) * len(out) // (2 * total)].append(f.relative_to(cwd).as_posix())
        done += size
    return [p for p in out if p]


def fingerprint(cwd: Path) -> str:
    """Huella del código que se prueba: commit más lo que haya sin confirmar."""
    raw = "\0".join((_git(cwd, "rev-parse", "HEAD"), _git(cwd, "diff", "HEAD", "--", *CODE),
                     _git(cwd, "status", "--porcelain", "--", *CODE)))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


# --- un trozo ---------------------------------------------------------------------------------
def read_counts(xml: Path) -> dict | None:
    """Recuento del informe de `pytest --junitxml`; None si no lo dejó (no corrió pruebas)."""
    try:
        cases = list(ET.parse(xml).getroot().iter("testcase"))
    except (OSError, ET.ParseError):
        return None
    bad = [c for c in cases if c.find("failure") is not None or c.find("error") is not None]
    skipped = sum(c.find("skipped") is not None for c in cases)
    return {"tests": len(cases), "passed": len(cases) - len(bad) - skipped, "skipped": skipped,
            "failed": [f"{c.get('classname')}::{c.get('name')}" for c in bad]}


def run_part(name: str, cmd: list[str], xml: Path | None, submit: Submit) -> dict:
    """Un trozo por la cola, repetido una vez si lo que falló pudo ser la cola y no el código."""
    pauses, ids, dur = 0, [], 0.0
    for attempt in range(TRIES):
        if xml is not None:
            xml.unlink(missing_ok=True)                  # que no se lea el de la vez anterior
        t0 = time.time()
        rc, job = submit(f"gate-{name}", cmd)
        dur += time.time() - t0
        counts = read_counts(xml) if xml is not None else None
        ended = job is not None and job.rc is not None \
            and job.state not in (CANCELLED, INTERRUPTED)
        ran = ended and (xml is None or bool(counts and counts["tests"]))
        status = INCOMPLETE if not ran else GREEN if rc == 0 and not (
            counts and counts["failed"]) else RED
        if job is not None:
            pauses, ids = pauses + job.pauses, [*ids, job.id]
        if status == GREEN or job is None or attempt == TRIES - 1 \
                or not (job.pauses or job.state == INTERRUPTED) or job.state == CANCELLED:
            break
    return {"name": name, "status": status, "rc": rc, "state": job.state if job else "perdido",
            "jobs": ids, "pauses": pauses, "dur_s": round(dur, 1), **(counts or {})}


# --- la corrida -------------------------------------------------------------------------------
def verdict(v: dict) -> dict:
    """Cierra el veredicto `v` a partir de sus trozos: estado, totales y motivo en llano."""
    ps = v["parts"]
    failed = [t for p in ps for t in p.get("failed", [])]
    bad = [p["name"] for p in ps if p["status"] == RED]
    half = [p["name"] for p in ps if p["status"] == INCOMPLETE]
    missing = v["expected"] - len(ps)
    why = ""
    if not v["files"]:
        why = "no hay pruebas que correr"
    elif v.get("code_changed"):
        why = "el código cambió durante la corrida"
    elif half:
        why = f"sin terminar: {', '.join(half)}"
    elif missing:
        why = f"faltaron {missing} trozos"
    v["status"] = RED if bad and not v.get("code_changed") else INCOMPLETE if why else GREEN
    v["failed"], v["why"] = failed, why
    for k in ("passed", "skipped", "pauses"):
        v[k] = sum(p.get(k, 0) for p in ps)
    v["dur_s"] = round(time.time() - v["at"], 1)
    bits = [f"GATE {v['status'].upper()}"]
    if bad:
        bits.append(f"falla {', '.join(failed[:3] or bad)}"
                    + (f" y {len(failed) - 3} más" if len(failed) > 3 else ""))
    if why:
        bits.append(why)
    bits += [f"{v['passed']} pasan, {len(failed)} fallan, {v['skipped']} omitidas",
             f"{v['dur_s'] / 60:.0f} min, {v['pauses']} pausas",
             f"commit {v['commit'][:7] or '?'}" + (" con cambios sin confirmar"
                                                   if v["dirty"] else "")]
    v["message"] = " · ".join(bits)
    return v


def _save(path: Path, d: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def run_gate(data_dir: Path, cwd: Path, submit: Submit, parts: int = PARTS,
             python: str | None = None) -> dict:
    """Corre el gate entero y devuelve su veredicto, que deja en disco tras cada trozo y, al
    final, firmado. `ident.Unresolved` si no hay Python del proyecto (no encola nada)."""
    data_dir, cwd = Path(data_dir).resolve(), Path(cwd).resolve()
    py = python or ident.resolve_cmd(["python"], cwd)[0]
    out, at = data_dir / "jobs" / "gate", time.time()
    run = time.strftime("%Y%m%d-%H%M%S", time.gmtime(at))
    out.mkdir(parents=True, exist_ok=True)
    for old in sorted(out.glob("2*"))[:-KEEP_RUNS * (PARTS + 1)]:
        old.unlink(missing_ok=True)
    files, before = suite_files(cwd), fingerprint(cwd)
    todo: list[tuple[str, list[str], Path | None]] = [
        ("ruff", [py, "-m", "ruff", "check", "eim", "tests"], None)]
    for n, chunk in enumerate(split(files, parts, cwd) if files else [], 1):
        xml = out / f"{run}-{n}.xml"
        todo.append((f"pruebas-{n}", [py, "-m", "pytest", "-q", f"--junitxml={xml}", *chunk], xml))
    v = {"version": 1, "run": run, "at": at, "cwd": str(cwd), "python": py,
         **ident.identity(cwd), "files": len(files), "expected": len(todo), "parts": []}
    try:
        for name, cmd, xml in todo:
            part = run_part(name, cmd, xml, submit)
            v["parts"].append(part)
            v["code_changed"] = fingerprint(cwd) != before
            _save(out / f"{run}.json", verdict(v))
            if part["state"] == CANCELLED or v["code_changed"]:   # cancelar un trozo, o seguir
                break                                   # con otro código, ya no da veredicto
    finally:
        _save(out / f"{run}.json", verdict(v))
        code = {k: v[k] for k in ("commit", "branch", "tree", "dirty")}
        cmd = [py, "-m", "eim.operation.jobs", "gate", "--cwd", str(cwd), "--parts", str(parts)]
        V.save(data_dir, V.of_gate(v, code, ident.machine(data_dir), cmd, EXIT[v["status"]]))
    return v


# --- la corrida programada (orquestador) ------------------------------------------------------
def publish(data_dir: Path, v: dict | None) -> None:
    """Deja el resultado donde lo comprueba el orquestador y cierra la pasada en su diario."""
    ok = v is not None and v["status"] == GREEN
    msg = v["message"] if v is not None else "GATE INCOMPLETO · se interrumpió"
    _save(Path(data_dir) / RESULT, {
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": "ok" if ok else "error",
        "message": msg, "run": v["run"] if v else "", "commit": v["commit"] if v else ""})
    J.mark(data_dir, ENTRY_ID, "end", "ok" if ok else "fail", msg)


def scheduled(data_dir: Path, gate: Callable[[], dict]) -> int:
    from eim.operation.watchdog import instance_lock
    if (lock := instance_lock(Path(data_dir) / "jobs" / "gate.lock")) is None:
        print("Ya hay un gate programado en marcha.", file=sys.stderr)
        return 0
    v = None
    try:
        J.mark(data_dir, ENTRY_ID, "start")
        v = gate()
        if v.get("code_changed"):              # entró un cambio a mitad: se prueba el nuevo
            v = gate()
    finally:
        publish(data_dir, v)
        lock.close()
    return EXIT[v["status"]]


def drill(data_dir: Path) -> dict:
    """Un gate rojo de mentira, juzgado por el orquestador con su código normal y sumado a su
    foto: se ve en el mapa y en el icono. La pasada siguiente (≤ 5 min) lo quita."""
    from eim.operation import orchestrator as orc
    from eim.operation.orch_cli import show_drill
    from eim.operation.orch_registry import BY_ID
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "v2" / "data"
        publish(data, {"status": RED, "message": "GATE ROJO · simulacro", "run": "simulacro",
                       "commit": ""})
        e = BY_ID[ENTRY_ID]
        machine = "simulacro" if e.host == "todos" else e.host
        st = orc.evaluate(data, data.parent, machine, J.now_ms(), (e,))
    item = dict(st["items"][0], id="simulacro_gate", simulacro=True,
                name="Simulacro: " + st["items"][0]["name"])
    return {**item, "shown": show_drill(Path(data_dir), item)}


# --- consola ----------------------------------------------------------------------------------
def add_arguments(p) -> None:
    p.add_argument("--cwd", default=".", help="carpeta v2/ que se prueba (p. ej. un worktree)")
    p.add_argument("--parts", type=int, default=PARTS, help="trozos de las pruebas")
    p.add_argument("--scheduled", action="store_true",
                   help="la corrida nocturna: anota inicio, fin y veredicto en el orquestador")
    p.add_argument("--drill", action="store_true", help="simulacro de un gate rojo en el mapa")


def run_cli(a) -> int:
    from eim.operation import jobs
    data, cwd = Path(a.data_dir), Path(a.cwd)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if a.drill:
        got = drill(data)
        print(f"{got['name']}: {got['level']}, {got['reason_es']}"
              + ("" if got["shown"] else " (sin pasada del orquestador a la que sumarlo)"))
        return 0 if got["shown"] else 1

    def gate() -> dict:
        v = run_gate(data, cwd, lambda name, cmd: jobs.submit_once(data, name, cmd, cwd), a.parts)
        print(v["message"])
        print(f"Veredicto firmado: {data.resolve() / V.DIR / ('gate-' + v['run'] + '.json')}")
        return v
    try:
        return scheduled(data, gate) if a.scheduled else EXIT[gate()["status"]]
    except ident.Unresolved as e:
        print(f"GATE NO ENCOLADO · {e}")
        return REJECTED
