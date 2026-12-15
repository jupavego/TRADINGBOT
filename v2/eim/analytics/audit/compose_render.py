"""La composición del libro en el informe y en la consola (T219). Puro: bloque → texto.

Los avisos van arriba (§1 y primeras líneas de la consola), no en una nota al pie; el detalle va en
la §8 del informe de la auditoría y en el informe diario (`reports/audit/composicion_<fecha>.md`).
"""

from __future__ import annotations

from collections.abc import Mapping

from eim.analytics.audit import composition, drift, independence

SHORT = {"side": "lado", "timeframe": "marco", "profile": "perfil", "strategy": "estrategia",
         "leverage": "apal.", "regime": "régimen"}
TOP = 6                     # categorías por dimensión en el detalle del informe


def _p(x) -> str:
    return "—" if x is None else f"{x:.1%}"


def _u(x) -> str:
    return "—" if x is None else f"{x:+,.1f}".replace(",", " ")


def _pp(x) -> str:
    return "—" if x is None else f"{100 * x:+.1f} pp"


def _days(x) -> str:
    return "—" if x is None else f"hace {x:.1f} d"


def alerts_line(c: Mapping) -> str:
    al = c.get("alerts") or []
    if not al:
        return "ninguno: la composición no se aparta del diseño en ningún umbral"
    return f"{len(al)} — " + "; ".join(a["title"] for a in al)


def bullet(c: Mapping | None) -> list[str]:
    """La línea de §1: los avisos con nombre propio, para que no queden en una nota al pie."""
    if not c:
        return []
    return [f"- **Avisos de composición (T219):** {alerts_line(c)}. Describen; no abren ni "
            "cierran nada (T145 D). Detalle en §8."]


def _dominants(win: Mapping) -> str:
    parts = []
    for d, _ in composition.DIMENSIONS:
        b = win["dims"][d]["by_n"]
        if b["share"] is not None:
            parts.append(f"{SHORT[d]} {b['dominant']} {b['share']:.0%}")
    return " · ".join(parts)


def console(c: Mapping | None) -> list[str]:
    """Hasta tres líneas y una por aviso: composición, independencia, contabilidades, avisos."""
    if not c:
        return []
    pr, live = c["profile"], c.get("live") or {}
    win = pr["last"] if pr["last"]["n"] else pr["all"]
    tag = f"{pr['days']} d" if pr["last"]["n"] else "todo"
    line = f"COMPOSICIÓN (T219, {tag}, n={win['n']}): {_dominants(win) or 'sin operaciones'}"
    if live.get("n"):
        tf = live["by"]["timeframe"]
        line += f" · riesgo vivo {tf['dominant']} {tf['share']:.0%} ({live['n']} pos.)"
    ch = c.get("changes") or {}
    if ch.get("previous"):
        line += (f" · avisos nuevos {ch['alerts_new'] or '—'}, resueltos "
                 f"{ch['alerts_gone'] or '—'}")
    out = [line, f"INDEPENDENCIA: {independence.text(c.get('independence') or {})}"]
    acc = c.get("accounts") or {}
    if acc.get("available"):
        t = acc["total"]
        bits = [f"libro {_u(t['book']['pnl_usdt'])}"]
        for k, name in (("accounting", "accounting"), ("cards", "fichas")):
            if t.get(k):
                d = t[f"d_{k}"]
                bits.append(f"{name} {_u(t[k]['pnl_usdt'])} (Δ {_u(d['usdt'])}, {_pp(d['pp'])})")
        out.append(f"CONTABILIDADES ({acc['symbol']}): " + " · ".join(bits))
    al = c.get("alerts") or []
    out.append(f"AVISOS (T219): {len(al) or 'ninguno'}")
    out += [f" ⚠ {a['title']}: {a['evidence']}" for a in al]
    return out


