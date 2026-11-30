"""T218: la re-derivación detecta los desvíos, no confunde «releer» con «re-derivar» y avisa de
lo que lleva más de un trimestre sin recalcularse.

Sin red ni almacén: las velas son una caminata aleatoria con semilla y el loader se inyecta.
"""

import json
import random
from datetime import date, timedelta

import pytest

from eim.analytics.audit.sides import gate_sign
from eim.analytics.figures import STALE_DAYS
from eim.analytics.figures import __main__ as cli
from eim.analytics.figures import inventory as I
from eim.analytics.figures import recipes as R
from eim.analytics.figures import verify as V
from eim.continuity import figures_state
from eim.core import Candle

H = 3_600_000
T0 = 1_787_184_000_000                      # 2026-08-20T00:00Z
TODAY = "2026-11-30"


def _walk(n: int, bar: int, seed: int) -> list[Candle]:
    rnd, p, out = random.Random(seed), 60_000.0, []
    for i in range(n):
        q = p * (1 + rnd.gauss(0, 0.006))
        out.append(Candle(t=T0 + i * bar, o=p, h=max(p, q), l=min(p, q), c=q, v=1.0))
        p = q
    return out


CANDLES = {"1h": _walk(2400, H, 1), "4h": _walk(600, 4 * H, 1)}


def loader(symbol, tf, start, end):
    return [c for c in CANDLES[tf] if start <= c.t < end]


RECIPE = {"kind": "gate_sign", "timeframe": "15m", "htf": ["1h", 21, 55], "clock": "1h",
          "symbol": "BTCUSDT", "start": "2026-08-20T00:00:00Z", "end": "2026-11-26T00:00:00Z",
          "field": "diff_pct"}


def _fig(fid="g", status="rederivable", value=None, recipe=None, **kw) -> dict:
    return {"id": fid, "decisions": ["d"], "task": "T215", "label": "x", "unit": "pp",
            "value": value, "date": "2026-11-26", "commit": "abc1234", "command": "c",
            "data": "d", "machine": "cualquiera", "source": "s", "status": status,
            "null": {"t216": None, "how": "x"}, "tolerance": 0.0005,
            "recipe": recipe if recipe is not None else dict(RECIPE), **kw}


def _truth() -> float:
    end = R._ms(RECIPE["end"])
    clock = loader("BTCUSDT", "1h", T0, end)
    return gate_sign(clock, clock, H, 21, 55)["diff_pct"]


def test_a_rederivable_figure_is_recomputed_and_matches():
    rec = V.verify_one(_fig(value=_truth()), v2=".", today=TODAY, loader=loader)
    assert rec["state"] == "coincide" and rec["detail"]["verdict"]


def test_a_changed_value_is_reported_as_a_deviation_and_fails_the_run():
    inv = {"figures": [_fig(value=_truth() + 0.01)]}
    res = V.run(inv, v2=".", today=TODAY, loader=loader)
    assert res["figures"]["g"]["state"] == "desvio" and res["bad"] == ["g"]
    assert "**DESVÍO**" in V.markdown(res, inv) and "no reabre" in V.markdown(res, inv)


def test_the_artifact_method_would_not_reproduce_the_good_figure():
    """El caso de T212 §5: el −0,180 % no sale de medir desde el giro."""
    rec = V.verify_one(_fig(value=-0.180), v2=".", today=TODAY, loader=loader)
    assert rec["state"] == "desvio"


def test_missing_candles_are_no_data_not_a_deviation():
    def empty(*_):
        return []

    rec = V.verify_one(_fig(value=0.2), v2=".", today=TODAY, loader=empty)
    assert rec["state"] == "sin_datos"


def test_candles_that_start_after_the_window_do_not_pass_as_the_figure():
    late = {**RECIPE, "start": "2026-08-01T00:00:00Z"}
    rec = V.verify_one(_fig(value=0.2, recipe=late), v2=".", today=TODAY, loader=loader)
    assert rec["state"] == "sin_datos" and "empiezan" in rec["note"]


def test_uncitable_figures_are_never_recomputed():
    def boom(*_):
        pytest.fail("no se recalcula lo que no se puede citar")

    for st in ("artefacto", "sin_fuente"):
        rec = V.verify_one(_fig(status=st, value=-0.18), v2=".", today=TODAY, loader=boom)
        assert rec["state"] == "no_citable"


def _report(tmp_path, data: dict) -> None:
    (tmp_path / "reports").mkdir(exist_ok=True)
    (tmp_path / "reports" / "x.json").write_text(json.dumps(data), encoding="utf-8")


def test_a_costly_figure_checks_its_record_and_says_so(tmp_path):
    _report(tmp_path, {"verdicts": [{"status": "RECHAZADA"}] * 86 + [{"status": "OTRA"}]})
    r = {"kind": "report", "path": "reports/x.json",
         "count": {"at": "verdicts", "field": "status", "equals": "RECHAZADA"}}
    ok = V.verify_one(_fig(status="con_coste", value=86, recipe=r, cost="banco"), v2=tmp_path,
                      today=TODAY)
    bad = V.verify_one(_fig(status="con_coste", value=87, recipe=r, cost="banco"), v2=tmp_path,
                       today=TODAY)
    assert ok["state"] == "registro_coincide" and bad["state"] == "registro_desvio"


