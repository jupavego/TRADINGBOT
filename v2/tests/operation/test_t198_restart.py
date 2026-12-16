"""T198 — reinicio completo y escalonado: cuándo, en qué orden y qué pasa si algo no vuelve."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from eim.operation import deploy as D
from eim.operation import deploy_manifest as M
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation import restart as R
from eim.operation import restart_pass as P
from eim.operation import restart_services as V
from eim.operation.orch_registry import BY_ID
from eim.operation.restart_drill import BAD, GOOD, drill, simulate
from eim.operation.restart_env import BUILDING, FAILED, MISSING, READY
from tests.operation.t198_host import FakeHost

V2 = Path(__file__).resolve().parents[2]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.delenv("EIM_RESTART", raising=False)
    data = tmp_path / "v2" / "data"
    data.mkdir(parents=True)
    return data.parent, data


def ask(data, *services, deps=False):
    return R.request(data, base=GOOD, head=BAD, services=list(services), deps=deps)


def go(data, h):
    return R.advance(data, h, "laptop-x", emit=False)


def moves(h):
    return [c for c in h.calls if c[0] in ("parar", "lanzar")]


# --- a quién le toca --------------------------------------------------------------------------
def test_only_the_services_whose_own_code_changed():
    assert V.affected(V2, ["v2/eim/operation/watchdog.py"])[0] == "vigilante"
    assert V.affected(V2, ["v2/eim/data/collectors/hft_ws.py"]) == ["captura"]
    # el servicio de líderes vive sobre todo fuera de `eim/leaders/`
    for f in ("eim/leaders/cli.py", "eim/data/leader_service.py", "eim/copytrading/stats.py"):
        assert V.affected(V2, ["v2/" + f]) == ["lideres"], f
    leaders = V.closure(V2, V.BY_ID["lideres"].entries)
    assert {f for f in leaders if "leader" in f} <= V.own_files(V2, V.BY_ID["lideres"])
    # lo de la API, la web, las pruebas, los documentos y lo compartido no reinician a nadie
    assert V.affected(V2, ["v2/eim/api/main.py", "v2/eim/web/src/a.ts", "v2/tests/x.py",
                           "PLAN/STATUS.md", "v2/eim/core/models.py"]) == []


def test_a_deploy_file_can_ask_for_more():
    m = M.parse("X", {"task": "X", "restart": "vigilante"})
    assert V.wanted(V2, [], [m]) == ["vigilante"]
    assert V.wanted(V2, [], [M.parse("X", {"task": "X", "restart": "all"})]) == list(V.ALL)
    assert D.plan([], [m])["restart"] == "api"
    assert [s.cuts for s in V.SERVICES] == [False] * 4 + [True] * 2     # la captura, al final


def test_every_service_entry_exists_and_both_scripts_know_it():
    stop = (V2 / "scripts" / "detener_servicio.ps1").read_text(encoding="utf-8-sig")
    start = (V2 / "scripts" / "servicio_continuo.ps1").read_text(encoding="utf-8-sig")
    for s in V.SERVICES:
        assert V.own_files(V2, s), f"{s.id}: ningún archivo propio"
        assert f"    {s.id} " in stop and f'Toca "{s.id}"' in start


# --- cuándo -----------------------------------------------------------------------------------
def test_waits_for_a_quiet_window_and_says_why(env):
    _, data = env
    ask(data, "vigilante")
    h = FakeHost(*env, why=["trabajo pesado en la cola (gate)"])
    out = go(data, h)
    assert out["status"] == "espera" and "trabajo pesado" in out["message"]
    assert moves(h) == [] and R.pending(data)["services"] == ["vigilante"]
    st = json.loads((data / R.STATE).read_text(encoding="utf-8"))
    st["pending"]["since_ms"] -= (P.LATE_S + 60) * 1000
    (data / R.STATE).write_text(json.dumps(st), encoding="utf-8")
    assert go(data, h)["status"] == "error"                 # un día esperando ya se tiene que ver


def test_the_switch_leaves_it_in_warn_only(env, monkeypatch):
    monkeypatch.setenv("EIM_RESTART", "0")
    ask(env[1], "vigilante")
    h = FakeHost(*env)
    assert "EIM_RESTART=0" in go(env[1], h)["message"] and h.calls == []


def test_nothing_pending_or_someone_else_on_it_does_nothing(env):
    from eim.operation.watchdog import instance_lock
    h = FakeHost(*env)
    assert go(env[1], h)["status_now"] == "nada"
    ask(env[1], "vigilante")
    lock = instance_lock(env[1] / R.LOCK)
    try:
        assert go(env[1], h)["status_now"] == "nada" and h.calls == []
    finally:
        lock.close()


# --- en orden, uno a uno ----------------------------------------------------------------------
def test_restarts_in_order_one_by_one_without_cutting_the_capture(env):
    ask(env[1], "lideres", "vigilante")
    h = FakeHost(*env, on=("vigilante", "lideres", "captura"))
    out = go(env[1], h)
    assert out["status"] == "ok" and out["services"] == ["vigilante", "lideres"]
    assert moves(h) == [("parar", "vigilante"), ("lanzar", "vigilante"),
                        ("parar", "lideres"), ("lanzar", "lideres")]
    cap = next(s for s in out["steps"] if s["step"] == "captura HFT")
    assert cap["level"] == "ok" and "misma corrida" in cap["text"]
    assert R.pending(env[1]) == {} and go(env[1], h)["status_now"] == "nada"
    assert len((env[1] / R.HISTORY).read_text(encoding="utf-8").splitlines()) == 1
    assert R.last_ok(env[1])["services"] == ["vigilante", "lideres"]     # `restart verify`


def test_what_was_not_running_is_not_started(env):
    ask(env[1], "vigilante", "video")
    h = FakeHost(*env, on=("vigilante",))
    assert go(env[1], h)["status"] == "ok" and "video" not in h.on


def test_a_restart_cut_halfway_is_finished_on_the_next_turn(env, monkeypatch):
    ask(env[1], "vigilante", "lideres")
    h = FakeHost(*env, on=("vigilante", "lideres"))
    monkeypatch.setattr(h, "launch", lambda ids: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):                   # un apagón tras parar el vigilante
        go(env[1], h)
    assert "vigilante" not in h.on
    monkeypatch.undo()
    out = go(env[1], h)
    assert out["status"] == "ok" and h.on == {"vigilante", "lideres"}


def test_a_second_merge_joins_and_keeps_the_last_good_version(env):
    ask(env[1], "vigilante")
    p = R.request(env[1], base=BAD, head="e" * 40, services=["captura"])
    assert (p["from"], p["to"], p["services"]) == (GOOD, "e" * 40, ["vigilante", "captura"])


# --- si algo no vuelve ------------------------------------------------------------------------
def test_gives_everything_back_when_a_service_does_not_return(env):
    data = env[1]
    (data / "operation").mkdir()
    (data / D.STATE).write_text(json.dumps({"deployed": BAD}), encoding="utf-8")
    ask(data, "vigilante", "lideres", "consumo")
    h = FakeHost(*env, broken=("lideres",))
    out = go(data, h)
    assert out["status"] == "error" and out["rolled_back"] and out["down"] == []
    assert h.version == GOOD and {"vigilante", "lideres", "consumo"} <= h.on
    assert ("parar", "consumo") not in h.calls               # lo siguiente no se llegó a tocar
    assert json.loads((data / D.STATE).read_text(encoding="utf-8"))["deployed"] == GOOD
    # el mismo commit no se vuelve a pedir ni a desplegar; el siguiente, sí
    assert R.held(data, BAD) and ask(data, "vigilante") == {}
    h.version = BAD
    assert D.run(*env, h, "laptop", "x", emit=False)["status_now"] == "retenido"
    assert R.request(data, base=GOOD, head="e" * 40, services=["vigilante"])
    assert R.release(data) and not R.held(data, BAD)


def test_an_api_that_does_not_answer_goes_back(env):
    data = env[1]
    R.request(data, base="9" * 40, head=GOOD, services=["captura"])    # otro reinicio esperaba
    h = FakeHost(*env, changed=["v2/eim/api/x.py"], why=["cola"])
    h.http_ok = lambda path: (h.version == GOOD, "")
    out = D.run(*env, h, "laptop", "x", since=GOOD, emit=False)
    assert out["status"] == "error" and out["attempts"] == 1
    h.api = False                                           # muere al arrancar: nadie escucha
    got = R.after_deploy(data, h, "x", out, emit=False)
    assert h.version == GOOD and got["down"] == [] and "todo en marcha" in got["message"]
    assert R.held(data, BAD) and R.pending(data)["services"] == ["captura"]
    assert moves(h) == []                                   # ningún otro servicio se tocó


def test_without_network_the_version_is_not_blamed(env):
    ask(env[1], "vigilante", "captura")
    h = FakeHost(*env, broken=("captura",), net=False)
    out = go(env[1], h)
    assert out["status"] == "espera" and h.version == BAD and not R.held(env[1], BAD)
    h.net, h.broken = True, set()
    h.on.discard("captura")                                 # se fue del todo mientras tanto, y
    h.why = ["la captura HFT lleva 900 s sin latir"]        # con ella caída no habría ventana
    out = go(env[1], h)                                     # solo lo que faltaba
    assert out["status"] == "ok" and h.calls.count(("parar", "vigilante")) == 1
    assert out["services"] == ["vigilante", "captura"]


def test_a_service_that_cannot_be_stopped_is_reported_not_rolled_back(env):
    ask(env[1], "vigilante")
    h = FakeHost(*env, stuck=("vigilante",))
    for _ in range(R.MAX_BLOCKED):
        out = go(env[1], h)
        assert out["status"] == "error" and "no se deja parar" in out["message"]
    assert h.version == BAD and go(env[1], h)["status_now"] == "nada"       # no insiste más


def test_says_so_when_it_cannot_go_back(env):
    ask(env[1], "vigilante")
    out = go(env[1], FakeHost(*env, broken=("vigilante",), back=False))
    assert not out["rolled_back"] and "SIGUE CAÍDO: Vigilante y API" in out["message"]
    assert not R.held(env[1], BAD)


# --- dependencias -----------------------------------------------------------------------------
def test_new_dependencies_are_built_aside_then_swapped(env):
    ask(env[1], deps=True)
    h = FakeHost(*env, env=MISSING, on=("vigilante", "captura"))
    assert go(env[1], h)["status"] == "espera" and h.calls == [("preparar", GOOD)]
    h._env = BUILDING
    assert go(env[1], h)["status"] == "espera" and moves(h) == []
    h._env = READY
    out = go(env[1], h)
    assert out["status"] == "ok" and h.env == "nuevo"
    assert out["services"] == ["vigilante", "captura"]      # todo usa el entorno: todo lo que corre


def test_broken_dependencies_never_touch_what_runs(env):
    ask(env[1], deps=True)
    h = FakeHost(*env, env=FAILED)
    out = go(env[1], h)
    assert out["status"] == "error" and out["rolled_back"] and h.version == GOOD
    assert moves(h) == [] and h.env == "anterior" and "no se tocó ningún servicio" in out["message"]


def test_dependencies_that_start_but_fail_come_back_with_the_old_environment(env):
    ask(env[1], deps=True)
    h = FakeHost(*env, broken=("captura",))
    out = go(env[1], h)
    assert out["status"] == "error" and (h.env, h.version) == ("anterior", GOOD)
    assert h.on == set(V.ALL) and out["down"] == []


# --- conectado al despliegue y al orquestador ---------------------------------------------------
def test_the_deploy_asks_and_leaves_the_api_to_the_watchdog_restart(env):
    (env[0] / "deploy").mkdir()
    (env[0] / "deploy" / "X.json").write_text(
        json.dumps({"task": "X", "restart": "vigilante",
                    "checks": [{"kind": "http", "path": "/v2/health"}]}), encoding="utf-8")
    h = FakeHost(*env, changed=["v2/eim/api/x.py"])
    out = D.run(*env, h, "laptop", "x", since=GOOD, emit=False)
    assert out["status"] == "aviso" and ("stop", 42) not in h.calls      # la API, una sola vez
    assert out["pending_checks"] and R.pending(env[1])["services"] == ["vigilante"]
    assert go(env[1], h)["status"] == "ok"
    again = D.run(*env, h, "laptop", "x", emit=False)                     # y luego se comprueba
    assert again["status"] == "ok" and again["pending_checks"] == []


def test_the_deploy_restarts_the_api_now_if_the_window_is_not_quiet(env, monkeypatch):
    (env[0] / "deploy").mkdir()
    (env[0] / "deploy" / "X.json").write_text(
        json.dumps({"task": "X", "restart": "vigilante"}), encoding="utf-8")
    h = FakeHost(*env, changed=["v2/eim/api/x.py"], why=["captura"])
    D.run(*env, h, "laptop", "x", since=GOOD, emit=False)
    assert ("stop", 42) in h.calls and R.pending(env[1])["services"] == ["vigilante"]


def test_the_deploy_holds_the_api_until_its_dependencies_are_there(env):
    h = FakeHost(*env, changed=["v2/requirements-lock.txt", "v2/eim/api/x.py"])
    h.deps = ["numpy==9.9"]
    D.run(*env, h, "laptop", "x", since=GOOD, emit=False)
    assert ("stop", 42) not in h.calls and R.pending(env[1])["deps"]
    h2 = FakeHost(*env, changed=["v2/pyproject.toml"])                    # sin nada que cambiar
    assert D.run(*env, h2, "laptop", "x", since=GOOD, emit=False)["plan"]["python_deps"]


def test_orchestrator_judges_it_and_the_drill_shows_red(env, monkeypatch):
    e = BY_ID["reinicio_escalonado"]
    assert e.state == "activo" and e.rollback and e.check and e.restarts
    ask(env[1], "vigilante")
    go(env[1], FakeHost(*env, why=["copia"]))
    level = orc.evaluate(env[1], env[0], "x", J.now_ms(), (e,))["items"][0]["level"]
    assert level == "verde"                                  # esperar su ventana no es un fallo
    go(env[1], FakeHost(*env, broken=("vigilante",)))
    assert orc.evaluate(env[1], env[0], "x", J.now_ms(), (e,))["items"][0]["level"] == "rojo"
    out, item, h = simulate("laptop-x")
    assert out["rolled_back"] and item["level"] == "rojo" and h.version == GOOD
    beats = []
    monkeypatch.setattr(orc, "beat", beats.append)
    orc._write_json(env[1] / orc.STATE, {"machine": "x", "items": [], "level": "verde"})
    assert drill(env[1], "x")["ok"] and not beats            # sin foto real no hay dónde sumarlo
    orc._write_json(env[1] / orc.STATE, {"machine": "x", "items": [{"id": "a", "level": "verde"}]})
    got = drill(env[1], "x")
    assert got["shown"] and beats[0]["items"][-1]["id"] == "simulacro_reinicio"
