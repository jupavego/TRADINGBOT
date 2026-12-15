"""Cuándo el libro se aparta de su diseño (T219 criterio 2). Puro: cifras → avisos con umbral.

Los umbrales viven **aquí, en el código**, y la interfaz solo los muestra. Los avisos son de
análisis: **no abren ni cierran nada** (T145 D) y ninguno toca la puerta que fija el lado
(T139 P1), los perfiles, los tamaños (T194) ni el costo (T143). Lo que miden:

- **perfil parado**: N días sin abrir nada y, en esos días, al menos M rechazos (el perfil ve
  ideas y las rechaza todas: conservador, plano desde el 2026-11-01 con 5 568 rechazos «en
  observación», T210). Sin rechazos medidos no se afirma: el perfil sale en la tabla, sin aviso.
- **lado dominante**: un lado por encima del X % de las cerradas de la ventana corta.
- **lado ausente**: un lado lleva D días sin una sola apertura mientras el otro sí abre (los 15
  días sin una larga del 2026-11-08 al 11-22 los vio el usuario, no el sistema; T215).
- **riesgo vivo concentrado**: un marco o una estrategia por encima del Y % del riesgo de las
  posiciones abiertas, con un mínimo de posiciones para que el reparto signifique algo.
- **contabilidades** (`accounts.py`): las fichas o `accounting` frente al libro oficial.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from eim.analytics.audit import accounts, composition, independence
from eim.paper.universe import PROFILES

DAY_MS = 86_400_000
#: Perfil parado: N días sin abrir y al menos M rechazos en esos días.
IDLE_DAYS = 7
IDLE_REJECTS = 100
#: Lado dominante: más del X % de las cerradas de la ventana corta, con al menos n operaciones.
SIDE_MAX_SHARE = 0.85
SIDE_MIN_N = 20
#: Lado ausente: D días sin una apertura de un lado mientras el otro abre.
SIDE_ABSENT_DAYS = 7
#: Riesgo vivo: cuota máxima de un marco o de una estrategia, con un mínimo de posiciones.
LIVE_MAX_SHARE: dict[str, float] = {"timeframe": 0.60, "strategy": 0.40}
LIVE_MIN_POSITIONS = 3
LIVE_WHO = {"timeframe": "Un marco", "strategy": "Una estrategia"}
NOTE = "aviso de análisis: describe, no abre ni cierra nada (T145 D)"
THRESHOLDS = {"idle_days": IDLE_DAYS, "idle_rejects": IDLE_REJECTS,
              "side_max_share": SIDE_MAX_SHARE, "side_min_n": SIDE_MIN_N,
              "side_absent_days": SIDE_ABSENT_DAYS, "live_max_share": LIVE_MAX_SHARE,
              "live_min_positions": LIVE_MIN_POSITIONS, "accounts_tol_usdt": accounts.TOL_USDT,
              "accounts_tol_pct": accounts.TOL_PCT, "api_tol_usdt": accounts.API_TOL_USDT}
SIDE_NAME = {"largo": ("larga", "largas"), "corto": ("corta", "cortas")}


def _f(x) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _date(t: float | None) -> str:
    return "—" if not t else datetime.fromtimestamp(t / 1000, tz=UTC).strftime("%Y-%m-%d %H:%M")


def count_rejections(events: Sequence[Mapping], now_ms: int, days: int = IDLE_DAYS,
                     limit: int | None = None) -> dict:
    """Rechazos de la bitácora de un perfil en la ventana, con sus motivos (`code`).

    `truncated`: la página traída (`limit`) acaba dentro de la ventana, así que hay al menos
    `n`; el aviso sigue valiendo porque el umbral es un mínimo."""
    t0 = now_ms - days * DAY_MS
    sel = [e for e in events if _f(e.get("t")) >= t0]
    oldest = min((_f(e.get("t")) for e in events), default=None)
    codes = Counter(str(e.get("code") or "—") for e in sel)
    return {"n": len(sel), "days": days, "codes": dict(codes.most_common(5)),
            "truncated": bool(limit and len(events) >= limit and oldest is not None
                              and oldest >= t0)}


def _last_open(rows: Sequence[Mapping], pos: Sequence[Mapping], keep) -> float | None:
    ts = [_f(r.get("opened_t")) for r in rows if keep(r)]
    ts += [_f(x.get("fill_t") or x.get("t")) for x in pos if keep(x)]
    ts = [t for t in ts if t > 0]
    return max(ts) if ts else None


def activity(rows: Sequence[Mapping], pos: Sequence[Mapping], rejections: Mapping | None,
             now_ms: int, profiles: Sequence[str] = PROFILES) -> dict:
    """Por perfil: última apertura (libro oficial y posiciones abiertas), días sin abrir y sus
    rechazos en la ventana (`None` = sin medir)."""
    out = {}
    for pid in profiles:
        t = _last_open(rows, pos, lambda r, p=pid: r.get("profile") == p)
        out[pid] = {"last_open_t": int(t) if t else None,
                    "idle_days": (now_ms - t) / DAY_MS if t else None,
                    "n_open": sum(1 for x in pos if x.get("profile") == pid),
                    "rejections": (rejections or {}).get(pid)}
    return out


def side_activity(rows: Sequence[Mapping], pos: Sequence[Mapping], now_ms: int) -> dict:
    """Por lado: última apertura y días sin abrir; y cuántas del otro lado desde entonces."""
    out = {}
    first = min((_f(r.get("opened_t")) for r in rows if _f(r.get("opened_t")) > 0), default=None)
    for name, sign in (("largo", 1), ("corto", -1)):
        t = _last_open(rows, pos, lambda r, s=sign: (_f(r.get("side")) > 0) == (s > 0))
        # un lado que nunca abrió lleva sin abrir desde la primera apertura del libro
        ref = t or first
        out[name] = {"last_open_t": int(t) if t else None, "never": t is None,
                     "days": (now_ms - ref) / DAY_MS if ref else None}
    for name, other in (("largo", "corto"), ("corto", "largo")):
        t = out[name]["last_open_t"] or 0
        out[name]["other_since"] = sum(
            1 for r in rows if _f(r.get("opened_t")) > t
            and composition.category(r, "side") == other)
    return out


def _alert(aid: str, kind: str, title: str, evidence: str, value, threshold: str) -> dict:
    return {"id": aid, "kind": kind, "title": title, "evidence": evidence, "value": value,
            "threshold": threshold, "ref": "T219", "note": NOTE}


def alerts(comp: Mapping, act: Mapping, sides: Mapping, live: Mapping) -> list[dict]:
    """Los avisos de composición (sin los de contabilidad, que trae `accounts`)."""
    out = []
    for pid, a in act.items():
        rej = a.get("rejections")
        idle = a.get("idle_days")
        if rej is None or rej["n"] < IDLE_REJECTS or a.get("n_open"):
            continue
        if idle is not None and idle < IDLE_DAYS:
            continue
        since = (f"{idle:.0f} d sin abrir (última apertura {_date(a['last_open_t'])} UTC)"
                 if idle is not None else "ninguna apertura en el libro oficial")
        why = ", ".join(f"{k} {v}" for k, v in rej["codes"].items())
        more = "al menos " if rej.get("truncated") else ""
        out.append(_alert(f"perfil_parado_{pid}", "perfil", f"El perfil {pid} no opera",
                          f"{pid}: {since}; {more}{rej['n']} rechazos en {rej['days']} d ({why})",
                          idle, f"≥ {IDLE_DAYS} d sin abrir y ≥ {IDLE_REJECTS} rechazos"))
    d = comp["last"]["dims"]["side"]
    c = d["by_n"]
    if d["n"] >= SIDE_MIN_N and c["share"] is not None and c["share"] > SIDE_MAX_SHARE:
        word = SIDE_NAME[c["dominant"]][1]
        out.append(_alert("lado_dominante", "lado",
                          f"El libro solo opera un lado: {c['share']:.1%} {word}",
                          f"{d['categories'][c['dominant']]['n']} de {d['n']} cerradas en los "
                          f"últimos {comp['days']} d son {word}", c["share"],
                          f"> {SIDE_MAX_SHARE:.0%} de las cerradas de {comp['days']} d "
                          f"(mínimo {SIDE_MIN_N})"))
    for name, s in sides.items():
        other = "corto" if name == "largo" else "largo"
        o = sides[other]
        if (s["days"] is None or s["days"] < SIDE_ABSENT_DAYS or o["days"] is None
                or o["days"] >= SIDE_ABSENT_DAYS):
            continue
        one, many = SIDE_NAME[name]
        when = ("ninguna desde la primera apertura del libro" if s.get("never") else
                f"última {one} abierta el {_date(s['last_open_t'])} UTC")
        out.append(_alert(f"lado_ausente_{name}", "lado",
                          f"{s['days']:.0f} días seguidos sin una sola {one}",
                          f"{when}; desde entonces {s['other_since']} "
                          f"{SIDE_NAME[other][1]} y ninguna {one}",
                          s["days"], f"≥ {SIDE_ABSENT_DAYS} d sin {many} mientras el otro "
                                     "lado abre"))
    if live.get("n", 0) >= LIVE_MIN_POSITIONS:
        for dim, cap in LIVE_MAX_SHARE.items():
            b = live["by"][dim]
            if b["share"] is None or b["share"] <= cap:
                continue
            idea = live["by"]["idea"]
            out.append(_alert(
                f"riesgo_vivo_{dim}", "riesgo_vivo",
                f"{LIVE_WHO[dim]} concentra el riesgo vivo: {b['dominant']} {b['share']:.0%}",
                f"{b['dominant']} lleva {b['weights'][b['dominant']]:.1f} de "
                f"{live['risk_usdt']:.1f} USDT de riesgo en {live['n']} posiciones de "
                f"{live['profiles']} perfil(es); la idea mayor pesa {idea['share']:.0%} "
                f"({idea['dominant']})", b["share"],
                f"> {cap:.0%} del riesgo vivo (mínimo {LIVE_MIN_POSITIONS} posiciones)"))
    return out


def block(official: Sequence[Mapping], now_ms: int, generated_at: str, *,
          view: Mapping | None = None, rejections: Mapping | None = None,
          prev: Mapping | None = None, icc: float | None = None,
          htf_map: Mapping | None = None, symbol: str = "BTCUSDT") -> dict:
    """Todo T219 en un diccionario serializable: perfil, riesgo vivo, actividad, contabilidades,
    independencia, avisos y cambios desde la medición anterior (`prev`: su bloque)."""
    pos = composition.positions(view)
    comp = composition.profile(official, now_ms)
    live = composition.live_risk(pos)
    act = activity(official, pos, rejections, now_ms)
    sides = side_activity(official, pos, now_ms)
    acc = accounts.compare(official, view, symbol)
    out = {"mode": "SIMULADO", "generated_at": generated_at, "now_ms": now_ms,
           "universe": "libro oficial (T144, `counts_as_result`) y posiciones abiertas de la vista",
           "thresholds": THRESHOLDS, "note": NOTE, "profile": comp, "live": live,
           "activity": act, "sides": sides, "accounts": acc,
           "independence": independence.measure(official, icc, htf_map),
           "alerts": alerts(comp, act, sides, live) + acc["alerts"]}
    out["changes"] = composition.changes(out, prev)
    return out
