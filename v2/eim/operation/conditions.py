"""Comprobaciones de los condicionantes (T203): cuándo uno de PLAN/CONDICIONANTES.md se cumple solo.

Un condicionante puede llevar en su quinta columna («Comprobación») una comprobación de solo
lectura. La primera vez que pasa se da por **cumplido para siempre** (`data/operation/
conditions.json`), sale del Vigía y deja su línea en la bitácora automática
(`data/operation/conditions_log.jsonl`) hasta que `python -m eim.operation.roadmap plegar` lo
pase a CONDICIONANTES.md y BITACORA.md en una rama. Formas (varias separadas por « ; », todas
deben pasar):

    http /v2/RUTA                     la API local responde 2xx
    http /v2/RUTA CAMPO OP VALOR      y su JSON cumple: CAMPO con puntos (a.b.c), OP uno de
                                      == != >= <= > <, VALOR un literal JSON ("" null true 40 "x")
    archivo PATRÓN                    hay un archivo (glob relativo a v2/), nuevo desde la fecha
    cuenta PATRÓN OP N                cuántos archivos casan con el patrón
    python -m eim.MÓDULO [args…]      el código de salida es 0

Se evalúa solo en su equipo (`cualquiera`: en los dos) y, si la columna «Fecha» es una fecha, a
partir de ese día (00:00 UTC). Nada sale del bucle local ni se escribe fuera de `data/`. Lo que
comprueba el otro equipo llega por el espejo del orquestador (`orch_mirror`, `peers.json`).
"""

from __future__ import annotations

import glob
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from eim.operation.deploy_manifest import ManifestError, _safe_rel

STORE = "operation/conditions.json"          # relativo a data/ (lo lee también build_roadmap.py)
LOG = "operation/conditions_log.jsonl"       # bitácora automática, solo adición
PEERS = "operation/orchestrator/peers.json"  # lo que trae el espejo del orquestador
ANY = ("cualquiera", "todos")
OPS = ("==", "!=", ">=", "<=", ">", "<")
# Estados de un condicionante en una pasada
DONE, PENDING, SCHEDULED, ELSEWHERE, MANUAL, BROKEN = (
    "cumplido", "pendiente", "programado", "otro equipo", "sin comprobación",
    "comprobación mal escrita")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_OP = r"\s*(==|!=|>=|<=|>|<)\s*"
_HTTP = re.compile(r"^http\s+(/v2/\S*)(?:\s+([A-Za-z_][\w.]*)" + _OP + r"(.+))?$")
_FILE = re.compile(r"^archivo\s+(\S+)$")
_COUNT = re.compile(r"^cuenta\s+(\S+)" + _OP + r"(\d+)$")
_PY = re.compile(r"^python\s+(-m\s+eim\.\S+.*)$")
_MISSING = object()


class CheckError(ValueError):
    """Comprobación mal escrita: el condicionante no se puede evaluar."""


@dataclass(frozen=True)
class Check:
    kind: str                                # http | archivo | cuenta | python
    path: str = ""                           # ruta de la API o patrón de archivos
    field: str = ""
    op: str = ""
    value: object = None
    args: tuple[str, ...] = ()


def _safe(pattern: str) -> str:
    try:
        return _safe_rel(pattern)
    except ManifestError as exc:
        raise CheckError(str(exc)) from exc


def parse_one(text: str) -> Check:
    t = " ".join(text.replace("`", "").split())
    if m := _HTTP.match(t):
        path, field, op, raw = m.groups()
        if not field:
            return Check("http", path)
        try:
            value = json.loads(raw)
        except ValueError as exc:
            raise CheckError(f"«{raw}» no es un valor JSON (texto entre comillas: \"…\")") from exc
        return Check("http", path, field, op, value)
    if m := _FILE.match(t):
        return Check("archivo", _safe(m.group(1)))
    if m := _COUNT.match(t):
        return Check("cuenta", _safe(m.group(1)), op=m.group(2), value=int(m.group(3)))
    if m := _PY.match(t):
        return Check("python", args=tuple(m.group(1).split()))
    raise CheckError(f"«{t}»: se admite http /v2/…, archivo, cuenta o python -m eim.…")


