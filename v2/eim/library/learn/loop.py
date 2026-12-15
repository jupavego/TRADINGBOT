"""Las tres tareas del ciclo de aprendizaje (T232): horario y pasadas.

- **Trazas** (cada día 00:20 UTC): la cadena operación → diagnóstico → estrategia → literatura →
  resultado de cada operación cerrada nueva del universo oficial, en `trace.jsonl` (solo adición,
  idempotente por `ledger_id`), y una línea por pasada en `data/library/learning/trazas.jsonl`.
  Si alguna operación que cuenta queda sin traza, la pasada falla.
- **Re-medición** (cada lunes 02:00 UTC, antes de la auditoría): `report.remeasure`.
- **Investigación** (cada mes, día 1 05:00 UTC): `research` sin `--full`; las posturas nuevas
  son hipótesis en `data/` y **no** entran en `cards.json` (pre-registro §4).

Lo usan el gancho de la API (`eim/api/library_learn.py`) y la consola (`__main__.py`).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta

from eim.data import library_learn as LL
from eim.data.library_digital import DigitalPaths, append_traces
from eim.library.digital.consensus import KnowledgeBase
from eim.library.digital.learning import evaluate
from eim.library.learn import report as R

TASKS = {"traces": ("lib_trazas", "daily", "00:20"), "remeasure": ("lib_remedicion", "weekly",
                                                                    "02:00"),
         "research": ("lib_investigacion", "monthly", "05:00")}


def slot(kind: str, at: str, now_ms: int) -> int:
    """La última hora programada ≤ ahora (ms): diaria, semanal (lunes) o mensual (día 1)."""
    now = datetime.fromtimestamp(now_ms / 1000, tz=UTC)
    h, m = (int(x) for x in at.split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if kind == "daily":
        if t > now:
            t -= timedelta(days=1)
    elif kind == "weekly":
        t -= timedelta(days=now.weekday())
        if t > now:
            t -= timedelta(days=7)
    else:
        t = t.replace(day=1)
        if t > now:
            t = (t - timedelta(days=1)).replace(day=1)
    return int(t.timestamp() * 1000)


def due(state: Mapping, task: str, now_ms: int) -> bool:
    _, kind, at = TASKS[task]
    last = int(((state.get(task) or {}).get("last_ms")) or 0)
    return last < slot(kind, at, now_ms)


def stance_map(traces: list[dict]) -> dict[str, int]:
    return {str(t["ledger_id"]): int((t.get("literatura") or {}).get("stance") or 0)
            for t in traces if t.get("ledger_id")}


def traces_pass(counted: list[dict], kb: KnowledgeBase, dpaths: DigitalPaths,
                lpaths: LL.LearnPaths, now_ms: int, kb_print: str) -> dict:
    """Registra las trazas nuevas y comprueba el efecto (toda operación que cuenta, trazada)."""
    rows = [r for r in counted if r.get("r") is not None]
    traced = {str(t.get("ledger_id")) for t in LL.read_jsonl(dpaths.trace)}
    new_rows = [r for r in rows if str(r.get("ledger_id")) not in traced]
    res = evaluate(new_rows, kb) if new_rows else {"traces": []}
    added = append_traces(dpaths, [{**t, "at": now_ms, "kb": kb_print} for t in res["traces"]])
    traced = {str(t.get("ledger_id")) for t in LL.read_jsonl(dpaths.trace)}
    missing = sorted(str(r.get("ledger_id")) for r in rows
                     if str(r.get("ledger_id")) not in traced)
    day_ago = now_ms - 86_400_000
    summary = {"at": now_ms, "state": "bien" if not missing else "FALLO", "added": added,
               "closes_24h": sum(1 for r in rows if int(r.get("exit_t") or 0) >= day_ago),
               "counted": len(rows), "traced": len(traced), "missing": len(missing),
               "kb": kb_print}
    if missing:
        raise RuntimeError(f"{len(missing)} operaciones que cuentan siguen sin traza "
                           f"(p. ej. {missing[0]})")
    LL.append_run(lpaths, summary)
    return summary


def remeasure_pass(counted: list[dict], ledger: list[dict], dpaths: DigitalPaths,
                   lpaths: LL.LearnPaths, stamps: Mapping[str, dict], now_ms: int,
                   tilt_rows: list | None = None, tilt_cfg=None, stem: str | None = None,
                   kb: KnowledgeBase | None = None, write: bool = True,
                   looks: bool = True) -> dict:
    """Informe `aprende_<fecha>` con M1–M3 (si `write`). Avisos ◆ y miradas solo con `write` y
    `looks`; con `looks=False` (lectura inicial) todo es descriptivo y nada se consume."""
    traces = LL.read_jsonl(dpaths.trace)
    stance = stance_map(traces)
    missing = [r for r in counted if str(r.get("ledger_id")) not in stance and r.get("r")
               is not None]
    if missing and kb is not None:      # sin traza todavía: la misma función con la base vigente
        stance |= stance_map(evaluate(missing, kb)["traces"])
    state = LL.load_state(lpaths)
    doc, decisions, new_state = R.remeasure(
        counted, ledger, stance, tilt_rows, tilt_cfg, stamps, state, now_ms,
        kb_prints=[t.get("kb") for t in traces if t.get("kb")], allow_looks=write and looks)
    if write:
        doc["paths"] = LL.write_report(lpaths, stem or f"aprende_{doc['date']}", doc,
                                       R.markdown(doc))
    if write and looks:
        doc["decisions_added"] = LL.append_decisions(lpaths, decisions)
        LL.save_state(lpaths, {**LL.load_state(lpaths), "looks": new_state["looks"]})
    return doc


def research_pass(dpaths: DigitalPaths, lpaths: LL.LearnPaths, now_ms: int,
                  http=None, log: Callable[[str], None] = lambda _m: None) -> dict:
    """Pasada mensual sin `--full`: compara lo leído con las fichas versionadas y deja las posturas
    nuevas como hipótesis (nunca reescribe `cards.json`)."""
    from eim.data.library_digital import load_cards, load_catalog
    from eim.data.library_research import research

    day = datetime.fromtimestamp(now_ms / 1000, tz=UTC).strftime("%Y-%m-%d")
    base = load_cards()
    cards = research(load_catalog(), dpaths, http, full=False, log=log)
    hyp = []
    for rid, c in sorted(cards.items()):
        old = base.get(rid)
        new_st = sorted(set(c.stances_verified) - set(old.stances_verified if old else []))
        new_cc = sorted(set(c.concepts) - set(old.concepts if old else []))
        if new_st or new_cc:
            hyp.append({"ref": rid, "coverage": c.coverage, "new_stances": new_st,
                        "new_concepts": new_cc})
    doc = {"mode": "SIMULADO", "task": "T232", "date": day, "at": now_ms, "read": len(cards),
           "coverage": {k: sum(1 for c in cards.values() if c.coverage == k)
                        for k in ("texto_completo", "resumen", "metadatos")},
           "hypotheses": hyp,
           "note": "Hipótesis: no entran en la base de conocimiento ni en la postura de M1; "
                   "pasarlas a `cards.json` es un commit propio."}
    lpaths.root.mkdir(parents=True, exist_ok=True)
    lpaths.research(day).write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    md = [f"# Investigación mensual de la biblioteca digital — {day} (T232)", "",
          f"Obras leídas: {doc['read']} ({doc['coverage']}). Sin `--full`. {doc['note']}", ""]
    md += [f"- `{h['ref']}` ({h['coverage']}): posturas nuevas {h['new_stances'] or '—'}; "
           f"conceptos nuevos {h['new_concepts'] or '—'}" for h in hyp] or [
        "Ninguna postura ni concepto nuevo respecto de las fichas versionadas."]
    doc["paths"] = LL.write_report(lpaths, f"investigacion_{day}", doc, "\n".join(md) + "\n")
    return doc
