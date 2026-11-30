"""Consola del inventario de cifras (T218). Ver `eim/analytics/figures/__init__.py`. Desde `v2/`:

    python -m eim.analytics.figures check            # formato del inventario (0 bien, 1 no)
    python -m eim.analytics.figures render [--check] # escribe PLAN/CIFRAS.md (o mira si está al día)
    python -m eim.analytics.figures verify [--solo id,id] [--sin-guardar] [--data-dir data]
    python -m eim.analytics.figures stale [--dias 92]

`verify` escribe `reports/cifras/verificacion_<fecha>.{json,md}` (con `--solo` conserva lo demás
de la verificación del mismo día) y sale con 1 si hay algún desvío, registro con desvío, condición
que ya no se mantiene o datos perdidos; 0 si no. Un desvío no reabre ninguna decisión.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

from eim.analytics.figures import DIR, INDEX, INVENTORY, STALE_DAYS, V2
from eim.analytics.figures import inventory as I
from eim.analytics.figures import render as RD
from eim.analytics.figures import verify as VF


def _machine(data_dir: Path) -> str | None:
    try:
        from eim.data.machine import clean

        raw = (data_dir / "machine_id").read_text(encoding="utf-8")
        mid = clean(raw)
    except (OSError, ImportError):
        return None
    return "juanpablo-cpu" if mid.startswith("juanpablo") else (
        "laptop" if mid.startswith("laptop") else mid)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.analytics.figures",
                                 description="Inventario de cifras re-derivables (T218).")
    ap.add_argument("--inventario", type=Path, default=INVENTORY)
    ap.add_argument("--raiz", type=Path, default=V2, help="carpeta `v2/` (rutas de las recetas)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="formato del inventario")
    r = sub.add_parser("render", help="PLAN/CIFRAS.md desde el inventario")
    r.add_argument("--check", action="store_true", help="solo comprobar que está al día")
    r.add_argument("--out", type=Path, default=INDEX)
    v = sub.add_parser("verify", help="recalcula lo que se puede e informa de los desvíos")
    v.add_argument("--solo", help="ids separados por comas")
    v.add_argument("--data-dir", type=Path, default=V2 / "data")
    v.add_argument("--out", type=Path, default=DIR)
    v.add_argument("--sin-guardar", action="store_true")
    s = sub.add_parser("stale", help="cifras de una decisión sin re-derivar hace más de N días")
    s.add_argument("--dias", type=int, default=STALE_DAYS)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    inv = I.load(a.inventario)

    if a.cmd == "check":
        probs = I.problems(inv)
        for p in probs:
            print("PROBLEMA:", p)
        print(f"{len(I.decisions(inv))} decisiones · {len(I.figures(inv))} cifras · "
              f"{len(probs)} problemas")
        return 1 if probs else 0
    if a.cmd == "render":
        text = RD.markdown(inv)
        cur = a.out.read_text(encoding="utf-8") if a.out.exists() else ""
        if a.check:
            same = cur.replace("\r\n", "\n") == text
            print(f"{a.out}: {'al día' if same else 'DESACTUALIZADO (corre render)'}")
            return 0 if same else 1
        a.out.write_text(text, encoding="utf-8")
        print(f"escrito {a.out}")
        return 0
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    if a.cmd == "stale":
        rows = I.stale(inv, I.verifications(a.inventario.parent), date.fromisoformat(today),
                       a.dias)
        for x in rows:
            print(f"{x['id']:32} {x['task']:6} {x['status']:12} última {x['last']} "
                  f"({x['age_days'] if x['age_days'] is not None else '—'} d)")
        print(f"{len(rows)} cifras sin re-derivar hace más de {a.dias} días")
        return 0
    only = set(a.solo.split(",")) if a.solo else None
    unknown = (only or set()) - set(I.by_id(inv))
    if unknown:
        print(f"ERROR: cifras desconocidas: {', '.join(sorted(unknown))}")
        return 2
    res = VF.run(inv, v2=a.raiz, today=today, machine=_machine(a.data_dir), only=only,
                 loader=VF.R.store_loader(a.data_dir), stamps=VF.nulls_stamps(a.raiz))
    prev = a.out / f"verificacion_{today}.json"
    if only and prev.exists():
        merged = {**json.loads(prev.read_text(encoding="utf-8")).get("figures", {}),
                  **res["figures"]}
        res = VF.assemble({k: merged[k] for k in I.by_id(inv) if k in merged}, today,
                          res["machine"])
    for fid, x in res["figures"].items():
        print(f"{fid:32} {VF.STATE_TEXT.get(x['state'], x['state']).replace('*', ''):40} "
              f"{VF._v(x.get('value_declared'))} → {VF._v(x.get('value'))}")
    print("RESUMEN: " + " · ".join(f"{k} {n}" for k, n in res["summary"].items()))
    if not a.sin_guardar:
        print(f"INFORME: {VF.save(res, inv, a.out).with_suffix('.md')}")
    return 1 if res["bad"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
