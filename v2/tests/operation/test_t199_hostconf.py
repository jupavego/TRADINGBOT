"""T199 — configuración por equipo: una vez por equipo, en orden, con vuelta atrás y a la vista."""

from __future__ import annotations

import json
import os

import pytest

from eim.operation import hostconf as H
from eim.operation import hostconf_cli as cli
from eim.operation import hostconf_ficha as C
from eim.operation import hostconf_files as F
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation import restart as R
from eim.operation.hostconf_drill import DrillMachine, drill
from eim.operation.orch_mirror import compact
from eim.operation.orch_registry import BY_ID
from eim.operation.restart_drill import BAD, GOOD
from tests.operation.t198_host import FakeHost

HEAD, NEXT = "a" * 40, "b" * 40
CANTERA = {"env": {"EIM_NURSERY": "1"}, "restart": ["vigilante"]}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.delenv("EIM_RESTART", raising=False)
    data = tmp_path / "v2" / "data"
    data.mkdir(parents=True)
    return data.parent, data


def put(root, name, **fields):
    d = root / F.DIR
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(
        {"task": "T199", "host": "laptop", "summary": "prueba", **fields}), encoding="utf-8")


def go(env, m, head=HEAD, role="laptop"):
    return H.run(env[0], env[1], m, role, f"{role}-x", head, emit=False)


def row(env):
    """Cómo juzga el orquestador la fila de este equipo."""
    it = orc.evaluate(env[1], env[0], "laptop-x", J.now_ms(), (BY_ID["config_equipo"],))["items"][0]
    return it["level"], it["reason_es"]


def verify(env, m, capsys):
    rc = cli.main(["--data-dir", str(env[1]), "verify"], m)
    return rc, capsys.readouterr().out


# --- una vez, en orden, en su equipo ------------------------------------------------------------
def test_first_turn_takes_the_machine_as_it_is(env):
    m = DrillMachine(env[0], {"EIM_BACKUP_KEEP": "7"})
    assert go(env, m)["status"] == "ok" and not m.calls
    f = C.load(env[1])
    assert f["env"] == {"EIM_BACKUP_KEEP": "7"} and f["managed"] == {} and f["pc"] == "simulacro"
    assert go(env, m)["status_now"] == "nada" and row(env)[0] == "verde"


def test_applies_its_own_once_and_in_order(env):
    put(env[0], "0001-a", env={"EIM_VIDEO": "1"}, restart=[])
    put(env[0], "0002-otro", host="juanpablo-cpu", **CANTERA)
    put(env[0], "0003-b", host="todos", env={"EIM_VIDEO": None, "EIM_BACKUP_KEEP": "9"},
        restart=[])
    m = DrillMachine(env[0])
    out = go(env, m)
    assert out["status"] == "ok" and out["applied"] == ["1", "3"]
    assert [c[1:] for c in m.calls if c[0] == "env"] == [
        ("EIM_VIDEO", "1"), ("EIM_VIDEO", None), ("EIM_BACKUP_KEEP", "9")]
    m.calls.clear()
    assert go(env, m, NEXT)["status_now"] == "nada" and not m.calls
    assert m.vars == {"EIM_BACKUP_KEEP": "9"} and not R.pending(env[1])


def test_a_late_lower_number_does_not_undo_a_later_one(env):
    put(env[0], "0002-nueva", env={"EIM_VIDEO": "2"}, restart=[])
    m = DrillMachine(env[0])
    go(env, m)
    put(env[0], "0001-tardia", env={"EIM_VIDEO": "1"}, restart=[])
    assert go(env, m, NEXT)["applied"] == ["1", "2"] and m.vars == {"EIM_VIDEO": "2"}


def test_data_from_another_machine_starts_a_new_sheet(env, monkeypatch):
    put(env[0], "0001-a", **CANTERA)
    go(env, DrillMachine(env[0]))
    other = DrillMachine(env[0], {"EIM_VIDEO": "1"})
    monkeypatch.setattr(other, "pc", lambda: "equipo-nuevo")
    assert go(env, other, NEXT)["status"] == "ok"
    assert other.vars == {"EIM_VIDEO": "1", "EIM_NURSERY": "1"}


