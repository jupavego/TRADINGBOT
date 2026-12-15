"""Las tres medidas del ciclo de aprendizaje de la biblioteca (T232), puras.

Reglas en `PLAN/notas/T232_preregistro.md`: solo lo vivido hacia adelante, miradas fijadas por el
tamaño de muestra (no por el calendario) con α = 0,05/3 en cada una, y «hay evidencia» = IC que
excluye 0 (o `ACEPTA` en M3) **y** nulidad pasada. Nada de aquí lee disco ni red.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from statistics import mean, stdev

import numpy as np
from scipy import stats as sps

from eim.validation.stats import rng_for

T0_MS = 1_796_774_400_000          # 2026-12-09T00:00:00Z: fecha del pre-registro
TILT_START_MS = 1_792_368_000_000  # 2026-10-19T00:00:00Z: k de `lit_tilt_v1` fijo desde entonces
ALPHA = 0.05
N_LOOKS = 3
ALPHA_LOOK = ALPHA / N_LOOKS
LOOKS = {"m1": (30, 60, 120), "m2": (30, 60, 120), "m3": (300, 600, 1200)}
MIN_VERSIONS = 9                   # las 9 versiones de la familia `literatura` de T54
SYMBOL = "BTCUSDT"
FAMILY = "literatura"
DAY_MS = 86_400_000
RATE_DAYS = 28
BOOT_REPS = 10_000                 # bootstrap-t de M2 (anexo 1 del pre-registro)
SEED = 232


# ── miradas y ritmo ────────────────────────────────────────────────────────────────────────────

def look_due(n: int, done: Iterable[int], thresholds: Sequence[int]) -> int | None:
    """La mirada que toca con `n`: el mayor umbral alcanzado que no se ha mirado; None si ninguna.
    Si una semana salta dos umbrales se mira una sola vez, en el mayor (gasta menos α)."""
    done = set(done)
    reached = [t for t in thresholds if n >= t and t not in done]
    if not reached or any(t in done for t in thresholds if t > max(reached)):
        return None
    return max(reached)


def next_threshold(n: int, done: Iterable[int], thresholds: Sequence[int]) -> int | None:
    done = set(done)
    return next((t for t in thresholds if t > n and t not in done), None)


def eta_days(times_ms: Sequence[int], n_now: int, target: int | None, now_ms: int) -> float | None:
    """Días hasta `target` al ritmo de los últimos 28 días; None si no hay ritmo o ya llegó."""
    if target is None or n_now >= target:
        return None
    recent = sum(1 for t in times_ms if now_ms - t <= RATE_DAYS * DAY_MS)
    if recent == 0:
        return None
    return round((target - n_now) / (recent / RATE_DAYS), 1)


# ── intervalos ─────────────────────────────────────────────────────────────────────────────────

def t_ci(xs: Sequence[float], level: float) -> tuple[float | None, float | None]:
    if len(xs) < 2:
        return None, None
    m, s = mean(xs), stdev(xs)
    h = sps.t.ppf(1 - (1 - level) / 2, len(xs) - 1) * s / math.sqrt(len(xs))
    return m - h, m + h


def boot_t_ci(xs: Sequence[float], level: float, label: str, reps: int = BOOT_REPS,
              seed: int = SEED) -> tuple[float | None, float | None]:
    """IC bootstrap-t (studentizado) del R medio. Con la asimetría de la escalera el IC t de
    Student ve ganancias que no hay (anexo 1 del pre-registro); el studentizado no."""
    x = np.asarray(xs, dtype=float)
    n = x.size
    if n < 2:
        return None, None
    m, s = float(x.mean()), float(x.std(ddof=1))
    if s == 0:
        return m, m
    rng = rng_for(seed, label)
    xb = x[rng.integers(0, n, size=(reps, n))]
    sb = xb.std(axis=1, ddof=1)
    sb[sb == 0] = np.inf
    tb = (xb.mean(axis=1) - m) / (sb / math.sqrt(n))
    q = (1 - level) / 2
    t_hi, t_lo = np.quantile(tb, [1 - q, q])
    return m - float(t_hi) * s / math.sqrt(n), m - float(t_lo) * s / math.sqrt(n)


def welch_ci(a: Sequence[float], b: Sequence[float], level: float
             ) -> tuple[float | None, float | None, float | None]:
    """(diferencia a − b, extremo inferior, superior) con grados de libertad de Welch."""
    if len(a) < 2 or len(b) < 2:
        return None, None, None
    va, vb = stdev(a) ** 2 / len(a), stdev(b) ** 2 / len(b)
    d = mean(a) - mean(b)
    se = math.sqrt(va + vb)
    if se == 0:
        return d, d, d
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    h = sps.t.ppf(1 - (1 - level) / 2, df) * se
    return d, d - h, d + h


def _excl(lo: float | None, hi: float | None) -> int:
    """+1 si el IC queda entero sobre 0, −1 si debajo, 0 si lo incluye (o no hay IC)."""
    if lo is None or hi is None:
        return 0
    return 1 if lo > 0 else -1 if hi < 0 else 0


# ── M1 · respaldadas frente a contradichas ────────────────────────────────────────────────────

def ideas(rows: Iterable[Mapping], stance_of: Mapping[str, int]) -> tuple[list[dict], int]:
    """Una observación por idea: media del R de sus filas y su postura. Devuelve también cuántas
    ideas se excluyeron por tener posturas distintas entre sus filas."""
    acc: dict[str, dict] = {}
    for r in rows:
        key = str(r.get("idea_id") or r.get("ledger_id"))
        g = acc.setdefault(key, {"idea_id": key, "rs": [], "stances": set(), "exit_t": 0})
        g["rs"].append(float(r["r"]))
        g["stances"].add(int(stance_of.get(str(r.get("ledger_id")), 0)))
        g["exit_t"] = max(g["exit_t"], int(r.get("exit_t") or 0))
    out, mixed = [], 0
    for g in acc.values():
        if len(g["stances"]) > 1:
            mixed += 1
            continue
        out.append({"idea_id": g["idea_id"], "stance": g["stances"].pop(),
                    "r": mean(g["rs"]), "n_rows": len(g["rs"]), "exit_t": g["exit_t"]})
    return sorted(out, key=lambda x: x["exit_t"]), mixed


def backed_vs_contra(backed: Sequence[float], contra: Sequence[float],
                     alpha: float = ALPHA_LOOK, min_n: int = LOOKS["m1"][0]) -> dict:
    """M1: diferencia de R medio por idea (respaldada − contradicha) con IC de Welch."""
    d, lo, hi = welch_ci(backed, contra, 1 - alpha)
    return {"n_backed": len(backed), "n_contra": len(contra),
            "mean_backed": round(mean(backed), 4) if backed else None,
            "mean_contra": round(mean(contra), 4) if contra else None,
            "diff": None if d is None else round(d, 4),
            "ci": None if lo is None else [round(lo, 4), round(hi, 4)],
            "level": round(1 - alpha, 5), "enough": min(len(backed), len(contra)) >= min_n,
            "excludes_zero": _excl(lo, hi)}


# ── M2 · R neto por regla ──────────────────────────────────────────────────────────────────────

def version_key(r: Mapping) -> str:
    s, tf = str(r.get("strategy") or ""), str(r.get("timeframe") or "")
    base = s if "@" in s else f"{s}@{tf}"
    return f"{base}@{r.get('rules_version') or 'sin_version'}"


def shadow_rows(rows: Iterable[Mapping]) -> list[Mapping]:
    """Filas de sombra vividas de la familia `literatura` (el único carril vivido de las reglas)."""
    from eim.paper.universe import is_retro  # la regla de `retro` vive allí (T144)

    seen, out = set(), []
    for r in rows:
        if (r.get("scope") == "sombra" and r.get("family") == FAMILY
                and r.get("origin") == "vivo" and not is_retro(r)
                and r.get("symbol") in (None, SYMBOL) and r.get("exit_t") is not None
                and r.get("r") is not None and r.get("ledger_id") not in seen):
            seen.add(r.get("ledger_id"))
            out.append(r)
    return out


def rule_net(groups: Mapping[str, Sequence[float]], alpha: float = ALPHA_LOOK,
             m: int | None = None, min_n: int = LOOKS["m2"][0]) -> dict:
    """M2: R neto medio por versión con IC bootstrap-t al nivel 1 − α/m (Bonferroni sobre la
    familia; anexo 1 del pre-registro)."""
    m = max(MIN_VERSIONS, len(groups)) if m is None else m
    level = 1 - alpha / m
    out = {}
    for k, xs in sorted(groups.items()):
        # con menos de la muestra mínima no hay IC que leer (el bootstrap-t con 3 operaciones
        # da extremos sin sentido): «no hay muestra para juzgar», como en T54
        lo, hi = boot_t_ci(xs, level, f"t232_m2|{k}") if len(xs) >= min_n else (None, None)
        out[k] = {"n": len(xs), "mean_r": round(mean(xs), 4) if xs else None,
                  "win_rate": round(sum(x > 0 for x in xs) / len(xs), 4) if xs else None,
                  "ci": None if lo is None else [round(lo, 4), round(hi, 4)],
                  "enough": len(xs) >= min_n,
                  "excludes_zero": _excl(lo, hi) if len(xs) >= min_n else 0}
    return {"m": m, "level": round(level, 6), "versions": out,
            "any_excludes": any(v["excludes_zero"] for v in out.values())}


# ── M3 · ajuste de escenarios sobre pronósticos vivos ────────────────────────────────────────

def thin(items: Sequence, step_ms: int, made_at=lambda x: x.out.made_at) -> list:
    """Sin solape: en orden cronológico, el siguiente solo si su origen está ≥ `step_ms` después."""
    out, last = [], None
    for x in sorted(items, key=made_at):
        t = made_at(x)
        if last is None or t >= last + step_ms:
            out.append(x)
            last = t
    return out


def tilt_forward(rows: Sequence, cfg) -> dict:
    """M3: `evaluate_tilt` de T54 (criterios de `lit_tilt_v1` sin tocar) sobre filas sin solape."""
    from eim.literature.tilt_eval import evaluate_tilt

    res = evaluate_tilt(rows, cfg)
    res.pop("curve", None)
    res["accepts"] = res.get("verdict") == "ACEPTA"
    return res
