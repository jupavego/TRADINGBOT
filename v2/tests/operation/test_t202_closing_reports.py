"""T202: qué lee y qué dice el informe de cada cierre. Sin red ni datos reales."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from eim.operation import closings as C
from eim.operation import closings_build as B
from eim.operation import orch_journal as J
from eim.paper.asym import prereg as asym
from eim.paper.asym import verdict as asym_verdict


def ms(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp() * 1000)


@pytest.fixture()
def v2(tmp_path):
    return tmp_path / "v2"


def put(v2: Path, rel: str, doc: dict) -> None:
    p = v2 / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")


# --- la tabla ---------------------------------------------------------------------------------
def test_the_table_covers_the_dates_of_the_plan():
    by = {c.id: c for c in B.CLOSINGS}
    assert len(by) == len(B.CLOSINGS)
    assert {"T31", "T178", "T135", "T187–T189", "T222"} == {c.task for c in B.CLOSINGS}
    looks = [by[f"t187_mirada_{k}"].at[:10] for k in (1, 2, 3)]
    assert looks == ["2026-12-17", "2027-01-14", "2027-02-11"]
    assert [by[f"t222_mirada_{k}"].at[:10] for k in (1, 2)] == ["2027-02-28", "2027-05-28"]
    for c in B.CLOSINGS:
        assert J.parse_ts(c.at) and c.host in ("todos", "laptop", "juanpablo-cpu")


# --- cada informe -----------------------------------------------------------------------------
def period(ci: list, n: int = 685) -> dict:
    return {"official": {"n": n, "mean_r": sum(ci) / 2, "ci95": ci, "pnl_usdt": -2031.81,
                         "total_r": -37.8, "counted_digest": "498b4209a391",
                         "tally": {"n_total": 719}},
            "acceptance": {"weeks_operated": 4.0, "recon_unresolved": 0}}


def test_t31_reads_the_latest_report_of_the_period_without_recomputing(v2):
    with pytest.raises(C.NotReady):
        B.t31_paper(v2, 0)
    stem = f"reports/operation/periodo_{B.T31_START_MS}_"
    put(v2, stem + "999999999999.json", period([0.01, 0.03], n=1))
    put(v2, stem + "1795822500000.json", period([-0.09, -0.02]))
    rep = B.t31_paper(v2, 0)
    assert "685 operaciones" in rep.headline and "pierde" in rep.headline
    assert "`498b4209a391`" in "\n".join(rep.lines) and rep.decision == ""
    put(v2, stem + "1795822500000.json", period([-0.09, 0.02]))
    assert "incluye el 0" in B.t31_paper(v2, 0).headline


def copy(v2: Path, stamp: str, size: int) -> None:
    put(v2, f"backups/eim_{stamp}/manifest.json", {"created_at": stamp, "dbs": {
        "leaders.duckdb": {"tables": {"leader_positions": 5, "leader_recon": 7}}}})
    (v2 / f"backups/eim_{stamp}/leaders.duckdb").write_bytes(b"0" * size)


def test_t178_measures_growth_between_the_daily_copies(v2):
    copy(v2, "20261202-134115", 9 * 2**20)
    copy(v2, "20261202-200000", 1 * 2**20)                       # la última del día
    put(v2, "backups/eim_20261203-000000/manifest.json",         # sin la base de líderes
        {"created_at": "20261203-000000", "dbs": {}})
    with pytest.raises(C.NotReady):
        B.t178_leaders(v2, 0)
    copy(v2, "20261204-000000", 3 * 2**20)
    rep = B.t178_leaders(v2, 0)
    assert rep.figures["mb_per_day"] == 1.0 and rep.figures["copies"] == 2
    assert "1 → 3 MB" in rep.headline and "alarma" not in "\n".join(rep.lines)
    copy(v2, "20261204-010000", 51 * 2**20)
    assert "Por encima de los 20 MB/día" in B.t178_leaders(v2, 0).lines[0]


def test_t135_does_not_cite_a_verdict_that_fails_its_null(v2):
    put(v2, "reports/t135_ab/veredicto.json", {"state": "PASA", "delta": 0.0266, "n": 1426,
                                               "ci": [0.0002, 0.0554], "at": "2026-12-07"})
    assert "no pasa su nulidad y no se cita" in B.t135_ab(v2, 0).headline   # sin nulidad, tampoco
    null = {"rule_fpr": {"passed": False, "rate": 0.1, "level": 0.05}, "exact_p_one_sided": 0.0356}
    put(v2, "reports/t135_ab/nulidad_real.json", null)
    rep = B.t135_ab(v2, 0)
    assert "no se cita" in rep.headline and "0,036" in "\n".join(rep.lines)
    null["rule_fpr"]["passed"] = True
    put(v2, "reports/t135_ab/nulidad_real.json", null)
    assert "no se cita" not in B.t135_ab(v2, 0).headline


RULES = asym.VERDICT_RULES


def look(at: str, **states) -> dict:
    return {"at": ms(at), "results": {r: {"state": states.get(r, asym_verdict.RUNNING), "n": 700,
                                          "delta": 0.03, "ci": [0.01, None], "why": "porque sí"}
                                      for r in RULES}}


def asym_case(v2: Path, looks: dict, *adopted: str) -> None:
    put(v2, f"{B.ASYM_DIR}/looks.json", looks)
    put(v2, f"{B.ASYM_DIR}/adopted.json", {r: {"from_ms": ms("2026-12-18T00:00:00")}
                                           for r in adopted})


@pytest.mark.parametrize("usable", [True, False])
def test_t187_reports_the_look_and_asks_only_what_is_for_the_user(v2, monkeypatch, usable):
    monkeypatch.setattr(B, "asym_null", lambda root: (usable, "sello"))
    with pytest.raises(C.NotReady):
        B.asym_look(0, v2, 0)
    asym_case(v2, {"0": look("2026-12-17T00:40:00")})
    rep = B.asym_look(0, v2, 0)
    assert rep.headline.startswith("Mirada 1") and rep.decision == ""
    assert all(r.upper() in "\n".join(rep.lines) for r in RULES)

    asym_case(v2, {"0": look("2026-12-17T00:40:00", t188="PASA", t189_15m="PASA")}, "t189_15m")
    rep = B.asym_look(0, v2, 0)
    assert "T188 pasa su pre-registro" in rep.decision
    assert "T189_15M está adoptada" in "\n".join(rep.lines)
    assert ("T189_15M** ya está adoptada" in rep.decision) is not usable
    assert ("no tiene nulidad pasada" in rep.decision) is not usable
    assert "EIM_ASYM_ADOPT" not in rep.decision                  # T188 no la mueve ese interruptor


@pytest.mark.parametrize("rule", asym.VERDICT_RULES)
def test_t187_asks_about_every_rule_that_passes_and_nobody_adopted(v2, rule):
    """Desde el 2026-12-11 el vigía solo avisa: lo que pasa y no se adoptó es una ◆."""
    asym_case(v2, {"0": look("2026-12-17T00:40:00", **{rule: "PASA"})})
    rep = B.asym_look(0, v2, 0)
    assert f"**{rule.upper()} pasa su pre-registro**" in rep.decision
    assert ("EIM_ASYM_ADOPT=1" in rep.decision) is (rule in asym.AUTO_RULES)


def test_t187_does_not_ask_twice_for_what_an_earlier_look_decided(v2, monkeypatch):
    monkeypatch.setattr(B, "asym_null", lambda root: (False, "sello"))
    asym_case(v2, {"0": look("2026-12-17T00:40:00", t188="PASA", t189_15m="PASA"),
                   "1": look("2027-01-14T00:40:00", t188="NO PASA", t187b="NO PASA")}, "t189_15m")
    rep = B.asym_look(1, v2, 0)
    assert rep.decision == ""
    assert "T188 ya estaba decidida en la mirada 1 (PASA)" in "\n".join(rep.lines)


def test_t187_puts_the_laptop_only_figure_beside_without_asking(v2):
    """La sensibilidad de la enmienda de T196 se lee de la mirada; nunca abre una ◆."""
    d = look("2026-12-17T00:40:00")
    asym_case(v2, {"0": d})
    assert "no la dejó escrita" in "\n".join(B.asym_look(0, v2, 0).lines)
    d["sensibilidad"] = {"decide": False, "t189": "T189 no la tiene", "rules": {
        "t187b": {"n": 512, "days": 28, "delta": 0.0123, "ci": [0.001, 0.02]}}}
    asym_case(v2, {"0": d})
    rep = B.asym_look(0, v2, 0)
    assert "| T187B | 512 (700) | +0,0123 | [+0,0010; +0,0200] |" in rep.lines
    assert "No decide" in "\n".join(rep.lines) and rep.decision == ""
    d["sensibilidad"] = {"decide": False, "rules": {}, "why": "se calcula en la portátil"}
    asym_case(v2, {"0": d})
    assert "se calcula en la portátil." in "\n".join(B.asym_look(0, v2, 0).lines)


def test_t187_says_so_when_a_look_was_skipped(v2):
    asym_case(v2, {"1": look("2027-01-14T00:40:00")})
    assert "no se hizo" in B.asym_look(0, v2, 0).headline


def test_t187_takes_its_null_from_the_registry(v2, monkeypatch):
    """Si la medida entra en el registro (T216), el informe cita su sello sin tocar nada aquí."""
    from eim.analytics.nulls import registry
    measured = replace(registry.REGISTRY[0], id="t187_x", module=B.ASYM_MODULE,
                       function="day_block_ci")
    monkeypatch.setattr(registry, "REGISTRY", ())
    assert B.asym_null(v2)[0] is False and "no está en el registro" in B.asym_null(v2)[1]
    monkeypatch.setattr(registry, "REGISTRY", (measured,))
    usable, text = B.asym_null(v2)
    assert usable is False and "sin corrida" in text


def test_t222_asks_for_the_look_and_never_runs_it(v2):
    rep = B.t222_look(1, v2, 0)
    assert "--look 1" in "\n".join(rep.lines) and "Correr la mirada 1" in rep.decision
    put(v2, "reports/t222_marco_15m.json", {"looks": {"1": {"verdict": {"status": "NO PASA"}}}})
    done = B.t222_look(2, v2, 0)
    assert "NO PASA" in done.headline and done.decision == ""
