"""Vigía de asimetría (T187–T189): mide cada hora, decide en sus fechas y avisa de lo que pasa."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

from eim.api import asym_watch as W
from eim.api.config import Settings
from eim.paper.asym import prereg as P
from eim.paper.params import ExecParams
from tests.paper.asym.helpers import row

CP = P.checkpoints_ms()
STEP = 15 * 60_000


def _path():
    t0 = P.START_MS
    n = 8 * 96                                               # 8 días de 15 m, plano
    t = np.array([t0 + k * STEP for k in range(n)], dtype=np.int64)
    flat = np.full(n, 100.0)
    return SimpleNamespace(t=t, o=flat, h=flat + 0.3, l=flat - 0.3, c=flat, step=STEP)


def _desk():
    view = SimpleNamespace(path=_path(), outcomes=[])
    return SimpleNamespace(symbols=("BTCUSDT",), pstore=None, ep=ExecParams(),
                           cached_view=lambda _s, wait_s=0.0: view)


def _rows(n):
    return [row(i, r=0.1 if i % 3 else -1.1, weight=1.4 if i % 2 else 0.5, day=i % 6,
                hour=1 + i % 5) for i in range(n)]


def test_runs_hourly_and_writes_strict_json(tmp_path, monkeypatch):
    monkeypatch.setattr(W.ledger, "query", lambda *_a, **_k: _rows(12))
    now = [P.START_MS + 3 * P.DAY_MS]
    w = W.AsymWatch(_desk(), tmp_path, clock=lambda: now[0])
    assert w.maybe_run() is True and w.error == ""
    assert w.maybe_run() is False                     # menos de una hora: no repite
    lines = (tmp_path / "paper" / "asym" / "reviews.jsonl").read_text("utf-8").splitlines()
    entry = json.loads(lines[-1])                     # JSON estricto (sin Infinity)
    assert entry["prereg"] == P.VERSION and entry["operaciones_medidas"] == 12
    assert entry["rules"]["t187b"]["state"] == "EN CURSO"
    assert entry["rules"]["t187a"]["state"] == "ADOPTADA POR DECISIÓN"
    assert entry["verdicts"] == {} and entry["adopted"] == {}
    assert not (tmp_path / "paper" / "asym" / "looks.json").exists()


def test_a_look_is_taken_once_with_data_before_its_date(tmp_path, monkeypatch):
    monkeypatch.setattr(W.ledger, "query", lambda *_a, **_k: _rows(12))
    w = W.AsymWatch(_desk(), tmp_path)
    w.run(CP[0] + 3_600_000)
    looks = json.loads((tmp_path / "paper" / "asym" / "looks.json").read_text("utf-8"))
    assert list(looks) == ["0"]
    # con 12 operaciones no llega a los mínimos: sigue en curso y no se adopta nada
    assert looks["0"]["results"]["t187b"]["state"] == "EN CURSO"
    w.run(CP[0] + 2 * 3_600_000)
    again = json.loads((tmp_path / "paper" / "asym" / "looks.json").read_text("utf-8"))
    assert again["0"]["at"] == looks["0"]["at"]       # la mirada no se rehace
    assert not (tmp_path / "paper" / "asym" / "adopted.json").exists()


def _central(monkeypatch, n=12, away=4):
    """Libro central: las últimas `away` filas las trajo el otro equipo."""
    monkeypatch.setattr(W.ledger, "query", lambda *_a, **_k: _rows(n))
    monkeypatch.setattr(W.provenance, "origins", lambda _s: {f"L{i}": "juanpablo-cpu"
                                                            for i in range(n - away, n)})


def test_the_laptop_only_figure_goes_beside_and_never_decides(tmp_path, monkeypatch):
    """Enmienda de T196: se informa al lado en las miradas; lo que decide no cambia."""
    _central(monkeypatch)
    entry = W.AsymWatch(_desk(), tmp_path, role="laptop").run(CP[0] + 3_600_000)
    look = json.loads((tmp_path / "paper" / "asym" / "looks.json").read_text("utf-8"))["0"]
    for s in (entry["sensibilidad"], look["sensibilidad"]):
        assert s["decide"] is False and set(s["rules"]) == {"t187b", "t187c", "t188"}
        assert s["rules"]["t187b"]["n"] == 8
        assert all("state" not in v for v in s["rules"].values())
        assert "T189" in s["t189"]
    assert entry["operaciones_medidas"] == 12 and look["results"]["t187b"]["n"] == 12

    # la misma mirada con la sensibilidad ausente (el otro equipo): idéntica en lo que decide
    other = W.AsymWatch(_desk(), tmp_path / "otro", role="juanpablo-cpu").run(CP[0] + 3_600_000)
    again = json.loads((tmp_path / "otro" / "paper" / "asym" / "looks.json").read_text("utf-8"))
    assert again["0"]["results"] == look["results"] and other["rules"] == entry["rules"]
    assert other["sensibilidad"]["rules"] == {} and "portátil" in other["sensibilidad"]["why"]


def test_a_failing_sensitivity_never_costs_the_look(tmp_path, monkeypatch):
    _central(monkeypatch)

    def boom(_s):
        raise RuntimeError("base ocupada")
    monkeypatch.setattr(W.provenance, "origins", boom)
    entry = W.AsymWatch(_desk(), tmp_path, role="laptop").run(CP[0] + 3_600_000)
    look = json.loads((tmp_path / "paper" / "asym" / "looks.json").read_text("utf-8"))["0"]
    assert look["results"]["t187b"]["n"] == 12 and "base ocupada" in look["sensibilidad"]["why"]
    assert entry["sensibilidad"]["rules"] == {}


def test_the_role_comes_from_the_machine(tmp_path, monkeypatch):
    monkeypatch.delenv("EIM_ORCH_HOST", raising=False)
    monkeypatch.setenv("EIM_MACHINE", "juanpablo-cpu")
    assert W.AsymWatch(_desk(), tmp_path).role == "juanpablo-cpu"
    monkeypatch.setenv("EIM_MACHINE", "laptop-abc123")
    assert W.AsymWatch(_desk(), tmp_path).role == "laptop"


def _passing(monkeypatch):
    """Todas las reglas PASAN en la primera mirada."""
    monkeypatch.setattr(W.ledger, "query", lambda *_a, **_k: _rows(12))
    monkeypatch.setattr(W.AsymWatch, "judge", staticmethod(
        lambda m, look, before_day=None: {r: {"state": "PASA", "why": "ok"}
                                          for r in P.VERDICT_RULES}))


def test_by_default_a_pass_is_told_and_not_adopted(tmp_path, monkeypatch):
    """◆ 2026-12-11: la medida no pasa su nulidad (T216); lo que PASE lo decide el usuario."""
    _passing(monkeypatch)
    w = W.AsymWatch(_desk(), tmp_path)
    entry = w.run(CP[0] + 3_600_000)
    assert entry["verdicts"]["t187b"]["state"] == "PASA"        # el veredicto queda escrito
    assert entry["adopt_enabled"] is False and entry["adopted"] == {}
    assert entry["por_decidir"] == list(P.VERDICT_RULES) == w.payload()["por_decidir"]
    assert not (tmp_path / "paper" / "asym" / "adopted.json").exists()


def test_turned_on_it_adopts_cost_and_risk_from_then_on(tmp_path, monkeypatch):
    _passing(monkeypatch)
    W.AsymWatch(_desk(), tmp_path).run(CP[0] + 3_600_000)
    later = CP[0] + 20 * P.DAY_MS + 3_600_000                   # se enciende 20 días después
    entry = W.AsymWatch(_desk(), tmp_path, adopt=True).run(later)
    assert set(entry["adopted"]) == set(P.AUTO_RULES) and entry["por_decidir"] == ["t188"]
    assert {v["from_ms"] for v in entry["adopted"].values()} == {CP[0] + 21 * P.DAY_MS}


def test_the_setting_is_off_unless_asked(monkeypatch):
    monkeypatch.delenv("EIM_ASYM_ADOPT", raising=False)
    assert Settings().asym_adopt is False and Settings.from_env().asym_adopt is False
    monkeypatch.setenv("EIM_ASYM_ADOPT", "0")
    assert Settings.from_env().asym_adopt is False
    monkeypatch.setenv("EIM_ASYM_ADOPT", "1")
    assert Settings.from_env().asym_adopt is True


def test_a_failure_never_breaks_the_hooks(tmp_path, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("base ocupada")
    monkeypatch.setattr(W.ledger, "query", boom)
    w = W.AsymWatch(_desk(), tmp_path, clock=lambda: P.START_MS)
    assert w.maybe_run() is False and "base ocupada" in w.error
    assert w.payload()["error"]


def test_clean_drops_non_finite_numbers():
    assert W.clean({"a": [1.0, float("inf")], "b": float("nan")}) == {"a": [1.0, None], "b": None}