def test_pointers_lengths_and_nulls(tmp_path):
    _report(tmp_path, {"a": {"b": [1, 2, 3], "c": None}})
    for ptr, val in (("a.b|len", 3), ("a.b.1", 2), ("a.c", None)):
        r = {"kind": "report", "path": "reports/x.json", "pointer": ptr}
        rec = V.verify_one(_fig(status="con_coste", value=val, recipe=r, cost="b"),
                           v2=tmp_path, today=TODAY)
        assert rec["state"] == "registro_coincide", ptr
    r = {"kind": "report", "path": "reports/x.json", "pointer": "a.zz"}
    rec = V.verify_one(_fig(status="con_coste", value=1, recipe=r, cost="b"), v2=tmp_path,
                       today=TODAY)
    assert rec["state"] == "sin_datos" and "a.zz" in rec["note"]


def test_data_missing_on_its_own_machine_is_data_lost(tmp_path):
    r = {"kind": "report", "path": "reports/no.json", "pointer": "n"}
    f = _fig(status="con_coste", value=1, recipe=r, cost="b", machine="juanpablo-cpu",
             needs=["backups/t131_banco"])
    here = V.verify_one(f, v2=tmp_path, today=TODAY, machine="juanpablo-cpu")
    other = V.verify_one(f, v2=tmp_path, today=TODAY, machine="laptop")
    assert here["state"] == "datos_perdidos" and other["state"] == "sin_datos"


def _audit(tmp_path, day: str, funding: float) -> None:
    d = tmp_path / "reports" / "audit"
    d.mkdir(parents=True, exist_ok=True)
    doc = {"generated_at": f"{day}T03:00:00Z", "funding_apr": {"BTCUSDT": funding},
           "book": {"all": {"gross_r": 0.05, "cost_r": 0.12}}}
    (d / f"audit_{day}.json").write_text(json.dumps(doc), encoding="utf-8")


def test_a_live_figure_reads_the_latest_audit_and_checks_its_condition(tmp_path):
    f = _fig(status="vivo", value=0.035, recipe={"kind": "audit", "pointer": "funding_apr.BTCUSDT"},
             condition={"op": "<", "ref": 0.04, "text": "D sigue"})
    _audit(tmp_path, "2026-11-23", 0.05)
    _audit(tmp_path, "2026-11-30", 0.03)
    assert V.verify_one(f, v2=tmp_path, today=TODAY)["state"] == "se_mantiene"
    _audit(tmp_path, "2026-11-30", 0.045)
    rec = V.verify_one(f, v2=tmp_path, today=TODAY)
    assert rec["state"] == "no_se_mantiene" and rec["as_of"] == "2026-11-30"
    g = _fig(status="vivo", value=0.05, recipe={"kind": "audit", "pointer": "book.all.gross_r",
                                                 "ref_pointer": "book.all.cost_r"},
             condition={"op": "<", "ref_pointer": "book.all.cost_r"})
    assert V.verify_one(g, v2=tmp_path, today=TODAY)["state"] == "se_mantiene"
    assert V.verify_one(f, v2=tmp_path, today="2027-01-30")["state"] == "sin_datos"


def test_staleness_counts_rederivations_not_rereading_a_record():
    today = date(2027, 3, 1)
    f = _fig(value=1.0) | {"date": str(today - timedelta(days=STALE_DAYS + 5))}
    inv = {"figures": [f, _fig("art", status="artefacto", value=1.0) | {"date": "2020-01-01"}]}
    assert [x["id"] for x in I.stale(inv, [], today)] == ["g"]
    reread = {"date": "2027-02-20", "figures": {"g": {"state": "registro_coincide"}}}
    assert I.stale(inv, [reread], today)
    redone = {"date": "2027-02-20", "figures": {"g": {"state": "coincide", "as_of": "2027-02-20"}}}
    assert I.stale(inv, [redone], today) == []


def test_continuity_warns_of_figures_older_than_a_quarter(tmp_path):
    assert figures_state.findings(tmp_path) == ({}, [])
    d = tmp_path / "reports" / "cifras"
    d.mkdir(parents=True)
    inv = {"decisions": [{"id": "d"}], "figures": [_fig(value=1.0) | {"date": "2026-01-01"}]}
    (d / "inventario.json").write_text(json.dumps(inv), encoding="utf-8")
    facts, found = figures_state.findings(tmp_path, today=date(2026, 11, 30))
    assert facts["stale"] == ["g"]
    assert [lvl for lvl, *_ in found] == ["ok", "warn"] and "2026-01-01" in found[1][1]
    _, fresh = figures_state.findings(tmp_path, today=date(2026, 2, 1))
    assert [lvl for lvl, *_ in fresh] == ["ok"]


def test_cli_verify_writes_the_report_and_returns_1_on_a_deviation(tmp_path, capsys):
    _report(tmp_path, {"n": 5})
    r = {"kind": "report", "path": "reports/x.json", "pointer": "n"}
    inv = {"decisions": [{"id": "d"}], "figures": [
        _fig("ok_fig", status="con_coste", value=5, recipe=r, cost="b"),
        _fig("bad_fig", status="con_coste", value=6, recipe=r, cost="b")]}
    p = tmp_path / "inventario.json"
    p.write_text(json.dumps(inv), encoding="utf-8")
    args = ["--inventario", str(p), "--raiz", str(tmp_path), "verify", "--out",
            str(tmp_path / "out"), "--data-dir", str(tmp_path)]
    assert cli.main(args) == 1
    saved = json.loads(next((tmp_path / "out").glob("verificacion_*.json")).read_text("utf-8"))
    assert saved["bad"] == ["bad_fig"]
    assert saved["figures"]["ok_fig"]["state"] == "registro_coincide"
    assert cli.main(args[:5] + ["--solo", "ok_fig"] + args[5:]) == 1    # conserva lo demás
    assert "registro con DESVÍO" in capsys.readouterr().out
