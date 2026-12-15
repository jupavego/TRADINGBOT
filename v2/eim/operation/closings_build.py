"""Los informes de los cierres por fecha (T202): qué lee cada uno y qué dice.

Todos leen lo que otra pieza ya dejó escrito (el vigía de T187, el informe del periodo, los
manifiestos de las copias…) y ninguno recalcula: la cifra del informe es la que se fijó en su
fecha. Si el dato no está, `NotReady`. Para un cierre nuevo: una función `(v2, ahora) -> Report`
y una fila en `CLOSINGS`.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from eim.analytics import tf_retire
from eim.operation.closings import DAY_MS, Closing, NotReady, Report, iso, read_json
from eim.operation.orch_journal import parse_ts
from eim.paper.asym import prereg as asym
from eim.paper.asym.verdict import PASS, RUNNING

T31_START_MS = 1793403300000                # 2026-10-30 23:35 UTC
LEADERS_BEFORE_MB_DAY = 53.0                # crecimiento antes de la retención (T178)
LEADERS_ALARM_MB_DAY = 20.0                 # la alarma de la ◆3 de T178 (BACKLOG)
ASYM_DIR = "data/paper/asym"
ASYM_MODULE = "eim.paper.asym.verdict"


def _num(x: float | None, spec: str = "+.4f") -> str:
    return "—" if x is None else format(x, spec).replace(".", ",")


def _ci(ci: list | None, spec: str = "+.4f") -> str:
    return f"[{_num(ci[0], spec)}; {_num(ci[1], spec)}]" if ci else "—"


# --- T31, T178 y T135: los tres cierres con los que nació la tarea -----------------------------
def t31_paper(root: Path, now: int) -> Report:
    """El informe del periodo completo que dejó `python -m eim.operation report` al cerrar."""
    files = sorted(root.glob(f"reports/operation/periodo_{T31_START_MS}_*.json"),
                   key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    if not files:
        raise NotReady(f"falta reports/operation/periodo_{T31_START_MS}_*.json en este equipo")
    rep = read_json(files[-1])
    off, acc = rep.get("official") or {}, rep.get("acceptance") or {}
    if not off.get("n"):
        raise NotReady(f"{files[-1].name} no trae la cifra oficial (T144)")
    ci = off.get("ci95")
    sign = ("sin intervalo" if not ci else "pierde (el intervalo excluye el 0)" if ci[1] < 0 else
            "gana (el intervalo excluye el 0)" if ci[0] > 0 else "el intervalo incluye el 0")
    return Report(
        f"{_num(acc.get('weeks_operated'), '.1f')} semanas en papel: R medio "
        f"{_num(off['mean_r'], '+.2f')} {_ci(ci, '+.2f')} en {off['n']} operaciones, {sign}",
        (f"- Universo oficial (T144): cuentan {off['n']} de {off['tally']['n_total']}; huella "
         f"`{off.get('counted_digest', '—')}`.",
         f"- PnL {_num(off.get('pnl_usdt'), '+.2f')} USDT; R total "
         f"{_num(off.get('total_r'), '+.2f')}.",
         f"- Reconciliaciones sin resolver: {acc.get('recon_unresolved', '—')}.",
         "- Capital real: no. Lo decide el usuario por escrito (T27 no pasa, T145).",
         f"- Fuente: `reports/operation/{files[-1].name}`, sin recalcular."),
        {"n": off["n"], "mean_r": off["mean_r"], "ci95": ci, "pnl_usdt": off.get("pnl_usdt")})


def t178_leaders(root: Path, now: int) -> Report:
    """Tamaño de `leaders.duckdb` en la última copia de cada día que hay en este equipo."""
    days: dict[str, tuple[float, dict]] = {}
    for man in sorted(root.glob("backups/eim_*/manifest.json")):
        doc, db = read_json(man), man.parent / "leaders.duckdb"
        stamp = str(doc.get("created_at", ""))
        tables = ((doc.get("dbs") or {}).get("leaders.duckdb") or {}).get("tables")
        if tables and len(stamp) >= 8 and db.exists():
            day = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
            days[day] = (db.stat().st_size / 2**20, tables)
    if len(days) < 2:
        raise NotReady("hacen falta copias de `leaders.duckdb` de dos días distintos")
    seq = sorted(days)
    first, last = seq[0], seq[-1]
    span = (parse_ts(f"{last}T00:00:00Z") - parse_ts(f"{first}T00:00:00Z")) / DAY_MS
    rate = (days[last][0] - days[first][0]) / span
    cols = ("leader_positions", "leader_recon", "leader_fills", "leader_follow")
    rows = [f"| {d} | {days[d][0]:.0f} | " + " | ".join(str(days[d][1].get(c, "—")) for c in cols)
            + " |" for d in seq]
    lines = [f"- Antes de la retención crecía {_num(LEADERS_BEFORE_MB_DAY, '+.0f')} MB/día.",
             "- Son las copias que quedan en este equipo, no las de la semana en que se midió.",
             "", "| Copia | MB | " + " | ".join(f"`{c}`" for c in cols) + " |",
             "|---|--:|" + "--:|" * len(cols), *rows]
    if rate > LEADERS_ALARM_MB_DAY:
        lines.insert(0, f"- **Por encima de los {LEADERS_ALARM_MB_DAY:.0f} MB/día** de la alarma "
                        "de T178 (BACKLOG, ◆3).")
    return Report(f"`leaders.duckdb`: {days[first][0]:.0f} → {days[last][0]:.0f} MB del {first} al "
                  f"{last} ({_num(rate, '+.1f')} MB/día)", tuple(lines),
                  {"mb_first": days[first][0], "mb_last": days[last][0], "mb_per_day": rate,
                   "from": first, "to": last, "copies": len(seq)})


def t135_ab(root: Path, now: int) -> Report:
    """El veredicto congelado del A/B de M8, con lo que dice de él su nulidad (T216)."""
    v = read_json(root / "reports/t135_ab/veredicto.json")
    null = read_json(root / "reports/t135_ab/nulidad_real.json")
    if not v.get("state"):
        raise NotReady("falta reports/t135_ab/veredicto.json")
    rule, p = null.get("rule_fpr") or {}, null.get("exact_p_one_sided")
    ok = bool(rule.get("passed"))
    tail = "" if ok else ", pero la regla no pasa su nulidad y no se cita"
    lines = [f"- Regla congelada: ΔE[R] {_num(v['delta'])} por operación, IC 95 % "
             f"{_ci(v['ci'])}, {v['n']} pares ({v['at']})."]
    if rule:
        lines.append(f"- Nulidad: dice PASA a una M8 sin efecto el {rule['rate']:.0%} de las veces "
                     f"(admite el {rule['level']:.0%}).")
    if p is not None:
        lines.append(f"- Lo citable es la p exacta por días, a una cola: {_num(p, '.3f')}.")
    lines.append("- Fuente: `reports/t135_ab/veredicto.json` y `nulidad_real.json`.")
    return Report(f"A/B de M8 frente a la escalera: {v['state']}{tail}", tuple(lines),
                  {"state": v["state"], "n": v["n"], "null_passed": ok, "p_exact": p})


# --- T187–T189: las tres miradas del pre-registro ----------------------------------------------
def asym_null(root: Path) -> tuple[bool, str]:
    """¿Pasa su nulidad la medida con la que el vigía da los veredictos? (T216)"""
    from eim.analytics.audit import nullity
    from eim.analytics.nulls.registry import REGISTRY
    ids = [m.id for m in REGISTRY if m.module == ASYM_MODULE]
    if not ids:
        return False, "**sin nulidad**: la medida no está en el registro (T216)"
    st = nullity.measure_stamps(nullity.load(root / nullity.DIR))[ids[0]]
    return st["usable"], st["text"]


def _decided_in(looks: dict) -> dict[str, int]:
    """Regla → mirada de su primer veredicto: el firme, que ya no se revisa (`adoption.settle`)."""
    out: dict[str, int] = {}
    for j in sorted(looks, key=int):
        for rule, v in (looks[j].get("results") or {}).items():
            if v.get("state") not in (None, RUNNING):
                out.setdefault(rule, int(j))
    return out


def asym_beside(look: dict) -> list[str]:
    """La sensibilidad declarada de T187 (enmienda de T196), tal como quedó en la mirada."""
    s = look.get("sensibilidad")
    if not s:
        return ["Sensibilidad «solo la portátil»: esta mirada no la dejó escrita.", ""]
    if not s.get("rules"):
        return [f"Sensibilidad «solo la portátil»: {s.get('why', 'sin dato')}.", ""]
    res = look.get("results") or {}
    return ["**Sensibilidad declarada: solo la portátil.** No decide; es el mismo cálculo sin las "
            "operaciones que trajo el otro equipo (`PLAN/notas/T196_enmienda_preregistros.md`).",
            "", f"| Regla | n (de los dos) | Δ R | IC {_num(100 * asym.LEVEL, '.2f')} % |",
            "|---|--:|--:|---|",
            *(f"| {r.upper()} | {v.get('n')} ({(res.get(r) or {}).get('n', '—')}) | "
              f"{_num(v.get('delta'))} | {_ci(v.get('ci'))} |" for r, v in s["rules"].items()),
            "", f"{s['t189']}.", ""]


def asym_look(k: int, root: Path, now: int) -> Report:
    """Lo que dijo el vigía en la mirada `k` (0, 1, 2), sin recalcularla."""
    looks = read_json(root / ASYM_DIR / "looks.json")
    if str(k) not in looks:
        if any(int(j) > k for j in looks):  # el vigía solo hace la última que toca
            return Report(f"La mirada {k + 1} no se hizo en este equipo: el vigía no corrió hasta "
                          "después de la siguiente, y solo hace la última que toca")
        raise NotReady(f"el vigía de asimetría aún no ha hecho la mirada {k + 1}")
    look, res = looks[str(k)], looks[str(k)].get("results") or {}
    adopted = read_json(root / ASYM_DIR / "adopted.json")
    usable, null_text = asym_null(root)
    firm = _decided_in(looks)
    new = {r for r, j in firm.items() if j == k}
    by: dict[str, list[str]] = {}
    for rule, v in sorted(res.items()):
        by.setdefault(v.get("state", "—"), []).append(rule.upper())
    lines = [f"Mirada {k + 1} de {len(asym.CHECKPOINT_DAYS)} de `{asym.VERSION}`, hecha el "
             f"{iso(look['at'])}. Nulidad de la medida: {null_text}.", "",
             f"| Regla | Estado | n | Δ R | IC {_num(100 * asym.LEVEL, '.2f')} % | Por qué |",
             "|---|---|--:|--:|---|---|"]
    lines += [f"| {r.upper()} | {v.get('state')} | {v.get('n')} | {_num(v.get('delta'))} | "
              f"{_ci(v.get('ci'))} | {v.get('why', '')} |" for r, v in sorted(res.items())] + [""]
    lines += asym_beside(looks[str(k)])
    lines += [f"- {r.upper()} ya estaba decidida en la mirada {j + 1} "
              f"({looks[str(j)]['results'][r]['state']}) y no se revisa."
              for r, j in sorted(firm.items()) if j < k]
    lines += [f"- {r.upper()} está adoptada desde el {iso(v['from_ms'])}."
              for r, v in sorted(adopted.items()) if firm.get(r, k) <= k]
    passed = [r for r in asym.VERDICT_RULES if r in new and res[r]["state"] == PASS]
    waiting = [r for r in passed if r not in adopted]
    ask = [f"**{r.upper()} pasa su pre-registro** y el vigía solo avisa: ¿se adopta?"
           for r in waiting]
    mine = ", ".join(r.upper() for r in passed if r in adopted)
    if mine and not usable:
        ask.append(f"**{mine}** ya está adoptada: ¿se mantiene?")
    if any(r in asym.AUTO_RULES for r in waiting):
        ask.append("Hoy no se puede adoptar una sola regla: `EIM_ASYM_ADOPT=1` adopta todas las "
                   "de costo y riesgo que pasen.")
    if ask and not usable:
        ask.append("La medida no tiene nulidad pasada: según T216, que una regla pase no basta "
                   "para adoptarla (`PLAN/notas/T187_nulidad.md`).")
    head = "; ".join(f"{s}: {', '.join(rs)}" for s, rs in sorted(by.items()))
    return Report(f"Mirada {k + 1} de la asimetría — {head}", tuple(lines),
                  {"look": k + 1, "states": {r: v.get("state") for r, v in res.items()},
                   "adopted": sorted(adopted), "null_usable": usable}, "\n\n".join(ask))


# --- T222: la mirada la corre una persona ------------------------------------------------------
def t222_look(k: int, root: Path, now: int) -> Report:
    """Avisa de que toca. No la corre: necesita la familia de Holm del día y los cambios de
    régimen, y el primer veredicto no se revisa (`PLAN/T222.md` §3.5–3.6)."""
    looks = read_json(root / "reports/t222_marco_15m.json").get("looks") or {}
    for j, d in sorted(looks.items()):
        status = (d.get("verdict") or {}).get("status")
        if status in (tf_retire.PASS, tf_retire.FAIL):
            return Report(f"T222 ya tiene veredicto desde su mirada {j}: {status}. No hay más "
                          "miradas que hacer")
    return Report(
        f"Toca la mirada {k} de T222 (¿sale 15 m de la mesa principal?)",
        ("No se corre sola: su primer veredicto no se revisa y necesita dos datos que hay que "
         "comprobar a mano, la familia de Holm del día y los cambios de régimen (`PLAN/T222.md` "
         "§3.6).", "", "```", f"python scripts/t222_marco_15m.py --look {k} --family <m del día> "
         "--api http://127.0.0.1:8000 --regime <ms>,<ms>", "```"),
        {"look": k}, f"Correr la mirada {k} de T222 y, si pasa, decidir si se retira 15 m.")


CLOSINGS: tuple[Closing, ...] = (
    Closing("t178_lideres", "T178", "Tamaño de la base de líderes", "2026-11-27T00:30:00Z",
            "todos", t178_leaders, settled="PLAN/notas/T178_retencion.md"),
    Closing("t31_papel", "T31", "Cuatro semanas en papel", "2026-11-27T23:40:00Z",
            "juanpablo-cpu", t31_paper, settled="PLAN/notas/T31_cierre.md"),
    Closing("t135_ab_m8", "T135", "A/B de M8 frente a la escalera", "2026-12-06T00:00:00Z",
            "todos", t135_ab, settled="PLAN/notas/T135_ab_m8.md"),
    *(Closing(f"t187_mirada_{k + 1}", "T187–T189", f"Asimetría, mirada {k + 1}", iso(t), "todos",
              partial(asym_look, k)) for k, t in enumerate(asym.checkpoints_ms())),
    *(Closing(f"t222_mirada_{k}", "T222", f"¿Sale 15 m?, mirada {k}", iso(t), "juanpablo-cpu",
              partial(t222_look, k)) for k, t in sorted(tf_retire.LOOKS_MS.items())),
)
