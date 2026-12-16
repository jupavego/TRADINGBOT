"""T198 — lo que el reinicio toca del equipo: entorno de Python, ventana, git y guiones."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

from eim.operation import restart_env as E
from eim.operation import restart_window as W
from eim.operation.jobs_store import Store
from eim.operation.restart_host import Host
from eim.operation.watchdog import instance_lock

V2 = Path(__file__).resolve().parents[2]
windows = pytest.mark.skipif(sys.platform != "win32" or not shutil.which("powershell"),
                             reason="guiones de Windows")


def venv(root: Path, name: str, **pkgs: str) -> Path:
    """Un entorno de mentira: el intérprete y los metadatos de lo instalado."""
    env = root / name
    exe = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"py")
    for n, v in pkgs.items():
        d = env / "Lib" / "site-packages" / f"{n}-{v}.dist-info"
        d.mkdir(parents=True)
        (d / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {n}\nVersion: {v}\n")
    return env


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "v2"
    data = root / "data"
    data.mkdir(parents=True)
    (root / E.LOCK).write_text("numpy==2.0\npandas == 3.1  # por T1\n# nada\n", encoding="utf-8")
    venv(root, E.CUR, numpy="1.9", pandas="3.1", arch="8.0.0", viejo="1.0")
    return root, data


# --- dependencias -----------------------------------------------------------------------------
def test_compares_the_lock_with_what_is_really_installed(env):
    root, _ = env
    assert E.outdated(root) == ["numpy==2.0"]
    # `arch` lo puso alguien a mano: se conserva; `viejo` salió del lock a propósito: no
    assert E.by_hand(root, old_lock="numpy==1.9\nviejo==1.0") == ["arch==8.0.0"]
    one = E.lock_id(root)
    (root / E.LOCK).write_text("pandas==3.1\nnumpy==2.0\n", encoding="utf-8")
    assert E.lock_id(root) == one                        # el orden y los comentarios no cuentan


def installer(root: Path, fail: str = "", numpy: str = "2.0"):
    seen = []

    def run(argv, cwd, limit):
        seen.append(argv)
        if "venv" in argv:
            venv(root, E.NEW, numpy=numpy, pandas="3.1", arch="8.0.0")
        return (1, "no hay versión") if fail and fail in argv else (0, "")
    return run, seen


def test_builds_aside_checks_and_only_then_is_ready(env):
    root, data = env
    assert E.state(root, data)[0] == E.MISSING
    run, seen = installer(root)
    assert E.build(root, data, "numpy==1.9\nviejo==1.0", run=run, say=lambda s: None)
    assert E.state(root, data)[0] == E.READY
    assert [a for a in seen if "arch==8.0.0" in a] and "eim.operation.restart_smoke" in seen[-1]
    assert E.installed(root / E.CUR)["numpy"] == "1.9"    # lo que corre no se tocó
    (root / E.LOCK).write_text("numpy==3.0\n", encoding="utf-8")
    assert E.state(root, data)[0] == E.MISSING            # otro lock: otro entorno


@pytest.mark.parametrize("kw", [{"fail": "eim.operation.restart_smoke"}, {"fail": "check"},
                                {"numpy": "1.9"}])
def test_a_bad_environment_is_retried_once_and_never_put(env, kw):
    root, data = env
    for left in (E.MISSING, E.FAILED):
        E.note(root, data, E.BUILDING, "en la cola", new_try=True)      # como `Host.build_env`
        assert not E.build(root, data, run=installer(root, **kw)[0], say=lambda s: None)
        assert E.state(root, data)[0] == left
    assert E.installed(root / E.CUR)["numpy"] == "1.9"


def test_swap_and_back(env):
    root, _ = env
    assert E.swap(root) == (False, f"no hay {E.NEW} que poner")
    venv(root, E.NEW, numpy="2.0")
    assert E.swap(root)[0] and E.installed(root / E.CUR)["numpy"] == "2.0"
    assert E.installed(root / E.OLD)["numpy"] == "1.9" and not (root / E.NEW).exists()
    assert E.unswap(root)[0] and E.installed(root / E.CUR)["numpy"] == "1.9"


def test_launchers_point_to_the_final_folder(tmp_path):
    new, cur = tmp_path / E.NEW, tmp_path / E.CUR
    (new / "Scripts").mkdir(parents=True)
    exe = new / "Scripts" / "pytest.exe"
    exe.write_bytes(b"MZ\x00#!" + str(new).encode() + b"\\Scripts\\python.exe\r\nPK\x03\x04zip")
    assert E.relocate(new, new, cur) == 1
    assert exe.read_bytes() == b"MZ\x00#!" + str(cur).encode() + \
        b"\\Scripts\\python.exe\r\nPK\x03\x04zip"


# --- ventana tranquila ------------------------------------------------------------------------
class FakeMonitor:
    def __init__(self, why=()):
        self.why = list(why)

    def pressure(self):
        return []

    def admission(self, job):
        return self.why


def test_quiet_window(tmp_path):
    data = tmp_path / "data"
    (data / "micro_hft").mkdir(parents=True)

    def why(mon=None):
        return W.reasons(data, sleep=lambda s: None, monitor=mon or FakeMonitor())
    assert why() == []                                    # equipo sin captura: nada que proteger
    assert why(FakeMonitor(["2 huecos nuevos en la captura"])) == ["2 huecos nuevos en la captura"]
    hb = data / "micro_hft" / "heartbeat.json"
    hb.write_text(json.dumps({"last_heartbeat": int(time.time() * 1000) - 900_000}))
    assert "sin latir" in why()[0]
    hb.write_text(json.dumps({"last_heartbeat": int(time.time() * 1000)}))
    part = tmp_path / "backups" / ".eim_x.partial"
    part.parent.mkdir()
    part.write_bytes(b"")
    assert why() == ["copia de seguridad en curso"]
    part.unlink()
    lock = instance_lock(Store(data).root / "runner.lock")
    assert "cola" in why()[0]
    lock.close()
    assert why() == []


# --- versión anterior -------------------------------------------------------------------------
def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=p", "-c", "user.email=p@p",
                           *args], capture_output=True, text=True, check=True).stdout.strip()


def test_goes_back_only_when_nothing_can_be_lost(tmp_path):
    repo = tmp_path / "repo"
    (repo / "v2").mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    shas = []
    for i in range(2):
        (repo / "v2" / "a.txt").write_text(str(i))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", str(i))
        shas.append(git(repo, "rev-parse", "HEAD"))
    h = Host(repo / "v2", repo / "v2" / "data")
    ok, text = h.back_to(shas[0])
    assert not ok and "no están en GitHub" in text         # sin origin/main que lo tenga
    git(repo, "update-ref", "refs/remotes/origin/main", shas[1])
    (repo / "v2" / "a.txt").write_text("a medias")
    assert h.back_to(shas[0]) == (False, "hay cambios sin confirmar en el checkout")
    git(repo, "checkout", "-q", "--", ".")
    (repo / "suelto.txt").write_text("sin rastrear")
    git(repo, "switch", "-qc", "otra")
    assert "no está en main" in h.back_to(shas[0])[1]
    git(repo, "switch", "-q", "main")
    assert h.back_to(shas[0])[0] and git(repo, "rev-parse", "HEAD") == shas[0]
    assert (repo / "v2" / "a.txt").read_text() == "0" and (repo / "suelto.txt").exists()


# --- guiones ----------------------------------------------------------------------------------
def test_sync_respects_the_held_commit():
    ps = (V2 / "scripts" / "sincronizar_main.ps1").read_text(encoding="utf-8-sig").split("#>")[1]
    hold = ps.index(r"restart\hold.json")
    assert hold < ps.index("merge --ff-only") and "$h.bad -eq $remoto" in ps


@windows
def test_solo_stops_one_service_of_this_data_folder(tmp_path):
    """Solo el servicio pedido, y solo el de esta carpeta de datos o este puerto."""
    stop, mark = V2 / "scripts" / "detener_servicio.ps1", f"EIM_PRUEBA_{uuid.uuid4().hex}"
    mine, other = str(tmp_path / "mia"), str(tmp_path / "otra")

    def fake(*args: str) -> subprocess.Popen:
        return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)", mark,
                                 *args], stdout=subprocess.DEVNULL)
    lid = ("-m", "eim.leaders", "--root", mine, "supervise")
    vig = fake("-m", "eim.operation", "run", "--data-dir", mine)
    api = fake("-m", "uvicorn", "eim.api.main:app", "--port", "8017")
    keep = [fake("-m", "uvicorn", "eim.api.main:app", "--port", "8000"), fake(*lid),
            fake("-m", "eim.operation", "run", "--data-dir", other)]
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              str(stop), "-SoloCon", mark, "-Solo", "vigilante", "-DataDir", mine,
                              "-Puerto", "8017"], capture_output=True, text=True, timeout=120)
        assert out.returncode == 0, out.stdout + out.stderr
        assert vig.wait(15) is not None and api.wait(15) is not None
        assert [p.poll() for p in keep] == [None] * 3
        bad = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                              str(stop), "-SoloCon", mark, "-Solo", "nadie"], capture_output=True,
                             text=True, timeout=120)
        assert bad.returncode == 3
    finally:
        for p in (vig, api, *keep):
            p.kill()
