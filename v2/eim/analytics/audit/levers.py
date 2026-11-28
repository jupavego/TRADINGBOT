"""Palancas de rentabilidad, disparadores y diferencias entre auditorías (T159). Puro.

Cada oportunidad lleva su **vía**, que es lo que la sesión puede hacer con ella sin reabrir una
decisión del usuario (`PLAN/ESTADO_PROYECTO.md` §4):

- `auto`: ya es una adaptación de `AUTO_ADAPT` (`eim/paper/t143_config.py`); solo se vigila.
- `variante`: se prueba en una corrida aparte (`EIM_PAPER_VARIANTS`), nunca en la oficial de T31.
- `◆`: necesita al usuario (catálogo, perfiles, umbral nuevo de riesgo).
- `cerrada`: una decisión vinculante la cerró (T134 salidas, T137 stop, T139 entradas, T145 D).

El impacto es lo que la palanca habría cambiado **en la muestra observada**, en USDT y en R por
operación. Es una cota, no una promesa: no corrige por selección ni por régimen.
"""

from __future__ import annotations

import math

from eim.analytics.audit import opp, sides

ALPHA = 0.05                # catálogo: p de Holm sobre el bruto (T175)
TF_MAX_COST_R = 0.15        # mismo umbral que `EXEC_T143.tf_max_cost_r`
TAIL_SHARE = 0.40           # las 5 peores pérdidas pesan ≥ 40 % de toda la pérdida
MIN_N = 20
VARIANT_MIN_N = 30
FUNDING_TRIGGER = 0.04      # BACKLOG T145 (3): ≥ 4 % anual en 12 meses móviles → reabrir B
L2_TRIGGER_DAYS = 365       # BACKLOG T145 (4): un año de libro L2 propio → valorar A
HFT_MIN_COMPLETE = 0.99     # T78
CALIB_BIAS = 0.05           # 5 pp entre probabilidad media y frecuencia real de un escenario
CALIB_MIN_EFF = 10          # T175: muestra efectiva mínima para leer una calibración
NEAR = 0.75                 # un disparador «cerca» al 75 % de su umbral
SIDE_SKEW = 0.70            # T215: desde qué reparto el libro es «una sola apuesta»


_opp = opp              # la forma de una oportunidad vive en el paquete (la comparte T215)


def gate_opps(gates: list[dict] | None) -> list[dict]:
    """T212: la puerta del marco mayor que lleva tiempo en contra del tramo reciente.

    Informativa por definición: cambiar la puerta es una entrada nueva y T139 la cerró con P1, así
    que la auditoría dice cuánto lleva en contra y cuántas ideas dejó fuera, y nada más.
    """
    out = []
    for g in gates or []:
        if not g.get("disagrees"):
            continue
        b = g.get("blocked") or {}
        ev = (f"{g['label']} desde hace {g['hours']:.0f} h con el precio {g['move_pct']:+.1f} % "
              f"frente al {'mínimo' if g['extreme_kind'] == 'min' else 'máximo'} de "
              f"{g['thresholds']['window_h'] / 24:.0f} d")
        if b.get("n"):
            ev += (f"; dejó fuera {b['ideas']} ideas en {b['window_h']:.0f} h "
                   f"({b['n']} rechazos: {b['long']} largos, {b['short']} cortos)")
        out.append(_opp(f"puerta_tarde_{g['timeframe']}", "dirección",
                        f"La puerta de {g['timeframe']} va en contra del tramo reciente", ev,
                        "cerrada (T139 P1: el retraso se mide, no se cambia)", "T212"))
    return out


