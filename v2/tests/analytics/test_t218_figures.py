"""T218: el inventario de las cifras que cierran decisiones: formato, §0 de la skill e índice.

El 2026-11-26 se comprobó que el −0,180 % de T212 §5 era un artefacto que llevaba tres días como
doctrina en la skill, y que ninguna de las cifras de §0 llevaba el comando que la reproduce. Estas
pruebas fijan que el inventario está completo, que §0 dice lo mismo que él (y marca lo que no se
puede citar) y que `PLAN/CIFRAS.md` está generado del inventario de hoy.
"""

import copy
from pathlib import Path

import pytest

from eim.analytics.figures import (
    ARTIFACT,
    INDEX,
    INVENTORY,
    NO_SOURCE,
    REDERIVABLE,
    STATUSES,
    UNCITABLE,
)
from eim.analytics.figures import inventory as I
from eim.analytics.figures import render as RD

SKILL = Path(__file__).resolve().parents[3] / ".claude" / "skills" / "eim-auditoria" / "SKILL.md"


@pytest.fixture(scope="module")
def inv():
    return I.load(INVENTORY)


def test_the_real_inventory_is_complete(inv):
    """Cada cifra con valor, unidad, fecha, commit real, comando, datos, equipo y nulidad."""
    from eim.analytics.nulls.registry import REGISTRY

    assert I.problems(inv, null_ids=[m.id for m in REGISTRY]) == []
    assert {f["status"] for f in I.figures(inv)} <= set(STATUSES)


def test_every_decision_of_section0_is_in_the_inventory_and_marked(inv):
    """§0 de la skill y el inventario dicen lo mismo, y lo no citable sale marcado así."""
    skill = SKILL.read_text(encoding="utf-8")
    assert RD.section0_problems(skill, inv) == []
    assert len(RD.section0_rows(skill)) == len(I.decisions(inv)) >= 12


def test_the_index_is_generated_from_todays_inventory(inv):
    """`PLAN/CIFRAS.md` no se edita a mano: `python -m eim.analytics.figures render`."""
    assert INDEX.read_text(encoding="utf-8").replace("\r\n", "\n") == RD.markdown(inv)


def test_t212_section5_is_sanitised(inv):
    """La versión mala, marcada como artefacto con su fecha y sus enlaces; la buena, re-derivable
    y con su nulidad de T216."""
    figs = I.by_id(inv)
    bad = figs["t212_signo_rapida_tramos"]
    assert bad["status"] == ARTIFACT and bad["value"] == -0.180
    assert bad["artifact"]["detected"] == "2026-11-26"
    assert any("T215" in x for x in bad["artifact"]["links"])
    assert any("T216" in x for x in bad["artifact"]["links"])
    good = figs[bad["artifact"]["superseded_by"]]
    assert good["status"] == REDERIVABLE and good["null"]["t216"] == "t215_signo_puerta"
    assert good["recipe"]["kind"] == "gate_sign" and good["value"] == 0.220
    for fid in ("t212_signo_lenta_1h_tramos", "t212_signo_lenta_4h_tramos"):
        assert figs[fid]["status"] == ARTIFACT and not I.citable(figs[fid])


def test_uncitable_figures_cannot_be_cited():
    assert set(UNCITABLE) == {NO_SOURCE, ARTIFACT}
    assert not I.citable({"status": NO_SOURCE}) and I.citable({"status": REDERIVABLE})


def _mini() -> dict:
    """Un inventario mínimo y correcto, para romperlo de una en una."""
    f = {"id": "x_cifra", "decisions": ["d_x"], "task": "T1", "label": "una cifra",
         "value": 3, "unit": "cosas", "date": "2026-11-01", "commit": "abc1234",
         "command": "python -m algo", "data": "el disco", "machine": "cualquiera",
         "null": {"t216": None, "how": "no aplica: recuento"}, "status": "con_coste",
         "cost": "un banco", "source": "PLAN/T1.md", "tolerance": 0,
         "recipe": {"kind": "report", "path": "reports/x.json", "pointer": "n"}}
    d = {"id": "d_x", "topic": "Tema", "decision": "se decidió", "task": "T1",
         "held_by": "◆ del usuario", "where": "T1"}
    return {"decisions": [d], "figures": [f]}


