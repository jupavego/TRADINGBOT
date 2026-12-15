"""Informe de la auditoría (T159): Markdown completo y un resumen corto para la consola. Puro."""

from __future__ import annotations

from eim.analytics.audit import compose_render, nullity, utility
from eim.analytics.audit import sides as sides_mod
from eim.operation.report_utility import pm
from eim.paper import utility_read as ur


def _r(x, d=3) -> str:
    return "—" if x is None else f"{x:+.{d}f}"


def _p(x) -> str:
    return "—" if x is None else f"{x:.1%}"


def _row(name: str, s: dict) -> str:
    if not s.get("n"):
        return f"| {name} | 0 | — | — | — | — | — | — | — |"
    mark = "" if s.get("readable") else " ·"
    return (f"| {name}{mark} | {s['n']} | {_p(s['win_rate'])} | {_p(s.get('breakeven_win_rate'))} "
            f"| {_r(s['e_r'])} | {pm(s.get('mde_r'))} | {_r(s.get('cost_r'))} "
            f"| {_r(s.get('gross_r'))} | {s['pnl_usdt']:+.1f} |")


# T210: cada E[R] lleva al lado su diferencia mínima detectable (dmd)
HEAD = ("| Grupo | n | Acierto | Equilibrio | E[R] neto | dmd | Costo R | Bruto R | PnL USDT |\n"
        "|---|---|---|---|---|---|---|---|---|")


def sides_line(a: dict) -> str:
    """T215 criterio 1: el reparto por lado y lo que el veto dejó fuera, por marco."""
    b = a["book"].get("sides") or {}
    if not b.get("n"):
        return ""
    out = sides_mod.text(b, (a.get("sides") or {}).get("contrast"))
    veto = [f"{g['timeframe']} {(g.get('blocked') or {})['long']}L/"
            f"{(g.get('blocked') or {})['short']}C"
            for g in a.get("gates") or [] if (g.get("blocked") or {}).get("n")]
    if veto:
        out += f" · `contra_tendencia` dejó fuera {', '.join(veto)}"
    return out


def sides_lines(a: dict) -> list[str]:
    """Sección del lado: los dos lados en la sombra y el signo de cada puerta (T215)."""
    s = a.get("sides") or {}
    c, signs = s.get("contrast") or {}, s.get("gate_signs") or []
    out = ["", "## 6. El lado del libro y el signo de las puertas (T215)", "",
           f"- Reparto: {sides_line(a) or 'sin operaciones'}", ""]
    if c.get("n"):
        g, raw, dg = c["grouped"], c["by_side"], c["diff_grouped"]
        out += [f"**Los dos lados en la {c['universe']}** ({c['n']} ideas). El veredicto sale del "
                "agrupado por vela de apertura, que no infla la muestra con ideas solapadas.", "",
                "| Lado | ideas | E[R] por idea | velas | E[R] por vela |", "|---|---|---|---|---|"]
        for k, name in (("long", "largo"), ("short", "corto")):
            out.append(f"| {name} | {raw[k]['n']} | {_r(raw[k]['e_r'])} | {g[k]['n']} "
                       f"| {_r(g[k]['e_r'])} |")
        out += ["", f"Diferencia largo − corto: **{_r(dg['diff'])} R** con mínimo detectable "
                f"{_r(dg['mdd'])} → **{c['verdict']}**"
                + ("" if c.get("reads") else " · muestra corta, no se lee"), "",
                f"Nulidad del contraste: {nullity.text(a, 't215_contraste_lados')}.", ""]
    if signs:
        span = max((x.get("span_days") or 0) for x in signs)
        out += [f"**El signo de cada puerta** en los {span:.0f} d de velas del disco: el retorno "
                f"de las {signs[0].get('horizon_h')} h siguientes **desde el instante en que "
                "gira**, un dato por giro (promediar las velas del tramo inventa signo, porque su "
                "ventana cae ya al otro lado del giro).", "",
                "| Puerta | giros ↑/↓ | ret. ↑ | ret. ↓ | diferencia | mín. detectable "
                "| lectura |", "|---|---|---|---|---|---|---|"]
        for x in signs:
            d = f"{_r(x['diff_pct'])} % | {_r(x['mdd_pct'])} %" if x.get("reads") else "— | —"
            out.append(f"| {x['timeframe']} ({x['htf']} EMA{x['fast']}/{x['slow']}) | "
                       f"{x['up']['stretches']}/{x['down']['stretches']} | "
                       f"{_r(x['up']['ret_pct'])} % | {_r(x['down']['ret_pct'])} % | {d} "
                       f"| {x['verdict']} |")
        out += ["", f"Nulidad del signo: {nullity.text(a, 't215_signo_puerta')}.", "",
                "Mientras la lectura de una puerta no sea «distingue (alcista rinde mejor)», "
                "acelerarla, invertirla o acortar sus EMAs cambia sesgo por ruido o por una "
                "ventana: es una entrada nueva, T139 la cerró con P1 y la decisión es ◆ del "
                "usuario, con pre-registro y contando en la familia de Holm (T49).", ""]
    return out


