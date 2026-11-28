"""La nulidad junto a cada cifra del informe (T216). Puro, salvo `load`.

Lee la última corrida del registro (`reports/nulls/nulidad_<fecha>.json`, de `python -m
eim.analytics.nulls`; con fecha en el nombre, como la auditoría, para que correrlo en la carpeta
principal no ensucie un archivo versionado) y sella cada cifra que decide algo con su estado:

- **pasa**: su nulidad se corrió, no dio más falsos positivos que su nivel más su tolerancia y
  la medida no ha cambiado desde entonces (huella del código). Solo esta puede sostener una
  decisión.
- **no pasa** · **caducada** (la medida cambió desde su corrida) · **sin corrida** · **sin
  nulidad** (la medida no está en el registro): las cuatro salen como «sin nulidad» y, por la
  regla escrita en `registry.RULE`, no sostienen una decisión ni cierran una tarea.
"""

from __future__ import annotations

import json
from pathlib import Path

DIR = Path("reports/nulls")
USABLE = "pasa"


def latest(folder: Path = DIR) -> Path | None:
    """La corrida más reciente de una carpeta (`nulidad_AAAA-MM-DD.json`), o ninguna."""
    files = sorted(Path(folder).glob("nulidad_*.json"))
    return files[-1] if files else None


def load(path: Path = DIR) -> dict:
    """Una corrida: la de `path` si es un archivo, o la más reciente si es una carpeta."""
    p = latest(Path(path)) if Path(path).is_dir() else Path(path)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p else {}
    except (OSError, ValueError):
        return {}


def _reg():
    from eim.analytics.nulls import registry  # perezoso: el registro importa la auditoría

    return registry


def measure_stamps(results: dict | None) -> dict[str, dict]:
    """El sello de cada medida registrada, con la corrida dada (o ninguna)."""
    reg, recs = _reg(), (results or {}).get("measures") or {}
    out = {}
    for m in reg.REGISTRY:
        rec = recs.get(m.id)
        st = {"measure": m.id, "task": m.task, "null": m.null, "level": m.level,
              "fix": m.fix, "date": (rec or {}).get("date")}
        if not rec:
            st |= {"state": "sin corrida",
                   "text": "**sin nulidad**: sin corrida (`python -m eim.analytics.nulls`)"}
        elif rec.get("sha") != reg.source_sha(m):
            st |= {"state": "caducada",
                   "text": f"**sin nulidad**: la medida cambió desde su corrida del {rec['date']}"}
        else:
            r = rec["result"]
            head = f"{m.null} · {r['hits']}/{r['reps']} falsos positivos ({r['rate']:.1%})"
            if r["passed"]:
                st |= {"state": USABLE, "text": f"{head}, admisibles ≤ {r['max_hits']} · "
                                                f"pasada {rec['date']}"}
            else:
                st |= {"state": "no pasa", "text": f"**sin nulidad**: no la pasa ({head} "
                                                   f"frente a {m.level:.1%}; → {m.fix or m.task})"}
        st["usable"] = st["state"] == USABLE
        out[m.id] = st
    return out


def for_opp(oid: str, stamps: dict[str, dict]) -> dict:
    m = _reg().for_opp(oid)
    if m is None or m.id not in stamps:
        return {"measure": None, "state": "sin nulidad", "usable": False,
                "text": "**sin nulidad**"}
    return stamps[m.id]


def block(results: dict | None, opps: list[dict]) -> dict:
    """Sella las oportunidades (en su sitio) y devuelve el resumen que guarda el informe."""
    stamps = measure_stamps(results)
    for o in opps:
        o["nullity"] = for_opp(o["id"], stamps)
    return {"generated_at": (results or {}).get("generated_at"), "rule": _reg().RULE,
            "measures": stamps,
            "opps_without": sorted(o["id"] for o in opps if not o["nullity"]["usable"])}


def text(audit: dict, mid: str) -> str:
    return (((audit.get("nulls") or {}).get("measures") or {}).get(mid) or {}).get(
        "text", "**sin nulidad**")


def lines(audit: dict) -> list[str]:
    """§7 del informe: el registro, su estado y la regla."""
    n = audit.get("nulls") or {}
    ms = n.get("measures") or {}
    out = ["", "## 7. Nulidad de las medidas (T216)", "",
           f"> {n.get('rule', '')}", "",
           f"Corrida del registro: {n.get('generated_at') or 'ninguna'} "
           "(`python -m eim.analytics.nulls`, detalle en `reports/nulls/nulidad_<fecha>.md`).",
           "",
           "| Medida | Tarea | Nulidad | Nivel | Estado |", "|---|---|---|---|---|"]
    out += [f"| `{mid}` | {s['task']} | {s['null']} | {s['level']:.1%} | {s['text']} |"
            for mid, s in ms.items()]
    wo = n.get("opps_without") or []
    out += ["", f"Oportunidades de §2 sin nulidad pasada: {len(wo)} "
                f"({', '.join(wo) or 'ninguna'}). Se informan; no sostienen una decisión."]
    return out


def console(audit: dict) -> str:
    n = audit.get("nulls") or {}
    ms = (n.get("measures") or {}).values()
    ok = [s for s in ms if s["usable"]]
    bad = [f"{s['measure']} ({s['state']})" for s in ms if not s["usable"]]
    return (f"NULIDAD: {len(ok)} de {len(ok) + len(bad)} medidas pasan"
            + (f" (corrida {n['generated_at']})" if n.get("generated_at") else "")
            + (f" · sin nulidad: {', '.join(bad)}" if bad else "")
            + f" · {len(n.get('opps_without') or [])} oportunidades sin nulidad")
