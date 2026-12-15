"""T203: la hoja de ruta viva se rehace sola desde STATUS.md y un condicionante con comprobación
sale solo del Vigía al cumplirse. Cada prueba arma un repo de mentira (PLAN/ + v2/data/)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from eim.operation import conditions as C
from eim.operation import orch_journal as J
from eim.operation import orchestrator as orc
from eim.operation import roadmap as R
from eim.operation import roadmap_cli
from eim.operation.orch_registry import BY_ID, problems

V2 = Path(__file__).resolve().parents[2]
ROW = BY_ID[R.ENTRY_ID]
STATUS = ("| Tarea | Título | Dep. | Estado | Notas |\n|---|---|---|---|---|\n"
          "| T01 | Primera | — | ☑ | hecha |\n| T02 | Segunda | T01 | ◐ | |\n")
MASTER = ("# Plan\n## Fases y orden\n| Fase | Tareas | Resultado |\n|---|---|---|\n"
          "| 0 Base | T01 | B |\n")
COND = ("| Tarea | Equipo | Condicionante | Fecha | Comprobación |\n|---|---|---|---|---|\n"
        "| T02 | laptop | Dejar la marca | ya | `archivo marca.txt` |\n"
        "| T02 | juanpablo-cpu | Allí | ya | `http /v2/alli ok == true` |\n"
        "| T02 | laptop | A mano | ya | — |\n")
HERE = "T02|laptop|archivo marca.txt"
THERE = "T02|juanpablo-cpu|http /v2/alli ok == true"


@pytest.fixture()
def rig(tmp_path):
    plan = tmp_path / "PLAN"
    plan.mkdir()
    shutil.copy(V2.parent / "PLAN" / "build_roadmap.py", plan)
    for name, text in (("STATUS.md", STATUS), ("00_MASTER.md", MASTER), ("CONDICIONANTES.md", COND),
                       ("roadmap.html", "<html></html>")):
        (plan / name).write_text(text, encoding="utf-8")
    for tid in ("T01", "T02"):
        (plan / f"{tid}.md").write_text(f"# {tid}\nFase 0 · Depende: — · Esfuerzo: bajo\n",
                                        encoding="utf-8")
    (tmp_path / "v2" / "data").mkdir(parents=True)
    return tmp_path / "v2"


def go(v2: Path, machine="laptop-x", now=None, **kw) -> dict:
    return R.run(v2, v2 / "data", machine, now or J.now_ms(), C.Env(v2), emit=False, **kw)


def live(v2: Path) -> dict:
    text = (v2 / "data" / R.LIVE / "status.js").read_text(encoding="utf-8")
    tasks = json.loads(text.split("=", 1)[1].rstrip().removesuffix(";"))["tasks"]
    return {t["id"]: t for t in tasks}


def texts(t: dict, field="where") -> list[str]:
    return [c["text"] for c in t.get(field) or []]


# --- el criterio: un condicionante con comprobación desaparece solo del Vigía -----------------
def test_a_condition_with_its_check_leaves_the_vigia_by_itself(rig):
    plan_before = {p.name: p.read_bytes() for p in (rig.parent / "PLAN").iterdir()}
    first = go(rig)
    assert (first["status"], first["changed"]) == ("ok", True)
    assert texts(live(rig)["T02"]) == ["Dejar la marca", "Allí", "A mano"]
    (rig / "marca.txt").write_text("hecho", encoding="utf-8")
    doc = go(rig)
    assert doc["status"] == "ok" and "T02 cumplido solo (marca.txt)" in doc["message"]
    t02 = live(rig)["T02"]
    assert texts(t02) == ["Allí", "A mano"] and texts(t02, "done_where") == ["Dejar la marca"]
    assert t02["done_where"][0]["by"] == "laptop-x" and t02["done_where"][0]["at"].endswith("Z")
    assert list(C.local_fulfilled(rig / "data")) == [HERE]
    assert [r["task"] for r in C.read_log(rig / "data")] == ["T02"]          # su bitácora
    (rig / "marca.txt").unlink()                                 # cumplido es para siempre
    assert "cumplido solo" not in go(rig)["message"]
    assert texts(live(rig)["T02"]) == ["Allí", "A mano"]
    assert len(C.read_log(rig / "data")) == 1
    assert {p.name: p.read_bytes() for p in (rig.parent / "PLAN").iterdir()} == plan_before


def test_what_the_other_machine_checked_also_leaves_here(rig):
    peers = rig / "data" / C.PEERS
    peers.parent.mkdir(parents=True)
    peers.write_text(json.dumps({"peers": {"juanpablo-cpu": {"conditions": {THERE: {
        "at": "2026-12-15T01:00:00Z", "by": "juanpablo-cpu", "detail": "ok = true"}}}}}),
        encoding="utf-8")
    doc = go(rig)
    assert doc["status"] == "ok" and "2 condicionantes se comprueban solos, 1 cumplidos" in (
        doc["message"])
    t02 = live(rig)["T02"]
    assert texts(t02) == ["Dejar la marca", "A mano"]
    assert t02["done_where"][0]["by"] == "juanpablo-cpu"
    assert C.local_fulfilled(rig / "data") == {}                 # no se lo apropia: no lo publica


def test_the_live_roadmap_follows_status_md_even_with_a_stale_status_js(rig):
    stale = 'window.EIM_STATUS = {"tasks": [], "phases": []};'
    (rig.parent / "PLAN" / "status.js").write_text(stale, encoding="utf-8")
    doc = go(rig)
    assert doc["postcheck"].startswith("2 tareas como en STATUS.md")
    assert {k: t["state"] for k, t in live(rig).items()} == {"T01": "done", "T02": "progress"}
    assert go(rig)["changed"] is False                           # sin cambios no reescribe
    counts = {"task": 3, "expires": {}, "untagged": 0, "archived": 1}        # T220: el recuento
    builder = R.load_builder(rig.parent / "PLAN")                            # de BACKLOG viaja
    builder.backlog = lambda: (counts, [])
    assert go(rig, builder=builder)["changed"] and not go(rig, builder=builder)["changed"]
    text = (rig / "data" / R.LIVE / "status.js").read_text(encoding="utf-8")
    assert json.loads(text.split("=", 1)[1].rstrip().removesuffix(";"))["backlog"] == counts


def test_the_post_check_fails_if_what_is_live_is_not_the_plan(rig, monkeypatch):
    go(rig)
    monkeypatch.setattr(R, "publish_live", lambda B, live, hidden: (False, 2))  # no escribe
    status = rig.parent / "PLAN" / "STATUS.md"
    status.write_text(STATUS.replace("| ◐ |", "| ☑ |"), encoding="utf-8")
    doc = go(rig)
    assert doc["status"] == "error" and "no coincide con STATUS.md" in doc["message"]
    assert "T02: progress ≠ done" in doc["message"]


def test_a_plan_that_cannot_be_rebuilt_fails_and_keeps_the_last_good_one(rig):
    go(rig)
    before = (rig / "data" / R.LIVE / "status.js").read_bytes()
    (rig.parent / "PLAN" / "T02.md").unlink()
    doc = go(rig)
    assert doc["status"] == "error" and "T02 no declaran fase" in doc["message"]
    assert (rig / "data" / R.LIVE / "status.js").read_bytes() == before


def test_a_badly_written_check_is_red_but_the_roadmap_still_publishes(rig):
    cond = rig.parent / "PLAN" / "CONDICIONANTES.md"
    cond.write_text(COND.replace("archivo marca.txt", "archivo ../marca.txt"), encoding="utf-8")
    doc = go(rig)
    assert doc["status"] == "error" and doc["published"]
    assert doc["message"].startswith("comprobación mal escrita en T02")


def test_a_checkout_behind_main_does_not_publish(rig):
    B = R.load_builder(rig.parent / "PLAN")
    B.behind_main = lambda: True
    doc = go(rig, builder=B)
    assert doc["status"] == "aviso" and not doc["published"]
    assert "NO publicada" in doc["message"] and not (rig / "data" / R.LIVE).exists()


@pytest.mark.parametrize(("status", "beat"), [("ok", "ok"), ("aviso", "degraded"),
                                              ("error", "error")])
def test_the_map_shows_how_the_pass_went(monkeypatch, status, beat):
    from eim.observability import hooks_service
    seen: list = []
    monkeypatch.setattr(hooks_service, "beat", lambda cid, **kw: seen.append((cid, kw["status"])))
    R.beat({"status": status, "message": "x"})
    assert seen == [(R.COMPONENT, beat)]


# --- orquestador ------------------------------------------------------------------------------
def test_its_row_is_active_in_both_machines_and_judged_by_its_result(rig):
    assert (ROW.state, ROW.host, ROW.task, ROW.beat.path) == (
        "activo", "todos", "T203", "data/operation/roadmap.json")
    assert ROW.command[1:] == ("-m", "eim.operation.roadmap", "run") and problems() == []
    data = rig / "data"
    go(rig)
    assert orc.evaluate(data, rig, "laptop-x", J.now_ms(), (ROW,))["items"][0]["level"] == "verde"
    (rig.parent / "PLAN" / "T02.md").unlink()
    go(rig)
    it = orc.evaluate(data, rig, "laptop-x", J.now_ms(), (ROW,))["items"][0]
    assert (it["level"], it["reason"]) == ("rojo", "fallo") and "FALLO" in it["last_text"]
    launched: list = []
    st = orc.evaluate(data, rig, "laptop-x", J.now_ms(), (ROW,), act=True,
                      launcher=lambda e, cmd, root: launched.append(cmd) or True)
    assert st["actions"] == [{"id": ROW.id, "action": "retry"}] and len(launched) == 1
    st = orc.evaluate(data, rig, "laptop-x", J.now_ms(), (ROW,), act=True,
                      launcher=lambda e, cmd, root: launched.append(cmd) or True)
    assert st["items"][0]["level"] == "rojo" and len(launched) == 1          # un reintento, no más
    late = J.now_ms() + 40 * 60_000                                           # el icono se paró
    assert orc.evaluate(data, rig, "laptop-x", late, (ROW,))["items"][0]["reason"] == "no_corrio"


def test_the_drill_turns_the_map_red_until_the_next_tick(rig, monkeypatch):
    beats: list = []
    monkeypatch.setattr(orc, "beat", beats.append)
    data = rig / "data"
    assert not roadmap_cli.drill(data, V2.parent / "PLAN")["shown"]       # aún sin pasada
    orc.tick(data, rig, machine="laptop-x", entries=(ROW,), emit=False)
    got = roadmap_cli.drill(data, V2.parent / "PLAN")
    assert (got["shown"], got["level"], got["reason"]) == (True, "rojo", "fallo")
    assert beats[-1]["level"] == "rojo" and beats[-1]["drill"]
    assert not (data / R.RESULT).exists() and not (data / R.LIVE).exists()   # nada en lo real
    st = orc.tick(data, rig, machine="laptop-x", entries=(ROW,), emit=False)
    assert "simulacro_hoja_ruta" not in {i["id"] for i in st["items"]}


def test_both_machines_share_what_they_checked_through_the_mirror(tmp_path):
    from eim.operation.orch_mirror import sync
    remote = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    env = {"EIM_ORCH_MIRROR_URL": remote.as_uri()}
    now = J.now_ms()
    a = orc.tick(tmp_path / "a", tmp_path, machine="laptop", now_ms=now, emit=False)
    b = orc.tick(tmp_path / "b", tmp_path, machine="juanpablo-cpu", now_ms=now, emit=False)
    rec = {"task": "T02", "at": "2026-12-15T01:00:00Z", "by": "juanpablo-cpu"}
    C.save(tmp_path / "b", {THERE: rec}, {THERE: rec}, now, [rec])
    assert sync(tmp_path / "b", b, now, env)["mirror"]["error"] == ""
    assert sync(tmp_path / "a", a, now, env, force=True)["mirror"]["error"] == ""
    assert C.peers_fulfilled(tmp_path / "a") == {THERE: rec}
    assert C.peers_fulfilled(tmp_path / "b") == {}                    # la portátil no tenía nada


# --- quién la lanza ---------------------------------------------------------------------------
def test_each_sync_round_rebuilds_the_roadmap_before_deploying():
    ps = (V2 / "scripts" / "sincronizar_main.ps1").read_text(encoding="utf-8-sig")
    assert "-m eim.operation.roadmap run" in ps and "'^\\[publicada\\]'" in ps
    assert ps.rindex("$hr = Publicar-HojaDeRuta") < ps.index("Desplegar $antes")
    assert ps.index("$hr = Publicar-HojaDeRuta") < ps.index('$dep = Desplegar ""')
