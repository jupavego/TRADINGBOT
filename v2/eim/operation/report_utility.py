"""Sección «La utilidad, con su potencia» del informe semanal (T210).

El 2026-11-23 hubo que calcular a mano que el «giro» de W46 → W47 (+0,0485 R/op) estaba muy por
debajo de lo que dos semanas pueden distinguir (0,121 R/op), que el signo lo ponían los topes
completos y que los cuatro perfiles eran casi una sola apuesta. Esta sección lo trae siempre: cada
ΔE[R] con su dmd y su lectura, la partición topes / resto y la correlación entre perfiles.
"""

from __future__ import annotations

from eim.paper.utility_read import BELOW


def _n(x, fmt: str = "{:+.3f}") -> str:
    return "—" if x is None else fmt.format(x)


def pm(x) -> str:
    """La dmd con su «±», o «—» si no hay muestra para calcularla."""
    return "—" if x is None else f"±{x:.3f}"


def split_cell(b: dict) -> tuple[str, str]:
    """(topes completos, el resto) como «n · USDT», para cualquier bloque con `split`."""
    s = b.get("split") or {}
    st, rest = s.get("stops") or {}, s.get("rest") or {}
    if not st and not rest:
        return "—", "—"
    return (f"{st.get('n', 0)} · {st.get('pnl_usdt', 0.0):+,.1f}",
            f"{rest.get('n', 0)} · {rest.get('pnl_usdt', 0.0):+,.1f}")


def _reading(d: dict) -> str:
    v = d.get("verdict") or "—"
    return f"**{v}**" if v == BELOW else v


def delta_row(name: str, d: dict) -> str:
    ci = d.get("ci95")
    return (f"| {name} | {d.get('n_prev', 0)} | {d.get('n', 0)} | {_n(d.get('prev_mean_r'))} "
            f"| {_n(d.get('mean_r'))} | {_n(d.get('diff'))} "
            f"| {'—' if not ci else f'{ci[0]:+.3f} … {ci[1]:+.3f}'} | {pm(d.get('mde'))} "
            f"| {_reading(d)} |")


def utility_lines(rep: dict) -> list[str]:
    u, off = rep.get("utility") or {}, rep.get("official") or {}
    out = ["", "## La utilidad, con su potencia (T210)", ""]
    if not u.get("available"):
        return out + [u.get("note") or "Sin libro: no se publica ΔE[R].", ""]
    out += [f"{u.get('note', '')}.", "",
            "**ΔE[R] de esta semana frente a la anterior** (R por operación, universo "
            "oficial):", "",
            "| Alcance | n ant. | n | E[R] ant. | E[R] | ΔE[R] | IC 95 % | dmd | Lectura |",
            "|---|--:|--:|--:|--:|--:|--:|--:|---|", delta_row("**TOTAL**", u.get("total") or {})]
    out += [delta_row(pid, d) for pid, d in (u.get("by_profile") or {}).items()]
    t = u.get("total") or {}
    if t.get("n_needed"):
        out += ["", f"Para distinguir el ΔE[R] total observado ({_n(t.get('diff'))} R/op) harían "
                f"falta ≈ {t['n_needed']:,} operaciones por lado, ≈ "
                f"{_n(t.get('periods_needed'), '{:.0f}')} {u.get('unit', 'periodos')} como estas."]
    out += _split_lines(off) + _corr_lines(off.get("sides") or {}, u.get("book") or {})
    return out + [""]


def _split_lines(off: dict) -> list[str]:
    s = off.get("split") or {}
    if not (s.get("stops") or {}).get("n") and not (s.get("rest") or {}).get("n"):
        return []
    wps = s.get("wins_per_stop")
    return ["", f"**Qué pone el signo:** {s['stops']['n']} topes completos dejan "
            f"{s['stops']['pnl_usdt']:+,.1f} USDT y las otras {s['rest']['n']} operaciones "
            f"{s['rest']['pnl_usdt']:+,.1f}; un tope cuesta de media "
            f"{_n(s.get('stop_mean_usdt'), '{:+,.1f}')} USDT y una ganancia deja "
            f"{_n(s.get('win_mean_usdt'), '{:+,.1f}')}"
            + (f" (1 tope ≈ {wps:.1f} ganancias)" if wps else "") + f". {s.get('definition', '')}."]


def _corr_lines(week: dict, book: dict) -> list[str]:
    """El lado de la semana y del libro, y la correlación diaria de TODO el libro (con 7 días no
    se lee una correlación)."""
    sd, c = book.get("sides") or {}, book.get("daily_corr") or {}
    if not sd.get("n"):
        return []
    out = ["", "**Una apuesta, no cuatro:** "
           + (f"esta semana {week['short']} de {week['n']} operaciones son cortas "
              f"({_n(week.get('short_share'), '{:.0%}')}); " if week.get("n") else "")
           + f"en todo el libro {sd['short']} de {sd['n']} "
           f"({_n(sd.get('short_share'), '{:.0%}')})."]
    if c.get("mean_rho") is not None:
        out[-1] += (f" Correlación media de los resultados diarios del libro entre "
                    f"{', '.join(c.get('eligible') or [])}: ρ̄ = {c['mean_rho']:+.2f} en "
                    f"{c['n_days']} días, ≈ {_n(c.get('n_eff'), '{:.1f}')} muestras independientes "
                    f"de {len(c.get('eligible') or [])}.")
    pairs = [f"{p['a']}–{p['b']} {_n(p.get('rho'), '{:+.2f}')}" for p in c.get("pairs") or []]
    if pairs:
        out += ["", f"Por par: {'; '.join(pairs)}. {c.get('note', '')}."]
    return out
