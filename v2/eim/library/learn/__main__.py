"""Consola del ciclo de aprendizaje de la biblioteca (T232), desde `v2/`:

    python -m eim.library.learn traces    [--ledger LIBRO | --api URL]
    python -m eim.library.learn remeasure [--ledger LIBRO | --api URL] [--stem NOMBRE]
                                          [--no-write] [--inicial]
    python -m eim.library.learn research
    python -m eim.library.learn status

`LIBRO` = CSV de `/v2/paper/ledger.csv` o el Parquet de la experiencia compartida
(`data/share_repo/view/<equipo>/<foto>/paper_ledger.parquet`). Fuera de la API no hay almacén de
pronósticos: M3 sale «no disponible». Lo normal es que las tres tareas corran solas en la API.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path

from eim.data import library_learn as LL
from eim.data.library_digital import DigitalPaths, load_kb
from eim.library.learn import loop


def _ledger(a: argparse.Namespace) -> list[dict]:
    if a.ledger:
        return LL.read_ledger_file(Path(a.ledger))
    import csv

    import httpx
    r = httpx.get(f"{a.api}/v2/paper/ledger.csv", timeout=120)
    r.raise_for_status()
    return [LL._coerce(x) for x in csv.DictReader(io.StringIO(r.text))]


def _stamps() -> dict:
    from eim.analytics.audit import nullity
    return nullity.measure_stamps(nullity.load(nullity.DIR))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.library.learn")
    ap.add_argument("cmd", choices=["traces", "remeasure", "research", "status"])
    ap.add_argument("--ledger")
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    ap.add_argument("--stem")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--inicial", action="store_true",
                    help="lectura descriptiva: escribe el informe sin hacer ni consumir miradas")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    dp, lp, now = DigitalPaths.from_env(), LL.LearnPaths.from_env(), int(time.time() * 1000)
    if a.cmd == "status":
        print(json.dumps({"state": LL.load_state(lp), "open": LL.open_decisions(lp)},
                         ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "research":
        from eim.data.library_digital import Http
        doc = loop.research_pass(dp, lp, now, Http(), log=print)
        print(f"{len(doc['hypotheses'])} hipótesis · INFORME: {doc['paths']['md']}")
        return 0
    from eim.paper.universe import result_rows
    rows = _ledger(a)
    counted = [dict(r) for r in result_rows(rows)]
    kb = load_kb()
    if a.cmd == "traces":
        print(json.dumps(loop.traces_pass(counted, kb, dp, lp, now, LL.kb_fingerprint()),
                         ensure_ascii=False))
        return 0
    doc = loop.remeasure_pass(counted, rows, dp, lp, _stamps(), now, stem=a.stem, kb=kb,
                              write=not a.no_write, looks=not a.inicial)
    print(doc["line"])
    if doc.get("paths"):
        print(f"INFORME: {doc['paths']['md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