def test_tasks_are_registered_only_if_missing(env):
    put(env[0], "0001-a", tasks=["opciones", "escaner"], remove_tasks=["copia_externa"],
        steps=[{"kind": "python", "args": ["-m", "eim.algo"]}])
    m = DrillMachine(env[0], tasks=("escaner", "copia_externa"))
    assert go(env, m)["status"] == "ok"
    assert m.calls == [("guion", "opciones_colector.ps1", "-Instalar"),
                       ("guion", "instalar_copia_externa.ps1", "-Quitar"),
                       ("python", "-m", "eim.algo")]
    assert C.load(env[1])["tasks"] == ["opciones", "escaner"]


# --- reinicio -----------------------------------------------------------------------------------
def test_asks_for_a_restart_only_if_something_changed(env):
    put(env[0], "0001-a", **CANTERA)
    go(env, DrillMachine(env[0], {"EIM_NURSERY": "1"}))
    assert not R.pending(env[1])                       # ya estaba puesta a mano: nada que estrenar
    put(env[0], "0002-b", env={"EIM_VIDEO": "1"}, restart=["video", "vigilante"])
    m = DrillMachine(env[0], {"EIM_NURSERY": "1"})
    go(env, m, NEXT)
    p = R.pending(env[1])
    assert p["services"] == ["vigilante", "video"] and p["config"] == [2] and ("avisar",) in m.calls
    h = FakeHost(env[0], env[1])
    h.version = NEXT
    assert R.advance(env[1], h, "laptop-x", emit=False)["status"] == "ok"
    assert ("lanzar", "vigilante") in h.calls and not R.pending(env[1])


def test_a_service_that_does_not_return_gets_its_variable_back(env, monkeypatch):
    put(env[0], "0001-a", **CANTERA)
    m = DrillMachine(env[0], {"EIM_NURSERY": "0"})
    go(env, m, BAD)
    R.request(env[1], base=GOOD, head=BAD, services=[])
    p = R.read_json(env[1] / R.STATE)
    p["pending"]["from"] = GOOD
    (env[1] / R.STATE).write_text(json.dumps(p), encoding="utf-8")
    h = FakeHost(env[0], env[1], broken=("vigilante",))
    monkeypatch.setattr(h, "undo_config", lambda ids, why: H.undo(env[1], ids, why, m))
    out = R.advance(env[1], h, "laptop-x", emit=False)
    assert out["status"] == "error" and "con la configuración anterior" in out["message"]
    assert m.vars == {"EIM_NURSERY": "0"}
    again = go(env, m, GOOD)                           # no se repite: pide una migración nueva
    assert again["status"] == "error" and "hace falta otra" in again["message"]
    assert m.vars == {"EIM_NURSERY": "0"} and row(env)[0] == "rojo"
    put(env[0], "0002-arreglo", env={"EIM_NURSERY": "2"}, restart=[])
    assert go(env, m, NEXT)["status"] == "ok" and row(env)[0] == "verde"


def test_with_the_same_code_only_the_variable_goes_back(env, monkeypatch):
    put(env[0], "0001-a", **CANTERA)
    m = DrillMachine(env[0], {"EIM_NURSERY": "0"})
    go(env, m)
    h = FakeHost(env[0], env[1])
    h.version = HEAD
    beat = h.beat
    monkeypatch.setattr(h, "beat", lambda rel: {} if m.vars["EIM_NURSERY"] == "1" else beat(rel))
    monkeypatch.setattr(h, "undo_config", lambda ids, why: H.undo(env[1], ids, why, m))
    out = R.advance(env[1], h, "laptop-x", emit=False)
    assert "Se deshizo: con la configuración anterior; todo en marcha" in out["message"]
    assert m.vars == {"EIM_NURSERY": "0"} and not R.held(env[1], HEAD) and not R.pending(env[1])