def _dim_rows(pr: Mapping, ch: Mapping) -> list[str]:
    out = ["| Dimensión | Ventana | n | k | Dominante | Cuota (n) | HHI (n) | ≈ equivalentes "
           "| Cuota del riesgo | HHI (riesgo) | Δ cuota desde la anterior |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d, label in composition.DIMENSIONS:
        for win, wname in composition.WINDOWS:
            x = pr[win]["dims"][d]
            b, r = x["by_n"], x["by_risk"]
            if b["share"] is None:
                continue
            rs = (x["categories"].get(b["dominant"]) or {}).get("risk_share")
            dc = (ch.get("dims") or {}).get(f"{win}.{d}")
            delta = "—" if not dc else (f"{100 * dc['share_delta']:+.1f} pp"
                                         + (f" (antes {dc['dominant_prev']})"
                                            if dc["dominant_changed"] else ""))
            rh = "—" if r["hhi"] is None else f"{r['hhi']:.3f}"
            out.append(f"| {label} | {wname} | {x['n']} | {b['k']} | {b['dominant']} "
                       f"| {_p(b['share'])} | {b['hhi']:.3f} | {b['n_equiv']:.1f} | {_p(rs)} "
                       f"| {rh} | {delta} |")
    return out


def _detail(pr: Mapping) -> list[str]:
    out = []
    for d, label in composition.DIMENSIONS:
        cats = pr["all"]["dims"][d]["categories"]
        if not cats:
            continue
        top = list(cats.items())[:TOP]
        rest = len(cats) - len(top)
        out.append(f"- {label}: " + ", ".join(f"{k} {v['n']} ({v['share']:.1%})" for k, v in top)
                   + (f" y {rest} más" if rest > 0 else ""))
    return out


def _accounts(acc: Mapping) -> list[str]:
    if not acc.get("available"):
        return [f"Sin comparar: {acc.get('why', 'sin datos')}.", ""]
    out = [f"Símbolo {acc['symbol']} (la vista es por símbolo; {acc['left_out']} operaciones "
           "oficiales de otros símbolos quedan fuera de la comparación). Referencia: el libro "
           "oficial (T144). Δ = contabilidad − libro, en USDT y en puntos del capital inicial.", "",
           "| Perfil | Libro oficial | `accounting` | Fichas del panel | Δ `accounting` "
           "| Δ fichas |", "|---|---|---|---|---|---|"]

    def cell(v):
        return "—" if not v else f"{_u(v['pnl_usdt'])} ({v['n']})"

    def dl(d):
        return "—" if not d else f"{_u(d['usdt'])} · {_pp(d['pp'])}"

    for pid, b in list(acc["by_profile"].items()) + [("**total**", acc["total"])]:
        out.append(f"| {pid} | {cell(b['book'])} | {cell(b['accounting'])} | {cell(b['cards'])} "
                   f"| {dl(b['d_accounting'])} | {dl(b['d_cards'])} |")
    return out + ["", "Entre paréntesis, el número de operaciones: si no coincide, la diferencia "
                  "es de **cobertura** (qué operaciones cuenta cada una), no de cálculo.", ""]


def lines(c: Mapping | None, title: str = "## 8. La composición del libro (T219)") -> list[str]:
    """La sección del informe: avisos, reparto, riesgo vivo, actividad, contabilidades e
    independencia."""
    if not c:
        return []
    th, pr, live = c["thresholds"], c["profile"], c.get("live") or {}
    out = ["", title, "",
           f"Describe; no corrige (T145 D). Universo: {c['universe']}. Umbrales en el código "
           f"(`eim/analytics/audit/drift.py`, `accounts.py`): perfil parado ≥ {th['idle_days']} d "
           f"con ≥ {th['idle_rejects']} rechazos; un lado > {th['side_max_share']:.0%} de "
           f"{pr['days']} d (mínimo {th['side_min_n']}) o ≥ {th['side_absent_days']} d sin abrir "
           f"mientras el otro abre; riesgo vivo > {th['live_max_share']['timeframe']:.0%} en un "
           f"marco o > {th['live_max_share']['strategy']:.0%} en una estrategia (≥ "
           f"{th['live_min_positions']} posiciones); fichas > {th['accounts_tol_usdt']:.0f} USDT "
           f"y > {th['accounts_tol_pct']:.0%} del capital frente al libro.", "", "### Avisos", ""]
    al = c.get("alerts") or []
    if al:
        out += ["| Aviso | Qué | Evidencia | Umbral |", "|---|---|---|---|"]
        out += [f"| `{a['id']}` | {a['title']} | {a['evidence']} | {a['threshold']} |" for a in al]
    else:
        out.append(alerts_line(c) + ".")
    ch = c.get("changes") or {}
    if ch.get("previous"):
        out += ["", f"Desde {ch['previous']}: avisos nuevos {ch['alerts_new'] or 'ninguno'}; "
                f"resueltos {ch['alerts_gone'] or 'ninguno'}."]
    out += ["", "### Reparto y concentración", "",
            "HHI = Σ cuota² (1 = todo en una categoría; 1/k = repartido por igual); "
            "«≈ equivalentes» = 1 / HHI. Riesgo = |PnL / R| de cada operación.", ""]
    out += _dim_rows(pr, ch) + ["", "Detalle (todo el libro):", ""] + _detail(pr)
    out += ["", "### Riesgo vivo (posiciones abiertas de la vista)", ""]
    if live.get("n"):
        out.append(f"{live['n']} posiciones de {live['profiles']} perfil(es), "
                   f"{live['risk_usdt']:.1f} USDT de riesgo:")
        for dim in composition.LIVE_DIMENSIONS:
            b = live["by"][dim]
            out.append(f"- {composition.LABEL.get(dim, dim)}: " + ", ".join(
                f"{k} {v:.1f} ({v / live['risk_usdt']:.0%})" if live["risk_usdt"] else k
                for k, v in b["weights"].items()))
    else:
        out.append("Ninguna posición abierta en la vista (o sin vista): no hay riesgo vivo que "
                   "repartir.")
    out += ["", "### Actividad por perfil", "",
            "| Perfil | Última apertura (UTC) | Días sin abrir | Abiertas | Rechazos | Motivos |",
            "|---|---|---|---|---|---|"]
    for pid, a in (c.get("activity") or {}).items():
        rej = a.get("rejections")
        rj = "sin medir" if rej is None else (("≥ " if rej.get("truncated") else "")
                                              + f"{rej['n']} en {rej['days']} d")
        why = "—" if not rej else ", ".join(f"{k} {v}" for k, v in rej["codes"].items()) or "—"
        idle = "—" if a.get("idle_days") is None else f"{a['idle_days']:.1f}"
        out.append(f"| {pid} | {drift._date(a.get('last_open_t'))} | {idle} | {a['n_open']} "
                   f"| {rj} | {why} |")
    s = c.get("sides") or {}
    out += ["", "Última apertura por lado: " + " · ".join(
        f"{k} {'nunca' if v.get('never') else drift._date(v['last_open_t'])} "
        f"({_days(v['days'])})" for k, v in s.items()), "",
        "### Las contabilidades, comparadas", ""]
    out += _accounts(c.get("accounts") or {})
    ind = c.get("independence") or {}
    out += ["### Independencia efectiva", "", f"{independence.text(ind)}.", ""]
    if ind.get("n"):
        g = ", ".join(f"{'/'.join(x['timeframes'])} → {x['htf']} EMA{x['fast']}/{x['slow']}"
                      for x in ind.get("gates") or [])
        out += [f"- Perfiles que comparten idea: {ind['profiles_per_idea']:.2f} perfiles por "
                f"idea; {ind['shared_ideas_share']:.0%} de las ideas las toma más de uno.",
                f"- Marcos y puertas: {g or 'sin puertas declaradas'}. En {ind['same_side_days']}"
                f" de {ind['multi_tf_days']} días con varios marcos abriendo, todos abrieron del "
                "mismo lado.",
                f"- Muestra efectiva para leer medias: n / efecto de diseño = {ind['n']} / "
                f"{ind['deff']:.2f} ≈ {ind['n_eff']:.0f} (ICC por día {ind['icc']:.3f}, T210). "
                "Ninguna lectura debe contar las n operaciones como n muestras ni los perfiles "
                "como muestras independientes.", ""]
    return out
