"""T197 — despliegue automático al avanzar `main`: sin guiones `aplicar_*.cmd`."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from eim.operation import deploy as D
from eim.operation import deploy_manifest as M
from eim.operation import deploy_steps as S
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation.deploy_drill import drill, simulate
from eim.operation.orch_registry import BY_ID

V2 = Path(__file__).resolve().parents[2]
A, B = "a" * 40, "b" * 40


class FakeHost(S.Host):
    def __init__(self, root: Path, *, head=B, changed=(), api=True, http=True, npm_ok=True):
        super().__init__(root)
        self._head, self._changed, self.api, self.http = head, list(changed), api, http
        self.npm_ok, self.calls, self.t = npm_ok, [], 0.0

    def head(self):
        return self._head

    def resolve(self, ref):
        return ref if len(ref) == 40 else (A if ref else "")

    def changed(self, old, new):
        return self._changed

    def tracked(self, rel):
        return False

    def npm(self, *args, timeout_s=900):
        self.calls.append(("npm", *args))
        return self.npm_ok, "bien" if self.npm_ok else "error TS2304"

    def api_pids(self):
        return [42] if self.api else []

    def stop(self, pid):
        self.calls.append(("stop", pid))
        return True

    def http_ok(self, path):
        self.calls.append(("http", path))
        return self.http, "HTTP 200" if self.http else "sin respuesta"

    def python(self, args, timeout_s):
        self.calls.append(("python", *args))
        return True, "rc 0"

    def sleep(self, s):
        self.t += s

    def now(self):
        return self.t


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "v2"
    data = root / "data"
    data.mkdir(parents=True)
    return root, data


def run(root, data, h, role="laptop", **kw):
    return D.run(root, data, h, role, "laptop-x", emit=False, **kw)


def manifest(root: Path, name: str, body: dict) -> None:
    (root / "deploy").mkdir(exist_ok=True)
    (root / "deploy" / f"{name}.json").write_text(json.dumps(body), encoding="utf-8")


def test_plan_reads_what_changed():
    p = D.plan(["v2/eim/web/src/a.ts", "v2/eim/web/package-lock.json", "v2/pyproject.toml",
                "v2/eim/api/x.py", "PLAN/STATUS.md"], [])
    assert p["build_web"] and p["npm_install"] and p["python_deps"] and p["restart"] == "api"
    assert D.plan(["PLAN/STATUS.md", "v2/tests/x.py"], [])["restart"] == "none"
    m = M.parse("X", {"task": "X", "restart": "all", "build_web": True})
    assert D.plan([], [m])["restart"] == "all" and D.plan([], [m])["build_web"]


def test_repo_manifests_are_valid_and_t197_retires_and_drills():
    files = M.available(V2)
    assert files, "falta v2/deploy/T197.json"
    ms = {p.stem: M.load(p) for p in files}
    kinds = [a.kind for a in ms["T197"].steps]
    assert kinds == ["retire_root", "drill"]
    assert any(c.path == "/v2/health" for c in ms["T197"].checks)


@pytest.mark.parametrize("bad", [
    {"task": "X", "steps": [{"kind": "python", "args": ["-c", "print(1)"]}]},
    {"task": "X", "steps": [{"kind": "python", "args": ["-m", "os"]}]},
    {"task": "X", "steps": [{"kind": "shell", "args": ["del"]}]},
    {"task": "X", "checks": [{"kind": "file", "path": "../secreto"}]},
    {"task": "X", "checks": [{"kind": "file", "path": "C:/Windows/x"}]},
    {"task": "X", "checks": [{"kind": "http", "path": "http://otro/x"}]},
    {"task": "X", "restart": "todo"},
    {"steps": []},
])
def test_manifest_rejects_anything_outside_the_contract(bad):
    with pytest.raises(M.ManifestError):
        M.parse("X", bad)


def test_nothing_to_do_writes_nothing(env):
    root, data = env
    out = run(root, data, FakeHost(root, head=A), since=A)
    assert out["status_now"] == "nada"
    assert not (data / D.STATE).exists() and not (data / J.RUNS).exists()


def test_python_change_restarts_api_and_checks_health(env):
    root, data = env
    manifest(root, "T905", {"task": "T905", "checks": [{"kind": "http", "path": "/v2/health"}]})
    h = FakeHost(root, changed=["v2/eim/api/x.py"])
    out = run(root, data, h, since=A)
    assert out["status"] == "ok" and out["deployed"] == B
    assert ("stop", 42) in h.calls and h.calls.count(("http", "/v2/health")) == 1
    assert not any(c[0] == "npm" for c in h.calls)
    marks = J.read_marks(data)[D.JOURNAL_ID]
    assert [m["phase"] for m in marks] == ["start", "end"] and marks[-1]["result"] == "ok"
    assert json.loads((data / D.HISTORY).read_text(encoding="utf-8"))["status"] == "ok"
    # la vuelta siguiente ya no tiene nada que hacer
    assert run(root, data, FakeHost(root))["status_now"] == "nada"


def test_failed_build_keeps_last_good_and_retries_once(env):
    root, data = env
    h = FakeHost(root, changed=["v2/eim/web/src/a.ts"], npm_ok=False)
    out = run(root, data, h, since=A)
    assert out["status"] == "error" and out["deployed"] == A and out["attempts"] == 1
    assert "compilar la web" in out["message"] and ("stop", 42) not in h.calls
    assert run(root, data, h)["attempts"] == 2
    h.calls.clear()
    again = run(root, data, h)
    assert again["status_now"] == "esperando arreglo" and h.calls == []
    # llega el arreglo a main: vuelve a intentarlo desde el último bueno
    fixed = FakeHost(root, head="c" * 40, changed=["v2/eim/web/src/a.ts"])
    assert run(root, data, fixed)["status"] == "ok"


def test_api_down_leaves_http_checks_pending_until_it_answers(env):
    root, data = env
    manifest(root, "T900", {"task": "T900", "checks": [{"kind": "http", "path": "/v2/x"}]})
    down = FakeHost(root, head=A, api=False, http=False)
    out = run(root, data, down, since=A)
    assert out["status"] == "aviso" and out["pending_checks"][0]["path"] == "/v2/x"
    assert run(root, data, down)["status_now"] == "nada"
    h = FakeHost(root, head=A)
    done = run(root, data, h)
    assert done["status"] == "ok" and done["pending_checks"] == [] and ("http", "/v2/x") in h.calls


def test_manifest_is_applied_once_and_respects_host(env):
    root, data = env
    manifest(root, "T901", {"task": "T901", "steps": [
        {"kind": "python", "args": ["-m", "eim.algo", "todos"]},
        {"kind": "python", "args": ["-m", "eim.algo", "cpu"], "host": "juanpablo-cpu"}]})
    h = FakeHost(root, head=A)
    assert run(root, data, h, since=A)["status"] == "ok"
    assert ("python", "-m", "eim.algo", "todos") in h.calls
    assert ("python", "-m", "eim.algo", "cpu") not in h.calls
    applied = json.loads((data / D.APPLIED).read_text(encoding="utf-8"))["names"]
    assert set(applied) == {"T901"}
    assert run(root, data, FakeHost(root, head=A))["status_now"] == "nada"


def test_api_seen_only_by_http_still_counts_as_running(env):
    root, data = env
    manifest(root, "T903", {"task": "T903", "checks": [{"kind": "http", "path": "/v2/y"}]})
    h = FakeHost(root, head=A, api=False)          # proceso invisible, pero responde
    assert run(root, data, h, since=A)["status"] == "ok" and ("http", "/v2/y") in h.calls


def test_failed_check_does_not_mark_the_manifest_applied(env):
    root, data = env
    manifest(root, "T904", {"task": "T904", "checks": [{"kind": "file", "path": "data/no"}]})
    out = run(root, data, FakeHost(root, head=A), since=A)
    assert out["status"] == "error" and not (data / D.APPLIED).exists()


def test_bad_manifest_is_a_failure_not_skipped(env):
    root, data = env
    manifest(root, "T902", {"task": "T902", "steps": [{"kind": "python", "args": ["-c", "1"]}]})
    out = run(root, data, FakeHost(root, head=A), since=A)
    assert out["status"] == "error" and "T902" in out["message"]
    assert not (data / D.APPLIED).exists()


def test_first_run_starts_from_last_sync(env):
    root, data = env
    log = data / "operation" / "logs" / "sync_main.log"
    log.parent.mkdir(parents=True)
    log.write_text("2026-12-09T20:00:00Z [up_to_date] Al día\n2026-12-09T20:05:00Z [updated] main "
                   "actualizado: 2 commits nuevos (1234abc -> 5678def). hoja\n"
                   "2026-12-09T20:10:00Z [up_to_date] Al día con GitHub\n", encoding="utf-8")
    assert D.last_sync_from(data) == "1234abc"


def test_retire_root_moves_only_untracked_scripts(tmp_path):
    repo = tmp_path / "repo"
    (repo / "v2" / "data").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    for n in ("aplicar_t1.cmd", "aplicar_versionado.cmd", "_t1_resultado.txt", "otro.cmd"):
        (repo / n).write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "aplicar_versionado.cmd"], check=True)
    h = S.Host(repo / "v2")
    ok, text, moved = S.retire_root(h, repo / "v2" / "data", today="20261209")
    assert ok and sorted(moved) == ["_t1_resultado.txt", "aplicar_t1.cmd"]
    assert (repo / "aplicar_versionado.cmd").exists() and (repo / "otro.cmd").exists()
    assert (repo / "v2/data" / S.RETIRED / "20261209" / "aplicar_t1.cmd").exists()
    assert S.retire_root(h, repo / "v2" / "data")[1] == "la raíz ya estaba limpia"


def test_orchestrator_judges_deploy_json(env):
    root, data = env
    e = BY_ID["despliegue"]
    assert e.state == "activo" and e.task == "T197" and e.trigger.kind == "event"
    run(root, data, FakeHost(root, changed=["v2/eim/api/x.py"], http=False), since=A)
    st = orc.evaluate(data, root, "laptop-x", J.now_ms(), (e,))
    assert st["items"][0]["level"] == "rojo" and st["items"][0]["reason"] == "fallo"
    run(root, data, FakeHost(root, head="c" * 40, changed=["v2/eim/api/x.py"]))
    st = orc.evaluate(data, root, "laptop-x", J.now_ms(), (e,))
    assert st["items"][0]["level"] == "verde"


def test_drill_shows_a_red_deploy_in_the_orchestrator(env, monkeypatch):
    root, data = env
    out, item = simulate("laptop-x")
    assert out["status"] == "error" and item["level"] == "rojo" and item["simulacro"]
    beats = []
    monkeypatch.setattr(orc, "beat", lambda st: beats.append(st))
    orc._write_json(data / orc.STATE, {"machine": "laptop-x", "beat_ms": 1, "level": "verde",
                                       "items": [{"id": "x", "level": "verde"}]})
    got = drill(data, root, "laptop-x")
    st = orc._read_json(data / orc.STATE)
    assert got["shown"] and st["level"] == "rojo" and st["drill"]
    assert beats and beats[0]["items"][-1]["id"] == "simulacro_despliegue"
    assert not (data / D.STATE).exists()          # el deploy.json real no se toca


def test_sync_script_hands_over_to_the_deploy():
    ps = (V2 / "scripts" / "sincronizar_main.ps1").read_text(encoding="utf-8-sig")
    assert '"eim.operation.deploy", "run"' in ps and "Desplegar $antes" in ps
    assert 'Desplegar ""' in ps
    assert "Stop-Process" not in ps and "npm install" not in ps.split("#>")[1]