# --- fallos y cortes ----------------------------------------------------------------------------
def test_a_failure_is_undone_retried_once_and_waits_for_a_fix(env, capsys):
    put(env[0], "0001-a", env={"EIM_NURSERY": "1", "EIM_VIDEO": "1"}, restart=["vigilante"],
        tasks=["opciones"])
    put(env[0], "0002-b", env={"EIM_BACKUP_KEEP": "9"}, restart=[])
    m = DrillMachine(env[0], {"EIM_NURSERY": "0"}, deaf={"EIM_VIDEO"})
    out = go(env, m)
    assert out["status"] == "error" and "EIM_VIDEO" in out["message"] and out["attempts"] == 1
    assert m.vars == {"EIM_NURSERY": "0"} and not m.win and not R.pending(env[1])
    assert row(env)[0] == "rojo" and verify(env, m, capsys)[0] == 1
    assert go(env, m)["attempts"] == 2
    m.calls.clear()
    assert go(env, m)["status_now"] == "esperando arreglo" and not m.calls
    m.deaf.clear()                                     # llega el arreglo a main
    assert go(env, m, NEXT)["status"] == "ok" and m.vars["EIM_BACKUP_KEEP"] == "9"
    assert row(env)[0] == "verde" and verify(env, m, capsys)[0] == 1     # falta su reinicio


def test_a_task_that_was_not_registered_is_removed_if_the_migration_fails(env, monkeypatch):
    put(env[0], "0001-a", tasks=["opciones"], steps=[{"kind": "python", "args": ["-m", "eim.x"]}])
    m = DrillMachine(env[0], tasks=("escaner",))
    monkeypatch.setattr(m, "python", lambda args, timeout_s: (False, "rc 1"))
    assert "eim.x" in go(env, m)["message"]
    assert list(m.win) == [F.WIN_TASKS["escaner"].name]


def test_a_cut_halfway_keeps_the_value_from_before_and_the_restart(env, monkeypatch):
    put(env[0], "0001-a", **CANTERA)
    m = DrillMachine(env[0], {"EIM_NURSERY": "0"})
    with monkeypatch.context() as mp:                  # se apaga con la variable ya puesta
        mp.setattr(H, "_tasks", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))
        with pytest.raises(KeyboardInterrupt):
            go(env, m)
    assert m.vars == {"EIM_NURSERY": "1"} and C.load(env[1])["doing"]["id"] == 1
    assert go(env, m)["status"] == "ok" and C.load(env[1])["doing"] == {}
    assert C.load(env[1])["done"]["1"]["prev"] == {"EIM_NURSERY": "0"}
    assert R.pending(env[1])["config"] == [1]


def test_a_broken_migration_file_stops_all_and_turns_red(env):
    put(env[0], "0001-a", **CANTERA)
    put(env[0], "0002-b", env={"EIM_EXECUTION": "testnet"}, restart=[])
    m = DrillMachine(env[0])
    assert go(env, m)["status"] == "error" and not m.vars and row(env)[0] == "rojo"


# --- ¿cumple su ficha? --------------------------------------------------------------------------
def test_something_set_by_hand_shows_amber_until_it_is_explained(env, capsys):
    put(env[0], "0001-a", tasks=["opciones"], **CANTERA)
    m = DrillMachine(env[0], {"EIM_NURSERY": "1"})
    go(env, m)
    assert verify(env, m, capsys)[0] == 0
    m.vars["EIM_VIDEO"] = "1"
    out = go(env, m)
    assert out["status"] == "aviso" and "EIM_VIDEO = 1 se puso sin migración" in out["message"]
    assert row(env)[0] == "aviso" and verify(env, m, capsys)[0] == 1
    assert go(env, m)["status_now"] == "nada"          # no se repite el aviso en cada vuelta
    assert cli.main(["--data-dir", str(env[1]), "accept", "--note", " "], m) == 2
    assert C.accept(env[1], m, "prueba de video") and C.load(env[1])["accepted"][0]["note"]
    assert go(env, m)["status"] == "ok" and row(env)[0] == "verde"
    m.win.clear()                                      # alguien borró la tarea de Windows
    assert "falta la tarea" in verify(env, m, capsys)[1]