def _impact(o: dict) -> str:
    u = "" if o["impact_usdt"] is None else f"{o['impact_usdt']:.0f} USDT"
    r = "" if o["impact_r_per_op"] is None else f"{o['impact_r_per_op']:+.3f} R/op"
    return " · ".join(x for x in (u, r) if x) or "—"


def markdown(a: dict) -> str:
    b = a["book"]
    s = b["all"]
    lines = [f"# Auditoría periódica EIM — {a['generated_at'][:10]}", "",
             f"**Modo: SIMULADO.** Generado {a['generated_at']} por `python -m eim.analytics.audit` "
             f"(T159). Universo: {b['universe']}; {b['rows_official']} de {b['rows_total']} filas "
             f"cuentan (excluidas: {b['excluded']}).", "",
             "## 1. Resultado", ""]
    if s.get("n"):
        cd = s.get("ci95_day") or [None, None]
        lines += [f"- E[R] neto **{_r(s['e_r'])} R/op** (IC 95 % {_r(s['e_r_ci'][0])} … "
                  f"{_r(s['e_r_ci'][1])} si las operaciones fueran independientes; por días "
                  f"{_r(cd[0])} … {_r(cd[1])}; dmd {pm(s.get('mde_r'))}: "
                  f"{s.get('e_r_reading', '—')}), bruto **{_r(s.get('gross_r'))}**, costo "
                  f"{_r(s.get('cost_r'))} R ({s.get('cost_bps_median') or 0:.1f} pb mediana).",
                  f"- Acierto {_p(s['win_rate'])} frente a equilibrio "
                  f"{_p(s.get('breakeven_win_rate'))}; ganadora {_r(s['avg_win_r'])} R, perdedora "
                  f"{_r(s['avg_loss_r'])} R. PnL {s['pnl_usdt']:+.1f} USDT, fricción "
                  f"{s['cost_usdt']:.1f} USDT.",
                  f"- Lado (T215): {sides_line(a) or 'sin operaciones'}.",
                  *compose_render.bullet(a.get("composition")),       # T219: avisos arriba
                  *utility.bullets(a), ""]
    lines += [HEAD, _row("todo", s), _row("últimos 28 d", b["last28"]),
              _row("7 d anteriores", b.get("prev7") or {}), _row("últimos 7 d", b["last7"]), ""]
    lines += utility.week_lines(a) + utility.profile_lines(b)
    for title, key in (("Marco", "by_timeframe"),
                       ("Tipo de entrada", "by_kind"), ("Salida", "by_reason"),
                       ("Apalancamiento", "by_leverage"), ("Estrategia", "by_strategy")):
        lines += [f"### {title}", "", HEAD] + [_row(k, v) for k, v in b[key].items()] + [""]
    lines += ["`·` = menos de 20 operaciones: se lista, no se lee como resultado.", "",
              "## 2. Oportunidades (impacto sobre la muestra observada; cota, no promesa)", "",
              "| # | Categoría | Oportunidad | Evidencia | Impacto | Vía | Ref. | Nulidad (T216) |",
              "|---|---|---|---|---|---|---|---|"]
    for i, o in enumerate(a["opportunities"], 1):
        nul = (o.get("nullity") or {}).get("text", "**sin nulidad**")
        lines.append(f"| {i} | {o['category']} | {o['title']} | {o['evidence']} | {_impact(o)} "
                     f"| {o['route']} | {o['ref']} | {nul} |")
    lines += ["", "## 3. Disparadores (BACKLOG T145) y salud de datos", "",
              "| Disparador | Valor | Umbral | ¿Saltó? | Acción |", "|---|---|---|---|---|"]
    for t in a["triggers"]:
        v = "sin medir" if t["value"] is None else f"{t['value']:.4g}"
        state = "**SÍ**" if t["fired"] else ("cerca" if t.get("near") else "no")
        lines.append(f"| {t['text']} | {v} | {t['threshold']} | {state} | {t['action']} |")
    for key, tf in (("calibration", "1h"), ("calibration_4h", "4h")):
        c = a.get(key) or {}
        if c.get("n_evaluated"):
            d = c.get("directional") or {}
            lines += ["", f"**Calibración BTCUSDT {tf}** (`/v2/calibration`): "
                      f"{c['n_evaluated']} pronósticos (efectiva ≈{c.get('n_effective', 0):.1f}), "
                      f"Brier skill {c.get('brier_skill', 0):+.3f}, acierto direccional "
                      f"{d.get('accuracy') or 0:.1%}, ECE {c.get('ece') or 0:.3f}. Nulidad del "
                      f"Brier skill: {nullity.text(a, 'calib_brier_skill')}; del ECE: "
                      f"{nullity.text(a, 'calib_ece')}."]
    lines += ["", "## 4. Cambios desde la auditoría anterior", ""]
    d = a["deltas"]
    if not d.get("previous"):
        lines.append("Primera auditoría: es la línea base.")
    else:
        lines.append(f"Anterior: {d['previous']}.")
        lines += [f"- `{k}`: {m['prev']:.4g} → {m['cur']:.4g} ({m['delta']:+.4g}"
                  + (f"; dmd {pm(m.get('mde'))}: {m['reading']}" if "reading" in m else "")
                  + ")" for k, m in d["metrics"].items()]
        lines += [f"- Oportunidades nuevas: {', '.join(d['new']) or 'ninguna'}; resueltas: "
                  f"{', '.join(d['gone']) or 'ninguna'}; disparadores nuevos: "
                  f"{', '.join(d['triggers_new']) or 'ninguno'}."]
    return "\n".join(lines + nursery_lines(a.get("nursery") or {}) + sides_lines(a)
                     + nullity.lines(a) + compose_render.lines(a.get("composition"))
                     + literature_lines(a.get("literature") or {})) + "\n"


