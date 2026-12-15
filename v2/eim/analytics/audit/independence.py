"""Independencia efectiva del libro (T219 criterio 4). Puro: filas → cuántas apuestas hay.

T210 lo dejó escrito: los cuatro perfiles son **una apuesta con cuatro tamaños** (587 de 643
cortas), no cuatro muestras. Para que ninguna lectura cuente cuatro donde hay una, se publica la
cadena que lleva de las n operaciones a las apuestas que de verdad son distintas:

1. **ideas**: una idea que toman varios perfiles es una sola (perfiles que comparten idea);
2. **decisiones**: marco, vela de apertura y lado (estrategias que entran en la misma vela del
   mismo marco y en el mismo lado son la misma decisión, como agrupa T215);
3. **apuestas direccionales**: lado y día UTC de apertura (marcos y estrategias que ese día van
   del mismo lado comparten el camino del BTC: la puerta del marco mayor fija el lado, T212);
4. **muestra efectiva** para leer medias: n / efecto de diseño con la agrupación por día de T210
   (ICC), la misma que usan las dmd de la auditoría;
5. **perfiles equivalentes**: k / (1 + (k − 1)·ρ̄) con la correlación diaria de T210.

Las puertas se cuentan aparte: qué marcos comparten la misma puerta (`ExecParams.htf`) y en
cuántos días con varios marcos activos todos abrieron del mismo lado. Describe; no decide nada,
así que no entra en el registro de nulidades (sus dos estadísticos son los de T210, que sí).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from eim.paper import utility_read as ur
from eim.paper.universe import PROFILES


def _f(x) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _day(t: float) -> str:
    return datetime.fromtimestamp(t / 1000, tz=UTC).strftime("%Y-%m-%d")


def _side(r: Mapping) -> int:
    return 1 if _f(r.get("side")) > 0 else -1


def gates(htf_map: Mapping[str, Sequence] | None) -> list[dict]:
    """Qué marcos comparten puerta: misma especificación (marco mayor, EMA rápida, lenta)."""
    groups: dict[tuple, list[str]] = defaultdict(list)
    for tf, spec in sorted((htf_map or {}).items()):
        groups[(str(spec[0]), int(spec[1]), int(spec[2]))].append(tf)
    return [{"htf": k[0], "fast": k[1], "slow": k[2], "timeframes": v}
            for k, v in sorted(groups.items(), key=lambda kv: kv[1])]


def measure(rows: Sequence[Mapping], icc: float | None = None,
            htf_map: Mapping[str, Sequence] | None = None,
            profiles: Sequence[str] = PROFILES) -> dict:
    """La cadena de las n operaciones a las apuestas independientes."""
    n = len(rows)
    if not n:
        return {"n": 0}
    ideas = Counter(str(r.get("idea_id") or r.get("ledger_id") or i) for i, r in enumerate(rows))
    decisions = {(str(r.get("timeframe")), int(_f(r.get("opened_t"))), _side(r)) for r in rows}
    bets = {(_side(r), _day(_f(r.get("opened_t")))) for r in rows}
    by_day: dict[str, dict[str, set[int]]] = defaultdict(lambda: defaultdict(set))
    for r in rows:
        by_day[_day(_f(r.get("opened_t")))][str(r.get("timeframe"))].add(_side(r))
    multi = [d for d, tfs in by_day.items() if len(tfs) >= 2]
    same = [d for d in multi if len(set().union(*by_day[d].values())) == 1]
    icc = ur.icc_by_day(rows)["icc"] if icc is None else icc
    deff = ur.design_effect(rows, icc)
    corr = ur.daily_corr(rows, list(profiles))
    return {
        "n": n,
        "ideas": len(ideas), "profiles_per_idea": n / len(ideas),
        "shared_ideas_share": sum(1 for v in ideas.values() if v >= 2) / len(ideas),
        "decisions": len(decisions), "bets": len(bets), "days": len(by_day),
        "multi_tf_days": len(multi), "same_side_days": len(same),
        "icc": icc, "deff": deff, "n_eff": n / deff if deff else None,
        "profiles_corr": {"mean_rho": corr.get("mean_rho"), "n_eff": corr.get("n_eff"),
                          "eligible": corr.get("eligible") or [], "n_days": corr.get("n_days")},
        "gates": gates(htf_map),
    }


def text(m: Mapping) -> str:
    """Una línea: de las operaciones a las apuestas, sin adjetivos."""
    if not m.get("n"):
        return "sin operaciones"
    out = (f"{m['n']} operaciones → {m['ideas']} ideas ({m['shared_ideas_share']:.0%} las "
           f"toman ≥ 2 perfiles) → {m['decisions']} decisiones (marco, vela, lado) → "
           f"{m['bets']} apuestas direccionales (lado, día) en {m['days']} d")
    if m.get("n_eff") is not None:
        out += f" · muestra efectiva ≈ {m['n_eff']:.0f} (ICC {m['icc']:.3f})"
    pc = m.get("profiles_corr") or {}
    if pc.get("n_eff") is not None:
        out += f" · perfiles ≈ {pc['n_eff']:.1f} de {len(pc['eligible'])}"
    return out