def opportunities(k: dict, variant: dict | None = None,
                  calib: dict | None = None, calib_4h: dict | None = None,
                  gates: list[dict] | None = None, contrast: dict | None = None,
                  signs: list[dict] | None = None) -> list[dict]:
    """Oportunidades ordenadas por impacto en USDT (las informativas, al final)."""
    out: list[dict] = []
    a = k.get("all", {})
    if not a.get("n"):
        return out
    if a.get("gross_r") is not None and a["gross_r"] <= 0:
        out.append(_opp("sin_bruto", "medición", "Sin ventaja bruta: el costo solo reduce la pérdida",
                        f"bruto {a['gross_r']:+.3f} R/op = neto {a['e_r']:+.3f} + costo "
                        f"{a['cost_r']:.3f} (n={a['n']})", "cerrada", "T139 P1 · T145 D"))
    for tf, s in k.get("by_timeframe", {}).items():
        if s.get("readable") and (s.get("cost_r") or 0) >= TF_MAX_COST_R:
            best = max(k["by_timeframe"].values(), key=lambda x: x.get("e_r", -9))
            warn = " · OJO: es el marco menos malo, retirarlo empeora" if best is s else ""
            out.append(_opp(f"marco_caro_{tf}", "costo", f"Marco {tf} con costo ≥ {TF_MAX_COST_R} R",
                            f"costo {s['cost_r']:.3f} R/op, E[R] {s['e_r']:+.3f}, n={s['n']}, "
                            f"PnL {s['pnl_usdt']:+.1f} USDT{warn}", "auto (tf_max_cost_r)", "T143",
                            -s["pnl_usdt"], -s["e_r"]))
    t = k.get("taker", {})
    if t.get("n_market", 0) >= MIN_N:
        out.append(_opp("maker", "costo", "Entradas a mercado que podrían ir como límite",
                        f"{t['n_market']} de {a['n']} a mercado ({t['share_market']:.0%}); "
                        "solo la diferencia de comisión de entrada", "auto (maker_entry_timeframes)",
                        "T143", t["usdt"], t.get("r_per_op")))
    if a.get("pnl_usdt", 0) < 0 and a.get("cost_usdt", 0) >= -a["pnl_usdt"]:
        out.append(_opp("friccion", "costo", "La fricción supera a la pérdida neta",
                        f"costo {a['cost_usdt']:.1f} USDT frente a PnL {a['pnl_usdt']:+.1f}",
                        "auto · variante", "T143"))
    if a.get("worst5_share", 0) >= TAIL_SHARE:
        lev = k.get("by_leverage", {})
        top = max(lev, key=lambda x: float(x.rstrip("x") or 0)) if lev else None
        s = lev.get(top, {}) if top else {}
        usdt = -0.5 * s["pnl_usdt"] if s.get("pnl_usdt", 0) < 0 else None
        out.append(_opp("cola", "riesgo", "Las 5 peores pérdidas pesan demasiado",
                        f"{a['worst5_share']:.0%} de la pérdida bruta; con {top}: E[R] "
                        f"{s.get('e_r', 0):+.3f}, n={s.get('n', 0)} (impacto = mitad de tamaño)",
                        "variante + umbral nuevo en AUTO_ADAPT (◆)", "T136", usdt))
    if a.get("beyond_sl_n", 0):
        out.append(_opp("mas_alla_sl", "riesgo", "Pérdidas por encima de 1 R",
                        f"{a['beyond_sl_n']} operaciones con bruto < −1,05 R (salto o "
                        "deslizamiento más allá del stop)", "auto (risk_includes_costs)", "T136"))
    out += strategy_opps(k.get("by_strategy", {}))
    be = a.get("breakeven_win_rate")
    if be is not None and a["win_rate"] < be:
        out.append(_opp("equilibrio", "medición", "Acierto por debajo del de equilibrio",
                        f"acierto {a['win_rate']:.1%} frente a equilibrio {be:.1%} (ganadora "
                        f"{a['avg_win_r']:+.3f} R, perdedora {a['avg_loss_r']:+.3f} R)",
                        "cerrada (T134 salidas)", "T134"))
    if variant is not None:
        out.append(variant_vs_official(k, variant))
        out += auto_not_reflected(variant)
    out += calibration_opps(calib or {})
    out += calibration_opps(calib_4h or {}, "4h")
    out += gate_opps(gates)                 # T212: el retraso de la puerta, informativo
    # T215: el lado y el signo de las puertas (en sides.py, que es su módulo)
    out += sides.side_opps(k.get("sides"), contrast, signs)
    return sorted(out, key=lambda o: -(o["impact_usdt"] or 0))


