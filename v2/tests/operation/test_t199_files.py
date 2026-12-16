"""T199 — formato de las migraciones de configuración y lo que está publicado en el repositorio."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from eim.operation import hostconf_files as F
from eim.operation.deploy_manifest import ManifestError

V2 = Path(__file__).resolve().parents[2]
OK = {"task": "T199", "host": "laptop", "summary": "prueba", "env": {"EIM_NURSERY": "1"},
      "restart": ["vigilante"]}


def test_reads_a_migration():
    m = F.parse("0007-cantera", {**OK, "env": {"EIM_NURSERY": "1", "EIM_VIDEO": None},
                                 "tasks": ["opciones"], "remove_tasks": ["dvol"],
                                 "steps": [{"kind": "python", "args": ["-m", "eim.algo"]}]})
    assert (m.id, m.label, m.host) == (7, "0007", "laptop")
    assert m.env == (("EIM_NURSERY", "1"), ("EIM_VIDEO", None))
    assert m.restart == ("vigilante",) and m.steps[0].args == ("-m", "eim.algo")


@pytest.mark.parametrize("name,change,why", [
    ("cantera", {}, "NNNN-nombre"),
    ("0000-cero", {}, "NNNN-nombre"),
    ("0001-x", {"host": "otro"}, "equipo"),
    ("0001-x", {"summary": " "}, "summary"),
    ("0001-x", {"sumary": "errata"}, "desconocidos"),
    ("0001-x", {"env": {"PATH": "C:/x"}}, "EIM_"),
    ("0001-x", {"env": {"EIM_TESTNET_API_KEY": "abc"}}, "clave"),
    ("0001-x", {"env": {"EIM_TELEGRAM_TOKEN": None}}, "clave"),
    ("0001-x", {"env": {"EIM_EXECUTION": "testnet"}}, "lo decide el usuario"),
    ("0001-x", {"env": {"EIM_ALLOWED_HOSTS": "*"}}, "lo decide el usuario"),
    ("0001-x", {"env": {"EIM_NURSERY": 1}}, "texto"),
    ("0001-x", {"env": {"EIM_NURSERY": ""}}, "texto"),
    ("0001-x", {"env": {"EIM_NURSERY": "%PATH%"}}, "texto"),
    ("0001-x", {"restart": ["api"]}, "restart"),
    ("0001-x", {"tasks": ["inventada"]}, "tasks"),
    ("0001-x", {"tasks": ["cantera"]}, "solo de juanpablo-cpu"),
    ("0001-x", {"tasks": ["opciones"], "remove_tasks": ["opciones"]}, "misma tarea"),
    ("0001-x", {"steps": [{"kind": "python", "args": ["-c", "print(1)"]}]}, "steps"),
    ("0001-x", {"env": {}}, "no cambia nada"),
])
def test_rejects_what_does_not_belong(name, change, why):
    with pytest.raises(ManifestError, match=why):
        F.parse(name, {**OK, **change})


def test_a_variable_must_say_who_reads_it():
    with pytest.raises(ManifestError, match="restart"):
        F.parse("0001-x", {k: v for k, v in OK.items() if k != "restart"})


def test_one_bad_file_or_a_repeated_number_is_an_error(tmp_path):
    d = tmp_path / F.DIR
    d.mkdir(parents=True)
    for name in ("0002-b", "0001-a", "0002-c"):
        (d / f"{name}.json").write_text(json.dumps(OK), encoding="utf-8")
    (d / "0003-roto.json").write_text("{", encoding="utf-8")
    migs, bad = F.available(tmp_path)
    assert [m.name for m in migs] == ["0001-a", "0002-b", "0002-c"]
    assert len(bad) == 2 and "0002 ya lo tiene" in bad[0] and "0003-roto" in bad[1]
    assert F.available(tmp_path / "nada") == ([], [])


# --- lo publicado -------------------------------------------------------------------------------
def test_repo_migrations_are_valid_and_their_variables_documented():
    migs, bad = F.available(V2)
    assert not bad and migs
    assert [m.id for m in migs] == list(range(1, len(migs) + 1)), "sin huecos en la numeración"
    doc = (V2 / "docs" / "OPERACION.md").read_text(encoding="utf-8")
    for name in {n for m in migs for n, _ in m.env}:
        assert f"`{name}`" in doc, f"{name} no está en OPERACION.md"


def test_every_catalogued_task_matches_its_script():
    """El nombre, el guion que lanza y los interruptores salen de guiones que existen."""
    for t in F.WIN_TASKS.values():
        text = (V2 / "scripts" / t.script).read_text(encoding="utf-8-sig")
        assert t.name in text, t.id
        assert (V2 / "scripts" / t.runs).is_file(), t.id
        assert t.runs == t.script or t.runs in text, t.id
        for switch in (*t.install, *t.remove):
            assert re.search(rf"\[switch\]\s*\${switch[1:]}\b", text), f"{t.id}: {switch}"
        assert "Register-ScheduledTask" in text and "-Force" in text, f"{t.id}: se puede repetir"


def test_the_launcher_prefers_the_user_value_of_what_a_migration_sets():
    text = (V2 / "scripts" / "servicio_continuo.ps1").read_text(encoding="utf-8-sig")
    assert "operation\\config\\ficha.json" in text and ".managed" in text
    assert text.index(".managed") < text.index("Start-Process")
