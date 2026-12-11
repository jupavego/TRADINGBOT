"""T202: los cierres por fecha escriben su informe solos, una vez, y el que no puede lo dice.
Sin red ni datos reales: cada prueba arma su carpeta `v2/` de mentira."""

from __future__ import annotations

from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest
from fastapi import FastAPI

from eim.api.library_closings import build_closings_router
from eim.operation import closings as C
from eim.operation import closings_build as B
from eim.operation import closings_cli, orch_schedule
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation.orch_registry import BY_ID, problems
from tests.local_client import LocalClient

ROW = BY_ID[C.ENTRY_ID]
OK = C.Report("todo bien", ("- una línea",), {"n": 3})
ASK = C.Report("hay que decidir", decision="¿se adopta?")


def ms(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp() * 1000)


def closing(build, at="2026-12-10T00:00:00Z", **kw) -> C.Closing:
    return C.Closing(kw.pop("id", "prueba"), "T900", "Prueba", at, kw.pop("host", "todos"), build,
                     **kw)


def says(rep: C.Report):
    return lambda root, now: rep


def not_ready(root, now):
    raise C.NotReady("falta el dato")


def broken(root, now):
    raise RuntimeError("se rompió")


@pytest.fixture()
def v2(tmp_path):
    (tmp_path / "v2" / "data").mkdir(parents=True)
    return tmp_path / "v2"


def go(v2: Path, *closings: C.Closing, now="2026-12-11T03:00:00", machine="laptop-x") -> dict:
    return C.run(v2 / "data", v2, machine, ms(now), closings, emit=False)


def go_now(v2: Path, *closings: C.Closing) -> dict:
    """Con la hora real: lo que lee el orquestador, que compara con la de las marcas."""
    return C.run(v2 / "data", v2, "laptop-x", J.now_ms(), closings, emit=False)


def judge(v2: Path) -> dict:
    """La fila de verdad del orquestador, justo después de la pasada."""
    return orc.evaluate(v2 / "data", v2, "laptop-x", J.now_ms(), (ROW,))["items"][0]


# --- la pasada --------------------------------------------------------------------------------
def test_a_due_closing_leaves_its_report_and_is_never_redone(v2):
    it = go(v2, closing(says(OK)))["items"][0]
    md = v2 / it["report"]
    assert it["state"] == C.DONE and it["new"]
    assert md.name == "2026-12-10_prueba_laptop-x.md"           # con el equipo: no chocan en git
    text = md.read_text("utf-8")
    assert "SIMULADO" in text and "todo bien" in text and "no decide" in text
    again = go(v2, closing(says(C.Report("otra cosa"))), now="2026-12-12T03:00:00")["items"][0]
    assert again["headline"] == "todo bien" and not again["new"]
    assert md.read_text("utf-8") == text


def test_nothing_happens_before_its_date_or_in_the_other_machine(v2):
    doc = go(v2, closing(broken, at="2026-12-17T00:00:00Z"),
             closing(broken, id="otro", host="juanpablo-cpu"))
    assert [i["state"] for i in doc["items"]] == [C.SCHEDULED, C.ELSEWHERE]
    assert doc["status"] == "ok" and "2026-12-17" in doc["message"]
    assert not (v2 / C.REPORTS).exists()


@pytest.mark.parametrize(("now", "state", "status"), [
    ("2026-12-10T03:00:00", C.WAITING, "ok"),
    ("2026-12-11T00:00:01", C.FAILED, "error"),
])
def test_missing_data_waits_one_day_and_then_fails(v2, now, state, status):
    doc = go(v2, closing(not_ready), now=now)
    assert doc["items"][0]["state"] == state and doc["status"] == status


def test_a_closing_already_settled_by_hand_is_not_demanded(v2):
    doc = go(v2, closing(not_ready, settled="PLAN/notas/x.md"), now="2027-06-01T00:00:00")
    assert doc["items"][0]["state"] == C.SETTLED and doc["status"] == "ok"
    assert go(v2, closing(says(OK), settled="PLAN/notas/x.md"))["items"][0]["state"] == C.DONE
    md = next((v2 / C.REPORTS).glob("*.md")).read_text("utf-8")
    assert "ya se hizo a mano (`PLAN/notas/x.md`)" in md


def test_a_broken_closing_does_not_silence_the_others(v2):
    doc = go(v2, closing(broken), closing(says(OK), id="bueno"))
    assert [i["state"] for i in doc["items"]] == [C.FAILED, C.DONE]
    assert doc["status"] == "error" and "T900 sin informe" in doc["message"]


def test_an_unreadable_report_is_a_failure_and_is_not_overwritten(v2):
    path = C.report_path(v2, closing(says(OK)), "laptop-x")
    path.parent.mkdir(parents=True)
    path.write_text("{", encoding="utf-8")
    assert go(v2, closing(says(OK)))["items"][0]["state"] == C.FAILED
    assert path.read_text("utf-8") == "{"


def test_the_report_only_counts_once_it_is_whole(v2, monkeypatch):
    real = C._write

    def full_disk(path, text):
        if path.suffix == ".json" and C.REPORTS in path.as_posix():
            raise OSError("disco lleno")
        real(path, text)
    monkeypatch.setattr(C, "_write", full_disk)
    assert go(v2, closing(says(OK)))["items"][0]["state"] == C.FAILED
    monkeypatch.undo()
    assert go(v2, closing(says(OK)))["items"][0]["state"] == C.DONE