def holm(p: dict[str, float]) -> dict[str, float]:
    """p ajustadas por Holm–Bonferroni (paso a paso, monótonas)."""
    out, prev, m = {}, 0.0, len(p)
    for i, (key, v) in enumerate(sorted(p.items(), key=lambda kv: kv[1])):
        prev = min(1.0, max(prev, (m - i) * v))
        out[key] = prev
    return out


def strategy_opps(by_strategy: dict[str, dict]) -> list[dict]:
    """Catálogo (T175): una estrategia se lleva al usuario si su BRUTO es peor que el azar.

    Antes bastaba con que el IC del neto quedara bajo cero, y eso lo produce el costo solo: con
    bruto 0, 0,126 R de costo y n ≈ 25, el 15 % de las estrategias lo cumple sin culpa. Se prueba
    el bruto contra 0 (normal, bilateral) y se ajusta por Holm sobre las legibles, que es como se
    juzga el catálogo (T49). Las que solo pierden por el costo salen en una línea informativa."""
    rd = {st: s for st, s in by_strategy.items() if s.get("readable") and s.get("gross_sd")}
    pv = {st: math.erfc(abs(s["gross_r"]) / (s["gross_sd"] / math.sqrt(s["n"])) / math.sqrt(2))
          for st, s in rd.items()}
    adj = holm(pv)
    out, cost_only = [], []
    for st, s in rd.items():
        if s["gross_r"] < 0 and adj[st] < ALPHA:
            out.append(_opp(f"estrategia_{st}", "catálogo", f"«{st}» peor que el azar en bruto",
                            f"bruto {s['gross_r']:+.3f} R (p Holm {adj[st]:.3f} entre {len(rd)}), "
                            f"neto {s['e_r']:+.3f} [{s['e_r_ci'][0]:+.3f}, {s['e_r_ci'][1]:+.3f}], "
                            f"n={s['n']}, PnL {s['pnl_usdt']:+.1f}", "◆ (catálogo; Holm cuenta)",
                            "T49", -s["pnl_usdt"] if s["pnl_usdt"] < 0 else None, -s["e_r"]))
        elif s["e_r_ci"][1] < 0:
            cost_only.append(f"{st} (bruto {s['gross_r']:+.3f}, p Holm {adj[st]:.2f})")
    if cost_only:
        out.append(_opp("estrategias_por_costo", "catálogo",
                        f"{len(cost_only)} estrategias pierden con IC neto < 0 solo por el costo",
                        "ninguna es peor que el azar en bruto: " + "; ".join(sorted(cost_only)),
                        "cerrada (el costo va por T143; T139 P1)", "T175 · T49"))
    return out


