"""T201: el gate por trozos con un único veredicto, su corrida nocturna y su fila en el
orquestador. Nada llama a la red ni a la cola real del equipo."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from eim.operation import jobs, jobs_gate, orch_schedule
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation.jobs_store import CANCELLED, DONE, FAILED, INTERRUPTED, Job
from eim.operation.orch_registry import BY_ID
from eim.operation.usage_jobs import is_executor

V2 = Path(__file__).resolve().parents[2]
GATE = BY_ID["gate_nocturno"]
XML = ('<testsuites><testsuite><testcase classname="t" name="a"/>'
       '<testcase classname="t" name="b"><skipped/></testcase>{}</testsuite></testsuites>')
BAD = '<testcase classname="tests.x" name="test_c"><failure/></testcase>'


def ms(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp() * 1000)


def suite(tmp_path: Path, **files: str) -> Path:
    v2 = tmp_path / "v2"
    (v2 / "tests").mkdir(parents=True)
    (v2 / "eim").mkdir()
    for name, body in files.items():
        (v2 / "tests" / f"test_{name}.py").write_text(body, encoding="utf-8")
    return v2


def fake(*plan):
    """Una cola de mentira: cada trozo toma el siguiente `(rc, estado, pausas, xml)` del plan."""
    calls: list[str] = []
    steps = iter(plan)

    def submit(name: str, cmd: list[str]):
        calls.append(name)
        rc, state, pauses, xml = next(steps, (0, DONE, 0, XML.format("")))
        out = [c.split("=", 1)[1] for c in cmd if c.startswith("--junitxml=")]
        if out and xml:
            Path(out[0]).write_text(xml, encoding="utf-8")
        job = Job(f"id{len(calls)}", name, cmd, ".", state=state, rc=rc, pauses=pauses)
        return (3 if rc is None else rc), job
    submit.calls = calls
    return submit


OK = (0, DONE, 0, XML.format(""))
RUFF = (0, DONE, 0, None)


@pytest.fixture(autouse=True)
def _python(monkeypatch):
    """El Python del proyecto es el que corre la suite, haya o no `.venv` (T217)."""
    monkeypatch.setenv("EIM_PYTHON", sys.executable)


@pytest.fixture()
def v2(tmp_path):
    return suite(tmp_path, a="def test_a():\n    pass\n", b="def test_b():\n    pass\n")


# --- trozos -----------------------------------------------------------------------------------
def test_every_test_file_of_the_repo_runs_in_exactly_one_part():
    files = jobs_gate.suite_files(V2)
    parts = jobs_gate.split(files, jobs_gate.PARTS, V2)
    flat = [f for p in parts for f in p]
    assert len(parts) == jobs_gate.PARTS
    assert flat == [f.relative_to(V2).as_posix() for f in files] and len(set(flat)) == len(flat)
    assert "tests/operation/test_t201_gate.py" in flat and "tests/test_suite_env.py" in flat
    size = [sum((V2 / f).stat().st_size for f in p) for p in parts]
    assert max(size) < 1.5 * min(size)                    # parecidos
    assert max(len(" ".join(p)) for p in parts) < 30_000  # caben en una orden de Windows


# --- veredicto --------------------------------------------------------------------------------
def test_the_real_queue_gives_one_green_verdict(tmp_path):
    v2 = suite(tmp_path, a="def test_a():\n    pass\n",
               b="import pytest\n\n\ndef test_b():\n    pytest.skip('x')\n")
    (v2 / "pyproject.toml").write_text("", encoding="utf-8")
    data = tmp_path / "data"
    mon = jobs.Monitor(data, ram=lambda: 8000, cpu=lambda: 5.0)
    v = jobs_gate.run_gate(data, v2, lambda n, c: jobs.submit_once(
        data, n, c, v2, monitor=mon, poll_s=0.05, say=lambda s: None), parts=2)
    assert v["status"] == "verde", v
    assert (v["passed"], v["skipped"], len(v["parts"])) == (1, 1, 3)
    disk = json.loads((data / "jobs" / "gate" / f"{v['run']}.json").read_text("utf-8"))
    assert disk["status"] == "verde" and disk["message"].startswith("GATE VERDE")
    assert [j.name for j in jobs.Store(data).all()] == ["gate-ruff", "gate-pruebas-1",
                                                        "gate-pruebas-2"]


def test_one_failing_test_makes_it_red_and_the_rest_still_runs(tmp_path, v2):
    sub = fake(RUFF, (1, FAILED, 0, XML.format(BAD)), OK)
    v = jobs_gate.run_gate(tmp_path / "data", v2, sub, parts=2)
    assert v["status"] == "rojo" and v["failed"] == ["tests.x::test_c"]
    assert sub.calls == ["gate-ruff", "gate-pruebas-1", "gate-pruebas-2"]   # sin repetir: no pausó
    assert "tests.x::test_c" in v["message"] and jobs_gate.EXIT[v["status"]] == 1


@pytest.mark.parametrize("step", [
    (0, DONE, 0, None),                         # terminó «bien» sin dejar ninguna prueba
    (1, FAILED, 0, None),                       # «No module named pytest» (2026-11-26)
    (0, DONE, 0, "<testsuites/>"),              # ninguna prueba dentro
    (None, FAILED, 0, None),                    # sin margen de RAM: no llegó a arrancar
])
def test_a_part_that_ran_no_tests_is_never_green(tmp_path, v2, step):
    v = jobs_gate.run_gate(tmp_path / "data", v2, fake(RUFF, step, OK), parts=2)
    assert v["status"] == "incompleto" and "pruebas-1" in v["why"]
    assert jobs_gate.EXIT[v["status"]] not in (0, 1)


def test_an_empty_suite_is_never_green(tmp_path):
    v = jobs_gate.run_gate(tmp_path / "data", suite(tmp_path), fake(RUFF))
    assert v["status"] == "incompleto"


@pytest.mark.parametrize("first", [(1, FAILED, 2, XML.format(BAD)), (None, INTERRUPTED, 0, None)])
def test_a_part_that_fails_after_a_pause_or_loses_its_runner_is_repeated_once(tmp_path, v2, first):
    sub = fake(RUFF, first, OK)
    v = jobs_gate.run_gate(tmp_path / "data", v2, sub, parts=1)
    assert v["status"] == "verde" and sub.calls == ["gate-ruff"] + ["gate-pruebas-1"] * 2
    again = fake(RUFF, first, first, OK)
    assert jobs_gate.run_gate(tmp_path / "data", v2, again, parts=1)["status"] != "verde"
    assert len(again.calls) == 3                            # una vez, no sin fin


def test_the_result_of_a_previous_try_is_not_read_again(tmp_path, v2):
    sub = fake(RUFF, (1, FAILED, 1, XML.format(BAD)), (0, DONE, 0, None))
    v = jobs_gate.run_gate(tmp_path / "data", v2, sub, parts=1)
    assert v["status"] == "incompleto" and v["failed"] == []


def test_cancelling_a_part_cancels_the_gate(tmp_path, v2):
    sub = fake(RUFF, (1, CANCELLED, 1, XML.format("")), OK)
    v = jobs_gate.run_gate(tmp_path / "data", v2, sub, parts=2)
    assert v["status"] == "incompleto" and len(sub.calls) == 2


def test_code_that_changes_halfway_gives_no_verdict(tmp_path, v2, monkeypatch):
    marks = iter(["antes", "antes", "después"])
    monkeypatch.setattr(jobs_gate, "fingerprint", lambda cwd: next(marks))
    sub = fake(RUFF, (1, FAILED, 0, XML.format(BAD)), OK)
    v = jobs_gate.run_gate(tmp_path / "data", v2, sub, parts=2)
    assert v["status"] == "incompleto" and "cambió" in v["why"]
    assert len(sub.calls) == 2                              # ni sigue: ya no daría veredicto


def test_the_command_returns_the_verdict_as_its_exit_code(tmp_path, v2, monkeypatch, capsys):
    monkeypatch.setattr(jobs, "submit_once", lambda d, n, c, w: fake(
        RUFF if n == "gate-ruff" else (1, FAILED, 0, XML.format(BAD)))(n, c))
    argv = ["--data-dir", str(tmp_path / "data"), "gate", "--cwd", str(v2), "--parts", "1"]
    assert jobs.main(argv) == 1
    assert "GATE ROJO" in capsys.readouterr().out


def test_the_gate_counts_as_the_runner_of_the_queue():
    assert is_executor({"n": 2, "cmd": "python -m eim.operation.jobs gate --scheduled"})


# --- corrida programada y orquestador ---------------------------------------------------------
def judge(data: Path, now: int) -> dict:
    orc._write_json(data / orc.SEEN, {GATE.id: 0})
    return orc.evaluate(data, data.parent, "juanpablo-cpu", now, (GATE,))["items"][0]


def verdict(status: str) -> dict:
    return {"status": status, "message": f"GATE {status.upper()}", "run": "r", "commit": "c"}


def test_the_nightly_run_tells_the_orchestrator_how_it_went(tmp_path):
    data = tmp_path / "v2" / "data"
    assert jobs_gate.scheduled(data, lambda: verdict("verde")) == 0
    assert judge(data, J.now_ms())["level"] == "verde"
    assert jobs_gate.scheduled(data, lambda: verdict("rojo")) == 1
    it = judge(data, J.now_ms())
    assert (it["level"], it["reason"]) == ("rojo", "fallo") and "ROJO" in it["last_text"]
    assert jobs_gate.scheduled(data, lambda: verdict("incompleto")) == 3
    assert judge(data, J.now_ms())["reason"] == "fallo"


def test_the_nightly_run_starts_over_once_if_main_moves(tmp_path):
    runs = [{**verdict("incompleto"), "code_changed": True}, verdict("verde")]
    assert jobs_gate.scheduled(tmp_path, lambda: runs.pop(0)) == 0 and runs == []
    moving = {**verdict("incompleto"), "code_changed": True}
    n: list = []
    assert jobs_gate.scheduled(tmp_path, lambda: n.append(1) or moving) == 3 and len(n) == 2


def test_a_run_that_breaks_is_a_failure_and_not_a_silence(tmp_path):
    data = tmp_path / "v2" / "data"

    def boom():
        raise RuntimeError("x")
    with pytest.raises(RuntimeError):
        jobs_gate.scheduled(data, boom)
    assert judge(data, J.now_ms())["reason"] == "fallo"


def test_a_run_without_its_result_file_is_no_effect(tmp_path):
    data = tmp_path / "v2" / "data"
    jobs_gate.scheduled(data, lambda: verdict("verde"))
    (data / jobs_gate.RESULT).unlink()
    assert judge(data, J.now_ms())["reason"] == "sin_efecto"


def test_a_missed_night_is_a_warning(tmp_path):
    assert judge(tmp_path / "v2" / "data", ms("2026-12-11T10:30:00"))["reason"] == "no_corrio"


def test_two_nightly_runs_never_overlap(tmp_path):
    inner = []

    def gate():
        inner.append(jobs_gate.scheduled(tmp_path, lambda: verdict("rojo")))
        return verdict("verde")
    assert jobs_gate.scheduled(tmp_path, gate) == 0 and inner == [0]
    assert [m["result"] for m in J.read_marks(tmp_path)[GATE.id]] == ["ok", "ok"]   # una pasada


def test_the_orchestrator_launches_it_once_per_night_and_only_there(tmp_path):
    calls: list = []

    def go(now: str, machine: str = "juanpablo-cpu", e=GATE):
        return orch_schedule.launch_due(tmp_path, tmp_path, machine, ms(now), (e,),
                                        lambda e, cmd, r: calls.append(cmd) or True)
    assert go("2026-12-11T03:59:00") == []                          # aún no
    assert go("2026-12-11T04:02:00", "laptop-x") == []              # la portátil no
    assert go("2026-12-11T04:02:00", e=replace(GATE, state="planeado")) == []
    assert go("2026-12-11T04:02:00") == ["gate_nocturno"]
    assert go("2026-12-11T04:07:00") == []                          # una vez
    assert go("2026-12-11T12:00:00") == []                          # fuera de ventana
    assert go("2026-12-12T10:01:00") == []                          # se perdió la noche: avisa
    assert go("2026-12-13T09:00:00") == ["gate_nocturno"]         # encendido tarde, aún a tiempo
    assert calls[0][1:] == ("-m", "eim.operation.jobs", "gate", "--scheduled")


def test_a_window_may_cross_midnight():
    t = replace(GATE.trigger, at="22:00")
    assert orch_schedule.open_window(t, ms("2026-12-11T02:00:00")) == ms("2026-12-10T22:00:00")
    assert orch_schedule.open_window(t, ms("2026-12-11T05:00:00")) is None


def test_it_is_not_put_inside_the_queue_it_feeds(monkeypatch, tmp_path):
    """Dentro de un trabajo de la cola esperaría a sus propios trozos para siempre."""
    seen: list = []
    monkeypatch.setattr(orc.subprocess, "Popen", lambda argv, **kw: seen.append(argv))
    assert GATE.heavy and orc.default_launcher(GATE, GATE.command, tmp_path)
    assert "submit" not in seen[0] and seen[0] == list(GATE.command)


def test_a_planned_entry_is_not_demanded_the_day_it_goes_live(tmp_path):
    data, plan = tmp_path / "data", replace(GATE, state="planeado")
    for now in ("2026-12-03T12:00:00", "2026-12-11T11:00:00"):
        orc.evaluate(data, tmp_path, "juanpablo-cpu", ms(now), (plan,))
    st = orc.evaluate(data, tmp_path, "juanpablo-cpu", ms("2026-12-11T11:05:00"), (GATE,))
    assert st["items"][0]["reason"] == "pendiente"
    st = orc.evaluate(data, tmp_path, "juanpablo-cpu", ms("2026-12-12T10:30:00"), (GATE,))
    assert st["items"][0]["reason"] == "no_corrio"


def test_the_drill_shows_a_red_gate_on_the_map(tmp_path, monkeypatch):
    beats: list = []
    monkeypatch.setattr(orc, "beat", beats.append)
    assert jobs_gate.drill(tmp_path)["shown"] is False          # sin foto a la que sumarlo
    orc._write_json(tmp_path / orc.STATE, {"machine": "x", "beat_ms": 1, "level": "verde",
                                           "items": [{"id": "x", "level": "verde"}]})
    got = jobs_gate.drill(tmp_path)
    st = orc._read_json(tmp_path / orc.STATE)
    assert (got["level"], got["reason"], got["shown"]) == ("rojo", "fallo", True)
    assert st["level"] == "rojo" and st["drill"] and beats[0]["items"][-1]["id"] == "simulacro_gate"
    assert not (tmp_path / jobs_gate.RESULT).exists()           # el veredicto real no se toca
    assert J.read_marks(tmp_path) == {}