# --- la ◆ -------------------------------------------------------------------------------------
def test_a_decision_stays_open_until_the_user_closes_it(v2):
    c = closing(says(ASK))
    assert len(C.open_decisions(go(v2, c)["items"])) == 1
    assert not C.decide(v2, c, "laptop-x", "  ", 0)               # sin nota no se cierra
    assert C.decide(v2, c, "laptop-x", "no se adopta", ms("2026-12-11T09:00:00"))
    doc = go(v2, c)
    assert C.open_decisions(doc["items"]) == [] and "◆" not in doc["message"]
    assert "no se adopta" in (v2 / doc["items"][0]["report"]).read_text("utf-8")
    assert not C.decide(v2, closing(says(OK), id="sin_rombo"), "laptop-x", "x", 0)


@pytest.mark.parametrize(("build", "status"), [(says(OK), "ok"), (says(ASK), "degraded"),
                                               (broken, "error")])
def test_the_map_shows_what_is_pending(v2, monkeypatch, build, status):
    from eim.observability import hooks_service
    seen: list = []
    monkeypatch.setattr(hooks_service, "beat", lambda cid, **kw: seen.append((cid, kw)))
    C.run(v2 / "data", v2, "laptop-x", ms("2026-12-11T03:00:00"), (closing(build),))
    assert [(cid, kw["status"]) for cid, kw in seen] == [("operation.closings", status)]


# --- orquestador ------------------------------------------------------------------------------
def test_its_row_is_launched_by_the_orchestrator_once_a_day_in_both_machines(tmp_path):
    assert ROW.state == "activo" and ROW.launched and ROW.host == "todos" and problems() == []
    calls: list = []

    def tick(now: str, machine: str) -> list[str]:
        return orch_schedule.launch_due(tmp_path, tmp_path, machine, ms(now), (ROW,),
                                        lambda e, cmd, r: calls.append(cmd) or True)
    assert tick("2026-12-11T02:59:00", "juanpablo-cpu") == []
    assert tick("2026-12-11T03:01:00", "juanpablo-cpu") == [C.ENTRY_ID]
    assert tick("2026-12-11T14:00:00", "juanpablo-cpu") == []     # ya se lanzó hoy
    assert tick("2026-12-12T22:00:00", "laptop-x") == [C.ENTRY_ID]   # encendida tarde: aún vale
    assert calls[0][1:] == ("-m", "eim.operation.closings", "run")


def test_the_orchestrator_sees_a_good_pass_a_failed_one_and_one_without_effect(v2):
    go_now(v2, closing(says(OK)))
    assert judge(v2)["level"] == "verde"
    go_now(v2, closing(broken, id="roto"))
    it = judge(v2)
    assert (it["level"], it["reason"]) == ("rojo", "fallo") and "se rompió" in it["last_text"]
    go_now(v2, closing(says(OK)))
    (v2 / "data" / C.RESULT).unlink()
    assert judge(v2)["reason"] == "sin_efecto"


def test_a_pass_that_dies_is_a_failure_and_not_a_silence(v2, monkeypatch):
    def boom(*a):
        raise OSError("disco lleno")
    monkeypatch.setattr(C, "run_pass", boom)
    with pytest.raises(OSError):
        go(v2, closing(says(OK)))
    assert judge(v2)["reason"] == "fallo"


def test_the_drill_turns_the_map_red_until_the_next_tick(v2, monkeypatch):
    beats: list = []
    monkeypatch.setattr(orc, "beat", beats.append)
    data = v2 / "data"
    assert not closings_cli.drill(data)["shown"]                  # sin pasada a la que sumarlo
    orc.tick(data, v2, machine="laptop-x", entries=(ROW,), emit=False)
    got = closings_cli.drill(data)
    assert (got["shown"], got["level"], got["reason"]) == (True, "rojo", "fallo")
    assert beats[-1]["level"] == "rojo" and beats[-1]["drill"]
    assert not (data / C.RESULT).exists()                         # nada de mentira en lo real
    st = orc.tick(data, v2, machine="laptop-x", entries=(ROW,), emit=False)
    assert "simulacro_cierres" not in {i["id"] for i in st["items"]}


# --- Biblioteca -------------------------------------------------------------------------------
def test_the_library_serves_the_closings_of_this_machine(v2):
    app = FastAPI()
    app.include_router(build_closings_router(v2 / "data"))
    api = LocalClient(app)
    empty = api.get("/v2/library/closings").json()
    assert empty["items"] == [] and "Aún sin" in empty["note"]
    go(v2, closing(says(ASK)), closing(says(OK), id="ajeno", host="juanpablo-cpu"))
    d = api.get("/v2/library/closings").json()
    assert d["mode"] == "SIMULADO" and d["open_decisions"] == 1
    assert [(i["id"], i["headline"]) for i in d["items"]] == [("prueba", "hay que decidir")]


# --- consola ----------------------------------------------------------------------------------
def test_the_console_runs_shows_and_closes_a_decision(v2, monkeypatch, capsys):
    c = closing(says(ASK), at="2026-12-01T00:00:00Z")
    monkeypatch.setattr(B, "CLOSINGS", (c,))
    monkeypatch.setattr(C, "beat", lambda doc: None)
    cli = partial(lambda *a: closings_cli.main(["--data-dir", str(v2 / "data"), *a]))
    assert cli("status") == 1 and cli("run") == 0
    assert "◆ ¿se adopta?" in capsys.readouterr().out
    assert cli("decidir", "no_existe", "x") == 1 and cli("decidir", "prueba", "no") == 0
    capsys.readouterr()
    assert cli("status") == 0 and "◆" not in capsys.readouterr().out
    monkeypatch.setattr(B, "CLOSINGS", (closing(broken, at="2026-12-01T00:00:00Z", id="roto"),))
    assert cli("run") == 1