def calibration_opps(c: dict, tf: str = "1h") -> list[dict]:
    """Calidad del pronóstico (lo que el sistema sigue haciendo con T145 D: analizar bien).

    T175: los pronósticos de horizonte largo se solapan, así que la muestra que cuenta es la
    efectiva (`n_effective`), no el número de pronósticos. Sin >= `CALIB_MIN_EFF` no se afirma
    nada, y un sesgo solo se señala si pasa de `CALIB_BIAS` **y** de dos errores típicos de una
    frecuencia con esa muestra (el 2026-11-16, «bear» -17 pp con n efectiva 30 no llegaba)."""
    sfx = "" if tf == "1h" else f"_{tf}"
    n_eff = float(c.get("n_effective") or 0)
    d = (c.get("directional") or {})
    if c.get("n_evaluated") and n_eff < CALIB_MIN_EFF:
        return [_opp(f"calib_sin_muestra{sfx}", "calibración",
                     f"Calibración BTC {tf}: sin muestra efectiva",
                     f"{c['n_evaluated']} pronósticos pero efectiva ≈{n_eff:.1f} (horizontes "
                     f"solapados); acierto direccional {d.get('accuracy') or 0:.1%} no se lee",
                     "esperar", "T160 · T175")]
    out = []
    if c.get("brier_skill") is not None and c["brier_skill"] <= 0:
        out.append(_opp(f"calib_sin_skill{sfx}", "calibración",
                        "Las probabilidades de escenario no superan a la caminata aleatoria"
                        + ("" if not sfx else f" ({tf})"),
                        f"Brier skill {c['brier_skill']:+.3f}, acierto direccional "
                        f"{d.get('accuracy') or 0:.1%} (n={d.get('n', 0)}, efectiva "
                        f"≈{n_eff:.0f})",
                        "cerrada (T160: ninguna recalibración pasó)", "T160"))
    mp, rf = c.get("mean_prob") or {}, c.get("realized_freq") or {}
    gaps = {s: mp[s] - rf[s] for s in mp if s in rf}
    if gaps:
        s, g = max(gaps.items(), key=lambda kv: abs(kv[1]))
        se = math.sqrt(max(rf[s] * (1 - rf[s]), 1e-9) / max(n_eff, 1.0))
        if abs(g) >= CALIB_BIAS and abs(g) >= 2 * se:
            out.append(_opp(f"calib_sesgo_{s}{sfx}", "calibración",
                            f"Escenario «{s}» descalibrado" + ("" if not sfx else f" ({tf})"),
                            f"probabilidad media {mp[s]:.1%} frente a frecuencia real "
                            f"{rf[s]:.1%} ({g:+.1%}; 2 errores típicos con n efectiva "
                            f"{n_eff:.0f} = {2 * se:.1%})",
                            "cerrada (T160: desvío de régimen, no del modelo)", "T160"))
    return out


def variant_vs_official(k: dict, v: dict) -> dict:
    """La corrida aparte (costo y riesgo adaptados) frente a la oficial, en la misma ventana.

    Manda la comparación **emparejada** (mismas ideas, T175); la de medias se da al lado, porque
    mezcla operaciones que una mesa toma y la otra no."""
    vs, os_ = v.get("all", {}), v.get("official_same_window", {})
    pr = v.get("paired") or {}
    n = vs.get("n", 0)
    if n < VARIANT_MIN_N or pr.get("n", 0) < VARIANT_MIN_N:
        return _opp("variante", "costo", "Corrida aparte T143: aún sin muestra",
                    f"n={n} (emparejadas {pr.get('n', 0)}) de {VARIANT_MIN_N} necesarias",
                    "esperar", "T143")
    d_e = vs["e_r"] - os_.get("e_r", 0)
    lo, hi = pr["d_r_ci"]
    return _opp("variante", "costo", "Corrida aparte T143 frente a la oficial",
                f"emparejado: ΔR {pr['d_r']:+.4f} [{lo:+.4f}, {hi:+.4f}] R/op, Δcosto "
                f"{pr['d_cost_r']:+.4f} (n={pr['n']} comunes; {pr['only_official']} solo oficial, "
                f"{pr['only_variant']} solo variante) · sin emparejar ΔE[R] {d_e:+.3f}",
                "◆ adoptar al cerrar T31 (2026-11-27)", "T143 · T31", None, pr["d_r"])


