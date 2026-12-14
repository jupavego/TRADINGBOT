"""Veredicto firmado de cada trabajo de la cola y de cada gate (T217).

Cada trabajo deja `data/jobs/verdict/<id>.json`, y cada gate por trozos `gate-<corrida>.json`, con
lo necesario para saber **qué se probó, dónde y qué salió**: commit, rama, huella del código
(`tree`, `jobs_ident.py`), equipo, orden, intérprete, rc, recuento de `pytest` (leído de su
salida), duración, pausas y el motivo del final. Va firmado con HMAC-SHA256 y una clave de esta
carpeta de datos (`data/jobs/verdict.key`, se crea sola y no sale del equipo): uno editado a mano
o copiado de otro equipo no pasa `read`.

**El «gate verde» es un veredicto `kind: gate` en verde con la huella del código que se va a
fusionar** (`jobs_close.py`): ni un código de salida ni una línea de consola, que se pierden por
el camino (el 2026-11-26 una sesión vio 0 con el trabajo `fallido` rc=1).

- **verde:** terminó con rc 0 y, si era `pytest`, corrió pruebas y ninguna falló.
- **rojo:** terminó y dijo que algo falla (pruebas, errores de colección, `ruff`, rc ≠ 0).
- **incompleto:** no dice nada del código: interrumpido, cancelado, no arrancó, `pytest` sin
  resumen (p. ej. `No module named pytest`) o sin pruebas, o el código cambió mientras corría.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
from pathlib import Path

from eim.operation.jobs_store import CANCELLED, INTERRUPTED, Job

GREEN, RED, INCOMPLETE = "verde", "rojo", "incompleto"
DIR, KEY = Path("jobs") / "verdict", Path("jobs") / "verdict.key"
KEEP_DAYS, TAIL_BYTES = 90, 64_000
_COUNT = re.compile(r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed|deselected)\b")
_TIMED = re.compile(r"\bin \d+(?:\.\d+)?s\b")


def iso(t: float | None) -> str | None:
    return None if t is None else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


# --- qué dijo el trabajo ----------------------------------------------------------------------
def is_pytest(cmd: list[str]) -> bool:
    return Path(cmd[0]).stem.lower() == "pytest" or any(
        a == "-m" and b == "pytest" for a, b in zip(cmd, cmd[1:], strict=False))


def pytest_counts(text: str) -> dict | None:
    """Recuento de la última línea de resumen de pytest (`4899 passed, 36 skipped in 1400.12s`);
    None si no la hay: no consta que corriera."""
    for line in reversed(text.splitlines()):
        if not _TIMED.search(line):
            continue
        found = _COUNT.findall(line)
        if not found and "no tests ran" not in line:
            continue
        n = {("errors" if w.startswith("error") else w): int(k) for k, w in found}
        return {"passed": n.get("passed", 0), "failed": n.get("failed", 0),
                "errors": n.get("errors", 0), "skipped": n.get("skipped", 0),
                "xfailed": n.get("xfailed", 0), "xpassed": n.get("xpassed", 0),
                "summary": line.strip(" =")[:200]}
    return None


def last_line(text: str) -> str:
    return next((ln.strip() for ln in reversed(text.splitlines()) if ln.strip()), "")[:200]


def judge(job: Job, text: str, changed: bool) -> tuple[str, str, dict | None]:
    """(estado, motivo del final, recuento de pytest) de un trabajo terminado."""
    tests = pytest_counts(text) if is_pytest(job.cmd) else None
    if job.state == CANCELLED:
        return INCOMPLETE, "cancelado" + (f": {job.note}" if job.note else ""), tests
    if job.state == INTERRUPTED:
        return INCOMPLETE, "interrumpido: " + (job.note or "sin causa anotada"), tests
    if job.rc is None:
        return INCOMPLETE, job.note or f"{job.state} sin código de salida", tests
    if changed:
        return INCOMPLETE, f"rc {job.rc}, pero el código cambió mientras corría", tests
    if is_pytest(job.cmd):
        if tests is None:
            return INCOMPLETE, (f"rc {job.rc} sin resumen de pytest: no consta que corriera "
                                f"ninguna prueba ({last_line(text) or 'sin salida'})"), tests
        if tests["failed"] or tests["errors"]:
            return RED, f"{tests['failed']} fallan, {tests['errors']} errores", tests
        if not tests["passed"]:
            return INCOMPLETE, "pytest no corrió ninguna prueba", tests
    if job.rc != 0:
        return RED, f"terminó con rc {job.rc} ({last_line(text) or 'sin salida'})", tests
    return GREEN, "terminó con rc 0" + (f": {tests['summary']}" if tests else ""), tests


def of_job(job: Job, text: str, ident: dict, changed: bool, where: dict, log: Path) -> dict:
    status, why, tests = judge(job, text, changed)
    dur = None if job.started is None else round((job.ended or time.time()) - job.started, 1)
    return {"version": 1, "kind": "job", "id": job.id, "name": job.name, "status": status,
            "why": why, "state": job.state, "rc": job.rc, "cmd": list(job.cmd), "cwd": job.cwd,
            "python": job.cmd[0], **ident, "code_changed": changed, **where, "tests": tests,
            "created": iso(job.created), "started": iso(job.started), "ended": iso(job.ended),
            "dur_s": dur, "pauses": job.pauses, "paused_s": round(job.paused_s, 1),
            "log": str(log), "at": iso(time.time())}


def of_gate(v: dict, ident: dict, where: dict, cmd: list[str], rc: int) -> dict:
    """El veredicto firmado de una corrida del gate por trozos (`jobs_gate.run_gate`)."""
    failed = v.get("failed", [])
    return {"version": 1, "kind": "gate", "id": f"gate-{v['run']}", "name": "gate",
            "status": v["status"], "why": v.get("why") or v.get("message", ""), "state": "",
            "rc": rc, "cmd": cmd, "cwd": v["cwd"], "python": v["python"], **ident,
            "code_changed": bool(v.get("code_changed")), **where,
            "tests": {"passed": v.get("passed", 0), "failed": len(failed), "errors": 0,
                      "skipped": v.get("skipped", 0), "failing": failed[:50]},
            "parts": [{"name": p["name"], "status": p["status"], "rc": p.get("rc"),
                       "jobs": p.get("jobs", [])} for p in v["parts"]],
            "expected": v.get("expected"), "files": v.get("files"), "message": v.get("message"),
            "created": iso(v["at"]), "started": iso(v["at"]), "ended": iso(time.time()),
            "dur_s": v.get("dur_s"), "pauses": v.get("pauses", 0), "at": iso(time.time())}


# --- firma y disco ----------------------------------------------------------------------------
def _key(data_dir: Path) -> bytes:
    path = Path(data_dir) / KEY
    for _ in range(50):
        try:
            raw = path.read_text(encoding="utf-8").strip()
            if len(raw) == 64:
                return bytes.fromhex(raw)
        except FileNotFoundError:
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with path.open("x", encoding="utf-8") as f:
                    f.write(secrets.token_hex(32))
            except FileExistsError:
                pass
            continue
        except (OSError, ValueError):
            pass
        time.sleep(0.02)                     # otro proceso la está escribiendo
    raise OSError(f"clave de veredictos ilegible: {path}")


def _body(v: dict) -> bytes:
    return json.dumps({k: x for k, x in v.items() if k != "sig"}, sort_keys=True,
                      ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign(data_dir: Path, v: dict) -> dict:
    return {**v, "sig": hmac.new(_key(data_dir), _body(v), hashlib.sha256).hexdigest()}


def save(data_dir: Path, v: dict) -> Path:
    """Firma `v` y lo deja en `data/jobs/verdict/<id>.json` (escritura atómica)."""
    path = Path(data_dir) / DIR / f"{v['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sign(data_dir, v), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return path


def check(data_dir: Path, v: dict) -> bool:
    """¿Lo firmó la cola de esta carpeta de datos, y nadie lo tocó después?"""
    try:
        good = hmac.new(_key(data_dir), _body(v), hashlib.sha256).hexdigest()
    except OSError:
        return False
    return hmac.compare_digest(good, str(v.get("sig", "")))


def read(data_dir: Path, path: Path) -> dict | None:
    """El veredicto de `path` con `valid` (firma buena); None si no se puede leer."""
    try:
        v = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {**v, "valid": check(data_dir, v)} if isinstance(v, dict) else None


def get(data_dir: Path, vid: str) -> dict | None:
    return read(data_dir, Path(data_dir) / DIR / f"{vid}.json")


def all_verdicts(data_dir: Path, kind: str | None = None) -> list[dict]:
    """Veredictos de la carpeta, del más reciente al más viejo."""
    folder = Path(data_dir) / DIR
    out = [v for f in (folder.glob("*.json") if folder.exists() else [])
           if (v := read(data_dir, f)) is not None and (kind is None or v.get("kind") == kind)]
    return sorted(out, key=lambda v: (v.get("ended") or v.get("at") or "", v.get("id", "")),
                  reverse=True)


def prune(data_dir: Path, now_s: float, keep_days: int = KEEP_DAYS) -> int:
    folder, cut, n = Path(data_dir) / DIR, now_s - keep_days * 86400, 0
    for f in folder.glob("*.json") if folder.exists() else []:
        if f.stat().st_mtime < cut:
            f.unlink(missing_ok=True)
            n += 1
    return n


def read_tail(path: Path, size: int = TAIL_BYTES) -> str:
    try:
        with Path(path).open("rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - size))
            return f.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def echo(text: str) -> None:
    """A stdout, sin reventar con una salida en cp1252 (redirigida): el trabajo ya terminó."""
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"), flush=True)


def line(v: dict | None, path: Path | None = None) -> str:
    """Una línea para la consola: estado, rc, pruebas, motivo y dónde está el veredicto."""
    if v is None:
        return "VEREDICTO: ninguno (el trabajo no dejó veredicto; no cuenta como verde)"
    t = v.get("tests") or {}
    tests = (f" · {t.get('passed', 0)} pasan, {t.get('failed', 0)} fallan, "
             f"{t.get('skipped', 0)} omitidas" if t else "")
    sig = "" if v.get("valid", True) else " · FIRMA NO VÁLIDA"
    where = f" -> {path}" if path else ""
    return (f"VEREDICTO {v['status'].upper()} · {v['name']} · rc={v['rc']}{tests} · "
            f"{v['why']}{sig}{where}")
