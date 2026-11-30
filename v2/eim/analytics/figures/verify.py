"""Re-derivación comprobable (T218): recorre el inventario, recalcula e informa de los desvíos.

Para cada cifra, según su estado:

- `rederivable` → corre su receta con los datos del disco: **coincide** (dentro de su tolerancia)
  o **desvío**.
- `vivo` → lee la auditoría más reciente y mira si la condición que sostenía la decisión **se
  mantiene** o **ya no se mantiene** (eso no reabre nada: es una ◆ para el usuario).
- `con_coste` → comprueba que el informe que dejó su comando dice lo mismo que el inventario
  (**registro coincide** / **registro con desvío**). Rehacerla entera se programa aparte.
- `sin_fuente` / `artefacto` → no se recalcula: **no citable**.

Si los datos no están en este equipo sale **sin datos aquí** (no es un desvío). Si el inventario
dice que viven en ESTE equipo y no están, sale **datos perdidos**: si no se recuperan, la cifra
pasa a «sin fuente». Ligero (lee parquet y JSON, segundos); con los servicios en marcha, mejor
`python -m eim.operation.priority run batch -- python -m eim.analytics.figures verify`.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from eim.analytics.figures import (
    COSTLY,
    LIVE,
    REDERIVABLE,
    RULE,
    STATUS_TEXT,
    UNCITABLE,
    V2,
)
from eim.analytics.figures import inventory as I
from eim.analytics.figures import recipes as R

BAD = ("desvio", "registro_desvio", "no_se_mantiene", "datos_perdidos")
STATE_TEXT = {
    "coincide": "coincide", "desvio": "**DESVÍO**", "registro_coincide": "registro coincide",
    "registro_desvio": "**registro con DESVÍO**", "se_mantiene": "condición se mantiene",
    "no_se_mantiene": "**condición ya NO se mantiene** (◆, no reabre nada sola)",
    "vigilada": "recalculada (sin condición)", "sin_datos": "sin datos aquí",
    "datos_perdidos": "**DATOS PERDIDOS** en su equipo", "no_citable": "no citable",
    "solo_comando": "re-derivable solo con su comando (con coste)",
}
_OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b,
        ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}


def _same(a, b, tol: float) -> bool:
    if isinstance(a, int | float) and isinstance(b, int | float) and not isinstance(a, bool):
        return abs(float(a) - float(b)) <= tol + 1e-12
    return a == b


def _null_text(f: dict, stamps: dict | None) -> str:
    mid = (f.get("null") or {}).get("t216")
    if not mid:
        return (f.get("null") or {}).get("how", "sin nulidad")
    if stamps is None:
        return f"`{mid}`: registro de nulidades no consultado"
    st = stamps.get(mid)
    return f"`{mid}`: {st['text']}" if st else f"`{mid}`: **sin nulidad** (no está en el registro)"


def _missing_needs(f: dict, v2: Path, machine: str | None) -> list[str]:
    if f.get("machine") not in (machine, "cualquiera"):
        return []
    return [p for p in f.get("needs") or [] if not (Path(v2) / p).exists()]


def verify_one(f: dict, *, v2: Path, today: str, machine: str | None = None,
               loader: R.Loader | None = None, stamps: dict | None = None) -> dict:
    st = f["status"]
    rec = {"status": st, "value_declared": f.get("value"), "null": _null_text(f, stamps)}
    if st in UNCITABLE:
        return rec | {"state": "no_citable", "note": STATUS_TEXT[st]}
    r = f.get("recipe")
    if r is None:
        return rec | {"state": "solo_comando", "note": f.get("cost", "")}
    try:
        if r["kind"] == "gate_sign":
            got = R.gate_sign(r, loader or R.store_loader(Path(v2) / "data"))
        elif r["kind"] == "audit":
            got = R.audit(r, v2, today)
        else:
            got = R.report(r, v2)
    except R.Unavailable as e:
        lost = _missing_needs(f, v2, machine)
        if lost:
            return rec | {"state": "datos_perdidos", "note": f"{e}; faltan {', '.join(lost)}"}
        return rec | {"state": "sin_datos", "note": str(e)}
    rec |= {"value": got["value"], "as_of": got.get("as_of"), "source": got.get("source")}
    if got.get("detail"):
        rec["detail"] = got["detail"]
    if st == LIVE:
        if got.get("stale"):
            return rec | {"state": "sin_datos", "note": got["stale"]}
        c = f.get("condition")
        if not c:
            return rec | {"state": "vigilada"}
        ref = got.get("ref") if "ref_pointer" in c else c["ref"]
        ok = _OPS[c["op"]](float(got["value"]), float(ref))
        return rec | {"state": "se_mantiene" if ok else "no_se_mantiene", "ref": ref,
                      "note": c.get("text", "")}
    same = _same(got["value"], f.get("value"), float(f.get("tolerance", 0)))
    if st == COSTLY:
        return rec | {"state": "registro_coincide" if same else "registro_desvio",
                      "note": f.get("cost", "")}
    assert st == REDERIVABLE
    return rec | {"state": "coincide" if same else "desvio"}


def nulls_stamps(v2: Path) -> dict | None:
    """El sello de T216 de cada medida registrada (la corrida más reciente del disco)."""
    try:
        from eim.analytics.audit import nullity
    except ImportError:
        return None
    try:
        return nullity.measure_stamps(nullity.load(Path(v2) / "reports" / "nulls"))
    except Exception:                       # noqa: BLE001 — sin registro, la cifra lo dice
        return None


def run(inv: dict, *, v2: Path = V2, today: str, machine: str | None = None,
        only: set[str] | None = None, loader: R.Loader | None = None,
        stamps: dict | None = None) -> dict:
    figs = {f["id"]: verify_one(f, v2=v2, today=today, machine=machine, loader=loader,
                                stamps=stamps)
            for f in I.figures(inv) if only is None or f["id"] in only}
    return assemble(figs, today, machine)


def assemble(figs: dict[str, dict], today: str, machine: str | None) -> dict:
    """El resultado de una verificación a partir de los registros de cada cifra."""
    states = Counter(r["state"] for r in figs.values())
    return {"date": today, "machine": machine, "rule": RULE, "figures": figs,
            "summary": dict(sorted(states.items())),
            "bad": sorted(k for k, r in figs.items() if r["state"] in BAD)}


def _v(x) -> str:
    if isinstance(x, float):
        return f"{x:.4g}".replace(".", ",")
    return "—" if x is None else str(x)


def markdown(res: dict, inv: dict) -> str:
    figs = I.by_id(inv)
    L = [f"# Re-derivación de las cifras — {res['date']}", "",
         f"**Modo: SIMULADO.** `python -m eim.analytics.figures verify` (T218) en el equipo "
         f"`{res.get('machine') or '?'}`. Inventario: `v2/reports/cifras/inventario.json` "
         "(índice en `PLAN/CIFRAS.md`).", "", f"> {res['rule']}", "",
         "Resumen: " + " · ".join(f"{STATE_TEXT.get(k, k)}: {n}"
                                  for k, n in res["summary"].items()), "",
         "| Cifra | Tarea | Estado | Declarada | Recalculada | Resultado | Nulidad (T216) | Nota |",
         "|---|---|---|---|---|---|---|---|"]
    for fid, r in res["figures"].items():
        f = figs.get(fid, {})
        note = (r.get("note") or "").replace("|", "/")
        if r.get("source"):
            note = f"{r['source']}" + (f" ({r['as_of']})" if r.get("as_of") else "") + (
                f"; {note}" if note else "")
        L.append(f"| `{fid}` | {f.get('task', '')} | {STATUS_TEXT.get(r['status'], '')} "
                 f"| {_v(r.get('value_declared'))} | {_v(r.get('value'))} "
                 f"| {STATE_TEXT.get(r['state'], r['state'])} | {r['null']} | {note} |")
    bad = res.get("bad") or []
    L += ["", f"Desvíos: {len(bad)} ({', '.join(bad) or 'ninguno'}). Un desvío **no reabre** "
              "ninguna decisión: se lleva al usuario como dato (◆) y, si toca entradas o la "
              "puerta, reabriría T139 y contaría en Holm (T49)."]
    return "\n".join(L) + "\n"


def save(res: dict, inv: dict, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"verificacion_{res['date']}.json"
    p.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    p.with_suffix(".md").write_text(markdown(res, inv), encoding="utf-8")
    return p
