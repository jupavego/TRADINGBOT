"""T219: la composición del libro, vigilada por el propio sistema (libros sintéticos, sin red)."""

from __future__ import annotations

import csv
import json
import time

import pytest

from eim.analytics.audit import accounts, build, composition, drift, independence, render
from eim.analytics.audit.__main__ import main
from eim.operation import orch_journal as J
from eim.operation.orch_registry import REGISTRY, problems

NOW = 1_800_000_000_000
DAY = 86_400_000
H = 3_600_000


def _row(side: int, *, opened_days=1.0, profile="moderado", tf="15m", strategy="s1", r=0.1,
         pnl=10.0, lev=5.0, regime="range", idea=None, symbol="BTCUSDT") -> dict:
    opened = NOW - int(opened_days * DAY)
    return {"side": side, "profile": profile, "timeframe": tf, "strategy": strategy, "r": r,
            "pnl_usdt": pnl, "leverage": lev, "regime": regime, "symbol": symbol,
            "idea_id": idea or f"{symbol}:{tf}:{opened}:{strategy}", "opened_t": opened,
            "exit_t": opened + H, "counts_as_result": True, "exclusion": ""}


def _block(rows, **kw) -> dict:
    return drift.block(rows, NOW, "2026-12-15T00:00:00Z", **kw)


def _ids(c: dict) -> set[str]:
    return {a["id"] for a in c["alerts"]}


def test_el_perfil_reparte_por_dimension_y_mide_la_concentracion():
    rows = ([_row(-1, tf="15m", r=0.1, pnl=10.0) for _ in range(6)]       # riesgo 100 cada una
            + [_row(1, tf="1h", r=0.1, pnl=30.0) for _ in range(2)]       # riesgo 300 cada una
            + [_row(-1, tf="4h", r=0.1, pnl=20.0, opened_days=20) for _ in range(2)])
    pr = composition.profile(rows, NOW)
    tf = pr["all"]["dims"]["timeframe"]
    assert pr["all"]["n"] == 10 and pr["last"]["n"] == 8
    assert tf["by_n"]["dominant"] == "15m" and tf["by_n"]["share"] == pytest.approx(0.6)
    assert tf["by_n"]["hhi"] == pytest.approx(0.36 + 0.04 + 0.04)
    assert tf["by_n"]["n_equiv"] == pytest.approx(1 / 0.44)
    # por riesgo pesa más el marco con menos operaciones pero más riesgo por operación
    assert tf["categories"]["1h"]["risk_share"] == pytest.approx(600 / 1600)
    assert pr["all"]["dims"]["side"]["categories"]["corto"]["n"] == 8
    assert pr["all"]["dims"]["leverage"]["by_n"]["dominant"] == "5x"
    assert composition.concentration({"a": 1.0})["hhi"] == 1.0
    assert composition.concentration({})["share"] is None


def test_quince_dias_sin_un_largo_es_un_aviso():
    """El caso de T215: 11-08 → 11-22 sin una sola larga, y nadie lo vio hasta que lo preguntó
    el usuario. Ahora es un aviso con su cifra, junto al del lado dominante."""
    rows = [_row(1, opened_days=d) for d in range(16, 30)]               # largas hasta hace 16 d
    rows += [_row(1, opened_days=15.0)]                                   # la última, hace 15 d
    rows += [_row(-1, opened_days=d / 4) for d in range(1, 60)]           # cortas a diario
    c = _block(rows)
    assert {"lado_ausente_largo", "lado_dominante"} <= _ids(c)
    a = next(x for x in c["alerts"] if x["id"] == "lado_ausente_largo")
    assert a["title"] == "15 días seguidos sin una sola larga" and a["value"] == pytest.approx(15)
    assert "59 cortas y ninguna larga" in a["evidence"]
    assert "lado_ausente_corto" not in _ids(c)
    # con una larga hace dos días ya no hay aviso de lado ausente
    assert "lado_ausente_largo" not in _ids(_block(rows + [_row(1, opened_days=2)]))


def test_un_lado_que_nunca_abrio_cuenta_desde_la_primera_apertura():
    rows = [_row(-1, opened_days=d / 2) for d in range(1, 21)]           # 10 días, solo cortas
    a = next(x for x in _block(rows)["alerts"] if x["id"] == "lado_ausente_largo")
    assert "ninguna desde la primera apertura del libro" in a["evidence"]
    # un libro que no abre nada no tiene «lado ausente»: lo que falta es actividad
    old = [_row(-1, opened_days=20 + d) for d in range(5)] + [_row(1, opened_days=30)]
    assert not {"lado_ausente_largo", "lado_ausente_corto"} & _ids(_block(old))


