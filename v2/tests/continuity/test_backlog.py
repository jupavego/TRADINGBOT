"""T220: cada línea de BACKLOG tiene un estado que se puede comprobar (tarea, fecha o archivo)."""

from datetime import date
from pathlib import Path

import pytest

from eim.continuity import __main__ as cli
from eim.continuity import backlog as B
from eim.continuity import tasks

PLAN = Path(__file__).resolve().parents[3] / "PLAN"
TODAY = date(2026, 12, 15)
KNOWN = {"T01", "T02"}


def _plan(tmp_path, text: str, archive: str = "") -> Path:
    (tmp_path / "STATUS.md").write_text("| T01 | A | — | ☑ | x |\n| T02 | B | — | ◐ | y |\n",
                                        encoding="utf-8")
    (tmp_path / B.OPEN).write_text(text, encoding="utf-8")
    if archive:
        (tmp_path / B.ARCHIVE).write_text(archive, encoding="utf-8")
    return tmp_path


def test_the_three_states_keep_the_original_text():
    i = B.parse("- [→ T02 T01] [T09] texto [con](enlace)", 7, B.OPEN, KNOWN)
    assert (i.state, i.tasks, i.text, i.error) == (B.TASK, ("T02", "T01"),
                                                  "[T09] texto [con](enlace)", "")
    i = B.parse("- [caduca 2027-03-31 · reabre: otro corte] texto", 8, B.OPEN, KNOWN)
    assert (i.until, i.why, i.error, i.ask) == (date(2027, 3, 31), "reabre: otro corte", "", False)
    i = B.parse("- [caduca 2027-03-31 · ◆ archivar: toca T145] texto", 8, B.OPEN, KNOWN)
    assert i.ask and not i.error
    i = B.parse("- [archivada 2026-12-15 · repetida] texto", 9, B.ARCHIVE, KNOWN)
    assert (i.state, i.until, i.error) == (B.ARCHIVED, None, "")      # la fecha es de cuándo salió


@pytest.mark.parametrize("line, file, why", [
    ("- texto suelto", B.OPEN, "no tiene estado"),
    ("- [T07] una referencia no es un estado", B.OPEN, "no tiene estado"),
    ("- [→ T99] a una tarea que no existe", B.OPEN, "T99 no está en STATUS.md"),
    ("- [→ la siguiente] texto", B.OPEN, "la forma es"),
    ("- [→ ] texto", B.OPEN, "la forma es"),
    ("- [caduca 2027-02-30 · reabre: x] texto", B.OPEN, "no existe"),
    ("- [caduca 2027-03-31] sin decir qué la reabre", B.OPEN, "la forma es"),
    ("- [caduca 2027-03-31 · algún día] texto", B.OPEN, "falta «reabre: …»"),
    ("- [archivada 2026-12-15 · repetida] sin mover", B.OPEN, "una archivada va en"),
    ("- [→ T01] en el archivo", B.ARCHIVE, "va en BACKLOG.md"),
    ("- [→ T01]", B.OPEN, "no tiene texto"),
])
def test_anything_else_is_a_line_without_a_valid_state(line, file, why):
    assert why in B.parse(line, 1, file, KNOWN).error


def test_nested_lines_and_prose_are_not_items(tmp_path):
    r = B.review(_plan(tmp_path, "# B\nprosa\n| tabla |\n- [→ T01] a\n  - detalle\n  1. otro\n"))
    assert [(i.line, i.text) for i in r.items] == [(4, "a")]


def test_a_line_expires_the_day_after_its_date(tmp_path):
    r = B.review(_plan(tmp_path, "- [caduca 2026-12-15 · reabre: x] hoy vale\n"
                                 "- [caduca 2026-12-14 · reabre: x] ayer venció\n"))
    assert [i.text for i in r.expired(TODAY)] == ["ayer venció"]


def test_report_fails_without_state_and_only_lists_the_expired(tmp_path):
    plan = _plan(tmp_path, "- [caduca 2026-01-01 · reabre: un corte] vieja\n"
                           "- [caduca 2027-01-01 · ◆ archivar: toca T145] del usuario\n")
    text, rc = B.report(tasks.read(plan).backlog, TODAY)
    assert rc == 0 and "VENCIDAS (1)" in text and "reabre: un corte" in text
    assert "ESPERAN TU DECISIÓN ◆ (1)" in text and "toca T145" in text
    _plan(tmp_path, "- suelta\n", "- [archivada 2026-12-15] sin motivo\n")
    text, rc = B.report(tasks.read(plan).backlog, TODAY)
    assert rc == 1 and "BACKLOG.md:1 suelta" in text and "BACKLOG_ARCHIVO.md:1" in text
    assert B.report(None, TODAY)[1] == 1


def test_the_command_lists_what_was_left_for_a_task(tmp_path, monkeypatch, capsys):
    (tmp_path / "PLAN").mkdir()
    _plan(tmp_path / "PLAN", "- [→ T02] mía\n- [→ T01] ajena\n")
    monkeypatch.setattr(cli, "V2", tmp_path / "v2")
    assert cli.main(["backlog", "--task", "T02"]) == 0
    out = capsys.readouterr().out
    assert "1 líneas de BACKLOG asignadas a T02" in out and "mía" in out and "ajena" not in out
    assert cli.main(["backlog"]) == 0


def test_alerts_name_the_tasks_over_the_cap(tmp_path):
    plan = _plan(tmp_path, "- [→ T01] a\n")
    assert tasks.read(plan).cap is None and tasks.alerts(tasks.read(plan), TODAY) == []
    cond = plan / "CONDICIONANTES.md"
    cond.write_text("x\n**Tope de tareas en curso (◐): 1.** Más…\n", encoding="utf-8")
    assert tasks.alerts(tasks.read(plan), TODAY) == []                    # justo en el tope
    cond.write_text("**Tope de tareas en curso (◐): 0.**\n", encoding="utf-8")
    [(text, _)] = tasks.alerts(tasks.read(plan), TODAY)
    assert text == "1 tareas en curso (◐) y el tope es 0: T02"


def test_the_real_plan_is_readable():
    """Solo que se lee: los estados los vigilan `build_roadmap.py` y la orden, al escribir la línea.
    Aquí saldrían rojos en el gate de otra sesión, no en el de quien la escribió."""
    t = tasks.read(PLAN)
    assert t.cap and t.backlog.of(B.TASK) and t.backlog.of(B.EXPIRES) and t.backlog.archived