def test_the_reason_travels_to_the_tray_the_map_and_the_other_machine(env):
    put(env[0], "0001-a", host="todos", tasks=["vigilante", "servicio"])
    m = DrillMachine(env[0], tasks=("vigilante", "servicio"))
    m.win[F.WIN_TASKS["vigilante"].name]["state"] = "Disabled"     # se respeta, y se dice
    assert go(env, m)["status"] == "aviso" and not m.calls
    st = orc.evaluate(env[1], env[0], "laptop-x", J.now_ms(), (BY_ID["config_equipo"],))
    why = "corrió pero no dejó su efecto: la tarea «EIM - vigilante del conjunto» está desactivada"
    assert st["items"][0]["reason_es"] == why and why in orc.summary_text(st)
    assert st["items"][0]["reason"] == "sin_efecto"                # el icono no repite el aviso
    assert compact(st, J.now_ms())["items"][0]["reason_es"] == why


@pytest.mark.parametrize("said,shown", [
    ("2026-12-16T01:50:05Z FALLO: sin red", "falló: FALLO: sin red"),
    ("KeyError: 'plan'\n  en la pasada", "falló: KeyError: 'plan' en la pasada"),
    ("EIM_TELEGRAM_" + "TOKEN=abc123 no vale", "falló: EIM_TELEGRAM_TOKEN=[REDACTED] no vale"),
    ("no existe C:\\Users\\alguien\\EIM\\x.py", "falló: no existe ~\\EIM\\x.py"),
    ("", "falló"),
])
def test_what_leaves_the_machine_has_no_keys_nor_user_folder(env, said, shown):
    J.mark(env[1], "config_equipo", "end", "fail", said)
    assert row(env) == ("rojo", shown)
    J.mark(env[1], "config_equipo", "end", "fail", "x" * 300)
    assert len(row(env)[1]) == len("falló: ") + orc.WHY_CHARS and row(env)[1].endswith("…")


def test_a_key_is_never_written_anywhere(env, capsys):
    secret, token = "EIM_TESTNET_API_" + "SECRET", "EIM_TELEGRAM_" + "TOKEN"
    m = DrillMachine(env[0], {secret: "valor-privado"})
    go(env, m)
    m.vars[token] = "otro-privado"
    out = go(env, m)
    C.accept(env[1], m, "aviso por Telegram")
    cli.main(["--data-dir", str(env[1]), "status"], m)
    wrote = "".join(p.read_text(encoding="utf-8") for p in env[1].rglob("*.json*"))
    assert "privado" not in wrote + json.dumps(out) + capsys.readouterr().out
    assert C.load(env[1])["env"] == {secret: C.SET, token: C.SET}


def test_a_process_opened_before_the_change_picks_up_the_new_value(env, monkeypatch):
    put(env[0], "0001-a", env={"EIM_NURSERY": "1", "EIM_VIDEO": None}, restart=[])
    m = DrillMachine(env[0], {"EIM_BACKUP_KEEP": "9"})
    for name, old in (("EIM_NURSERY", "0"), ("EIM_VIDEO", "1"), ("EIM_BACKUP_KEEP", "7")):
        monkeypatch.setenv(name, old)
    go(env, m)
    C.refresh_process(env[1], m)
    assert os.environ["EIM_NURSERY"] == "1" and "EIM_VIDEO" not in os.environ
    assert os.environ["EIM_BACKUP_KEEP"] == "7"        # la que nadie gestiona se queda como vino


def test_the_drill_shows_red_and_touches_nothing_real(env):
    got = drill(env[1], "laptop-x")
    assert got["ok"] and got["undone"] and got["level"] == "rojo"
    assert not (env[1] / H.STATE).exists() and not (env[1] / C.FICHA).exists()


def test_run_refuses_outside_the_main_folder(env, capsys):
    assert cli.main(["--data-dir", str(env[1]), "run"], DrillMachine(env[0])) == 2
    assert "carpeta principal" in capsys.readouterr().out