def test_el_lado_dominante_pide_muestra():
    few = [_row(-1, opened_days=1) for _ in range(drift.SIDE_MIN_N - 1)]
    assert "lado_dominante" not in _ids(_block(few))
    mixed = ([_row(-1, opened_days=1) for _ in range(17)]
             + [_row(1, opened_days=1) for _ in range(3)])                # 85 %: no pasa de X
    assert "lado_dominante" not in _ids(_block(mixed))


def test_perfil_parado_con_rechazos_y_sin_rechazos_medidos():
    rows = [_row(-1, opened_days=1, profile="moderado"),
            _row(-1, opened_days=20, profile="conservador")]
    ev = [{"t": NOW - i * H, "code": "observacion"} for i in range(150)]
    rej = {"conservador": drift.count_rejections(ev, NOW, drift.IDLE_DAYS),
           "moderado": drift.count_rejections([], NOW)}
    c = _block(rows, rejections=rej)
    a = next(x for x in c["alerts"] if x["id"] == "perfil_parado_conservador")
    assert "20 d sin abrir" in a["evidence"] and "150 rechazos en 7 d (observacion 150)" in \
        a["evidence"]
    assert "perfil_parado_moderado" not in _ids(c)
    # pocos rechazos: el perfil no ve ideas, no las rechaza; no es este aviso
    few = {"conservador": drift.count_rejections(ev[:50], NOW)}
    assert "perfil_parado_conservador" not in _ids(_block(rows, rejections=few))
    # sin rechazos medidos no se afirma, pero la tabla dice cuánto lleva sin abrir
    c2 = _block(rows)
    assert "perfil_parado_conservador" not in _ids(c2)
    assert c2["activity"]["conservador"]["idle_days"] == pytest.approx(20, abs=0.01)
    assert c2["activity"]["conservador"]["rejections"] is None
    # un perfil que nunca abrió y rechaza todo también está parado
    c3 = _block(rows[:1], rejections=rej)
    assert "ninguna apertura" in next(
        x for x in c3["alerts"] if x["id"] == "perfil_parado_conservador")["evidence"]


def test_los_rechazos_cuentan_la_ventana_y_avisan_si_la_pagina_se_queda_corta():
    ev = [{"t": NOW - i * H, "code": "costo" if i % 2 else "pausa"} for i in range(400)]
    r = drift.count_rejections(ev, NOW, days=7, limit=400)
    assert r["n"] == 7 * 24 + 1 and not r["truncated"]
    assert r["codes"] == {"pausa": 85, "costo": 84}
    assert drift.count_rejections(ev[:100], NOW, days=7, limit=100)["truncated"]


def _view(cards: dict[str, tuple[float, int]], acc: dict[str, tuple[float, int]] | None,
          positions: dict[str, list[dict]] | None = None) -> dict:
    pos = positions or {}
    v = {"profiles": [{"id": pid, "realized": cards.get(pid, (0.0, 0))[0],
                       "n_closed": cards.get(pid, (0.0, 0))[1], "initial": 10_000.0,
                       "positions": pos.get(pid, [])}
                      for pid in sorted(set(cards) | set(pos))]}
    if acc is not None:
        v["accounting"] = {"ok": True, "by_profile": {pid: {"pnl_usdt": p, "n": n}
                                                      for pid, (p, n) in acc.items()}}
    return v


