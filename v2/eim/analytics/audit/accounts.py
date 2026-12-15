"""Coherencia entre contabilidades (T219 criterio 3). Puro: libro, `accounting` y fichas → Δ.

El 2026-11-23 las fichas del panel decían −5 057,1 USDT y el libro oficial −2 584,7 (agresivo
−34,5 % frente a −17,0 %): ≈ 2 500 USDT de diferencia que se vio de refilón en T210 y que ninguna
cifra publicaba. Aquí se comparan las tres que existen, por perfil y en total, con la misma base:

- **libro oficial** (T144): las filas de `ledger.csv` que cuentan (`counts_as_result`), del
  símbolo de la vista. Es la referencia: lo que decide.
- **`accounting`**: lo que publica la API (`GET /v2/paper` → `accounting`, misma función del
  universo sobre el mismo libro). Debe coincidir al céntimo; si no, es un fallo, no una lectura.
- **fichas del panel**: `profiles[].realized` y `n_closed`, la mecánica del motor sobre la vista
  recalculada. T210 la declaró «vista» y puso la oficial al lado; su diferencia sigue siendo
  real y aquí se publica en USDT y en puntos del capital inicial, con su número de operaciones
  (si no cuentan lo mismo, la diferencia es de **cobertura**, no de cálculo).

Por encima del umbral, la diferencia es un aviso con nombre propio (`contabilidad_fichas`,
`contabilidad_api`), no una nota al pie. Describe; no corrige ninguna de las dos.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from eim.paper.universe import PROFILES

#: Umbrales (en el código, no en la interfaz): fichas frente a libro.
TOL_USDT = 50.0             # por debajo, una operación en curso o un redondeo
TOL_PCT = 0.01              # 1 punto del capital inicial del perfil (1 pp de rentabilidad)
#: `accounting` y el libro leen el mismo libro con la misma regla: deben coincidir.
API_TOL_USDT = 1.0
NOTE = "aviso de análisis: describe, no corrige ninguna contabilidad (T145 D)"


def _f(x) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _initial(pid: str, cards: Mapping[str, Mapping]) -> float | None:
    c = cards.get(pid) or {}
    if _f(c.get("initial")) > 0:
        return _f(c["initial"])
    from eim.paper.accounting import INITIAL
    return INITIAL.get(pid)


def _delta(src: Mapping | None, ref: Mapping, initial: float | None) -> dict | None:
    if src is None:
        return None
    d = src["pnl_usdt"] - ref["pnl_usdt"]
    return {"usdt": d, "pp": d / initial if initial else None,
            "rel": d / abs(ref["pnl_usdt"]) if ref["pnl_usdt"] else None,
            "n": src["n"] - ref["n"]}


def _over(d: Mapping | None, initial: float | None) -> bool:
    if d is None:
        return False
    return abs(d["usdt"]) > max(TOL_USDT, TOL_PCT * (initial or 0.0))


def compare(official: Sequence[Mapping], view: Mapping | None, symbol: str = "BTCUSDT",
            profiles: Sequence[str] = PROFILES) -> dict:
    """Las tres contabilidades, por perfil y en total, con su diferencia frente al libro."""
    view = view or {}
    cards = {str(p.get("id")): p for p in view.get("profiles") or []}
    acc = view.get("accounting") or {}
    if not cards and not acc:
        return {"available": False, "symbol": symbol, "alerts": [],
                "why": "sin la vista del panel (`--ledger` o API sin `/v2/paper`): no se compara"}
    rows = [r for r in official if str(r.get("symbol") or symbol) == symbol]
    left_out = len(official) - len(rows)
    acc_by = acc.get("by_profile") or {}
    out: dict = {"available": True, "symbol": symbol, "left_out": left_out,
                 "accounting_ok": acc.get("ok", bool(acc)), "by_profile": {}}
    tot = {k: {"n": 0, "pnl_usdt": 0.0} for k in ("book", "accounting", "cards")}
    tot_init = 0.0
    pids = list(profiles) + sorted(set(cards) - set(profiles))
    for pid in pids:
        mine = [r for r in rows if r.get("profile") == pid]
        book = {"n": len(mine), "pnl_usdt": sum(_f(r.get("pnl_usdt")) for r in mine)}
        a = acc_by.get(pid)
        a = {"n": int(_f(a.get("n"))), "pnl_usdt": _f(a.get("pnl_usdt"))} if a else (
            {"n": 0, "pnl_usdt": 0.0} if acc_by else None)
        c = cards.get(pid)
        c = {"n": int(_f(c.get("n_closed"))), "pnl_usdt": _f(c.get("realized"))} if c else None
        init = _initial(pid, cards)
        tot_init += init or 0.0
        for k, v in (("book", book), ("accounting", a), ("cards", c)):
            if v is not None:
                tot[k]["n"] += v["n"]
                tot[k]["pnl_usdt"] += v["pnl_usdt"]
        out["by_profile"][pid] = {"initial": init, "book": book, "accounting": a, "cards": c,
                                  "d_accounting": _delta(a, book, init),
                                  "d_cards": _delta(c, book, init)}
    has_acc, has_cards = bool(acc_by), bool(cards)
    total = {"initial": tot_init, "book": tot["book"],
             "accounting": tot["accounting"] if has_acc else None,
             "cards": tot["cards"] if has_cards else None}
    total["d_accounting"] = _delta(total["accounting"], total["book"], tot_init)
    total["d_cards"] = _delta(total["cards"], total["book"], tot_init)
    out["total"] = total
    out["alerts"] = alerts(out)
    return out


def _pp(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:+.1f} pp"


def alerts(acc: Mapping) -> list[dict]:
    """El descuadre por encima del umbral, con nombre propio y el perfil que más se aparta."""
    out = []
    t, bp = acc["total"], acc["by_profile"]
    over = [(pid, b) for pid, b in bp.items() if _over(b["d_cards"], b["initial"])]
    if over or _over(t["d_cards"], t["initial"]):
        d = t["d_cards"]
        ev = (f"total fichas {t['cards']['pnl_usdt']:+.1f} frente a libro oficial "
              f"{t['book']['pnl_usdt']:+.1f} USDT (Δ {d['usdt']:+.1f}; {_pp(d['pp'])} del capital "
              f"de los perfiles; {t['cards']['n']} frente a {t['book']['n']} operaciones)")
        if over:
            pid, b = max(over, key=lambda x: abs(x[1]["d_cards"]["usdt"]))
            ev += (f"; el que más, {pid}: {b['cards']['pnl_usdt']:+.1f} frente a "
                   f"{b['book']['pnl_usdt']:+.1f} ({_pp(b['d_cards']['pp'])})")
        out.append({"id": "contabilidad_fichas", "kind": "contabilidad",
                    "title": "Las fichas del panel no cuadran con el libro oficial",
                    "evidence": ev, "value": d["usdt"],
                    "threshold": f"> {TOL_USDT:.0f} USDT y > {TOL_PCT:.0%} del capital inicial",
                    "ref": "T219 · T210 · T144", "note": NOTE})
    bad = [(pid, b) for pid, b in bp.items() if b["d_accounting"] is not None
           and (abs(b["d_accounting"]["usdt"]) > API_TOL_USDT or b["d_accounting"]["n"])]
    if bad:
        pid, b = max(bad, key=lambda x: abs(x[1]["d_accounting"]["usdt"]))
        ev = (f"{len(bad)} perfil(es) con `accounting` distinto del libro; el que más, {pid}: "
              f"{b['accounting']['pnl_usdt']:+.1f} frente a {b['book']['pnl_usdt']:+.1f} USDT "
              f"({b['accounting']['n']} frente a {b['book']['n']} operaciones)")
        out.append({"id": "contabilidad_api", "kind": "contabilidad",
                    "title": "`accounting` no cuadra con el libro oficial (deberían coincidir)",
                    "evidence": ev, "value": b["d_accounting"]["usdt"],
                    "threshold": f"> {API_TOL_USDT:.0f} USDT o distinto número de operaciones",
                    "ref": "T219 · T144", "note": NOTE})
    return out
