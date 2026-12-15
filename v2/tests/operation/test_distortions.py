"""T142 — El informe de T31 recoge las distorsiones medidas de los libros."""

from __future__ import annotations

from dataclasses import replace

from eim.operation import distortions, report, weekly

MON = 1_793_577_600_000      # 2026-11-02 00:00 UTC, lunes
FAULT = distortions.Distortion(machine="a", t0=MON + 10, t1=MON + 20, title="Fallo",
                               detail="Medido.", ref="PLAN/notas/x.md")


def _in(t0: int, t1: int, d: distortions.Distortion = FAULT) -> list[dict]:
    return distortions.overlapping(t0, t1, "a", (d,))


def test_a_distortion_shows_only_in_the_periods_it_touches():
    assert _in(MON, MON + 11)[0]["title"] == "Fallo"
    assert _in(MON + 19, MON + 30)[0]["ref"] == "PLAN/notas/x.md"
    assert _in(MON, MON + 10) == []                  # el periodo acaba cuando empieza
    assert _in(MON + 20, MON + 30) == []             # el periodo empieza cuando ya acabó


def test_a_distortion_shows_only_in_the_reports_of_the_measured_machine():
    assert distortions.overlapping(MON, MON + 11, "otro", (FAULT,)) == []
    assert distortions.overlapping(MON, MON + 11, None, (FAULT,)) == []


def test_an_unresolved_distortion_shows_in_every_later_report():
    assert _in(MON + 10**9, MON + 10**9 + 1, replace(FAULT, t1=None))


def test_report_section_says_what_where_and_until_when():
    lines = report._distortion_lines(_in(MON, MON + 11))
    assert lines[1] == "## Distorsiones conocidas de los libros"
    assert "**Fallo**" in lines[3] and "Medido." in lines[3] and "`PLAN/notas/x.md`" in lines[3]
    assert "hasta" in lines[3]
    still = _in(MON, MON + 11, replace(FAULT, t1=None))
    assert "sin resolver" in report._distortion_lines(still)[3]
    assert report._distortion_lines([]) == []


def _known(task: str) -> distortions.Distortion:
    return next(d for d in distortions.KNOWN if f"/{task}_" in d.ref)


def _week_report(known: distortions.Distortion, tmp_path, monkeypatch, at: int) -> str:
    (tmp_path / "machine_id").write_text(known.machine, encoding="utf-8")
    monkeypatch.delenv("EIM_MACHINE", raising=False)
    t0, t1 = weekly.week_bounds(at)
    rep = weekly.compose(t0=t0, t1=t1, mode="SIMULADO", symbols=("BTCUSDT",), trades=[],
                         fee_rate=0.0004, equity=[], alerts=[], active_alerts=[], decisions=[],
                         edge=None, calib={"BTCUSDT": weekly.calibration([], {}, 25)},
                         started_at=t0, data_dir=tmp_path)
    _, md = report.write(rep, tmp_path)
    return md.read_text(encoding="utf-8")


def _refs(t0: int, t1: int, machine: str) -> list[str]:
    return [d["ref"] for d in distortions.overlapping(t0, t1, machine)]


def test_t142_starts_when_the_first_operation_froze():
    d = _known("T142")
    assert report._d(d.t0) == "2026-11-04 00:32 UTC" and d.machine == "juanpablo-cpu"
    assert report._d(d.t1) == "2026-11-07 02:34 UTC"


def test_t142_reaches_the_report_of_its_week_and_not_the_previous_one(tmp_path, monkeypatch):
    known = _known("T142")
    assert weekly.week_bounds(known.t0) == (MON, MON + weekly.WEEK_MS)
    text = _week_report(known, tmp_path, monkeypatch, known.t0)
    assert "5 posiciones fantasma" in text and "T142_posiciones_fantasma.md" in text
    assert known.ref not in _refs(MON - weekly.WEEK_MS, MON, known.machine)


def test_t209_spans_from_the_first_window_veto_to_the_deploy():
    d = _known("T209")
    assert d.machine == "juanpablo-cpu"
    assert report._d(d.t0) == "2026-10-19 09:39 UTC"
    assert report._d(d.t1) == "2026-11-27 19:24 UTC"


def test_t209_is_noted_as_a_rule_change_in_the_week_it_was_deployed(tmp_path, monkeypatch):
    known = _known("T209")
    text = _week_report(known, tmp_path, monkeypatch, known.t1 - 1)
    assert "Cambio de reglas de la corrida" in text and "T209_vetos_datos.md" in text
    _, t1 = weekly.week_bounds(known.t1)
    assert known.ref not in _refs(t1, t1 + weekly.WEEK_MS, known.machine)   # la semana siguiente
    w0, _ = weekly.week_bounds(known.t0)
    assert known.ref not in _refs(w0 - weekly.WEEK_MS, w0, known.machine)   # la anterior al fallo


def test_t228_starts_where_t209_ends_and_closes_at_its_deploy():
    """T228 toma el relevo de T209 (los vetos de 4h que T209 no explicaba) y se cierra cuando la
    API arrancó con la medida en tiempo (verificado en vivo en el cierre de 4h de las 16:00)."""
    d, prev = _known("T228"), _known("T209")
    assert d.machine == "juanpablo-cpu" and d.t0 == prev.t1
    assert "Cambio de reglas de la corrida" in d.detail and d.ref == "PLAN/notas/T228_veto_4h.md"
    assert report._d(d.t1) == "2026-11-30 15:44 UTC"
