"""E/S del ciclo de aprendizaje de la biblioteca (T232): rutas, estado, resúmenes y avisos ◆.

Todo lo que escribe es de solo adición o vive en `data/` (ignorada por git): el estado de las
tareas (`state.json`), una línea por pasada de las trazas (`trazas.jsonl`), los avisos ◆
(`decisiones.jsonl`) y las hipótesis de la investigación mensual. Los informes de re-medición e
investigación van a `reports/literature/` con su fecha en el nombre (archivo nuevo, nunca uno
versionado). Lee también el libro fijo exportado (CSV o Parquet) para la consola sin API.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

from eim.data.library_digital import CARDS, CATALOG

REPORTS = Path("reports/literature")


@dataclass(frozen=True)
class LearnPaths:
    root: Path                     # data/library/learning
    reports: Path = REPORTS

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> LearnPaths:
        env = dict(os.environ if env is None else env)
        return cls(Path(env.get("EIM_DATA_DIR", "data")) / "library" / "learning")

    @property
    def state(self) -> Path:
        return self.root / "state.json"

    @property
    def runs(self) -> Path:
        return self.root / "trazas.jsonl"

    @property
    def decisions(self) -> Path:
        return self.root / "decisiones.jsonl"

    def research(self, day: str) -> Path:
        return self.root / f"investigacion_{day}.json"


def _append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def load_state(p: LearnPaths) -> dict:
    try:
        d = json.loads(p.state.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(p: LearnPaths, state: dict) -> None:
    p.root.mkdir(parents=True, exist_ok=True)
    tmp = p.state.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p.state)


def append_run(p: LearnPaths, row: dict) -> None:
    """Una línea por pasada de las trazas (la sonda `jsonl_at` del orquestador la lee)."""
    _append(p.runs, row)


def append_decisions(p: LearnPaths, items: list[dict]) -> int:
    """Añade los avisos ◆ nuevos (por `key`); nunca reescribe. Devuelve cuántos añadió."""
    seen = {d.get("key") for d in read_jsonl(p.decisions)}
    new = [d for d in items if d.get("key") and d["key"] not in seen]
    for d in new:
        _append(p.decisions, d)
    return len(new)


def open_decisions(p: LearnPaths) -> list[dict]:
    """Avisos sin cerrar: una línea `{"key": …, "closed": …}` posterior cierra el suyo."""
    rows = read_jsonl(p.decisions)
    closed = {d["key"] for d in rows if d.get("closed")}
    return [d for d in rows if not d.get("closed") and d.get("key") not in closed]


def write_report(p: LearnPaths, stem: str, doc: dict, md: str) -> dict[str, str]:
    p.reports.mkdir(parents=True, exist_ok=True)
    js, mdp = p.reports / f"{stem}.json", p.reports / f"{stem}.md"
    js.write_text(json.dumps(doc, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    mdp.write_text(md, encoding="utf-8")
    return {"json": str(js), "md": str(mdp)}


def latest_report(folder: Path = REPORTS, prefix: str = "aprende_") -> dict:
    """El informe de re-medición más reciente por su instante (`at`), no por el nombre: el mismo
    día puede haber una lectura inicial (`_inicial`) y la de la tarea, y «_» ordena tras «.»."""
    best: dict = {}
    for f in Path(folder).glob(f"{prefix}*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and int(d.get("at") or 0) >= int(best.get("at") or 0):
            best = d
    return best


def kb_fingerprint(paths: tuple[Path, ...] = (CATALOG, CARDS)) -> str:
    """Huella corta de la base de conocimiento versionada (catálogo y fichas)."""
    h = hashlib.sha256()
    for f in paths:
        try:
            h.update(f.read_bytes().replace(b"\r\n", b"\n"))
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:12]


_NUM = {"side", "opened_t", "fill_t", "exit_t", "recorded_ms"}
_FLOAT = {"r", "pnl_usdt", "weight", "fill", "exit_price", "sl", "tp", "net_frac"}


def _coerce(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if v in ("", None):
            out[k] = None
        elif k in _NUM:
            out[k] = int(float(v))
        elif k in _FLOAT:
            out[k] = float(v)
        elif k == "retro":
            out[k] = str(v).lower() in ("true", "1")
        else:
            out[k] = v
    return out


def read_ledger_file(path: Path) -> list[dict]:
    """Libro fijo exportado: CSV de `/v2/paper/ledger.csv` o Parquet de la experiencia compartida
    (`data/share_repo/view/<equipo>/<foto>/paper_ledger.parquet`)."""
    path = Path(path)
    if path.suffix == ".parquet":
        import duckdb

        con = duckdb.connect()
        cur = con.execute("SELECT * FROM read_parquet(?)", [str(path)])
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
        con.close()
        return [_coerce({k: v for k, v in r.items() if k != "payload"}) for r in rows]
    with path.open(encoding="utf-8", newline="") as fh:
        return [_coerce(r) for r in csv.DictReader(fh)]
