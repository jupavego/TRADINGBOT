"""La utilidad por perfil con su potencia, en la auditoría (T210). Puro.

Lo que el diagnóstico del 2026-11-23 tuvo que calcular a mano y la auditoría trae ahora sola:

- cada E[R] de perfil o de ventana con su **dmd** (corregida por la agrupación por día) y su
  lectura frente a 0; la de 7 días frente a los 7 anteriores, con la dmd de la diferencia; y el
  cambio del E[R] acumulado desde la auditoría anterior, con la suya;
- la **partición** topes completos / el resto, que es la que explica el signo;
- el **lado** y la **correlación diaria** entre perfiles: no son cuatro muestras independientes.

Por la quinta trampa de la skill, un Δ por debajo de su dmd se informa «dentro del ruido».
"""

from __future__ import annotations

from eim.analytics.audit import nullity
from eim.operation.report_utility import delta_row, pm, split_cell
from eim.paper import utility_read as ur


def _r(x, d: int = 3) -> str:
    return "—" if x is None else f"{x:+.{d}f}"


def annotate_deltas(deltas: dict, book: dict, prev_book: dict | None) -> None:
    """El cambio del E[R] acumulado desde la auditoría anterior, con su dmd y su lectura.

    Si la muestra anterior está dentro de la actual, el cambio lo ponen solo las operaciones
    nuevas: su dmd es la de «nuevas frente a anteriores», escalada por su peso (`cumulative_mde`).
    """
    metrics, prev_book = deltas.get("metrics") or {}, prev_book or {}
    icc = book.get("icc", 0.0)
    m, a, p = metrics.get("all.e_r"), book.get("all") or {}, prev_book.get("all") or {}
    if m and a.get("sd_r") and p.get("n"):
        per_day = (book.get("icc_detail") or {}).get("per_day", 1.0)
        _read(m, ur.cumulative_mde(a["sd_r"], int(p["n"]), int(a["n"]),
                                   max(1.0, 1 + (per_day - 1) * icc)))
    # los 7 días de ahora y los de la auditoría anterior son muestras distintas: Welch
    m, a, p = metrics.get("last7.e_r"), book.get("last7") or {}, prev_book.get("last7") or {}
    if m and a.get("n", 0) >= 2 and p.get("n", 0) >= 2:
        va, vp = _var(a, icc), _var(p, icc)
        _read(m, None if va is None or vp is None else ur.Z_MDE * (va + vp) ** 0.5)


def _var(s: dict, icc: float) -> float | None:
    """Varianza de la media de una ventana de 7 días, con su efecto de diseño por día. Una
    auditoría anterior a T210 no guarda `sd_r`: se saca de su IC 95 % (media ± 1,96·sd/√n)."""
    n, sd = s["n"], s.get("sd_r")
    if sd is None and s.get("e_r_ci") and all(x is not None for x in s["e_r_ci"]):
        sd = (s["e_r_ci"][1] - s["e_r_ci"][0]) / 2 / ur.Z_CI * n ** 0.5
    return None if sd is None else sd ** 2 / n * max(1.0, 1 + (n / 7 - 1) * icc)


def _read(m: dict, dmd: float | None) -> None:
    m["mde"] = dmd
    m["reading"] = ur.NO_SAMPLE if dmd is None else (ur.BELOW if abs(m["delta"]) < dmd
                                                     else ur.ABOVE)


def profile_lines(book: dict) -> list[str]:
    """Tabla por perfil: E[R] con su dmd y su lectura frente a 0, PnL y su partición."""
    out = ["### Perfil (con su potencia y su partición, T210)", "",
           "| Perfil | n | Acierto | E[R] neto | dmd | IC 95 % por días | Lectura frente a 0 "
           "| PnL USDT | Topes completos (n · USDT) | Resto (n · USDT) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in (book.get("by_profile") or {}).items():
        ci = s.get("ci95_day")
        out.append(f"| {k} | {s['n']} | {s['win_rate']:.1%} | {_r(s['e_r'])} | "
                   f"{pm(s.get('mde_r'))} | "
                   f"{'—' if not ci else f'{ci[0]:+.3f} … {ci[1]:+.3f}'} | "
                   f"{s.get('e_r_reading', '—')} | {s['pnl_usdt']:+.1f} | "
                   f"{' | '.join(split_cell(s))} |")
    return out + [""]


def week_lines(a: dict) -> list[str]:
    """Los últimos 7 días frente a los 7 anteriores, total y por perfil, con su dmd."""
    w = (a.get("book") or {}).get("week_delta") or {}
    if not w:
        return []
    out = ["### Los últimos 7 días frente a los 7 anteriores (T210)", "",
           f"{w.get('note', '')}. Nulidad del giro: {nullity.text(a, 't210_giro_semana')}; "
           f"del E[R] frente a 0: {nullity.text(a, 't210_er_cero')}.", "",
           "| Alcance | n ant. | n | E[R] ant. | E[R] | ΔE[R] | IC 95 % | dmd | Lectura |",
           "|---|--:|--:|--:|--:|--:|--:|--:|---|", delta_row("**TOTAL**", w.get("total") or {})]
    out += [delta_row(pid, d) for pid, d in (w.get("by_profile") or {}).items()]
    return out + [""]


def bullets(a: dict) -> list[str]:
    """Las dos líneas de §1: qué pone el signo y por qué los cuatro perfiles son una apuesta."""
    b = a.get("book") or {}
    s = (b.get("all") or {}).get("split") or {}
    out = []
    if (s.get("stops") or {}).get("n") is not None and b.get("all", {}).get("n"):
        wps = s.get("wins_per_stop")
        out.append(f"- Partición (T210): {s['stops']['n']} topes completos dejan "
                   f"{s['stops']['pnl_usdt']:+.1f} USDT y el resto ({s['rest']['n']}) "
                   f"{s['rest']['pnl_usdt']:+.1f}" + (f"; 1 tope ≈ {wps:.1f} ganancias" if wps
                                                       else "") + ".")
    c = ((b.get("week_delta") or {}).get("book") or {}).get("daily_corr") or {}
    if c.get("mean_rho") is not None:
        out.append(f"- Una apuesta, no cuatro (T210): correlación media de los resultados diarios "
                   f"ρ̄ = {c['mean_rho']:+.2f} entre {', '.join(c['eligible'])} "
                   f"({c['n_days']} días), ≈ {c['n_eff']:.1f} muestras independientes de "
                   f"{len(c['eligible'])}. Agrupación por día de `r`: ICC {b.get('icc', 0):.3f}.")
    return out


def console(a: dict) -> list[str]:
    """Una línea para la consola: el giro de la semana con su dmd, y qué pone el signo."""
    b = a.get("book") or {}
    t = (b.get("week_delta") or {}).get("total") or {}
    s = (b.get("last7") or {}).get("split") or {}
    c = ((b.get("week_delta") or {}).get("book") or {}).get("daily_corr") or {}
    if t.get("diff") is None:
        return []
    line = (f"SEMANA (T210): ΔE[R] {_r(t['diff'])} (dmd {pm(t.get('mde'))}) → {t['verdict']}")
    if (s.get("stops") or {}).get("n") is not None:
        line += (f" · 7 d: topes {s['stops']['n']} = {s['stops']['pnl_usdt']:+.0f}, resto "
                 f"{s['rest']['n']} = {s['rest']['pnl_usdt']:+.0f} USDT")
    if c.get("mean_rho") is not None:
        line += f" · ρ̄ {c['mean_rho']:+.2f} (≈ {c['n_eff']:.1f} de {len(c['eligible'])})"
    return [line]
