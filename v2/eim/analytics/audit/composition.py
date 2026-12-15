"""El perfil de composición del libro (T219 criterio 1). Puro: filas y posiciones → reparto.

T215 hizo que **el lado** se midiera solo; el resto de la composición no, y el libro pudo dejar de
ser lo que su diseño dice que es durante semanas sin que nada avisara: 15 días seguidos sin una
sola larga (lo vio el usuario), conservador plano desde el 2026-11-01, cuatro perfiles que eran
una apuesta con cuatro tamaños. Aquí se describe el reparto por lado, marco, perfil, estrategia,
apalancamiento y régimen, con su concentración y su cambio desde la medición anterior.

- **Concentración:** la cuota del dominante y el índice de Herfindahl (HHI = Σ cuota²; 1 = todo en
  una categoría, 1/k = repartido por igual) con su inversa, el «número equivalente» de categorías.
  Se da por número de operaciones y por **riesgo tomado** (|PnL / R| de cada operación, en USDT),
  porque los perfiles no arriesgan lo mismo por operación (agresivo pesa más que su número).
- **Riesgo vivo:** el de las posiciones abiertas de la vista (`profiles[].positions[].risk_usd`),
  por marco, estrategia, lado, perfil e idea: el libro cerrado no ve lo que está en juego ahora.

Describe; no corrige (T145 D, solo análisis). Los avisos que se apartan del diseño están en
`drift.py`; ninguno abre ni cierra nada.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence

DAY_MS = 86_400_000
WINDOW_DAYS = 7
#: Las dimensiones del perfil de composición, con su nombre en el informe.
DIMENSIONS: tuple[tuple[str, str], ...] = (
    ("side", "lado"), ("timeframe", "marco"), ("profile", "perfil"), ("strategy", "estrategia"),
    ("leverage", "apalancamiento"), ("regime", "régimen"))
LABEL = dict(DIMENSIONS)
#: Por qué dimensiones se reparte el riesgo vivo (la idea dice si varios perfiles van juntos).
LIVE_DIMENSIONS: tuple[str, ...] = ("timeframe", "strategy", "side", "profile", "idea")
WINDOWS = (("all", "todo el libro"), ("last", f"últimos {WINDOW_DAYS} d"))


def _f(x) -> float:
    if x is None or isinstance(x, bool):
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def category(row: Mapping, dim: str) -> str:
    """La categoría de una fila (o posición) en una dimensión, con una sola forma de escribirla."""
    v = row.get(dim)
    if dim == "side":
        return "largo" if _f(v) > 0 else "corto"
    if dim == "leverage":
        return f"{_f(v):g}x"
    s = str(v if v is not None else "").strip()
    return s or "—"


def risk_of(row: Mapping) -> float:
    """Riesgo tomado por una operación cerrada, en USDT: |PnL / R| (1 R = lo que arriesgaba)."""
    r = _f(row.get("r"))
    return abs(_f(row.get("pnl_usdt")) / r) if r else 0.0


def concentration(weights: Mapping[str, float]) -> dict:
    """Cuota del dominante, HHI y número equivalente de categorías (1 / HHI)."""
    tot = sum(w for w in weights.values() if w > 0)
    if tot <= 0:
        return {"k": len(weights), "dominant": None, "share": None, "hhi": None, "n_equiv": None}
    shares = {k: max(w, 0.0) / tot for k, w in weights.items()}
    dom = min(shares, key=lambda k: (-shares[k], k))           # empate: el primero por nombre
    hhi = sum(s * s for s in shares.values())
    return {"k": len(shares), "dominant": dom, "share": shares[dom], "hhi": hhi,
            "n_equiv": 1.0 / hhi}


def dimension(rows: Sequence[Mapping], dim: str) -> dict:
    """Reparto de una dimensión: por categoría (n, cuota, riesgo) y su concentración."""
    n: Counter[str] = Counter()
    risk: dict[str, float] = defaultdict(float)
    for r in rows:
        c = category(r, dim)
        n[c] += 1
        risk[c] += risk_of(r)
    tot_n, tot_r = sum(n.values()), sum(risk.values())
    cats = {c: {"n": n[c], "share": n[c] / tot_n,
                "risk_usdt": risk[c], "risk_share": risk[c] / tot_r if tot_r else None}
            for c in sorted(n, key=lambda c: (-n[c], c))}
    return {"label": LABEL.get(dim, dim), "n": tot_n, "categories": cats,
            "by_n": concentration(n), "by_risk": concentration(risk)}


def window(rows: Sequence[Mapping], now_ms: int, days: int = WINDOW_DAYS) -> list[Mapping]:
    """Las cerradas en los últimos `days` días (por cierre, como la ventana de `kpis`)."""
    t0 = now_ms - days * DAY_MS
    return [r for r in rows if _f(r.get("exit_t")) >= t0]


def profile(rows: Sequence[Mapping], now_ms: int, days: int = WINDOW_DAYS) -> dict:
    """El perfil de composición: todo el libro oficial y la ventana corta, por dimensión."""
    out: dict = {"days": days}
    for key, sel in (("all", rows), ("last", window(rows, now_ms, days))):
        out[key] = {"n": len(sel), "dims": {d: dimension(sel, d) for d, _ in DIMENSIONS}}
    return out


def positions(view: Mapping | None) -> list[dict]:
    """Las posiciones abiertas de la vista del panel, con su perfil (para el riesgo vivo)."""
    out = []
    for p in (view or {}).get("profiles") or []:
        for x in p.get("positions") or []:
            out.append({**x, "profile": p.get("id"), "idea": x.get("id")})
    return out


def live_risk(pos: Sequence[Mapping]) -> dict:
    """El riesgo en juego ahora, repartido: cuánto concentra cada marco, estrategia, lado, perfil
    e idea. Sin posiciones no hay reparto que leer."""
    tot = sum(max(_f(x.get("risk_usd")), 0.0) for x in pos)
    by = {}
    for dim in LIVE_DIMENSIONS:
        w: dict[str, float] = defaultdict(float)
        for x in pos:
            w[category(x, dim)] += max(_f(x.get("risk_usd")), 0.0)
        by[dim] = {"weights": dict(sorted(w.items(), key=lambda kv: (-kv[1], kv[0]))),
                   **concentration(w)}
    return {"n": len(pos), "risk_usdt": tot,
            "profiles": len({x.get("profile") for x in pos}), "by": by}


def changes(cur: Mapping, prev: Mapping | None) -> dict:
    """Qué cambió desde la medición anterior: dominante, su cuota y el HHI de cada dimensión."""
    if not prev or not prev.get("profile"):
        return {"previous": None}
    out = {}
    for win, _ in WINDOWS:
        for d, _ in DIMENSIONS:
            a = (cur["profile"][win]["dims"].get(d) or {}).get("by_n") or {}
            b = ((((prev["profile"].get(win) or {}).get("dims") or {}).get(d) or {})
                 .get("by_n") or {})
            if a.get("share") is None or b.get("share") is None:
                continue
            out[f"{win}.{d}"] = {"dominant_prev": b["dominant"], "dominant": a["dominant"],
                                 "share_prev": b["share"], "share": a["share"],
                                 "share_delta": a["share"] - b["share"],
                                 "hhi_delta": a["hhi"] - b["hhi"],
                                 "dominant_changed": a["dominant"] != b["dominant"]}
    ids = {x["id"] for x in cur.get("alerts") or []}
    pids = {x["id"] for x in prev.get("alerts") or []}
    return {"previous": prev.get("generated_at"), "dims": out,
            "alerts_new": sorted(ids - pids), "alerts_gone": sorted(pids - ids)}