def test_dos_contabilidades_que_discrepan_son_un_aviso_con_nombre_propio():
    """El caso de T210: −5 057,1 en las fichas frente a −2 584,7 en el libro oficial."""
    rows = ([_row(-1, profile="agresivo", pnl=-100.0, r=-1.0) for _ in range(17)]
            + [_row(-1, profile="moderado", pnl=-50.0, r=-1.0) for _ in range(10)]
            + [_row(1, profile="moderado", pnl=99.0, symbol="ETHUSDT")])     # fuera del símbolo
    v = _view({"agresivo": (-3_450.0, 40), "moderado": (-500.0, 10)},
              {"agresivo": (-1_700.0, 17), "moderado": (-500.0, 10)})
    c = _block(rows, view=v)
    acc = c["accounts"]
    assert acc["left_out"] == 1
    ag = acc["by_profile"]["agresivo"]
    assert ag["book"] == {"n": 17, "pnl_usdt": -1_700.0}
    assert ag["d_cards"]["usdt"] == pytest.approx(-1_750.0)
    assert ag["d_cards"]["pp"] == pytest.approx(-0.175)
    assert ag["d_cards"]["n"] == 23
    assert ag["d_accounting"]["usdt"] == 0.0
    assert acc["total"]["d_cards"]["usdt"] == pytest.approx(-1_750.0)
    a = next(x for x in c["alerts"] if x["id"] == "contabilidad_fichas")
    assert "el que más, agresivo" in a["evidence"] and "-17.5 pp" in a["evidence"]
    assert "contabilidad_api" not in _ids(c)
    # `accounting` distinto del libro: no es una lectura, es un fallo, y se nombra aparte
    bad = _view({"agresivo": (-1_700.0, 17), "moderado": (-500.0, 10)},
                {"agresivo": (-1_650.0, 16), "moderado": (-500.0, 10)})
    c2 = _block(rows, view=bad)
    assert _ids(c2) & {"contabilidad_api", "contabilidad_fichas"} == {"contabilidad_api"}
    # por debajo del umbral (50 USDT y 1 % del capital), sin aviso
    near = _view({"agresivo": (-1_730.0, 17), "moderado": (-500.0, 10)}, None)
    assert not {"contabilidad_fichas", "contabilidad_api"} & _ids(_block(rows, view=near))
    # sin vista no se compara, y se dice
    assert not _block(rows)["accounts"]["available"]
    assert accounts.TOL_USDT == 50.0 and accounts.TOL_PCT == 0.01


def _pos(tf: str, strategy: str, risk: float, idea: str) -> dict:
    return {"id": idea, "timeframe": tf, "strategy": strategy, "side": -1, "risk_usd": risk,
            "t": NOW - H, "fill_t": NOW - H}


def test_el_riesgo_vivo_concentrado_en_una_idea_de_tres_perfiles():
    same = {pid: [_pos("4h", "ind_supertrend", 100.0, "I1")]
            for pid in ("moderado", "agresivo", "ppp_btcusdt")}
    same["ppp_btcusdt"].append(_pos("15m", "otra", 50.0, "I2"))
    c = _block([_row(-1)], view=_view({}, None, same))
    assert {"riesgo_vivo_timeframe", "riesgo_vivo_strategy"} <= _ids(c)
    live = c["live"]
    assert live["n"] == 4 and live["profiles"] == 3 and live["risk_usdt"] == 350.0
    assert live["by"]["idea"]["share"] == pytest.approx(300 / 350)
    # dos posiciones no son un reparto que leer
    two = {"moderado": [_pos("4h", "x", 100.0, "I1")], "agresivo": [_pos("4h", "x", 100.0, "I1")]}
    assert not {"riesgo_vivo_timeframe", "riesgo_vivo_strategy"} & _ids(
        _block([_row(-1)], view=_view({}, None, two)))
    # una posición abierta cuenta como apertura reciente del perfil
    assert c["activity"]["agresivo"]["n_open"] == 1


def test_la_independencia_cuenta_apuestas_y_no_operaciones():
    """Cuatro perfiles que toman las mismas ideas son una apuesta con cuatro tamaños (T210)."""
    rows = []
    for d in range(10):
        for s in ("a", "b"):                    # dos estrategias en la misma vela, mismo lado
            for pid in ("conservador", "moderado", "agresivo", "ppp_btcusdt"):
                rows.append(_row(-1, opened_days=d + 0.5, profile=pid, strategy=s,
                                 idea=f"I{d}{s}"))
    m = independence.measure(rows, icc=0.1, htf_map={"15m": ("1h", 21, 55),
                                                     "1h": ("4h", 21, 55),
                                                     "4h": ("4h", 21, 55)})
    assert m["n"] == 80 and m["ideas"] == 20 and m["profiles_per_idea"] == 4.0
    assert m["shared_ideas_share"] == 1.0
    assert m["decisions"] == 10 and m["bets"] == 10 and m["days"] == 10
    assert m["n_eff"] < m["n"] and m["deff"] == pytest.approx(1 + 7 * 0.1)
    assert [g["timeframes"] for g in m["gates"]] == [["15m"], ["1h", "4h"]]
    assert "80 operaciones → 20 ideas" in independence.text(m)


