"""T205: orquestador y vigía de la automatización. Registro, juicio con fallos simulados, respuesta
acotada, latido en el mapa, estado para el icono y espejo entre equipos (remoto = repo vacío)."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation.orch_cli import drill_items
from eim.operation.orch_registry import REGISTRY, Entry, Probe, Trigger, problems

V2 = Path(__file__).resolve().parents[2]


def ms(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp() * 1000)


NOW = ms("2026-12-03T12:00:00")


def iso(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def entry(id: str, *, log: str = "", effect: Probe | None = None, **kw) -> Entry:
    trig = kw.pop("trigger", Trigger("interval", every_s=3600, grace_s=600))
    return Entry(id, id.replace("_", " "), "T205", kw.pop("host", "todos"), trig,
                 Probe("log", log) if log else Probe("journal"), effect, check="prueba", **kw)


@pytest.fixture()
def rig(tmp_path):
    root = tmp_path / "v2"
    (root / "data" / "operation" / "logs").mkdir(parents=True)

    def write(rel: str, text: str) -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def run(entries, now=NOW, act=False, launcher=None, first=0):
        orc._write_json(root / "data" / orc.SEEN, {e.id: first for e in entries})
        kw = {"launcher": launcher} if launcher else {}
        return orc.evaluate(root / "data", root, "laptop", now, tuple(entries), act, **kw)
    return root, write, run


def by_id(state: dict) -> dict:
    return {i["id"]: i for i in state["items"]}


# --- registro ---------------------------------------------------------------------------------
def test_registry_is_consistent_and_covers_today_and_phase_32():
    assert problems() == []
    ids = {e.id for e in REGISTRY}
    today = {"sync_main", "copia_externa", "cantera_informe", "retencion_lideres",
             "fase2_fecha", "libro_central_fecha", "vigia_calibracion", "vigia_asimetria",
             "vigia_direccion"}
    assert today <= ids
    # Retiradas al quitarse su tarea programada: con la fila activa darían «no corrió» en falso.
    assert not {"ab_m8_semanal"} & ids                       # T135, cerrada el 2026-12-09
    # T197, T198 y T201–T203 ya están construidas (activas); el resto de la fase 32, planeado.
    planned = {e.task for e in REGISTRY if e.state == "planeado"}
    assert {"T199", "T200", "T204"} <= planned
    built = {e.task for e in REGISTRY if e.state == "activo"}
    assert {"T197", "T198", "T201", "T202", "T203"} <= built
    assert all(e.check for e in REGISTRY)
    assert {e.host for e in REGISTRY} <= {"laptop", "juanpablo-cpu", "todos"}


def test_options_collector_is_judged_on_the_laptop_that_runs_it(tmp_path):
    """T213 instaló su tarea solo en la portátil: en `juanpablo-cpu`, sin tomas ni registro, la
    fila daba «no corrió a su hora» cada hora (2026-12-12). Allí es de otro equipo; en la
    portátil se exige y, con su toma de la hora, queda en verde."""
    [opc] = [e for e in REGISTRY if e.id == "opciones"]
    assert opc.host == "laptop"
    root = tmp_path / "v2"
    data = root / "data"
    (data / "operation" / "logs").mkdir(parents=True)
    orc._write_json(data / orc.SEEN, {"opciones": 0})
    cpu = by_id(orc.evaluate(data, root, "juanpablo-cpu", NOW, (opc,)))["opciones"]
    assert (cpu["level"], cpu["reason"]) == ("gris", "otro_equipo")
    laptop = by_id(orc.evaluate(data, root, "laptop-i6pf9ovp-ab12c3", NOW, (opc,)))["opciones"]
    assert (laptop["level"], laptop["reason"]) == ("aviso", "no_corrio")    # sí se vigila
    (data / "operation" / "logs" / "opciones.log").write_text(
        f"{iso(NOW - 600_000)} bien: BTC filas=956\n", encoding="utf-8")
    snap = data / "options" / "BTC" / "2026-12-03" / "11.jsonl.gz"
    snap.parent.mkdir(parents=True)
    snap.write_bytes(b"x")
    os.utime(snap, (NOW / 1000 - 600, NOW / 1000 - 600))
    laptop = by_id(orc.evaluate(data, root, "laptop-i6pf9ovp-ab12c3", NOW, (opc,)))["opciones"]
    assert (laptop["level"], laptop["reason"]) == ("verde", "ok")


def test_registry_is_written_as_json(tmp_path, monkeypatch):
    monkeypatch.setattr(orc, "beat", lambda st: None)
    orc.tick(tmp_path / "data", tmp_path, machine="laptop", now_ms=NOW, emit=False)
    reg = json.loads((tmp_path / "data" / orc.REGISTRY_FILE).read_text(encoding="utf-8"))
    assert len(reg["entries"]) == len(REGISTRY)
    keys = {"trigger", "beat", "retries", "rollback", "host", "trigger_text"}
    assert keys <= set(reg["entries"][0])


# --- horario ----------------------------------------------------------------------------------
def test_required_since_by_trigger_kind():
    daily = Trigger("daily", at="01:30", grace_s=7200)
    assert orc.required_since(daily, ms("2026-12-03T04:00:00")) == ms("2026-12-03T01:30:00")
    assert orc.required_since(daily, ms("2026-12-03T02:00:00")) == ms("2026-12-02T01:30:00")
    weekly = Trigger("weekly", weekday=0, at="02:30", grace_s=3600)      # 2026-11-30 es lunes
    assert orc.required_since(weekly, NOW) == ms("2026-11-30T02:30:00")
    date = Trigger("date", date="2026-12-29T14:00:00Z", grace_s=3600)
    assert orc.required_since(date, NOW) is None
    assert orc.required_since(date, ms("2026-12-29T16:00:00")) == ms("2026-12-29T14:00:00")
    assert orc.required_since(Trigger("event", event="x"), NOW) is None
    assert orc.required_since(Trigger("interval", every_s=300, grace_s=60), NOW) == NOW - 360_000


# --- juicio con fallos simulados ---------------------------------------------------------------
def test_missed_failed_and_no_effect_are_warnings_and_the_map_turns_amber(rig, monkeypatch):
    root, write, run = rig
    write("logs/missed.log", f"{iso(NOW - 3 * 3600_000)} bien: hace tres horas\n")
    write("logs/failed.log", f"{iso(NOW - 600_000)} FALLO: sin red\n")
    write("logs/noeff.log", f"{iso(NOW - 600_000)} bien: escribió… o eso dice\n")
    write("logs/good.log", f"{iso(NOW - 600_000)} bien: todo en orden\n")
    write("out/good.json", "{}")
    es = [entry("missed", log="logs/missed.log"),
          entry("failed", log="logs/failed.log", retries=1, command=("x",)),
          entry("noeff", log="logs/noeff.log", effect=Probe("newest", "out/noeff.json", 7200)),
          entry("good", log="logs/good.log", effect=Probe("newest", "out/good.json", 7200))]
    st = run(es)
    got = by_id(st)
    assert got["missed"]["reason"] == "no_corrio" and got["missed"]["level"] == "aviso"
    # sin EIM_ORCH_ACT no reintenta: rojo
    assert got["failed"]["reason"] == "fallo" and got["failed"]["level"] == "rojo"
    assert got["noeff"]["reason"] == "sin_efecto" and got["noeff"]["level"] == "aviso"
    assert got["good"]["level"] == "verde"
    assert st["level"] == "rojo" and st["counts"]["aviso"] == 2 and st["actions"] == []
    seen: list = []
    from eim.observability import hooks_service
    monkeypatch.setattr(hooks_service, "beat", lambda cid, **kw: seen.append((cid, kw)))
    orc.beat(st)
    cid, kw = seen[0]
    assert cid == orc.COMPONENT and kw["status"] == "error"
    assert kw["detail"]["automatismos"]["missed"] == "aviso"
    assert "no corrió a su hora" in kw["detail"]["state"]


def test_drill_raises_the_three_cases_with_the_real_code():
    got = {i["reason"] for i in drill_items("laptop", NOW)}
    assert got == {"no_corrio", "fallo", "sin_efecto"}


def test_journal_only_entries_are_not_demanded_before_they_were_registered(rig):
    root, write, run = rig
    daily = Trigger("daily", at="01:30", grace_s=3600)
    es = [entry("nuevo", trigger=daily)]
    assert by_id(run(es, first=NOW - 60_000))["nuevo"]["reason"] == "pendiente"
    assert by_id(run(es, first=0))["nuevo"]["reason"] == "no_corrio"


def test_a_log_with_history_is_demanded_even_right_after_registering(rig):
    """El escáner de la portátil, parado desde el 30-nov: «no corrió», no «sin efecto»."""
    root, write, run = rig
    write("logs/esc.log", f"{iso(NOW - 3 * 86_400_000)} bien: ok\n")
    es = [entry("esc", log="logs/esc.log", trigger=Trigger("daily", at="00:45", grace_s=8 * 3600),
                effect=Probe("newest", "out/view.json", 30 * 3600))]
    assert by_id(run(es, first=NOW - 60_000))["esc"]["reason"] == "no_corrio"


def test_other_host_planned_and_past_dates_stay_grey(rig):
    root, write, run = rig
    es = [entry("ajeno", host="juanpablo-cpu"), entry("plan", state="planeado"),
          entry("fecha", trigger=Trigger("date", date="2026-11-28T00:00:00Z", grace_s=3600))]
    got = by_id(run(es, first=NOW))
    assert [got[k]["level"] for k in ("ajeno", "plan", "fecha")] == ["gris"] * 3
    assert got["fecha"]["reason"] == "previo"


def test_start_without_end_is_running_then_hung(rig):
    root, write, run = rig
    data = root / "data"
    J.mark(data, "largo", "start", at_ms=NOW - 600_000)
    es = [entry("largo", timeout_s=3600)]
    assert by_id(run(es))["largo"]["reason"] == "en_curso"
    assert by_id(run(es, now=NOW + 2 * 3600_000))["largo"]["reason"] == "colgado"


def test_journal_marks_and_log_conventions(tmp_path):
    with J.journal_run(tmp_path, "a"):
        pass
    with pytest.raises(RuntimeError), J.journal_run(tmp_path, "b"):
        raise RuntimeError("boom")
    marks = J.read_marks(tmp_path)
    assert J.from_marks(marks["a"]).ok and not J.from_marks(marks["b"]).ok
    assert "boom" in J.from_marks(marks["b"]).text
    (tmp_path / "x.log").write_text("=== 2026 ===\nsalida 1\n", encoding="utf-8")
    assert not J.probe("log", tmp_path, "x.log").ok
    (tmp_path / "y.log").write_text("﻿2026-12-03T01:00:00Z bien: 3 filas, 0 errores\n",
                                    encoding="utf-8")
    y = J.probe("log", tmp_path, "y.log")
    assert y.ok and y.at_ms == ms("2026-12-03T01:00:00")
    (tmp_path / "s.json").write_text('{"at": "2026-12-03T11:58:00Z", "status": "error"}',
                                     encoding="utf-8")
    assert not J.probe("json_at", tmp_path, "s.json").ok


# --- respuesta --------------------------------------------------------------------------------
def test_bounded_retry_then_red_only_when_acting(rig):
    root, write, run = rig
    write("logs/f.log", f"{iso(NOW - 600_000)} FALLO: sin red\n")
    calls: list = []
    es = [entry("f", log="logs/f.log", retries=1, command=("cmd",))]
    st = run(es, act=True, launcher=lambda e, cmd, r: calls.append((e.id, cmd)) or True)
    assert calls == [("f", ("cmd",))] and st["actions"] == [{"id": "f", "action": "retry"}]
    assert by_id(st)["f"]["level"] == "aviso"                 # aún le quedaba un reintento
    st2 = run(es, act=True, launcher=lambda e, cmd, r: calls.append((e.id, cmd)) or True)
    assert len(calls) == 1 and by_id(st2)["f"]["level"] == "rojo"     # agotado: rojo y quieto


def test_rollback_once_after_retries_one_heavy_at_a_time_and_dependencies(rig):
    root, write, run = rig
    for n in ("a", "b", "c"):
        write(f"logs/{n}.log", f"{iso(NOW - 600_000)} FALLO: x\n")
    J.mark(root / "data", "busy", "start", at_ms=NOW - 60_000)
    calls: list = []
    es = [entry("a", log="logs/a.log", rollback_command=("undo",)),
          entry("b", log="logs/b.log", retries=1, command=("b",), heavy=True),
          entry("c", log="logs/c.log", retries=1, command=("c",), after=("a",)),
          entry("busy", heavy=True)]
    st = run(es, act=True, launcher=lambda e, cmd, r: calls.append(cmd) or True)
    assert calls == [("undo",)]
    got = by_id(st)
    assert got["b"]["held"] == "otro movimiento pesado en curso"
    assert got["c"]["held"] == "espera a a"
    run(es, act=True, launcher=lambda e, cmd, r: calls.append(cmd) or True)
    assert calls == [("undo",)]                                # la vuelta atrás, una sola vez


def test_restarting_moves_respect_the_t31_brake(rig):
    root, write, run = rig
    write("logs/r.log", f"{iso(ms('2026-11-20T00:00:00'))} FALLO: x\n")
    es = [entry("r", log="logs/r.log", retries=1, command=("r",), restarts=True)]
    calls: list = []
    st = run(es, now=ms("2026-11-20T01:00:00"), act=True,
             launcher=lambda e, c, r: calls.append(c) or True)
    assert calls == [] and by_id(st)["r"]["held"].startswith("freno de T31")


def test_not_acting_by_default_and_the_role_of_each_machine():
    assert not orc.acting({}) and orc.acting({"EIM_ORCH_ACT": "1"})
    assert orc.role_of("laptop-i6pf9ovp-ab12c3", {}) == "laptop"
    assert orc.role_of("juanpablo-cpu", {}) == "juanpablo-cpu"
    assert orc.role_of("otro", {"EIM_ORCH_HOST": "juanpablo-cpu"}) == "juanpablo-cpu"


# --- icono, API y espejo ----------------------------------------------------------------------
def test_state_for_the_tray_and_the_watcher_of_the_watcher(tmp_path):
    from eim.api.orchestrator import orchestrator_status
    data = tmp_path / "data"
    assert orchestrator_status(data, NOW)["alive"] is False          # nunca latió
    orc.tick(data, tmp_path, machine="laptop", now_ms=NOW, emit=False)
    st = orchestrator_status(data, NOW + 60_000)
    assert st["alive"] and st["state"]["machine"] == "laptop"
    assert orchestrator_status(data, NOW + (orc.STALE_S + 60) * 1000)["alive"] is False


def test_tray_launches_the_pass_and_warns_when_it_stops():
    ps = (V2 / "scripts" / "icono_bandeja.ps1").read_text(encoding="utf-8-sig")
    assert '"eim.operation.orchestrator", "tick", "--publish"' in ps
    assert "orchestrator\\state.json" in ps and "dejo de latir" in ps and "OrqAvisos" in ps


def test_both_machines_see_each_other_through_the_mirror(tmp_path):
    from eim.operation.orch_mirror import sync
    remote = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    env = {"EIM_ORCH_MIRROR_URL": remote.as_uri()}
    a = orc.tick(tmp_path / "a", tmp_path, machine="laptop", now_ms=NOW, emit=False)
    b = orc.tick(tmp_path / "b", tmp_path, machine="juanpablo-cpu", now_ms=NOW, emit=False)
    assert sync(tmp_path / "a", a, NOW, env)["mirror"]["error"] == ""
    got_b = sync(tmp_path / "b", b, NOW, env)
    assert got_b["mirror"]["error"] == "" and got_b["peers"]["laptop"]["machine"] == "laptop"
    got_a = sync(tmp_path / "a", a, NOW + 1000, env)                  # aún no toca: 15 min
    assert "juanpablo-cpu" not in got_a["peers"]
    got_a = sync(tmp_path / "a", a, NOW + 1000, env, force=True)
    assert got_a["peers"]["juanpablo-cpu"]["mirror"]["machine"] == "juanpablo-cpu"
    assert sync(tmp_path / "a", a, NOW, {"EIM_ORCH_MIRROR": "0"}) == got_a
