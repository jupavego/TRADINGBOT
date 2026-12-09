"""T232: la biblioteca aprende sola — trazas, re-medición, miradas, ◆ y orquestador (sin red)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from eim.api.library_learn import LearnLoop, build_learn_router
from eim.data import library_learn as LL
from eim.data.library_digital import DigitalPaths
from eim.library.learn import loop
from eim.library.learn import measures as M
from eim.library.learn import report as R
from eim.operation import orch_registry as O
from eim.operation.orch_journal import read_marks

DAY = 86_400_000
NOW = M.T0_MS + 40 * DAY
PASS = {m: {"state": "pasa", "text": "pasa"} for m in R.MEASURES.values()}
NONE = {m: {"state": "sin corrida", "text": "**sin nulidad**"} for m in R.MEASURES.values()}


def row(i: int, r: float, exit_t: int, *, idea: str | None = None, profile: str = "moderado",
        scope: str = "perfil", family: str = "indicadores", strategy: str = "ind_supertrend",
        version: str = "v1", retro: bool = False) -> dict:
    return {"ledger_id": f"{scope}|{profile}|BTCUSDT|{idea or i}", "idea_id": idea or str(i),
            "scope": scope, "profile": profile if scope == "perfil" else "", "symbol": "BTCUSDT",
            "strategy": strategy, "family": family, "timeframe": "1h", "side": 1,
            "origin": "vivo", "weight": 1.0, "retro": retro, "opened_t": exit_t - 3_600_000,
            "exit_t": exit_t, "r": r, "pnl_usdt": r * 10, "regime": None,
            "rules_version": version}


def paths(tmp_path) -> tuple[DigitalPaths, LL.LearnPaths]:
    return (DigitalPaths(tmp_path / "library" / "digital"),
            LL.LearnPaths(tmp_path / "library" / "learning", reports=tmp_path / "reports"))


# ── trazas ─────────────────────────────────────────────────────────────────────────────────────

def test_las_trazas_son_idempotentes_y_cuadran_con_los_cierres(tmp_path, kb):
    dp, lp = paths(tmp_path)
    rows = [row(i, 0.3 if i % 2 else -0.8, NOW - i * 3_600_000) for i in range(6)]
    s1 = loop.traces_pass(rows, kb, dp, lp, NOW, "kb1")
    s2 = loop.traces_pass(rows, kb, dp, lp, NOW + 1, "kb1")
    assert s1["added"] == 6 and s2["added"] == 0                 # dos veces: no duplica
    assert s1["missing"] == s2["missing"] == 0 and s1["closes_24h"] == 6
    lines = LL.read_jsonl(dp.trace)
    assert len(lines) == 6 and all(t["kb"] == "kb1" and t["at"] == NOW for t in lines)
    assert len(LL.read_jsonl(lp.runs)) == 2                       # una línea por pasada
    s3 = loop.traces_pass(rows + [row(9, 0.2, NOW)], kb, dp, lp, NOW + 2, "kb1")
    assert s3["added"] == 1 and s3["traced"] == 7


def test_una_operacion_sin_traza_hace_fallar_la_pasada(tmp_path, kb, monkeypatch):
    dp, lp = paths(tmp_path)
    monkeypatch.setattr(loop, "append_traces", lambda *_a, **_k: 0)  # el registro no escribe
    with pytest.raises(RuntimeError, match="sin traza"):
        loop.traces_pass([row(1, 0.3, NOW)], kb, dp, lp, NOW, "kb1")
    assert not lp.runs.exists()                                  # no deja «bien»


# ── miradas ────────────────────────────────────────────────────────────────────────────────────

def test_cada_umbral_se_mira_una_sola_vez():
    th = M.LOOKS["m1"]
    assert M.look_due(29, [], th) is None and M.look_due(30, [], th) == 30
    assert M.look_due(45, [30], th) is None and M.look_due(70, [30], th) == 60
    assert M.look_due(130, [], th) == 120                        # salta dos: una sola mirada
    assert M.look_due(500, [120], th) is None
    assert M.next_threshold(45, [30], th) == 60 and M.next_threshold(200, [120], th) is None


def test_el_ritmo_estima_la_fecha_de_la_siguiente_mirada():
    times = [NOW - d * DAY for d in range(14)]                   # 14 en 28 días = 0,5 por día
    assert M.eta_days(times, 20, 30, NOW) == 20.0
    assert M.eta_days([], 20, 30, NOW) is None and M.eta_days(times, 30, 30, NOW) is None


# ── re-medición ───────────────────────────────────────────────────────────────────────────────

def _m1_rows(n_b: int, n_c: int, mb: float, mc: float, seed: int = 1) -> tuple[list, dict]:
    rng = np.random.default_rng(seed)
    rows, stance = [], {}
    for i in range(n_b + n_c):
        r = row(i, float(rng.normal(mb if i < n_b else mc, 0.3)), M.T0_MS + DAY + i * 3_600_000)
        rows.append(r)
        stance[r["ledger_id"]] = 1 if i < n_b else -1
    return rows, stance


def test_muestra_insuficiente_no_levanta_nada(tmp_path):
    rows, stance = _m1_rows(50, 10, 1.0, -1.0)
    doc, dec, st = R.remeasure(rows, rows, stance, None, None, PASS, {}, NOW)
    assert doc["m1"]["n_contra"] == 10 and doc["m1"]["look"] is None and dec == []
    assert doc["m1"]["kind"] == R.DESCRIPTIVE and st["looks"]["m1"] == []
    assert "M1 50 respaldadas / 10 contradichas" in doc["line"]


def test_una_medida_sin_nulidad_no_levanta_la_decision():
    rows, stance = _m1_rows(40, 35, 1.0, -1.0)
    _, dec, st = R.remeasure(rows, rows, stance, None, None, NONE, {}, NOW)
    assert dec == [] and st["looks"]["m1"] == [30]               # la mirada se gasta igual
    doc, dec, st = R.remeasure(rows, rows, stance, None, None, PASS, {}, NOW)
    assert len(dec) == 1 and dec[0]["sign"] == "positivo" and doc["m1"]["evidence"]
    d = dec[0]
    assert d["key"] == "t232_respaldo_contra|respaldo|30" and "remeasure" in d["command"]
    assert d["inventory_entry"]["null"]["t216"] == "t232_respaldo_contra"
    _, again, _ = R.remeasure(rows, rows, stance, None, None, PASS, st, NOW)
    assert again == []                                            # mirada hecha: no se repite


def test_la_lectura_inicial_no_mira_ni_consume():
    rows, stance = _m1_rows(40, 35, 1.0, -1.0)
    doc, dec, st = R.remeasure(rows, rows, stance, None, None, PASS, {}, NOW, allow_looks=False)
    assert dec == [] and st["looks"]["m1"] == [] and doc["m1"]["look"] is None
    assert "no es una mirada" in R.markdown(doc)


def test_lo_anterior_a_t0_no_decide_y_se_publica_aparte():
    rows, stance = _m1_rows(40, 35, 1.0, -1.0)
    for r in rows:
        r["exit_t"] -= 30 * DAY                                  # todo antes del pre-registro
    doc, dec, _ = R.remeasure(rows, rows, stance, None, None, PASS, {}, NOW)
    assert doc["m1"]["ideas"] == 0 and dec == []
    assert doc["m1"]["cumulative"]["n_backed"] == 40


def test_las_ideas_cuentan_una_vez_aunque_las_tomen_varios_perfiles():
    rows = [row(0, 1.0, M.T0_MS + DAY, idea="x", profile=p) for p in ("moderado", "agresivo")]
    ids, mixed = M.ideas(rows, {r["ledger_id"]: 1 for r in rows})
    assert len(ids) == 1 and ids[0]["n_rows"] == 2 and mixed == 0
    ids, mixed = M.ideas(rows, {rows[0]["ledger_id"]: 1, rows[1]["ledger_id"]: -1})
    assert ids == [] and mixed == 1


def test_m2_lee_solo_la_sombra_viva_de_la_familia_y_corrige_por_m():
    lit = [row(i, 0.5 + 0.01 * (i % 3), M.T0_MS + i * 3_600_000, scope="sombra",
               family="literatura", strategy="lit_rsi_recruce") for i in range(40)]
    noise = [row(100, 9.0, NOW, scope="sombra", family="literatura", retro=True),
             row(101, 9.0, NOW, scope="perfil", family="literatura"),
             row(102, 9.0, NOW, scope="sombra", family="indicadores")]
    b, dec, done = R.m2_block(lit + noise, {}, PASS, NOW)
    assert b["rows"] == 40 and b["m"] == M.MIN_VERSIONS and list(b["versions"]) == [
        "lit_rsi_recruce@1h@v1"]
    v = b["versions"]["lit_rsi_recruce@1h@v1"]
    assert v["look"] == 30 and v["evidence"] and dec[0]["subject"] == "lit_rsi_recruce@1h@v1"
    assert done == {"lit_rsi_recruce@1h@v1": [30]}
    assert b["level"] == pytest.approx(1 - M.ALPHA_LOOK / M.MIN_VERSIONS)


def test_la_remedicion_no_usa_nada_posterior_al_momento(tmp_path):
    dp, lp = paths(tmp_path)
    rows, _ = _m1_rows(40, 35, 0.2, 0.1)
    future = row(999, 50.0, NOW + DAY)
    a = loop.remeasure_pass(rows, rows, dp, lp, NONE, NOW, write=False)
    b = loop.remeasure_pass(rows + [future], rows + [future], dp, lp, NONE, NOW, write=False)
    assert a["m1"]["ideas"] == b["m1"]["ideas"] and a["m1"]["diff"] == b["m1"]["diff"]


def test_el_bootstrap_t_es_reproducible_y_cubre_la_media():
    xs = list(np.random.default_rng(3).normal(0.1, 0.5, 80))
    a, b = M.boot_t_ci(xs, 0.95, "x"), M.boot_t_ci(xs, 0.95, "x")
    assert a == b and a[0] < float(np.mean(xs)) < a[1]


# ── el gancho, el orquestador y la API ─────────────────────────────────────────────────────────

def test_las_tres_filas_estan_en_el_orquestador_y_pasan_problems():
    ids = {"lib_trazas", "lib_remedicion", "lib_investigacion"}
    assert ids <= set(O.BY_ID) and O.problems() == []
    assert {O.BY_ID[i].task for i in ids} == {"T232"}
    assert O.BY_ID["lib_trazas"].effect.path == "data/library/learning/trazas.jsonl"
    assert {loop.TASKS[k][0] for k in loop.TASKS} == ids


def test_el_horario_de_cada_tarea():
    mon = M.T0_MS + 5 * DAY                                      # 2026-12-14 es lunes
    assert loop.slot("weekly", "02:00", mon + 3 * 3_600_000) == mon + 2 * 3_600_000
    assert loop.slot("weekly", "02:00", mon + 3_600_000) == mon + 2 * 3_600_000 - 7 * DAY
    assert loop.due({}, "traces", NOW) and not loop.due({"traces": {"last_ms": NOW}}, "traces",
                                                          NOW)


def test_el_gancho_corre_lo_que_toca_una_vez_y_lo_anota(tmp_path, kb, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rows = [row(i, 0.3, NOW - i * 3_600_000) for i in range(4)]
    seen = []
    lpk = LearnLoop(lambda: rows, tmp_path, None, clock=lambda: NOW, kb=lambda: kb,
                    stamps=lambda: NONE, threaded=False)
    monkeypatch.setattr(lpk, "research", lambda now: seen.append(now) or {})
    assert lpk.maybe_run() is True
    marks = read_marks(tmp_path)
    assert {"lib_trazas", "lib_remedicion", "lib_investigacion"} <= set(marks)
    assert all(m[-1]["result"] == "ok" for m in marks.values())
    assert list((tmp_path / "reports" / "literature").glob("aprende_*.md"))
    assert lpk.maybe_run() is False and seen == [NOW]           # nada más hasta su hora
    assert lpk.payload()["state"]["traces"]["ok"] is True


def test_un_aviso_abierto_pone_el_gancho_en_ambar(tmp_path, kb, monkeypatch):
    monkeypatch.chdir(tmp_path)
    lpk = LearnLoop(lambda: [], tmp_path, None, clock=lambda: NOW, kb=lambda: kb,
                    stamps=lambda: NONE, threaded=False)
    LL.append_decisions(lpk.lp, [{"key": "k1", "text": "x"}])
    beats = []
    monkeypatch.setattr("eim.api.library_learn.hooks_service.beat",
                        lambda *a, **k: beats.append(k.get("status")))
    monkeypatch.setattr(lpk, "research", lambda now: {})
    assert lpk.maybe_run() is False and beats == ["degraded"]
    LL._append(lpk.lp.decisions, {"key": "k1", "closed": "2026-12-10"})
    assert LL.open_decisions(lpk.lp) == []


def test_la_ruta_del_ciclo_responde_sin_bróker(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    app.include_router(build_learn_router(None))
    c = TestClient(app)
    assert c.get("/v2/library/digital/learning/loop").json()["enabled"] is False
    assert c.get("/v2/library/digital/learning/remeasure").json()["enabled"] is False


def test_el_libro_exportado_se_lee_en_csv(tmp_path):
    p = tmp_path / "l.csv"
    r = row(1, 0.5, NOW)
    p.write_text(",".join(r) + "\n" + ",".join(str(v) if v is not None else "" for v in
                                                 r.values()) + "\n", encoding="utf-8")
    got = LL.read_ledger_file(p)[0]
    assert got["r"] == 0.5 and got["exit_t"] == NOW and got["retro"] is False
    json.dumps(got)


def test_el_orquestador_ve_si_una_tarea_de_la_biblioteca_no_corre(tmp_path):
    """El juicio del simulacro de T205 sobre las tres filas reales: sin pasadas tras su hora,
    «no corrió»; con su marca y su efecto, verde."""
    from eim.operation import orchestrator as orc
    from eim.operation.orch_journal import mark

    entries = tuple(O.BY_ID[i] for i in ("lib_trazas", "lib_remedicion", "lib_investigacion"))
    data, now = tmp_path / "data", NOW
    orc._write_json(data / orc.SEEN, {e.id: 0 for e in entries})
    st = orc.evaluate(data, tmp_path, "laptop", now, entries)
    assert {i["reason"] for i in st["items"]} == {"no_corrio"}
    for e in entries:
        mark(data, e.id, "start", at_ms=now - 1000)
        mark(data, e.id, "end", at_ms=now - 500)
    (data / "library" / "learning").mkdir(parents=True)
    (data / "library" / "learning" / "trazas.jsonl").write_text(
        json.dumps({"at": now - 400}) + "\n", encoding="utf-8")
    (data / "library" / "learning" / "investigacion_x.json").write_text("{}", encoding="utf-8")
    (tmp_path / "reports" / "literature").mkdir(parents=True)
    (tmp_path / "reports" / "literature" / "aprende_x.json").write_text("{}", encoding="utf-8")
    st = orc.evaluate(data, tmp_path, "laptop", now, entries)
    got = {i["id"]: i["reason"] for i in st["items"]}
    assert got["lib_trazas"] == "ok"
    mark(data, "lib_remedicion", "end", "fail", "x", at_ms=now - 100)
    st = orc.evaluate(data, tmp_path, "laptop", now, entries)
    assert {i["id"]: i["reason"] for i in st["items"]}["lib_remedicion"] == "fallo"


def test_la_investigacion_deja_hipotesis_y_no_toca_las_fichas(tmp_path, monkeypatch):
    import eim.data.library_research as LR
    from eim.data import library_digital as D

    dp, lp = paths(tmp_path)
    base = D.load_cards()
    rid, card = next(iter(base.items()))
    extra = card.model_copy(update={"stances_verified": [*card.stances_verified, "zz_nuevo"]})
    before = D.CARDS.read_bytes()
    monkeypatch.setattr(LR, "research", lambda *a, **k: {rid: extra})
    doc = loop.research_pass(dp, lp, NOW, None)
    assert doc["hypotheses"] == [{"ref": rid, "coverage": card.coverage,
                                  "new_stances": ["zz_nuevo"], "new_concepts": []}]
    assert D.CARDS.read_bytes() == before                         # cards.json intacto
    assert list(lp.root.glob("investigacion_*.json")) and "hipótesis" in doc["note"].lower()


def test_la_ultima_remedicion_es_la_mas_reciente_por_instante(tmp_path):
    for name, at in (("aprende_2026-12-09_inicial", 2), ("aprende_2026-12-09", 5),
                     ("aprende_2026-12-08", 1)):
        (tmp_path / f"{name}.json").write_text(json.dumps({"at": at, "line": name}),
                                               encoding="utf-8")
    assert LL.latest_report(tmp_path)["line"] == "aprende_2026-12-09"
