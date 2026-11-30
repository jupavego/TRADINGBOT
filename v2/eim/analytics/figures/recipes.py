"""Cómo vuelve a calcularse cada cifra (T218): tres recetas, cada una con su honestidad declarada.

- `gate_sign`: **re-deriva** de verdad. Lee las velas del disco (parquet, solo lectura, no compite
  con el servicio) en la ventana declarada y corre la misma función que publicó la cifra
  (`eim.analytics.audit.sides.gate_sign`), con la puerta **tal como era** al medirla (marco mayor y
  EMAs escritos en la receta, no los de `ExecParams` de hoy).
- `audit`: cifras **vivas** del libro y del entorno (bruto, funding, muestra efectiva…). Se
  re-derivan en cada auditoría semanal (`python -m eim.analytics.audit`); aquí se lee la más
  reciente del disco y se dice de qué fecha es.
- `report`: **no** re-deriva: lee el informe que dejó el comando caro (banco, backtest) y comprueba
  que el inventario dice lo mismo que ese registro. Por eso solo vale para el estado `con_coste`.

Todas devuelven `{"value", "as_of", "source"}` o lanzan `Unavailable` con el motivo (datos que no
están en este equipo, informe ausente…), que `verify` publica como «sin datos aquí».
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

TF_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
#: Una auditoría más vieja que esto no cuenta como «la más reciente» de una cifra viva.
AUDIT_MAX_AGE_DAYS = 14

Loader = Callable[[str, str, int, int], Sequence]


class Unavailable(Exception):
    """La cifra no se puede recalcular en este equipo ahora (no es un desvío)."""


def pointer(obj, path: str):
    """`a.b.0.c` dentro de un JSON; `…|len` devuelve la longitud. Falla con `Unavailable`."""
    want_len = path.endswith("|len")
    cur = obj
    for part in (path[:-4] if want_len else path).split("."):
        try:
            cur = cur[int(part)] if isinstance(cur, list) else cur[part]
        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise Unavailable(f"el campo `{path}` no está en el registro") from e
    return len(cur) if want_len else cur


def count(obj, spec: dict) -> int:
    """Cuántos elementos de la lista `at` tienen `field == equals`."""
    rows = pointer(obj, spec["at"])
    return sum(1 for r in rows if isinstance(r, dict) and r.get(spec["field"]) == spec["equals"])


def _ms(iso: str) -> int:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return int((d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp() * 1000)


def report(recipe: dict, v2: Path) -> dict:
    p = Path(v2) / recipe["path"]
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except OSError as e:
        raise Unavailable(f"el informe `{recipe['path']}` no está en este equipo") from e
    except ValueError as e:
        raise Unavailable(f"el informe `{recipe['path']}` no se puede leer: {e}") from e
    value = count(doc, recipe["count"]) if recipe.get("count") else pointer(doc, recipe["pointer"])
    return {"value": value, "as_of": None, "source": recipe["path"]}


def latest_audit(folder: Path) -> tuple[Path, dict]:
    files = sorted(Path(folder).glob("audit_*.json"))
    if not files:
        raise Unavailable(f"no hay auditorías en `{folder}` (`python -m eim.analytics.audit`)")
    try:
        return files[-1], json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Unavailable(f"la auditoría `{files[-1].name}` no se puede leer: {e}") from e


def audit(recipe: dict, v2: Path, today: str) -> dict:
    path, doc = latest_audit(Path(v2) / recipe.get("folder", "reports/audit"))
    as_of = str(doc.get("generated_at") or path.stem.removeprefix("audit_"))[:10]
    age = (datetime.fromisoformat(today) - datetime.fromisoformat(as_of)).days
    out = {"value": pointer(doc, recipe["pointer"]), "as_of": as_of,
           "source": f"reports/audit/{path.name}", "age_days": age}
    if recipe.get("ref_pointer"):
        out["ref"] = pointer(doc, recipe["ref_pointer"])
    if age > recipe.get("max_age_days", AUDIT_MAX_AGE_DAYS):
        out["stale"] = (f"la auditoría más reciente de este equipo es del {as_of} ({age} d): "
                        "no cuenta como re-derivación")
    return out


def store_loader(data_dir: Path) -> Loader:
    """Velas del almacén del disco (`eim.data.store.Store`), con `start <= t < end`."""
    def load(symbol: str, tf: str, start: int, end: int) -> Sequence:
        try:
            from eim.data.store import Store  # perezoso: duckdb solo cuando hay que leer velas

            return Store(data_dir).read_candles(symbol, tf, start=start, end=end)
        except Exception as e:              # noqa: BLE001 — sin velas = sin datos, no un desvío
            raise Unavailable(f"sin velas {symbol} {tf} en `{data_dir}`: {e}") from e
    return load


def gate_sign(recipe: dict, loader: Loader) -> dict:
    """El signo de una puerta medido desde el giro (T215 §6), en la ventana de la receta."""
    from eim.analytics.audit.sides import gate_sign as measure

    htf, fast, slow = recipe["htf"][0], int(recipe["htf"][1]), int(recipe["htf"][2])
    sym, clock_tf = recipe.get("symbol", "BTCUSDT"), recipe.get("clock", "1h")
    start, end = _ms(recipe["start"]), _ms(recipe["end"])
    # El marco mayor como lo leyó la auditoría que publicó la cifra: sus últimas `htf_bars`
    # velas hasta el final de la ventana (`sources.candles`, last=3000), o desde `start`.
    htf_start = end - int(recipe["htf_bars"]) * TF_MS[htf] if recipe.get("htf_bars") else start
    clock = list(loader(sym, clock_tf, start, end))
    big = clock if htf == clock_tf and htf_start == start else list(
        loader(sym, htf, htf_start, end))
    if not clock or not big:
        raise Unavailable(f"sin velas {sym} {clock_tf}/{htf} entre {recipe['start']} y "
                          f"{recipe['end']} en este equipo")
    first = datetime.fromtimestamp(clock[0].t / 1000, UTC).strftime("%Y-%m-%d %H:%M")
    if clock[0].t - start > 2 * TF_MS.get(clock_tf, 3_600_000):
        raise Unavailable(f"las velas de {clock_tf} de este equipo empiezan el {first} UTC, "
                          f"después del inicio de la ventana ({recipe['start']})")
    res = measure(clock, big, TF_MS[htf], fast, slow,
                  horizon_h=int(recipe.get("horizon_h", 24)))
    return {"value": pointer(res, recipe["field"]), "as_of": recipe["end"][:10],
            "source": f"velas {sym} {clock_tf}+{htf} del disco, {recipe['start'][:10]} → "
                      f"{recipe['end'][:16]}", "detail": {k: res.get(k) for k in (
                          "stretches", "measured", "diff_pct", "mdd_pct", "verdict")}}
