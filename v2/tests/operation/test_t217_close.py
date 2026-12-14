"""T217: el intérprete del proyecto (o encolado rechazado), la huella del código, el veredicto
firmado del gate y el cierre de tareas y la auditoría que lo leen. Git solo en carpetas
temporales; nada toca la cola real del equipo."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from eim.continuity import check as C
from eim.operation import jobs, jobs_close, jobs_gate
from eim.operation import jobs_ident as ident
from eim.operation import jobs_verdict as V
from eim.operation.jobs_store import DONE, Job, Store

V2 = Path(__file__).resolve().parents[2]
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT = ["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
       "-c", "core.hooksPath=/dev/null"]
STATUS = ("| Tarea | Título | Dep. | Estado | Notas |\n|---|---|---|---|---|\n"
          "| T01 | Primera | — | ☑ | hecha |\n| T02 | Segunda | T01 | ◐ | |\n")
MODULES = ("__init__.py", "operation/__init__.py", "operation/jobs_close.py",
           "operation/jobs_ident.py", "operation/jobs_verdict.py", "operation/jobs_store.py",
           "operation/jobs_proc.py", "operation/nowindow.py")


@pytest.fixture(autouse=True)
def _no_git_env(monkeypatch):
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        monkeypatch.delenv(k)                       # un hook de git apuntaría al repo real
    monkeypatch.delenv("EIM_PYTHON", raising=False)


def git(cwd: Path, *args: str) -> str:
    return subprocess.run([*GIT, *args], cwd=cwd, env=ENV, capture_output=True, text=True,
                          check=True).stdout.strip()


def repo(tmp_path: Path, modules: bool = False) -> Path:
    """Un repositorio con `PLAN/STATUS.md`, `v2/{eim,tests,pyproject.toml}` y su `.venv`; su
    `origin/main` es el primer commit. Devuelve su `v2/`."""
    root = tmp_path / "repo"
    v2 = root / "v2"
    for rel in MODULES if modules else ("__init__.py",):
        dst = v2 / "eim" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(V2 / "eim" / rel, dst)
    (v2 / "tests").mkdir()
    (v2 / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    (v2 / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    (root / "PLAN").mkdir()
    (root / "PLAN" / "STATUS.md").write_text(STATUS, encoding="utf-8")
    (root / ".gitignore").write_text("__pycache__/\n.venv/\nv2/data/\n", encoding="utf-8")
    venv = v2 / ".venv" / "Scripts"
    venv.mkdir(parents=True)
    for exe in ("python.exe", "pytest.exe"):
        (venv / exe).write_text("", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "a")
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    return v2


def close_t02(v2: Path) -> None:
    status = v2.parent / "PLAN" / "STATUS.md"
    status.write_text(STATUS.replace("| ◐ |", "| ☑ |"), encoding="utf-8")


def gate(data: Path, v2: Path, status: str = V.GREEN, run: str = "r1", tree: str | None = None):
    """Un veredicto del gate firmado por la cola de `data`, para el código de `v2`."""
    code = ident.identity(v2)
    if tree is not None:
        code["tree"] = tree
    v = {"run": run, "status": status, "cwd": str(v2), "python": sys.executable, "parts": [],
         "at": time.time(), "passed": 5, "why": "", "message": f"GATE {status.upper()}"}
    return V.save(data, V.of_gate(v, code, ident.machine(data), ["gate"], 0))


# --- intérprete -------------------------------------------------------------------------------
def test_python_resolves_to_the_venv_of_the_main_checkout_from_a_worktree(tmp_path):
    v2 = repo(tmp_path)
    git(v2.parent, "worktree", "add", "-q", "-b", "w", str(tmp_path / "wt"))
    wt = tmp_path / "wt" / "v2"
    venv = v2 / ".venv" / "Scripts"
    assert not (wt / ".venv").exists()
    got = ident.resolve_cmd(["python", "-m", "pytest", "-q"], wt, env={}, launcher="")
    assert Path(got[0]) == venv / "python.exe" and got[1:] == ["-m", "pytest", "-q"]
    assert Path(ident.resolve_cmd(["pytest"], wt, env={}, launcher="")[0]) == venv / "pytest.exe"
    assert ident.resolve_cmd(["git", "status"], wt, env={}, launcher="") == ["git", "status"]
    mine = str(tmp_path / "mi_python.exe")
    assert ident.resolve_cmd([mine, "-V"], wt, env={}, launcher="") == [mine, "-V"]
    assert ident.main_twin(wt).resolve() == v2.resolve()


def test_without_a_project_python_the_job_is_refused_not_run_with_the_system_one(
        tmp_path, monkeypatch):
    bare = tmp_path / "sin_repo"
    bare.mkdir()
    with pytest.raises(ident.Unresolved, match="no se lanza con el del sistema"):
        ident.resolve_cmd(["python", "-m", "pytest"], bare, env={}, launcher="")
    with pytest.raises(ident.Unresolved):                         # EIM_PYTHON que no existe
        ident.resolve_cmd(["python"], bare, env={"EIM_PYTHON": str(bare / "no.exe")})
    assert ident.resolve_cmd(["python"], bare, env={"EIM_PYTHON": sys.executable}) == [
        sys.executable]
    monkeypatch.setattr(sys, "prefix", sys.base_prefix)            # quien encola, sin venv
    said: list[str] = []
    assert jobs.submit(tmp_path / "data", "gate", ["python", "-m", "pytest"], bare,
                       say=said.append) == 2
    assert Store(tmp_path / "data").all() == [] and "rechazado" in said[0]
    with pytest.raises(ident.Unresolved):
        jobs_gate.run_gate(tmp_path / "data", bare, lambda n, c: pytest.fail("encoló"))
    argv = ["--data-dir", str(tmp_path / "data"), "gate", "--cwd", str(bare)]
    assert jobs.main(argv) == jobs_gate.REJECTED


# --- huella del código ------------------------------------------------------------------------
def test_the_code_print_is_the_same_before_and_after_committing_it(tmp_path):
    v2 = repo(tmp_path)
    clean = ident.code_tree(v2)
    (v2 / "eim" / "x.py").write_text("X = 1\n", encoding="utf-8")
    dirty = ident.identity(v2)
    assert dirty["dirty"] and dirty["tree"] not in ("", clean)
    git(v2.parent, "add", "-A")
    git(v2.parent, "commit", "-q", "-m", "x")
    assert ident.identity(v2)["tree"] == dirty["tree"] and not ident.identity(v2)["dirty"]
    close_t02(v2)                                                # solo PLAN/: el código es el mismo
    git(v2.parent, "commit", "-q", "-am", "plan")
    assert ident.code_tree(v2) == dirty["tree"]
    (v2 / "tests" / "test_b.py").write_text("def test_b():\n    pass\n", encoding="utf-8")
    assert ident.code_tree(v2) != dirty["tree"]                  # una prueba nueva sin añadir
    before = ident.code_tree(v2)
    (v2 / "docs").mkdir()
    (v2 / "docs" / "OPERACION.md").write_text("| `EIM_X` |\n", encoding="utf-8")
    assert ident.code_tree(v2) != before                         # las pruebas leen docs/
    assert ident.code_tree(tmp_path) == ""                       # fuera de git


# --- el veredicto del gate --------------------------------------------------------------------
def test_the_gate_leaves_its_signed_verdict(tmp_path):
    v2 = tmp_path / "v2"
    (v2 / "tests").mkdir(parents=True)
    (v2 / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    xml = '<testsuites><testsuite><testcase classname="t" name="a"/></testsuite></testsuites>'

    def submit(name: str, cmd: list[str]):
        out = [c.split("=", 1)[1] for c in cmd if c.startswith("--junitxml=")]
        if out:
            Path(out[0]).write_text(xml, encoding="utf-8")
        return 0, Job(f"id-{name}", name, cmd, ".", state=DONE, rc=0)
    data = tmp_path / "data"
    v = jobs_gate.run_gate(data, v2, submit, parts=1, python=sys.executable)
    got = V.get(data, f"gate-{v['run']}")
    assert got["valid"] and (got["kind"], got["status"], got["rc"]) == ("gate", "verde", 0)
    assert got["python"] == sys.executable and got["tests"]["passed"] == 1
    assert [p["jobs"] for p in got["parts"]] == [["id-gate-ruff"], ["id-gate-pruebas-1"]]


# --- cierre de tareas y auditoría -------------------------------------------------------------
def test_a_task_is_not_closed_without_a_green_gate_of_the_code_to_merge(tmp_path):
    v2, data = repo(tmp_path), tmp_path / "data"
    assert jobs_close.check_closing(v2, data) == (True, "")        # nada se cierra aquí
    close_t02(v2)
    assert jobs_close.closing_tasks((v2.parent / "PLAN" / "STATUS.md").read_text("utf-8"),
                                    STATUS) == ["T02"]
    ok, msg = jobs_close.check_closing(v2, data)
    assert not ok and "T02" in msg and "ningún veredicto" in msg and "gate --cwd" in msg
    gate(data, v2, tree="otra-huella", run="r0")
    ok, msg = jobs_close.check_closing(v2, data)
    assert not ok and "otro código" in msg
    gate(data, v2, run="r1")
    ok, msg = jobs_close.check_closing(v2, data)
    assert ok and "gate-r1" in msg
    argv = ["--data-dir", str(data), "verdict", "--cwd", str(v2)]
    assert jobs.main(argv) == 0
    path = gate(data, v2, status=V.RED, run="r2")                 # el último de este código
    assert not jobs_close.check_closing(v2, data)[0] and jobs.main(argv) == 1
    path.unlink()
    (v2 / "eim" / "y.py").write_text("Y = 1\n", encoding="utf-8")   # cambia el código
    assert not jobs_close.check_closing(v2, data)[0]


def test_a_tampered_gate_verdict_does_not_close_anything(tmp_path):
    v2, data = repo(tmp_path), tmp_path / "data"
    close_t02(v2)
    path = gate(data, v2, status=V.RED)
    path.write_text(path.read_text("utf-8").replace('"rojo"', '"verde"'), encoding="utf-8")
    assert not jobs_close.check_closing(v2, data)[0]


def test_build_roadmap_refuses_to_close_a_task_without_the_verdict(tmp_path):
    v2 = repo(tmp_path, modules=True)
    plan = v2.parent / "PLAN"
    shutil.copy(V2.parent / "PLAN" / "build_roadmap.py", plan)
    (plan / "00_MASTER.md").write_text("## Fases y orden\n| Fase | Tareas |\n|---|---|\n"
                                       "| 0 Base | T01 T02 |\n", encoding="utf-8")
    for t in ("T01", "T02"):
        (plan / f"{t}.md").write_text(f"# {t}\nFase 0 · Depende: —\n", encoding="utf-8")
    git(v2.parent, "add", "-A")
    git(v2.parent, "commit", "-q", "-m", "plan")
    git(v2.parent, "update-ref", "refs/remotes/origin/main", "HEAD")
    close_t02(v2)
    cmd = [sys.executable, str(plan / "build_roadmap.py"), "--no-publish"]
    env = {**ENV, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}

    def build():
        return subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8")
    r = build()
    assert r.returncode == 1 and "T02" in r.stderr and "T217" in r.stderr, r.stderr
    assert not (plan / "status.js").exists()
    gate(v2 / "data", v2)                       # la cola del checkout: <v2>/data
    r = build()
    assert r.returncode == 0 and "gate verde" in r.stdout, r.stderr
    assert (plan / "status.js").exists()


def test_the_continuity_check_says_whose_code_the_last_verdict_is(tmp_path):
    v2, data = repo(tmp_path), tmp_path / "data"

    def found() -> list[tuple[str, str]]:
        r = C.Report("ahora", "equipo", "id")
        C._verification(r, v2, data)
        return [(f.level, f.text) for f in r.findings if f.area == "verificación"]
    (data / "jobs").mkdir(parents=True)
    [(level, text)] = found()
    assert level == C.WARN and "sin veredicto" in text
    gate(data, v2, tree="otra-huella")
    [(level, text)] = found()
    assert level == C.WARN and "otro código" in text
    gate(data, v2, run="r9")
    [(level, text)] = found()
    assert level == C.OK and "gate-r9" in text
