"""T203: las comprobaciones de los condicionantes (forma, equipo, fecha) y el plegado a los .md.
Sin red: la API y `python -m` los sustituye un equipo de mentira."""

from __future__ import annotations

import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from eim.operation import conditions as C
from eim.operation import roadmap_fold

PLAN = Path(__file__).resolve().parents[3] / "PLAN"


def ms(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp() * 1000)


class FakeEnv(C.Env):
    """La API responde lo que diga `api` (None = no responde); `python -m` sale con `py_ok`."""

    def __init__(self, root: Path, api: dict | None = None, py_ok: bool = True):
        super().__init__(root)
        self.api, self.py_ok = api or {}, py_ok

    def get(self, path):
        got = self.api.get(path)
        if got is None:
            return None, None, "sin respuesta (simulada)"
        return got[0], got[1], f"HTTP {got[0]}"

    def python(self, args, timeout_s=120):
        return self.py_ok, "rc 0" if self.py_ok else "rc 1"


# --- forma ------------------------------------------------------------------------------------
def test_the_four_forms_parse_and_several_are_joined_with_semicolons():
    got = C.parse('`http /v2/nursery mirror_publish.error == ""` ; archivo reports/x/*.md ; '
                  "cuenta tests/fixtures/*.json >= 40 ; python -m eim.algo check ; http /v2/health")
    assert [c.kind for c in got] == ["http", "archivo", "cuenta", "python", "http"]
    assert (got[0].field, got[0].op, got[0].value) == ("mirror_publish.error", "==", "")
    assert (got[2].op, got[2].value) == (">=", 40)
    assert got[3].args == ("-m", "eim.algo", "check") and got[4].field == ""


@pytest.mark.parametrize("bad", [
    "", "   ", "curl http://x", "http /api/otra", "http /v2/x campo", "http /v2/x n == hola",
    "archivo ../fuera.md", "archivo C:/x.md", "cuenta x/*.json muchos", "python -c 'print(1)'",
    "python -m os",
])
def test_anything_else_is_a_badly_written_check(bad):
    with pytest.raises(C.CheckError):
        C.parse(bad)


def test_comparisons_follow_json_and_order_only_numbers():
    assert C.compare("", "==", "") and C.compare(None, "==", None) and C.compare(3, "!=", 4)
    assert C.compare(41, ">=", 40) and not C.compare(39, ">=", 40)
    assert not C.compare(None, ">", 0) and not C.compare(True, ">", 0)      # ni null ni booleanos
    assert not C.compare("50", ">", 40)