def test_a_complete_mini_inventory_has_no_problems():
    assert I.problems(_mini()) == []


@pytest.mark.parametrize("breaks, expect", [
    (lambda f: f.pop("command"), "falta `command`"),
    (lambda f: f.update(commit="main@2026-11-26T03:00:00Z"), "hash de git"),
    (lambda f: f.update(status="inventado"), "desconocido"),
    (lambda f: f.update(decisions=["d_otra"]), "decisión desconocida"),
    (lambda f: f.update(null={"how": "x"}), "`null` debe decir"),
    (lambda f: f.update(date="26-11-2026"), "AAAA-MM-DD"),
    (lambda f: f.pop("cost"), "sin `cost`"),
    (lambda f: f.update(status="rederivable"), "releer un informe no es re-derivar"),
    (lambda f: f.update(machine="otro-pc"), "`machine`"),
    (lambda f: f.update(recipe={"kind": "magia"}), "tipo desconocido"),
])
def test_problems_catches_each_missing_piece(breaks, expect):
    inv = _mini()
    breaks(inv["figures"][0])
    assert any(expect in p for p in I.problems(inv)), I.problems(inv)


def test_pending_commits_are_only_allowed_before_applying():
    inv = _mini()
    inv["figures"][0]["commit"] = "git:v2/eim/x.py"
    assert I.problems(inv) and I.problems(inv, allow_pending=True) == []


def test_an_artifact_needs_its_date_links_and_a_citable_good_version():
    inv = _mini()
    art = copy.deepcopy(inv["figures"][0]) | {"id": "x_mala", "status": ARTIFACT,
                                               "command": "", "artifact": {}}
    inv["figures"].append(art)
    got = " ".join(I.problems(inv))
    assert "fecha de detección" in got and "enlaces" in got and "superseded_by" in got
    art["artifact"] = {"detected": "2026-11-26", "links": ["T215"], "superseded_by": "x_cifra"}
    assert I.problems(inv) == []
    inv["figures"][0]["status"] = NO_SOURCE
    assert any("tampoco es citable" in p for p in I.problems(inv))


def test_unknown_null_ids_are_caught():
    inv = _mini()
    inv["figures"][0]["null"]["t216"] = "no_existe"
    assert any("no está en el registro" in p for p in I.problems(inv, null_ids=["a"]))


def test_section0_must_mark_what_cannot_be_cited():
    inv = _mini()
    inv["figures"][0]["status"] = NO_SOURCE
    head = ("## 0. Decidido\n\n| Tema | Decisión vigente | Dónde | Cifra (T218) |\n"
            "|---|---|---|---|\n")
    ok = head + "| Tema | se decidió | T1 | `x_cifra` **sin fuente** |\n\n## 1. Base\n"
    assert RD.section0_problems(ok, inv) == []
    bad = ok.replace(" **sin fuente**", " re-derivable")
    assert any("debe salir marcada" in p for p in RD.section0_problems(bad, inv))
    missing = head + "| Otro | x | T2 | — |\n\n## 1. Base\n"
    probs = RD.section0_problems(missing, inv)
    assert any("no tiene decisión" in p for p in probs) and any("falta la fila" in p
                                                                  for p in probs)
    old = "## 0. Decidido\n\n| Tema | Decisión | Dónde |\n|---|---|---|\n| Tema | x | T1 |\n## 1."
    assert any("columna «Cifra (T218)»" in p for p in RD.section0_problems(old, inv))


def test_the_index_marks_artifacts_and_states(inv):
    md = RD.markdown(inv)
    assert "## 3. Artefactos detectados" in md and "`t212_signo_rapida_tramos`" in md
    assert "re-derivable con coste" in md and "No editar a mano" in md
