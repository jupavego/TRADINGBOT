"""Latido y resultado de los movimientos automáticos (T205): el diario y las sondas de solo lectura.

Diario `data/operation/orchestrator/runs.jsonl` (solo añadir): una línea por marca
`{"at": ms, "id": …, "phase": "start"|"end"|"retry"|"rollback", "result": "ok"|"fail", …}`.
Lo escriben los automatismos que se construyan (T197–T204), la retención de líderes y el propio
orquestador al reintentar. `mark` nunca lanza: un automatismo no se cae por no poder anotar.

Las sondas leen lo que los automatismos ya dejaban (registro de una línea por pasada, JSON con
`at`, JSONL de revisiones, el archivo más nuevo de un patrón) y lo convierten en un `Seen`:
cuándo terminó la última pasada y cómo salió.
"""

from __future__ import annotations

import contextlib
import glob
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

RUNS = "operation/orchestrator/runs.jsonl"
_ISO = re.compile(r"^(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?Z?)")
# Convención de los guiones: «<ISO> bien: …» / «<ISO> FALLO: …»; la copia externa cierra con
# «salida <código>».
_FAIL = re.compile(r"\bFALLO\b|^salida\s+-?[1-9]\d*\s*$")
_TAIL = 64 * 1024


@dataclass(frozen=True)
class Seen:
    at_ms: int                       # cuándo terminó (o empezó, si `running`)
    ok: bool
    text: str = ""
    running: bool = False            # hay un inicio sin fin


def now_ms() -> int:
    return int(time.time() * 1000)


def parse_ts(v) -> int | None:
    """ms UTC desde un número (s o ms) o un texto ISO; None si no se entiende."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v if v > 1e11 else v * 1000)
    m = _ISO.match(str(v).strip())
    if not m:
        return None
    s = m.group(1).replace(" ", "T").rstrip("Z")
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp() * 1000)


def _tail_lines(path: Path) -> list[str]:
    try:
        with path.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - _TAIL))
            raw = fh.read()
    except OSError:
        return []
    text = raw.decode("utf-8", errors="replace").lstrip("﻿")
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def _mtime_ms(path: Path) -> int | None:
    try:
        return int(path.stat().st_mtime * 1000)
    except OSError:
        return None


# --- diario -----------------------------------------------------------------------------------
def mark(data_dir: str | Path, id: str, phase: str, result: str = "ok", note: str = "",
         at_ms: int | None = None, **extra) -> bool:
    """Anota una marca. Devuelve False (sin lanzar) si no pudo."""
    row = {"at": at_ms if at_ms is not None else now_ms(), "id": id, "phase": phase,
           "result": result, "note": str(note)[:300], **extra}
    try:
        p = Path(data_dir) / RUNS
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except (OSError, TypeError, ValueError):
        return False


@contextlib.contextmanager
def journal_run(data_dir: str | Path, id: str):
    """`with journal_run(data, "x"):` anota inicio, y fin «ok» o «fail» (y relanza el error)."""
    mark(data_dir, id, "start")
    try:
        yield
    except BaseException as exc:
        mark(data_dir, id, "end", "fail", f"{type(exc).__name__}: {exc}")
        raise
    mark(data_dir, id, "end")


def read_marks(data_dir: str | Path, keep: int = 5000) -> dict[str, list[dict]]:
    """Marcas por automatismo, en orden de llegada (las últimas `keep`)."""
    out: dict[str, list[dict]] = {}
    for ln in _tail_lines(Path(data_dir) / RUNS)[-keep:]:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and isinstance(r.get("id"), str) and isinstance(r.get("at"), int):
            out.setdefault(r["id"], []).append(r)
    return out


def from_marks(marks: list[dict]) -> Seen | None:
    """Última pasada según el diario: un `start` sin `end` posterior = en curso."""
    last_end = next((m for m in reversed(marks) if m.get("phase") == "end"), None)
    last_start = next((m for m in reversed(marks) if m.get("phase") == "start"), None)
    if last_start and (last_end is None or last_start["at"] > last_end["at"]):
        return Seen(last_start["at"], True, str(last_start.get("note", "")), running=True)
    if last_end:
        return Seen(last_end["at"], last_end.get("result") == "ok", str(last_end.get("note", "")))
    return None


def count_since(marks: list[dict], phase: str, since_ms: int) -> int:
    return sum(1 for m in marks if m.get("phase") == phase and m["at"] >= since_ms)


# --- sondas -----------------------------------------------------------------------------------
def probe(kind: str, root: Path, rel: str) -> Seen | None:
    """Lee una sonda (`orch_registry.Probe`) bajo `root` (la carpeta v2/)."""
    if kind == "journal" or not rel:
        return None
    path = root / rel
    if kind == "log":
        lines = _tail_lines(path)
        if not lines:
            return None
        last = lines[-1]
        at = parse_ts(last) or _mtime_ms(path)
        body = last[len(m.group(1)):].strip() if (m := _ISO.match(last)) else last
        return Seen(at, not _FAIL.search(body), last[:200]) if at else None
    if kind == "json_at":
        try:
            d = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return None
        if not isinstance(d, dict):
            return None
        at = parse_ts(d.get("at")) or _mtime_ms(path)
        status = str(d.get("status", "ok"))
        return Seen(at, status != "error", str(d.get("message", status))[:200]) if at else None
    if kind == "jsonl_at":
        for ln in reversed(_tail_lines(path)):
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            at = parse_ts(d.get("at")) if isinstance(d, dict) else None
            if at:
                return Seen(at, True, str(d.get("state", ""))[:200])
        return None
    if kind == "newest":
        best = max((m for m in (_mtime_ms(Path(p)) for p in glob.glob(str(path))) if m),
                   default=None)
        return Seen(best, True, rel) if best else None
    return None


def latest(*seen: Seen | None) -> Seen | None:
    """La más reciente de varias lecturas (diario y sonda)."""
    got = [s for s in seen if s is not None]
    return max(got, key=lambda s: s.at_ms) if got else None
