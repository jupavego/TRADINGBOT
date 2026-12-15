"""Consola de la auditoría periódica (T159). Ver `eim/analytics/audit/__init__.py`."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from eim.analytics.audit import compose_render, drift, nullity, render, sources
from eim.analytics.audit.build import build, composition


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eim.analytics.audit",
                                 description="Auditoría de rentabilidad y calibración (SIMULADO).")
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    ap.add_argument("--data-dir", default="data", type=Path)
    ap.add_argument("--out", default="reports/audit", type=Path)
    ap.add_argument("--ledger", type=Path, help="libro en CSV en vez de la API (sin variantes)")
    ap.add_argument("--sin-red", action="store_true", help="no consultar el funding público")
    ap.add_argument("--cantera", default="reports/nursery/latest.json", type=Path,
                    help="resumen de la cantera (T172)")
    ap.add_argument("--nulidad", default=nullity.DIR, type=Path,
                    help="corrida del registro de nulidades, o su carpeta (la más reciente; T216)")
    ap.add_argument("--biblioteca", default="reports/literature", type=Path,
                    help="carpeta de las re-mediciones de la biblioteca (T232)")
    ap.add_argument("--composicion", action="store_true",
                    help="solo la composición del libro y sus avisos (T219, el informe diario)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    now_ms = int(time.time() * 1000)
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    today = stamp[:10]
    variant_rows: dict[str, list[dict]] = {}
    try:
        if a.ledger:
            rows = sources.read_csv(a.ledger)
        else:
            rows = sources.fetch_csv(a.api, "/v2/paper/ledger.csv")
            for name in [] if a.composicion else sources.variants(a.api):
                variant_rows[name] = sources.fetch_csv(a.api, f"/v2/paper/variant/{name}/ledger.csv")
    except Exception as e:                  # noqa: BLE001 — se informa y se sale con código 2
        print(f"ERROR: no se pudo leer el libro ({e}). ¿API en marcha en {a.api}?")
        return 2
    # T219: la vista se lee una vez (puertas, fichas, `accounting`, posiciones) y la bitácora da
    # los rechazos de cada perfil; con `--ledger` no hay ni una ni otra y la comparación no se hace
    from eim.paper.universe import PROFILES
    view = {} if a.ledger else sources.paper_view(a.api)
    rej = None if a.ledger else sources.rejections(a.api, PROFILES, now_ms, drift.IDLE_DAYS)
    a.out.mkdir(parents=True, exist_ok=True)
    prev_comp = sources.previous_composition(a.out, today)
    if a.composicion:
        return daily(rows, now_ms, stamp, view, rej, prev_comp, a.out, a.data_dir)
    funding = ({s: None for s in ("BTCUSDT", "ETHUSDT")} if a.sin_red
               else sources.funding_apr(("BTCUSDT", "ETHUSDT"), now_ms))
    audit = build(rows, now_ms, stamp, variant_rows=variant_rows, funding=funding,
                  hft=sources.hft_quality(a.data_dir),
                  calibration={} if a.ledger else sources.calibration(a.api),
                  calibration_4h={} if a.ledger else sources.calibration(a.api, tf="4h"),
                  prev=sources.previous(a.out, today), nursery=sources.nursery(a.cantera),
                  gates=sources.gates(a.api, view=view),
                  candles=sources.candles(a.data_dir), nulls=nullity.load(a.nulidad),
                  literature=sources.literature(a.biblioteca), view=view, rejections=rej,
                  prev_composition=prev_comp)
    base = a.out / f"audit_{today}"
    audit["paths"] = {"json": str(base.with_suffix(".json")), "md": str(base.with_suffix(".md"))}
    base.with_suffix(".json").write_text(json.dumps(audit, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    base.with_suffix(".md").write_text(render.markdown(audit), encoding="utf-8")
    print(render.console(audit))
    return 0


ENTRY_ID = "composicion_diaria"           # su fila en el registro del orquestador (T205)


def daily(rows: list[dict], now_ms: int, stamp: str, view: dict, rej: dict | None,
          prev: dict | None, out: Path, data_dir: Path) -> int:
    """El informe diario de la composición (T219): `composicion_<fecha>.{json,md}`, sus avisos
    en la consola y su inicio y fin en el diario del orquestador. Un aviso no es un fallo: la
    pasada sale 0 y su nota dice cuántos avisos hubo y cuáles."""
    from eim.analytics.audit.kpis import official
    from eim.operation import orch_journal as J
    from eim.paper import utility_read as ur

    J.mark(data_dir, ENTRY_ID, "start", at_ms=now_ms)
    note = "la composición no se pudo escribir"
    ok = False
    try:
        c = composition(rows, now_ms, stamp, ur.icc_by_day(official(rows))["icc"], view, rej,
                        prev)
        base = out / f"composicion_{stamp[:10]}"
        c["paths"] = {"json": str(base.with_suffix(".json")), "md": str(base.with_suffix(".md"))}
        base.with_suffix(".json").write_text(json.dumps(c, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
        head = [f"# Composición del libro EIM — {stamp[:10]}", "",
                f"**Modo: SIMULADO.** Generado {stamp} por `python -m eim.analytics.audit "
                "--composicion` (T219, informe diario). Solo lectura: describe, no corrige.", ""]
        body = compose_render.bullet(c) + compose_render.lines(
            c, "## La composición del libro (T219)")
        base.with_suffix(".md").write_text("\n".join(head + body) + "\n", encoding="utf-8")
        print(f"COMPOSICIÓN DIARIA {stamp} · SIMULADO")
        print("\n".join(compose_render.console(c) + [f"INFORME: {c['paths']['md']}"]))
        al = c["alerts"]
        note = f"avisos: {len(al)} ({', '.join(x['id'] for x in al) or 'ninguno'})"
        ok = True
        return 0
    finally:
        J.mark(data_dir, ENTRY_ID, "end", "ok" if ok else "fail", note)


if __name__ == "__main__":
    raise SystemExit(main())
