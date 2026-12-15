"""Re-medición semanal del ciclo de aprendizaje (T232): informe, miradas y avisos ◆. Puro.

`remeasure` recibe lo ya leído (libro fijo, posturas de las trazas, pronósticos vivos de M3 o
ninguno, sellos de nulidad y el estado de las miradas) y devuelve el informe, los avisos ◆ que
tocan y el estado nuevo. Una mirada solo se hace al cruzar su umbral de muestra (pre-registro §2);
entre miradas todo es «descriptiva: no es una mirada» y no puede levantar nada.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, datetime

from eim.library.learn import measures as M

MEASURES = {"m1": "t232_respaldo_contra", "m2": "t232_regla_neta", "m3": "t232_ajuste_escenarios"}
PREREG = "PLAN/notas/T232_preregistro.md"
CMD = {"m1": "python -m eim.library.learn remeasure --ledger <libro exportado>",
       "m2": "python -m eim.library.learn remeasure --ledger <libro exportado>",
       "m3": "GET http://127.0.0.1:8000/v2/library/digital/learning/remeasure (necesita el "
             "almacén de pronósticos de la API)"}
DESCRIPTIVE = "descriptiva: no es una mirada"


def _day(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%d")


def _null_ok(stamps: Mapping[str, dict], key: str) -> tuple[bool, str]:
    st = stamps.get(MEASURES[key]) or {}
    return st.get("state") == "pasa", st.get("text") or "**sin nulidad**: sin corrida"


def _decision(key: str, subject: str, look: int, figure: float | None, ci, sign: int,
              null_text: str, now_ms: int, text: str, unit: str) -> dict:
    day = _day(now_ms)
    fid = f"{MEASURES[key]}_{subject}".replace("@", "_").replace("|", "_")[:80]
    return {
        "key": f"{MEASURES[key]}|{subject}|{look}", "at": now_ms, "date": day,
        "measure": MEASURES[key], "subject": subject, "look": look, "figure": figure,
        "ci": ci, "sign": "positivo" if sign > 0 else "negativo" if sign < 0 else "—",
        "nullity": null_text, "command": CMD[key], "prereg": PREREG, "text": text,
        "decision": "◆ del usuario: nada entra en la síntesis, la proyección ni el riesgo sin ella",
        "inventory_entry": {"id": fid, "task": "T232", "label": text, "value": figure,
                            "unit": unit, "date": day, "command": CMD[key],
                            "data": "libro fijo vivido (sin backtest)", "machine": "cualquiera",
                            "null": {"t216": MEASURES[key], "how": null_text},
                            "status": "vivo"}}


def _next(n: int, done: list[int], look: int | None, allow: bool, th) -> int | None:
    """Umbral de la siguiente mirada. En una lectura sin miradas, si ya se alcanzó uno que nadie
    ha mirado, ese sigue pendiente (lo hará la tarea automática)."""
    if not allow and (pend := M.look_due(n, done, th)) is not None:
        return pend
    return M.next_threshold(n, done + ([look] if look else []), th)


def m1_block(counted: Iterable[Mapping], stance_of: Mapping[str, int], done: list[int],
             stamps: Mapping[str, dict], now_ms: int, allow: bool = True
             ) -> tuple[dict, list[dict], list[int]]:
    rows = [r for r in counted if r.get("r") is not None]
    fwd = [r for r in rows if int(r.get("exit_t") or 0) >= M.T0_MS]
    ids, mixed = M.ideas(fwd, stance_of)
    grp = {s: [x["r"] for x in ids if x["stance"] == s] for s in (1, 0, -1)}
    n = min(len(grp[1]), len(grp[-1]))
    look = M.look_due(n, done, M.LOOKS["m1"]) if allow else None
    stat = M.backed_vs_contra(grp[1], grp[-1])
    ok, ntext = _null_ok(stamps, "m1")
    limit = -1 if len(grp[-1]) <= len(grp[1]) else 1
    nxt = _next(n, done, look, allow, M.LOOKS["m1"])
    all_ids, _ = M.ideas(rows, stance_of)
    cum = M.backed_vs_contra([x["r"] for x in all_ids if x["stance"] == 1],
                             [x["r"] for x in all_ids if x["stance"] == -1])
    block = {"measure": MEASURES["m1"], "since": _day(M.T0_MS), "ideas": len(ids),
             "rows": len(fwd), "mixed_excluded": mixed, "neutral": len(grp[0]), **stat,
             "look": look, "kind": "mirada" if look else DESCRIPTIVE, "nullity": ntext,
             "next_look": nxt,
             "eta_days": M.eta_days([x["exit_t"] for x in ids if x["stance"] == limit], n, nxt,
                                    now_ms),
             "cumulative": {**cum, "note": "incluye lo visto en T155: descriptivo, no decide"}}
    if not grp[-1]:
        block["note"] = ("Ninguna operación contradicha por la literatura: con la base actual el "
                         "grupo de comparación no se forma y la medida no puede llegar a muestra.")
    decisions = []
    if look:
        done = sorted(set(done) | {t for t in M.LOOKS["m1"] if t <= look})
        if stat["excludes_zero"] and ok:
            better = "mejor" if stat["excludes_zero"] > 0 else "peor"
            decisions.append(_decision(
                "m1", "respaldo", look, stat["diff"], stat["ci"], stat["excludes_zero"], ntext,
                now_ms, f"Las ideas respaldadas por la literatura rinden {better} que las "
                f"contradichas ({stat['diff']:+.3f} R, mirada {look})", "R por idea"))
        block["evidence"] = bool(stat["excludes_zero"] and ok)
    return block, decisions, done


def m2_block(rows: Iterable[Mapping], done: Mapping[str, list[int]], stamps: Mapping[str, dict],
             now_ms: int, allow: bool = True) -> tuple[dict, list[dict], dict[str, list[int]]]:
    sh = M.shadow_rows(rows)
    groups: dict[str, list[float]] = {}
    times: dict[str, list[int]] = {}
    for r in sh:
        k = M.version_key(r)
        groups.setdefault(k, []).append(float(r["r"]))
        times.setdefault(k, []).append(int(r["exit_t"]))
    stat = M.rule_net(groups)
    ok, ntext = _null_ok(stamps, "m2")
    new_done = {k: list(v) for k, v in done.items()}
    decisions, looks = [], {}
    for k, v in stat["versions"].items():
        prev = new_done.get(k, [])
        look = M.look_due(v["n"], prev, M.LOOKS["m2"]) if allow else None
        v["look"] = look
        v["kind"] = "mirada" if look else DESCRIPTIVE
        nxt = _next(v["n"], prev, look, allow, M.LOOKS["m2"])
        v["next_look"], v["eta_days"] = nxt, M.eta_days(times[k], v["n"], nxt, now_ms)
        if look:
            looks[k] = look
            new_done[k] = sorted(set(prev) | {t for t in M.LOOKS["m2"] if t <= look})
            v["evidence"] = bool(v["excludes_zero"] and ok)
            if v["evidence"]:
                word = "gana" if v["excludes_zero"] > 0 else "pierde"
                decisions.append(_decision(
                    "m2", k, look, v["mean_r"], v["ci"], v["excludes_zero"], ntext, now_ms,
                    f"La regla {k} {word} hacia adelante ({v['mean_r']:+.3f} R neto con "
                    f"{v['n']} operaciones, mirada {look})", "R neto por operación"))
    block = {"measure": MEASURES["m2"], "rows": len(sh), **stat, "looks": looks,
             "nullity": ntext,
             "note": "Carril de sombra: las reglas no están en los perfiles (T54 §A)."}
    if not sh:
        block["note"] += " Sin operaciones de sombra vividas de la familia `literatura`."
    return block, decisions, new_done


def m3_block(rows: list | None, cfg, done: list[int], stamps: Mapping[str, dict],
             now_ms: int, allow: bool = True) -> tuple[dict, list[dict], list[int]]:
    ok, ntext = _null_ok(stamps, "m3")
    if rows is None:
        return ({"measure": MEASURES["m3"], "available": False, "nullity": ntext,
                 "note": "no disponible fuera de la API (sin almacén de pronósticos)"},
                [], done)
    n = len(rows)
    look = M.look_due(n, done, M.LOOKS["m3"]) if allow else None
    res = M.tilt_forward(rows, cfg)
    nxt = _next(n, done, look, allow, M.LOOKS["m3"])
    block = {"measure": MEASURES["m3"], "available": True, "since": _day(M.TILT_START_MS),
             "n": n, "n_active": res.get("n_active", 0), "verdict": res.get("verdict"),
             "reason": res.get("reason"), "checks": res.get("checks", []), "look": look,
             "kind": "mirada" if look else DESCRIPTIVE, "nullity": ntext, "next_look": nxt,
             "eta_days": M.eta_days([r.out.made_at for r in rows], n, nxt, now_ms)}
    decisions = []
    if look:
        done = sorted(set(done) | {t for t in M.LOOKS["m3"] if t <= look})
        block["evidence"] = bool(res["accepts"] and ok)
        if block["evidence"]:
            gain = (res.get("brier") or {}).get("gain")
            decisions.append(_decision(
                "m3", "lit_tilt_v1", look, gain, (res.get("brier") or {}).get("ci"), 1, ntext,
                now_ms, f"El ajuste bibliográfico de escenarios mejora la calibración del "
                f"pronóstico vivo (Brier {gain:+.5f}, mirada {look})", "Brier multiclase"))
    return block, decisions, done


def remeasure(counted: list[Mapping], ledger: list[Mapping], stance_of: Mapping[str, int],
              tilt_rows: list | None, tilt_cfg, stamps: Mapping[str, dict], state: dict,
              now_ms: int, kb_prints: Iterable[str] = (), allow_looks: bool = True
              ) -> tuple[dict, list[dict], dict]:
    """Con `allow_looks=False` (lectura inicial o al vuelo) nada es una mirada ni la consume.
    Nada cerrado después de `now_ms` entra: la re-medición no ve el futuro."""
    looks, a = dict(state.get("looks") or {}), allow_looks
    counted = [r for r in counted if int(r.get("exit_t") or 0) <= now_ms]
    ledger = [r for r in ledger if int(r.get("exit_t") or 0) <= now_ms]
    if tilt_rows is not None:
        tilt_rows = [x for x in tilt_rows if x.out.made_at <= now_ms]
    b1, d1, looks["m1"] = m1_block(counted, stance_of, list(looks.get("m1") or []), stamps,
                                   now_ms, a)
    b2, d2, looks["m2"] = m2_block(ledger, looks.get("m2") or {}, stamps, now_ms, a)
    b3, d3, looks["m3"] = m3_block(tilt_rows, tilt_cfg, list(looks.get("m3") or []), stamps,
                                   now_ms, a)
    decisions = d1 + d2 + d3
    doc = {"mode": "SIMULADO", "task": "T232", "date": _day(now_ms), "at": now_ms,
           "prereg": PREREG, "kb_prints": sorted(set(kb_prints)), "looks_allowed": a,
           "m1": b1, "m2": b2, "m3": b3,
           "decisions": decisions, "line": line(b1, b2, b3, decisions)}
    return doc, decisions, {**state, "looks": looks}


def line(b1: dict, b2: dict, b3: dict, decisions: list[dict]) -> str:
    """La línea del informe semanal de la auditoría."""
    v = b2.get("versions") or {}
    best = max((x["n"] for x in v.values()), default=0)
    m3 = (f"M3 {b3['n']} pronósticos sin solape ({b3['verdict']})" if b3.get("available")
          else "M3 solo en la API")
    return (f"BIBLIOTECA (T232): M1 {b1['n_backed']} respaldadas / {b1['n_contra']} contradichas "
            f"desde {b1['since']} · M2 {b2['rows']} op. de sombra en {len(v)} versiones (máx. "
            f"{best} en una) · {m3} · ◆ {len(decisions) or 'ninguna'}")


def _f(x, d: int = 3) -> str:
    return "—" if x is None else f"{x:+.{d}f}"


def _ci(ci) -> str:
    return "—" if not ci else f"[{ci[0]:+.3f}, {ci[1]:+.3f}]"


def _pct(x) -> str:
    return "—" if x is None else f"{x:.0%}"


def _eta(b: Mapping, n: int | None = None) -> str:
    if b.get("next_look") is None:
        return "sin más miradas"
    if n is not None and n >= b["next_look"]:
        return f"mirada de {b['next_look']} pendiente: la hace la tarea automática"
    e = b.get("eta_days")
    return (f"siguiente mirada con {b['next_look']}: "
            + ("sin fecha al ritmo actual" if e is None else f"≈ {e:.0f} días"))


def markdown(doc: dict) -> str:
    b1, b2, b3 = doc["m1"], doc["m2"], doc["m3"]
    out = [f"# La biblioteca aprende — re-medición del {doc['date']} (T232)", "",
           "**Modo SIMULADO.** Solo lo vivido hacia adelante (nada de backtest). Pre-registro: "
           f"`{doc['prereg']}`. Una mirada solo ocurre al cruzar su umbral de muestra; lo demás "
           "es descriptivo y no levanta nada."
           + ("" if doc.get("looks_allowed", True) else " **Esta lectura no es una mirada de "
              "ninguna medida ni consume ninguna**: es descriptiva de punta a punta."),
           "", f"> {doc['line']}", "",
           "## M1 · Respaldadas frente a contradichas (por idea)", "",
           f"Desde {b1['since']}: {b1['ideas']} ideas ({b1['rows']} operaciones); respaldadas "
           f"{b1['n_backed']} (R medio {_f(b1['mean_backed'])}), contradichas {b1['n_contra']} "
           f"(R medio {_f(b1['mean_contra'])}), neutrales {b1['neutral']}. Diferencia "
           f"{_f(b1['diff'])} R, IC {b1['level']:.4f} {_ci(b1['ci'])}. **{b1['kind']}**"
           + (f" (umbral {b1['look']})" if b1["look"] else "")
           + f". {_eta(b1, min(b1['n_backed'], b1['n_contra']))}.",
           f"Nulidad: {b1['nullity']}."]
    if b1.get("note"):
        out.append(f"{b1['note']}")
    c = b1["cumulative"]
    out += [f"Acumulado desde el inicio ({c['note']}): respaldadas {c['n_backed']} "
            f"(R {_f(c['mean_backed'])}), contradichas {c['n_contra']}.", "",
            "## M2 · R neto por regla de los libros (sombra vivida)", "",
            f"{b2['rows']} operaciones; Bonferroni sobre m = {b2['m']} versiones (nivel "
            f"{b2['level']:.5f} por IC). {b2['note']}", "",
            "| Versión | n | R neto | IC | Acierto | Estado | Próxima |",
            "|---|---|---|---|---|---|---|"]
    for k, v in (b2.get("versions") or {}).items():
        out.append(f"| `{k}` | {v['n']} | {_f(v['mean_r'])} | {_ci(v['ci'])} | "
                   f"{_pct(v['win_rate'])} | "
                   f"{v['kind']}{' ' + str(v['look']) if v['look'] else ''} | {_eta(v, v['n'])} |")
    out += ["", f"Nulidad: {b2['nullity']}.", "",
            "## M3 · Ajuste de escenarios `lit_tilt_v1` (pronósticos vivos)", ""]
    if not b3.get("available"):
        out.append(f"{b3['note']}. Nulidad: {b3['nullity']}.")
    else:
        out += [f"Desde {b3['since']}: {b3['n']} pronósticos sin solape ({b3['n_active']} con neto "
                f"≠ 0). Veredicto de los criterios T1–T6: **{b3['verdict']}** — {b3['reason']}. "
                f"**{b3['kind']}**. {_eta(b3, b3['n'])}. Nulidad: {b3['nullity']}."]
        out += [f"- {x['id']} {x['name']}: {x['value']} ({'cumple' if x['ok'] else 'no cumple'})"
                for x in b3.get("checks") or []]
    out += ["", "## Avisos ◆", ""]
    if not doc["decisions"]:
        out.append("Ninguno: ninguna mirada cumplió el criterio (IC que excluye 0 y nulidad "
                   "pasada). Nada cambia en la síntesis, la proyección ni el riesgo.")
    out += [f"- ◆ {d['text']} · IC {_ci(d['ci'])} · {d['nullity']} · re-derivar: "
            f"`{d['command']}`" for d in doc["decisions"]]
    return "\n".join(out) + "\n"