def literature_lines(b: dict) -> list[str]:
    """La línea de la biblioteca (T232): describe la última re-medición; no decide nada."""
    if not b:
        return ["", "Biblioteca (T232): sin re-medición todavía (`reports/literature/aprende_*`)."]
    return ["", f"{b.get('line')} (re-medición del {b.get('date')}; pre-registro "
            "`PLAN/notas/T232_preregistro.md`)."]


def nursery_lines(n: dict) -> list[str]:
    """Sección de la cantera (T172, nota §9.4): describe; no es una mirada del escalafón."""
    out = ["", "## 5. Cantera (fase 27, T172)", ""]
    if not n:
        return out + ["Sin resumen: corre `python -m eim.nursery report` (lo deja en "
                      "`reports/nursery/latest.json`)."]
    out.append(f"Lectura del {n.get('date')} (día {n.get('elapsed_days')}, revisiones "
               f"{n.get('reviews_done')}): etapas {n.get('stages')}, {n.get('n_closed')} cierres, "
               f"rentabilidad neta mediana {n.get('median_net_return_pct')} % frente a comprar y "
               f"mantener {n.get('buy_hold_pct')} %, {n.get('events')} eventos de AUTO_ADAPT. "
               "Describe; ascensos y bajas solo en las revisiones mensuales.")
    out += [f"- [{o['route']}] {o['text']}" for o in n.get("opportunities") or []]
    return out