def parse(text: str) -> tuple[Check, ...]:
    if not (parts := [p for p in text.split(";") if p.strip()]):
        raise CheckError("comprobación vacía")
    return tuple(parse_one(p) for p in parts)


# --- el equipo (las pruebas lo sustituyen) ------------------------------------------------------
class Env:
    """Lo que leen las comprobaciones: la API local, los archivos de `v2/` y `python -m eim.…`."""

    def __init__(self, root: Path, port: int = 8000, timeout_s: float = 10.0):
        self.root, self.port, self.timeout_s = Path(root), port, timeout_s

    def get(self, path: str) -> tuple[int | None, object, str]:
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_s) as r:   # noqa: S310 (bucle local)
                body, status = r.read(4_000_000), r.status
        except urllib.error.HTTPError as exc:
            return exc.code, None, f"HTTP {exc.code}"
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            return None, None, f"sin respuesta ({exc})"
        try:
            return status, json.loads(body), f"HTTP {status}"
        except ValueError:
            return status, None, f"HTTP {status} (sin JSON)"

    def files(self, pattern: str) -> list[Path]:
        return [Path(p) for p in glob.glob(str(self.root / pattern)) if Path(p).is_file()]

    def python(self, args: tuple[str, ...], timeout_s: int = 120) -> tuple[bool, str]:
        from eim.operation.deploy_steps import _run
        rc, out = _run([sys.executable, *args], self.root, timeout_s)
        return rc == 0, f"rc {rc}" + (f": {out[-200:]}" if rc else "")


def _dig(data: object, field: str) -> object:
    for part in field.split("."):
        if not isinstance(data, dict) or part not in data:
            return _MISSING
        data = data[part]
    return data


def compare(got: object, op: str, want: object) -> bool:
    if op == "==":
        return got == want
    if op == "!=":
        return got != want
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (got, want)):
        return False
    return {">=": got >= want, "<=": got <= want, ">": got > want, "<": got < want}[op]


def run_check(c: Check, env: Env, since_ms: int | None) -> tuple[bool | None, str]:
    """(pasa, texto). None = hoy no se puede saber (la API no responde): no es un fallo."""
    if c.kind == "http":
        code, data, text = env.get(c.path)
        if code is None:
            return None, f"GET {c.path}: {text}"
        if not 200 <= code < 300 or not c.field:
            return 200 <= code < 300, f"GET {c.path}: {text}"
        got = _dig(data, c.field)
        if got is _MISSING:
            return False, f"GET {c.path}: sin «{c.field}»"
        shown = json.dumps(got, ensure_ascii=False)[:80]
        return compare(got, c.op, c.value), f"{c.field} = {shown}"
    if c.kind == "archivo":
        found = [p for p in env.files(c.path)
                 if since_ms is None or p.stat().st_mtime * 1000 >= since_ms]
        if not found:
            return False, f"ningún {c.path}" + (f" desde {iso(since_ms)[:10]}" if since_ms else "")
        newest = max(found, key=lambda p: p.stat().st_mtime)
        return True, f"{newest.relative_to(env.root).as_posix()}"
    if c.kind == "cuenta":
        n = len(env.files(c.path))
        return compare(n, c.op, c.value), f"{n} archivos {c.path}"
    return env.python(c.args)


# --- una pasada ---------------------------------------------------------------------------------
def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def due_ms(when: str) -> int | None:
    """La columna «Fecha» como instante (00:00 UTC); None si no es una fecha («ya», texto)."""
    w = (when or "").strip()
    return int(datetime.fromisoformat(w).replace(tzinfo=UTC).timestamp() * 1000) \
        if _DATE.match(w) else None