def auto_not_reflected(v: dict) -> list[dict]:
    """¿La variante aplica de verdad la puerta de costo que se adapta sola? (T175)

    La puerta decide con el costo de la sombra que algún perfil aceptaría, un número por marco;
    el libro paga el de lo que cada perfil toma. Si la variante sigue operando un marco cuyo costo
    vivido pasa el umbral, la adaptación automática no se está reflejando y eso hay que verlo,
    no darlo por hecho (skill `eim-auditoria`, paso 3)."""
    out = []
    for tf, s in (v.get("by_timeframe") or {}).items():
        if not s.get("readable") or (s.get("cost_r") or 0) < TF_MAX_COST_R:
            continue
        caros = sorted(f"{key.split('@')[0]} {x['cost_r']:.3f} R (n={x['n']})"
                       for key, x in (v.get("by_profile_tf") or {}).items()
                       if key.endswith(f"@{tf}") and (x.get("cost_r") or 0) >= TF_MAX_COST_R)
        out.append(_opp(f"auto_no_refleja_{tf}", "costo",
                        f"La variante sigue operando {tf} con costo vivido ≥ {TF_MAX_COST_R} R",
                        f"costo {s['cost_r']:.3f} R, E[R] {s['e_r']:+.3f}, n={s['n']} en el libro "
                        f"de la variante; por perfil sobre el umbral: {', '.join(caros) or '—'}",
                        "◆ (medir la puerta por perfil y marco en AUTO_ADAPT)", "T143 · T175",
                        -s["pnl_usdt"] if s["pnl_usdt"] < 0 else None, -s["e_r"]))
    return out


def triggers(funding: dict[str, float | None], l2_days: float | None,
             hft_complete: float | None) -> list[dict]:
    """Disparadores de BACKLOG T145 y salud de la única fuente propia (T78)."""
    out = []
    for sym, apr in funding.items():
        out.append({"id": f"funding_{sym}", "fired": apr is not None and apr >= FUNDING_TRIGGER,
                    "near": apr is not None and NEAR * FUNDING_TRIGGER <= apr < FUNDING_TRIGGER,
                    "value": apr, "threshold": FUNDING_TRIGGER,
                    "text": f"Funding medio 12 m de {sym} anualizado"
                            + ("" if apr is not None else " (sin medir)"),
                    "action": "reabrir B con el pre-registro congelado de T180 · ◆"})
    out.append({"id": "l2_un_ano", "fired": l2_days is not None and l2_days >= L2_TRIGGER_DAYS,
                "near": l2_days is not None and NEAR * L2_TRIGGER_DAYS <= l2_days < L2_TRIGGER_DAYS,
                "value": l2_days, "threshold": L2_TRIGGER_DAYS,
                "text": "Días de libro L2 propio", "action": "valorar A (T80) con pre-registro · ◆"})
    out.append({"id": "hft_calidad", "fired": hft_complete is not None
                and hft_complete < HFT_MIN_COMPLETE, "near": False, "value": hft_complete,
                "threshold": HFT_MIN_COMPLETE, "text": "Horas completas de la captura HFT",
                "action": "diagnosticar cortes (T148 · usage incidents)"})
    return out


DELTA_KEYS = (("all", "n"), ("all", "e_r"), ("all", "win_rate"), ("all", "cost_r"),
              ("all", "gross_r"), ("all", "pnl_usdt"), ("last7", "n"), ("last7", "e_r"),
              ("taker", "share_market"), ("sides", "short_share"))


def deltas(cur: dict, prev: dict | None) -> dict:
    """Qué cambió desde la auditoría anterior: cifras clave y oportunidades nuevas o resueltas."""
    if not prev:
        return {"previous": None}
    ck, pk = cur["book"], prev.get("book", {})
    metrics = {}
    for sec, key in DELTA_KEYS:
        a, b = ck.get(sec, {}).get(key), pk.get(sec, {}).get(key)
        if isinstance(a, int | float) and isinstance(b, int | float):
            metrics[f"{sec}.{key}"] = {"prev": b, "cur": a, "delta": a - b}
    ids = {o["id"] for o in cur["opportunities"]}
    pids = {o["id"] for o in prev.get("opportunities", [])}
    fired = {t["id"] for t in cur["triggers"] if t["fired"]}
    pfired = {t["id"] for t in prev.get("triggers", []) if t.get("fired")}
    return {"previous": prev.get("generated_at"), "metrics": metrics,
            "new": sorted(ids - pids), "gone": sorted(pids - ids),
            "triggers_new": sorted(fired - pfired)}