def console(a: dict) -> str:
    """Lo mínimo que la skill necesita leer (≈ 25 líneas)."""
    s = a["book"]["all"]
    out = [f"AUDITORÍA {a['generated_at']} · SIMULADO · n={s.get('n', 0)}"]
    if s.get("n"):
        out.append(f"E[R] {_r(s['e_r'])} [{_r(s['e_r_ci'][0])},{_r(s['e_r_ci'][1])}] dmd "
                   f"{pm(s.get('mde_r'))} · bruto "
                   f"{_r(s.get('gross_r'))} · costo {_r(s.get('cost_r'))} · acierto "
                   f"{_p(s['win_rate'])}/eq {_p(s.get('breakeven_win_rate'))} · PnL "
                   f"{s['pnl_usdt']:+.0f}")
    l7 = a["book"]["last7"]
    if l7.get("n"):
        out.append(f"7 d: n={l7['n']} E[R] {_r(l7['e_r'])} (dmd {pm(l7.get('mde_r'))}) costo "
                   f"{_r(l7.get('cost_r'))}")
    out += utility.console(a)
    sl = sides_line(a)
    if sl:
        out.append(f"LADO: {sl}")
    out += compose_render.console(a.get("composition"))     # T219: composición y avisos
    signs = (a.get("sides") or {}).get("gate_signs") or []
    if signs:
        out.append("PUERTAS: " + " · ".join(
            f"{x['timeframe']} {x['verdict']} ({x['stretches']} tramos"
            + (f", dif {_r(x['diff_pct'])} ± {_r(x['mdd_pct'])} %)" if x.get("reads") else ")")
            for x in signs))
    out.append("OPORTUNIDADES:")
    out += [f" {i}. [{o['category']}] {o['title']} — {_impact(o)} — vía: {o['route']} ({o['ref']})"
            for i, o in enumerate(a["opportunities"], 1)]
    fired = [t for t in a["triggers"] if t["fired"]]
    near = [t for t in a["triggers"] if t.get("near")]
    out.append("DISPARADORES: " + (", ".join(f"{t['id']}={t['value']:.4g}" for t in fired)
                                   if fired else "ninguno")
               + (" · cerca: " + ", ".join(f"{t['id']}={t['value']:.4g}/{t['threshold']}"
                                          for t in near) if near else ""))
    d = a["deltas"]
    if d.get("previous"):
        ch = [f"{k} {m['delta']:+.3g}" + (f" (dmd {pm(m.get('mde'))}: "
                                           f"{'ruido' if m['reading'] == ur.BELOW else 'fuera'})"
                                           if m.get("mde") else "")
              for k, m in d["metrics"].items() if m["delta"]]
        out.append(f"DESDE {d['previous'][:10]}: " + ("; ".join(ch) or "sin cambios"))
        out.append(f" nuevas: {d['new'] or '—'} · resueltas: {d['gone'] or '—'}")
    else:
        out.append("PRIMERA AUDITORÍA (línea base)")
    n = a.get("nursery") or {}
    if n:
        out.append(f"CANTERA {n.get('date')}: día {n.get('elapsed_days')}, etapas "
                   f"{n.get('stages')}, revisiones {n.get('reviews_done')}")
    if a.get("nulls"):
        out.append(nullity.console(a))
    if (a.get("literature") or {}).get("line"):
        out.append(a["literature"]["line"])
    out.append(f"INFORME: {a['paths']['md']}")
    return "\n".join(out)
