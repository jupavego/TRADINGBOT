"""Corrida de las nulidades del registro (T216). Ver `eim/analytics/nulls/registry.py`.

    python -m eim.analytics.nulls [--reps N] [--solo id,id] [--out reports/nulls]

Escribe `reports/nulls/nulidad_<fecha>.{json,md}`: lo que lee la auditoría (la más reciente) para
sellar cada cifra con su nulidad y la fecha en que la pasó. Con `--solo` corre esas medidas y
conserva las demás de la corrida más reciente. Devuelve 1 si alguna medida no da lo que declara
(la que dice pasar y no pasa, o la declarada como fallida que ya pasa). Ligero (≈ 1 min, un proceso, < 200 MB), pero es CPU
sostenida: con los servicios en marcha, por la cola o con `eim.operation.priority run batch`.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from eim.analytics.audit.nullity import latest
from eim.analytics.nulls.registry import REGISTRY, RULE, run_all


def _pct(x: float) -> str:
    return f"{x:.1%}"


def markdown(res: dict) -> str:
    L = [f"# Nulidad de las medidas — {res['generated_at']}", "",
         "**Modo: SIMULADO.** Generado por `python -m eim.analytics.nulls` (T216). Cada medida se "
         "corre con su función real sobre datos sin señal; pasa si sus falsos positivos caben en "
         "el percentil 99 de una binomial con su nivel y sus repeticiones.", "", f"> {RULE}", "",
         "| Medida | Tarea | Nulidad | Nivel | Falsos positivos | Admisibles | Estado | Decide |",
         "|---|---|---|---|---|---|---|---|"]
    for mid, r in res["measures"].items():
        x = r["result"]
        state = ("pasa" if x["passed"] else f"**no pasa** → {r['fix'] or r['task']}")
        if not r["consistent"]:
            state += " · **distinto de lo declarado**"
        L.append(f"| `{mid}` {r['name']} | {r['task']} | {r['null']} | {_pct(r['level'])} "
                 f"| {x['hits']}/{x['reps']} ({_pct(x['rate'])}) | ≤ {x['max_hits']} "
                 f"| {state} | {r['decides']} |")
    L += ["", "**Mínimo detectable de cada medida**", ""]
    L += [f"- `{mid}`: {r['mdd']}" for mid, r in res["measures"].items()]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.analytics.nulls",
                                 description="Nulidad de las medidas registradas (T216).")
    ap.add_argument("--reps", type=int, help="repeticiones (por defecto, las de cada medida)")
    ap.add_argument("--solo", help="ids separados por comas")
    ap.add_argument("--out", default="reports/nulls", type=Path)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    only = set(a.solo.split(",")) if a.solo else None
    unknown = (only or set()) - {m.id for m in REGISTRY}
    if unknown:
        print(f"ERROR: medidas desconocidas: {', '.join(sorted(unknown))}")
        return 2
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    res = run_all(today, a.reps, only)
    path = a.out / f"nulidad_{today}.json"
    prev_path = latest(a.out) if a.out.is_dir() else None
    if only and prev_path is not None:
        prev = json.loads(prev_path.read_text(encoding="utf-8"))
        res["measures"] = {**prev.get("measures", {}), **res["measures"]}
    res["measures"] = {m.id: res["measures"][m.id] for m in REGISTRY if m.id in res["measures"]}
    a.out.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    path.with_suffix(".md").write_text(markdown(res), encoding="utf-8")
    bad = []
    for mid, r in res["measures"].items():
        x = r["result"]
        print(f"{mid:24} {r['null']:12} {x['hits']:4d}/{x['reps']:<4d} {_pct(x['rate']):>6} "
              f"≤ {x['max_hits']:<3d} {'pasa' if x['passed'] else 'NO PASA'}"
              + ("" if r["consistent"] else "  ← distinto de lo declarado"))
        if not r["consistent"]:
            bad.append(mid)
    print(f"INFORME: {path.with_suffix('.md')}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
