"""T217: `submit` no puede dar 0 con el trabajo fallido, cada trabajo deja un veredicto firmado
y un trabajo que muere con su lanzador queda `interrumpido` (con su causa) y se reencola."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from eim.operation import jobs, jobs_cli
from eim.operation import jobs_end as end
from eim.operation import jobs_verdict as V
from eim.operation.jobs_monitor import Monitor
from eim.operation.jobs_store import CANCELLED, DONE, FAILED, INTERRUPTED, RUNNING, Job, Store
from eim.operation.usage_jobs import is_executor

V2 = Path(__file__).resolve().parents[2]
# El caso de 2026-11-26: «python -m pytest» con un Python sin pytest (aquí, sin site-packages).
NO_PYTEST = [sys.executable, "-S", "-m", "pytest", "-q"]
# El mismo `python -m eim.operation.jobs` de siempre, con el equipo «tranquilo» para no esperar.
BOOT = ("import runpy, sys\nfrom eim.operation import jobs_monitor as m\n"
        "m.Monitor.admission = lambda self, job: []\nm.Monitor.pressure = lambda self: []\n"
        "sys.argv = ['eim.operation.jobs', *sys.argv[1:]]\n"
        "runpy.run_module('eim.operation.jobs', run_name='__main__', alter_sys=True)\n")


def calm(data: Path) -> Monitor:
    return Monitor(data, ram=lambda: 8000, cpu=lambda: 5.0)


def run(data: Path, cmd: list[str], name: str = "t", said: list | None = None) -> int:
    return jobs.submit(data, name, cmd, data, monitor=calm(data), poll_s=0.05,
                       say=(said if said is not None else []).append)


def only(data: Path) -> tuple[Job, dict]:
    [job] = Store(data).all()
    return job, V.get(data, job.id)


# --- 1. el código de salida (el caso de hoy) --------------------------------------------------
def test_the_case_of_2026_11_26_can_never_exit_0_again(tmp_path):
    """Por un proceso de verdad, como lo lanzó la sesión: el rc del trabajo llega a la consola y
    la última línea de stdout dice el veredicto. Si `submit` vuelve a dar 0, esto falla."""
    data = tmp_path / "data"
    r = subprocess.run([sys.executable, "-c", BOOT, "--data-dir", str(data), "submit", "--name",
                        "gate-t213", "--cwd", str(tmp_path), "--", *NO_PYTEST], cwd=V2,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=300, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    job, v = only(data)
    assert (job.state, job.rc) == (FAILED, 1)
    assert r.returncode == 1 != 0, r.stderr
    last = r.stdout.strip().splitlines()[-1]
    assert last.startswith("VEREDICTO INCOMPLETO") and "rc=1" in last and job.id in last
    assert (v["status"], v["rc"], v["tests"], v["valid"]) == (V.INCOMPLETE, 1, None, True)
    assert "No module named pytest" in v["why"]


def test_submit_and_the_console_return_the_rc_of_the_job(tmp_path, monkeypatch):
    data = tmp_path / "data"
    assert run(data, [sys.executable, "-c", "import sys; sys.exit(7)"]) == 7
    monkeypatch.setattr(jobs, "Monitor", lambda d: calm(d))
    argv = ["--data-dir", str(data), "submit", "--name", "x", "--cwd", str(tmp_path), "--",
            sys.executable, "-c", "import sys; sys.exit(5)"]
    assert jobs.main(argv) == 5


@pytest.mark.parametrize(("state", "rc", "code"), [
    (DONE, 0, 0), (FAILED, 4, 4), (FAILED, None, 3), (INTERRUPTED, None, 3),
    (CANCELLED, None, 130), (CANCELLED, 1, 1)])
def test_a_job_that_did_not_finish_never_gives_0(state, rc, code):
    assert end.exit_code(Job("i", "n", ["x"], ".", state=state, rc=rc)) == code
    assert end.exit_code(None) == 3


# --- 2. el veredicto --------------------------------------------------------------------------
def test_every_job_leaves_a_signed_verdict_with_what_ran_where(tmp_path):
    data = tmp_path / "data"
    code = "print('3 passed, 1 skipped in 0.20s')"
    assert run(data, [sys.executable, "-c", code, "-m", "pytest"]) == 0
    job, v = only(data)
    assert v["valid"] and (v["kind"], v["id"], v["status"], v["rc"]) == ("job", job.id, "verde", 0)
    for k in ("commit", "branch", "tree", "dirty", "host", "machine", "cmd", "python", "cwd",
              "dur_s", "pauses", "why", "started", "ended", "log"):
        assert k in v, k
    assert v["python"] == sys.executable and v["tests"]["passed"] == 3
    assert v["tests"]["skipped"] == 1 and v["host"]


def test_a_verdict_edited_by_hand_or_copied_from_elsewhere_is_not_valid(tmp_path):
    data = tmp_path / "data"
    run(data, [sys.executable, "-c", "import sys; sys.exit(1)"])
    job, v = only(data)
    path = data / V.DIR / f"{job.id}.json"
    raw = json.loads(path.read_text("utf-8"))
    path.write_text(json.dumps({**raw, "status": "verde", "rc": 0}), encoding="utf-8")
    assert V.read(data, path)["valid"] is False
    other = tmp_path / "otro" / "data"
    run(other, [sys.executable, "-c", "pass"])                       # su propia clave
    assert V.read(other, data / V.DIR / f"{job.id}.json")["valid"] is False
    assert jobs.main(["--data-dir", str(data), "verdict", job.id]) == 4


@pytest.mark.parametrize(("line", "want"), [
    ("====== 4899 passed, 36 skipped, 2 warnings in 1400.12s (0:23:20) ======", (4899, 0, 0, 36)),
    ("1 failed, 10 passed, 2 errors in 3.21s", (10, 1, 2, 0)),
    ("2 errors in 0.50s", (0, 0, 2, 0)),
    ("no tests ran in 0.01s", (0, 0, 0, 0))])
def test_the_pytest_summary_is_read_from_its_output(line, want):
    got = V.pytest_counts(f"algo antes\n{line}\n")
    assert (got["passed"], got["failed"], got["errors"], got["skipped"]) == want
    assert V.pytest_counts("ModuleNotFoundError: No module named pytest\n") is None


def test_the_gate_order_prints_the_count_the_verdict_reads():
    """`pytest -q` con la configuración del repo imprime «N passed in Ms». Con `addopts = "-q"`
    en `pyproject.toml` eran `-qq` y la línea no salía nunca (BACKLOG T147 (4))."""
    one = "tests/plan/test_build_roadmap.py::test_a_phase_without_name_is_drawn_and_warned"
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", one],
                       cwd=V2, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=300)
    got = V.pytest_counts(r.stdout)
    assert r.returncode == 0 and got is not None and got["passed"] == 1, r.stdout[-500:]


PYTEST = [sys.executable, "-m", "pytest", "-q"]


@pytest.mark.parametrize(("cmd", "state", "rc", "out", "changed", "status"), [
    (PYTEST, DONE, 0, "5 passed in 1.0s", False, "verde"),
    (PYTEST, FAILED, 1, "1 failed, 4 passed in 1.0s", False, "rojo"),
    (PYTEST, FAILED, 1, "No module named pytest", False, "incompleto"),
    (PYTEST, FAILED, 5, "no tests ran in 0.01s", False, "incompleto"),
    (PYTEST, DONE, 0, "5 passed in 1.0s", True, "incompleto"),        # el código cambió
    (PYTEST, INTERRUPTED, None, "", False, "incompleto"),
    (["ruff", "check"], FAILED, 1, "Found 2 errors.", False, "rojo"),
    (["ruff", "check"], DONE, 0, "All checks passed!", False, "verde")])
def test_only_a_job_that_ran_and_passed_is_green(cmd, state, rc, out, changed, status):
    assert V.judge(Job("i", "n", cmd, ".", state=state, rc=rc), out, changed)[0] == status


# --- 3. interrumpido ≠ fallido, y se reencola -------------------------------------------------
def test_a_job_whose_launcher_died_is_interrupted_with_its_cause(tmp_path):
    data = tmp_path / "data"
    store = Store(data)
    job = store.new("gate-t213b", [sys.executable, "-c", "pass"], tmp_path)
    job.state, job.started = RUNNING, 1.0
    store.save(job)
    (store.root / end.RUNNER).write_text(json.dumps({"pid": 999999, "since": "ayer",
                                                     "cmd": "jobs submit --name gate"}))
    out = subprocess.run([sys.executable, "-m", "eim.operation.jobs", "--data-dir", str(data),
                          "list"], cwd=V2, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    j = store.get(job.id)
    assert j.state == INTERRUPTED != FAILED and "pid 999999" in j.note and "requeue" in j.note
    assert "interrumpido" in out.stdout and "incompleto" in out.stdout
    v = V.get(data, job.id)
    assert v["status"] == V.INCOMPLETE and "pid 999999" in v["why"] and v["valid"]


class _Dies:
    """Un proceso de trabajo de mentira; la cola recibe Ctrl+C mientras lo vigila."""
    pid = 1

    def __init__(self, *a, **k) -> None:
        self.killed = False

    def poll(self):
        raise KeyboardInterrupt

    def kill(self) -> None:
        self.killed = True

    def close(self) -> None:
        pass


def test_a_runner_that_is_stopped_marks_its_job_interrupted_not_failed(tmp_path):
    store = Store(tmp_path)
    job = store.new("largo", ["x"], tmp_path)
    with pytest.raises(KeyboardInterrupt):
        jobs.Runner(store, calm(tmp_path), say=lambda s: None, spawn=_Dies).drain()
    j = store.get(job.id)
    assert j.state == INTERRUPTED and "KeyboardInterrupt" in j.note
    assert V.get(tmp_path, job.id)["status"] == V.INCOMPLETE


def test_requeue_runs_the_same_order_again_without_rewriting_it(tmp_path):
    data = tmp_path / "data"
    store = Store(data)
    old = store.new("import", [sys.executable, "-c", "import sys; sys.exit(0)"], tmp_path,
                    min_ram_mb=10)
    old.state, old.note = INTERRUPTED, "murió su ejecutor"
    store.save(old)
    said: list[str] = []
    assert jobs_cli.requeue(data, old.id, monitor=calm(data), poll_s=0.05, say=said.append) == 0
    new = [j for j in store.all() if j.id != old.id]
    assert [(j.name, j.cmd, j.cwd, j.min_ram_mb, j.state) for j in new] == [
        (old.name, old.cmd, old.cwd, 10, DONE)]
    assert V.get(data, new[0].id)["status"] == V.GREEN and any("Reencolo" in s for s in said)
    assert jobs_cli.requeue(data, "no-existe", say=said.append) == end.REJECTED
    pending = store.new("en-cola", ["x"], tmp_path)
    assert jobs_cli.requeue(data, pending.id, say=said.append) == end.REJECTED
    assert is_executor({"n": 2, "cmd": f"python -m eim.operation.jobs requeue {old.id}"})