def evaluate(rows: dict[str, list[dict]], role: str, env: Env, now_ms: int,
             fulfilled: dict[str, dict]) -> list[dict]:
    """Estado de cada condicionante. Los que pasan ahora salen con `new` y su `detail`."""
    out = []
    for task, conds in rows.items():
        for c in conds:
            item = {"task": task, "machine": c["machine"], "text": c["text"], "when": c["when"],
                    "check": c.get("check", ""), "key": c.get("key", ""), "state": MANUAL,
                    "detail": "", "new": False}
            out.append(item)
            if not item["check"]:
                continue
            try:
                checks = parse(item["check"])
            except CheckError as exc:
                item.update(state=BROKEN, detail=str(exc))
                continue
            if item["key"] in fulfilled:
                rec = fulfilled[item["key"]]
                item.update(state=DONE,
                            detail=f"el {rec.get('at', '')[:10]} en {rec.get('by', '')}")
                continue
            if item["machine"] not in (*ANY, role):
                item["state"] = ELSEWHERE
                continue
            due = due_ms(item["when"])
            if due is not None and now_ms < due:
                item["state"] = SCHEDULED
                continue
            item.update(_judge(checks, env, due))
    return out


def _judge(checks: tuple[Check, ...], env: Env, since_ms: int | None) -> dict:
    seen = []
    for c in checks:
        try:
            ok, text = run_check(c, env, since_ms)
        except Exception as exc:              # noqa: BLE001 — una comprobación rota no calla a las demás
            ok, text = False, f"{type(exc).__name__}: {exc}"
        seen.append(text)
        if ok is not True:
            return {"state": PENDING, "detail": "; ".join(seen)[:300]}
    return {"state": DONE, "new": True, "detail": "; ".join(seen)[:300]}


# --- lo que queda escrito -----------------------------------------------------------------------
def read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _records(data_dir: Path, field: str) -> dict[str, dict]:
    got = read_json(Path(data_dir) / STORE).get(field)
    return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}


def local_fulfilled(data_dir: Path) -> dict[str, dict]:
    """Lo comprobado cumplido en este equipo (lo publica el espejo del orquestador)."""
    return _records(data_dir, "fulfilled")


def read_hidden(data_dir: Path) -> dict[str, dict]:
    """Lo cumplido aquí o en el otro equipo: lo que la hoja de ruta ya no muestra."""
    return _records(data_dir, "hidden")


def peers_fulfilled(data_dir: Path) -> dict[str, dict]:
    """Lo que comprobó cumplido el otro equipo, según la última foto que trajo el espejo."""
    out: dict[str, dict] = {}
    for peer in (read_json(Path(data_dir) / PEERS).get("peers") or {}).values():
        got = peer.get("conditions") if isinstance(peer, dict) else None
        for k, v in (got.items() if isinstance(got, dict) else ()):
            if isinstance(v, dict) and (k not in out or v.get("at", "") < out[k].get("at", "")):
                out[k] = v
    return out


def record(item: dict, machine: str, now_ms: int) -> dict:
    return {"task": item["task"], "machine": item["machine"], "text": item["text"],
            "check": item["check"], "at": iso(now_ms), "by": machine, "detail": item["detail"]}


def save(data_dir: Path, fulfilled: dict[str, dict], hidden: dict[str, dict], now_ms: int,
         new: list[dict]) -> None:
    """Guarda lo cumplido (de aquí y lo que se oculta) y anota lo nuevo en la bitácora."""
    p = Path(data_dir) / STORE
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"version": 1, "at": iso(now_ms), "fulfilled": fulfilled,
                               "hidden": hidden}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    if new:
        with (Path(data_dir) / LOG).open("a", encoding="utf-8") as fh:
            for rec in new:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_log(data_dir: Path) -> list[dict]:
    try:
        lines = (Path(data_dir) / LOG).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [d for d in map(_loads, lines) if isinstance(d, dict)]


def _loads(line: str) -> object:
    try:
        return json.loads(line)
    except ValueError:
        return None