def test_los_avisos_describen_y_no_proponen_nada():
    rows = [_row(1, opened_days=d) for d in range(16, 30)]
    rows += [_row(-1, opened_days=d / 4) for d in range(1, 60)]
    v = _view({"moderado": (-5_000.0, 80)}, {"moderado": (0.0, 0)})
    a = build.build(rows, NOW, "2026-12-15T00:00:00Z", view=v)
    al = a["composition"]["alerts"]
    assert len(al) >= 3
    assert all("no abre ni cierra" in x["note"] or "no corrige" in x["note"] for x in al)
    assert all(x["ref"].startswith("T219") and "route" not in x for x in al)
    # no se mezclan con las oportunidades: no llevan vía, ni piden nulidad, ni se proponen
    assert not {x["id"] for x in al} & {o["id"] for o in a["opportunities"]}


def test_los_cambios_desde_la_medicion_anterior():
    before = _block([_row(-1, tf="1h") for _ in range(10)])
    rows = [_row(-1, tf="15m") for _ in range(30)]
    after = _block(rows, prev=before)
    ch = after["changes"]
    assert ch["previous"] == "2026-12-15T00:00:00Z"
    tf = ch["dims"]["all.timeframe"]
    assert tf["dominant_prev"] == "1h" and tf["dominant"] == "15m" and tf["dominant_changed"]
    assert ch["alerts_new"] == ["lado_dominante"] and ch["alerts_gone"] == []
    assert composition.changes(after, None) == {"previous": None}


def test_la_auditoria_trae_la_composicion_arriba_y_en_su_seccion():
    rows = [_row(-1, opened_days=d / 5) for d in range(1, 30)]
    a = build.build(rows, NOW, "2026-12-15T00:00:00Z",
                    view=_view({"moderado": (-900.0, 29)}, {"moderado": (290.0, 29)}))
    a["paths"] = {"md": "x.md", "json": "x.json"}
    md, out = render.markdown(a), render.console(a)
    assert "## 8. La composición del libro (T219)" in md
    head = md.split("## 2.")[0]
    assert "Avisos de composición (T219)" in head
    assert "El libro solo opera un lado" in head                # el aviso, arriba, por su nombre
    assert "| `contabilidad_fichas` |" in md and "### Independencia efectiva" in md
    assert "COMPOSICIÓN (T219, 7 d, n=29)" in out and "AVISOS (T219): 2" in out
    assert "CONTABILIDADES (BTCUSDT): libro +290.0" in out and "INDEPENDENCIA:" in out
    assert len(out.splitlines()) < 40


def _csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_el_informe_diario_escribe_la_composicion_y_marca_el_diario(tmp_path, capsys):
    led, out, data = tmp_path / "libro.csv", tmp_path / "audit", tmp_path / "data"
    # la consola usa el reloj real: el libro se fecha respecto a él, no a NOW
    shift = int(time.time() * 1000) - NOW
    rows = [{**r, "opened_t": r["opened_t"] + shift, "exit_t": r["exit_t"] + shift}
            for r in (_row(-1, opened_days=d / 5) for d in range(1, 30))]
    _csv(led, rows)
    out.mkdir()
    prev = drift.block([_row(1)], NOW - DAY, "2000-01-01T00:00:00Z")
    (out / "composicion_2000-01-01.json").write_text(json.dumps(prev), encoding="utf-8")
    assert main(["--composicion", "--ledger", str(led), "--out", str(out),
                 "--data-dir", str(data)]) == 0
    text = capsys.readouterr().out
    assert text.startswith("COMPOSICIÓN DIARIA") and "AVISOS (T219)" in text
    names = sorted(p.name for p in out.iterdir())
    assert len(names) == 3 and not any(n.startswith("audit_") for n in names)
    today = next(n for n in names if n.endswith(".json") and "2000" not in n)
    c = json.loads((out / today).read_text(encoding="utf-8"))
    assert c["changes"]["previous"] == "2000-01-01T00:00:00Z"
    assert not c["accounts"]["available"]                        # con `--ledger` no hay vista
    marks = J.read_marks(data)["composicion_diaria"]
    assert [m["phase"] for m in marks] == ["start", "end"]
    assert marks[-1]["result"] == "ok" and marks[-1]["note"] == "avisos: 1 (lado_dominante)"


def test_el_orquestador_la_lanza_cada_dia():
    [e] = [x for x in REGISTRY if x.id == "composicion_diaria"]
    assert e.task == "T219" and e.launched and e.trigger.kind == "daily"
    assert e.command[-2:] == ("eim.analytics.audit", "--composicion")
    assert not e.heavy and not e.restarts and not problems()