# --- evaluación -------------------------------------------------------------------------------
def rows(*conds: tuple[str, str, str, str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for task, machine, when, check in conds:
        row = {"machine": machine, "text": f"hacer {task}", "when": when}
        if check:
            row.update(check=check, key=f"{task}|{machine}|{check}")
        out.setdefault(task, []).append(row)
    return out


def test_each_condition_is_judged_only_in_its_machine_and_from_its_date(tmp_path):
    env = FakeEnv(tmp_path, {"/v2/x": (200, {"a": {"b": 0}})})
    got = C.evaluate(rows(("T1", "laptop", "ya", "http /v2/x a.b == 0"),
                          ("T2", "juanpablo-cpu", "ya", "http /v2/x a.b == 0"),
                          ("T3", "cualquiera", "2026-12-18", "http /v2/x a.b == 0"),
                          ("T4", "laptop", "ya", ""),
                          ("T5", "laptop", "cuando haya 40", "http /v2/x a.b == 1"),
                          ("T6", "juanpablo-cpu", "ya", "http /v2/x a.b ==")),
                     "laptop", env, ms("2026-12-15T00:00:00"), {})
    assert [(i["task"], i["state"]) for i in got] == [
        ("T1", C.DONE), ("T2", C.ELSEWHERE), ("T3", C.SCHEDULED), ("T4", C.MANUAL),
        ("T5", C.PENDING), ("T6", C.BROKEN)]                 # mal escrita: se ve en los dos
    assert got[0]["new"] and got[0]["detail"] == "a.b = 0" and not got[4]["new"]


def test_a_silent_api_leaves_it_pending_and_all_parts_must_pass(tmp_path):
    env = FakeEnv(tmp_path, {"/v2/y": (200, {"ok": True})})
    got = C.evaluate(rows(("T1", "laptop", "ya", "http /v2/caida"),
                          ("T2", "laptop", "ya", "http /v2/y ok == true ; http /v2/y n > 0"),
                          ("T3", "laptop", "ya", "http /v2/y ok == true ; python -m eim.x")),
                     "laptop", env, ms("2026-12-15T00:00:00"), {})
    assert [i["state"] for i in got] == [C.PENDING, C.PENDING, C.DONE]
    assert "sin respuesta" in got[0]["detail"] and "sin «n»" in got[1]["detail"]


def test_a_file_only_counts_if_it_is_new_since_the_date(tmp_path):
    rep = tmp_path / "reports" / "nursery" / "cantera_2026-12-18.md"
    rep.parent.mkdir(parents=True)
    rep.write_text("x", encoding="utf-8")
    os.utime(rep, (ms("2026-12-10T00:00:00") / 1000,) * 2)          # uno viejo, de antes
    r = rows(("T1", "laptop", "2026-12-18", "archivo reports/nursery/cantera_*.md"))
    now = ms("2026-12-18T02:00:00")
    assert C.evaluate(r, "laptop", FakeEnv(tmp_path), now, {})[0]["state"] == C.PENDING
    os.utime(rep, (ms("2026-12-18T01:30:00") / 1000,) * 2)
    got = C.evaluate(r, "laptop", FakeEnv(tmp_path), now, {})[0]
    assert got["state"] == C.DONE and got["detail"] == "reports/nursery/cantera_2026-12-18.md"


def test_counting_files_and_once_fulfilled_it_stays_fulfilled(tmp_path):
    (tmp_path / "f").mkdir()
    for i in range(3):
        (tmp_path / "f" / f"{i}.json").write_text("{}", encoding="utf-8")
    r = rows(("T1", "laptop", "ya", "cuenta f/*.json >= 3"))
    first = C.evaluate(r, "laptop", FakeEnv(tmp_path), 0, {})[0]
    assert first["state"] == C.DONE and first["detail"] == "3 archivos f/*.json"
    shutil.rmtree(tmp_path / "f")
    done = {first["key"]: C.record(first, "laptop-x", ms("2026-12-15T00:00:00"))}
    again = C.evaluate(r, "laptop", FakeEnv(tmp_path), 0, done)[0]
    assert again["state"] == C.DONE and not again["new"] and "2026-12-15" in again["detail"]


def test_the_real_conditions_file_has_only_well_written_checks():
    """Un error de escritura en CONDICIONANTES.md se ve en el gate, no en rojo en los equipos."""
    from eim.operation.roadmap import load_builder
    B = load_builder(PLAN)
    conds = [c for cs in B.conditions().values() for c in cs]
    checked = [c for c in conds if c.get("check")]
    assert conds and checked
    for c in checked:
        C.parse(c["check"])
        assert c["machine"] in ("laptop", "juanpablo-cpu", *C.ANY), c
    assert len({c["key"] for c in checked}) == len(checked)


# --- plegar -----------------------------------------------------------------------------------
TABLE = ("# Condicionantes\r\n\r\n| Tarea | Equipo | Condicionante | Fecha | Comprobación |\r\n"
         "|---|---|---|---|---|\r\n"
         "| T1 | laptop | Mirar `x` | ya | `archivo a.md` |\r\n"
         "| T2 | laptop | A mano | ya | — |\r\n"
         "| T3 | juanpablo-cpu | Otro | ya | `http /v2/x n > 0` |\r\n")


def _plan(tmp_path: Path) -> Path:
    plan = tmp_path / "PLAN"
    plan.mkdir()
    shutil.copy(PLAN / "build_roadmap.py", plan)
    (plan / "CONDICIONANTES.md").write_bytes(TABLE.encode("utf-8"))
    (plan / "BITACORA.md").write_bytes("# Bitácora\r\n\r\n## antes\r\n- algo\r\n".encode())
    return plan


def test_fold_removes_fulfilled_rows_and_writes_their_logbook_entry(tmp_path):
    plan = _plan(tmp_path)
    hidden = {"T1|laptop|archivo a.md": {"at": "2026-12-15T01:00:00Z", "by": "laptop-x",
                                         "detail": "a.md"},
              "T3|juanpablo-cpu|http /v2/x n > 0": {"at": "2026-12-16T01:00:00Z",
                                                    "by": "juanpablo-cpu", "detail": "n = 2"}}
    gone = roadmap_fold.fold(plan, hidden, "laptop-x", "2026-12-16")
    assert [g["task"] for g in gone] == ["T1", "T3"]
    table = (plan / "CONDICIONANTES.md").read_bytes().decode()
    assert "| T2 |" in table and "| T1 |" not in table and "| T3 |" not in table
    assert table.count("\r\n") == table.count("\n")                        # sin mezclar finales
    log = (plan / "BITACORA.md").read_bytes().decode()
    assert log.startswith("# Bitácora\r\n\r\n## antes\r\n- algo\r\n\r\n## 2026-12-16 · laptop-x")
    assert ("**T1** (laptop): Mirar x. Comprobado el 2026-12-15T01:00:00Z en `laptop-x`: a.md."
            in log)
    assert "**T3** (juanpablo-cpu)" in log and log.count("\n") == log.count("\r\n")
    assert roadmap_fold.fold(plan, hidden, "laptop-x", "2026-12-17") == []   # ya no hay nada


def test_fold_refuses_on_main_and_says_when_there_is_nothing(tmp_path, monkeypatch):
    plan = _plan(tmp_path)
    v2 = tmp_path / "v2"
    (v2 / "data").mkdir(parents=True)
    monkeypatch.setattr(roadmap_fold, "principal_data", lambda v: v / "data")
    monkeypatch.setattr(roadmap_fold, "branch", lambda v: "main")
    rc, text = roadmap_fold.run(v2, "2026-12-16", "laptop-x")
    assert rc == 1 and "nunca en main" in text
    monkeypatch.setattr(roadmap_fold, "branch", lambda v: "claude/x")
    assert roadmap_fold.run(v2, "2026-12-16", "laptop-x") == (
        0, "nada que plegar: ningún condicionante de CONDICIONANTES.md está cumplido")
    C.save(v2 / "data", {}, {"T1|laptop|archivo a.md": {"at": "x", "by": "y"}}, 0, [])
    rc, text = roadmap_fold.run(v2, "2026-12-16", "laptop-x")
    assert rc == 0 and text.startswith("1 plegado(s): T1") and "| T1 |" not in (
        plan / "CONDICIONANTES.md").read_text(encoding="utf-8")
