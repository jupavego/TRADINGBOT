"""El inventario de cifras (T218): lectura, validación y antigüedad. Puro salvo `load`/`verifications`.

`v2/reports/cifras/inventario.json` tiene dos listas:

- `decisions`: cada decisión vinculante de §0 de la skill `eim-auditoria` (tema, decisión, tarea,
  fecha y quién la sostiene). Todas las sostiene la ◆ del usuario; las cifras son su respaldo, y
  una decisión sin cifra re-derivable sigue vigente igual.
- `figures`: cada cifra que sostiene una o varias decisiones, con valor, unidad, fecha, commit,
  comando exacto, datos, equipo, nulidad (T216), estado y, si `verify` puede recalcularla, su
  receta (`recipes.py`).

`problems()` dice lo que falta en una declaración (lo exige la prueba del inventario), y `stale()`
qué cifras llevan más de `STALE_DAYS` sin re-derivarse (lo lee `eim.continuity check`).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path

from eim.analytics.figures import (
    ARTIFACT,
    COSTLY,
    DIR,
    INVENTORY,
    LIVE,
    NO_SOURCE,
    REDERIVABLE,
    STALE_DAYS,
    STATUSES,
    UNCITABLE,
)

RECIPE_KINDS = ("report", "audit", "gate_sign")
CONDITION_OPS = ("<", "<=", ">", ">=")
MACHINES = ("juanpablo-cpu", "laptop", "cualquiera")
#: Estados de la verificación que cuentan como re-derivación (la cifra se volvió a calcular).
REDERIVED_STATES = ("coincide", "se_mantiene", "no_se_mantiene", "vigilada")
_ID = re.compile(r"^[a-z0-9][a-z0-9_]*$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SHA = re.compile(r"^[0-9a-f]{7,40}$")
#: Commits por resolver al aplicar la entrega (`git:<ruta>` = primer commit que la añadió;
#: `main@<ISO>` = `main` en ese instante). En el inventario fusionado no queda ninguno.
_PENDING = re.compile(r"^(git:.+|main@\d{4}-\d{2}-\d{2}T[\d:]+Z)$")


def load(path: Path = INVENTORY) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def figures(inv: dict) -> list[dict]:
    return list(inv.get("figures") or [])


def decisions(inv: dict) -> list[dict]:
    return list(inv.get("decisions") or [])


def by_id(inv: dict) -> dict[str, dict]:
    return {f["id"]: f for f in figures(inv)}


def figures_of(inv: dict, did: str) -> list[dict]:
    """Las cifras que sostienen una decisión, en el orden del inventario."""
    return [f for f in figures(inv) if did in (f.get("decisions") or [])]


def citable(f: dict) -> bool:
    """¿Puede citarse para cerrar una tarea o mantener una decisión? (Además pide nulidad: T216.)"""
    return f.get("status") not in UNCITABLE


def _d(s: str | None) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def _recipe_problems(fid: str, r: dict | None, status: str) -> list[str]:
    if r is None:
        return ([f"{fid}: estado {status} sin receta que `verify` pueda correr"]
                if status in (REDERIVABLE, LIVE) else [])
    kind = r.get("kind")
    if kind not in RECIPE_KINDS:
        return [f"{fid}: receta de tipo desconocido {kind!r} (valen {', '.join(RECIPE_KINDS)})"]
    out = []
    if kind == "report" and not (r.get("path") and (r.get("pointer") or r.get("count"))):
        out.append(f"{fid}: receta `report` sin `path` o sin `pointer`/`count`")
    if kind == "audit" and not r.get("pointer"):
        out.append(f"{fid}: receta `audit` sin `pointer`")
    if kind == "gate_sign":
        for k in ("timeframe", "field", "start", "end"):
            if not r.get(k):
                out.append(f"{fid}: receta `gate_sign` sin `{k}`")
    if status == REDERIVABLE and kind == "report":
        out.append(f"{fid}: releer un informe no es re-derivar: con `report` el estado es "
                   f"{COSTLY} (se comprueba el registro)")
    return out


def _figure_problems(f: dict, dec_ids: set[str], fig_ids: dict[str, dict],
                     allow_pending: bool = False) -> list[str]:
    fid = f.get("id", "?")
    st = f.get("status")
    out = []
    if not _ID.match(str(fid)):
        out.append(f"{fid}: id inválido (minúsculas, dígitos y «_»)")
    if st not in STATUSES:
        return out + [f"{fid}: estado {st!r} desconocido (valen {', '.join(STATUSES)})"]
    for k in ("task", "label", "unit", "data", "source"):
        if not str(f.get(k) or "").strip():
            out.append(f"{fid}: falta `{k}`")
    if "value" not in f:
        out.append(f"{fid}: falta `value`")
    if not _DATE.match(str(f.get("date") or "")) or _d(f.get("date")) is None:
        out.append(f"{fid}: `date` debe ser AAAA-MM-DD")
    if f.get("rederived") and _d(f["rederived"]) is None:
        out.append(f"{fid}: `rederived` debe ser AAAA-MM-DD")
    if f.get("machine") not in MACHINES:
        out.append(f"{fid}: `machine` debe ser uno de {', '.join(MACHINES)}")
    decs = f.get("decisions") or []
    if not decs:
        out.append(f"{fid}: no sostiene ninguna decisión (¿qué hace en el inventario?)")
    out += [f"{fid}: decisión desconocida {d!r}" for d in decs if d not in dec_ids]
    nul = f.get("null")
    if not isinstance(nul, dict) or not str(nul.get("how") or "").strip() or "t216" not in nul:
        out.append(f"{fid}: `null` debe decir `t216` (id del registro o null) y `how`")
    if st in (REDERIVABLE, COSTLY, LIVE):
        for k in ("command", "commit"):
            if not str(f.get(k) or "").strip():
                out.append(f"{fid}: falta `{k}` (sin él, el estado es {NO_SOURCE})")
    c = str(f.get("commit") or "")
    if c and not _SHA.match(c) and not (allow_pending and _PENDING.match(c)):
        out.append(f"{fid}: `commit` debe ser un hash de git (dice {c!r})")
    if st == COSTLY and not str(f.get("cost") or "").strip():
        out.append(f"{fid}: {COSTLY} sin `cost` (qué hace falta para rehacerla)")
    if st == LIVE and f.get("condition") is not None:
        c = f["condition"]
        if c.get("op") not in CONDITION_OPS or ("ref" not in c and "ref_pointer" not in c):
            out.append(f"{fid}: `condition` necesita `op` ({', '.join(CONDITION_OPS)}) y "
                       "`ref` o `ref_pointer`")
    if st == ARTIFACT:
        a = f.get("artifact") or {}
        if _d(a.get("detected")) is None:
            out.append(f"{fid}: artefacto sin fecha de detección (`artifact.detected`)")
        if not a.get("links"):
            out.append(f"{fid}: artefacto sin enlaces (`artifact.links`)")
        sup = fig_ids.get(a.get("superseded_by") or "")
        if sup is None:
            out.append(f"{fid}: artefacto sin `artifact.superseded_by` que exista")
        elif not citable(sup):
            out.append(f"{fid}: su versión buena {sup['id']} tampoco es citable")
    if st in (REDERIVABLE, LIVE, COSTLY):
        out += _recipe_problems(fid, f.get("recipe"), st)
    tol = f.get("tolerance", 0)
    if not isinstance(tol, int | float) or tol < 0:
        out.append(f"{fid}: `tolerance` debe ser un número ≥ 0")
    return out


def problems(inv: dict, null_ids: Iterable[str] | None = None,
             allow_pending: bool = False) -> list[str]:
    """Todo lo que falta o no cuadra en el inventario; vacío si está completo."""
    out = []
    decs, figs = decisions(inv), figures(inv)
    dec_ids = [d.get("id") for d in decs]
    fig_list = [f.get("id") for f in figs]
    out += [f"decisión repetida: {i}" for i in sorted({i for i in dec_ids if dec_ids.count(i) > 1})]
    out += [f"cifra repetida: {i}" for i in sorted({i for i in fig_list if fig_list.count(i) > 1})]
    for d in decs:
        for k in ("id", "topic", "decision", "task", "held_by", "where"):
            if not str(d.get(k) or "").strip():
                out.append(f"decisión {d.get('id', '?')}: falta `{k}`")
    fig_ids = {f.get("id"): f for f in figs}
    for f in figs:
        out += _figure_problems(f, set(dec_ids), fig_ids, allow_pending)
    if null_ids is not None:
        known = set(null_ids)
        out += [f"{f['id']}: nulidad {f['null']['t216']!r} no está en el registro de T216"
                for f in figs if isinstance(f.get("null"), dict) and f["null"].get("t216")
                and f["null"]["t216"] not in known]
    return out


def verifications(folder: Path = DIR) -> list[dict]:
    """Las verificaciones guardadas (`verificacion_<fecha>.json`), de la más vieja a la más nueva."""
    out = []
    for p in sorted(Path(folder).glob("verificacion_*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def last_rederived(f: dict, verifs: Iterable[dict] = ()) -> date | None:
    """La última fecha en que la cifra se volvió a calcular de verdad.

    Cuenta la fecha del inventario (`rederived` si se rehízo con coste, si no `date`) y cada
    verificación que la recalculó (`REDERIVED_STATES`, con la fecha de los datos que usó). Releer
    el informe que dejó un banco («registro») **no** es re-derivar y no cuenta.
    """
    best = _d(f.get("rederived")) or _d(f.get("date"))
    for v in verifs:
        rec = (v.get("figures") or {}).get(f["id"]) or {}
        if rec.get("state") in REDERIVED_STATES:
            got = _d(rec.get("as_of")) or _d(v.get("date"))
            if got and (best is None or got > best):
                best = got
    return best


def stale(inv: dict, verifs: Iterable[dict], today: date,
          days: int = STALE_DAYS) -> list[dict]:
    """Cifras citables de una decisión que llevan más de `days` días sin re-derivarse."""
    verifs = list(verifs)
    out = []
    for f in figures(inv):
        if not citable(f):
            continue
        last = last_rederived(f, verifs)
        age = (today - last).days if last else None
        if age is None or age > days:
            out.append({"id": f["id"], "task": f["task"], "status": f["status"],
                        "decisions": f.get("decisions") or [], "last": str(last or "nunca"),
                        "age_days": age})
    return out
