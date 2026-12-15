"""La sensibilidad «solo la portátil» de T187–T188: mismas reglas, solo sus filas, sin decidir."""

from __future__ import annotations

from eim.paper.asym import prereg as P
from eim.paper.asym import sensitivity as S
from eim.paper.asym.loss_side import Pair, capped_weight, one_bet
from eim.paper.params import FeedbackParams
from tests.paper.asym.helpers import row

OTHER = "juanpablo-cpu"


def fb(_pid: str) -> FeedbackParams:
    return FeedbackParams()


def test_without_imports_it_is_the_main_calculation():
    rows = [row(i, r=0.1 if i % 3 else -1.1, weight=1.4 if i % 2 else 0.5, day=i % 5)
            for i in range(20)]
    runner = [Pair(f"L{i}", i % 5, 0.1, 0.2) for i in range(20)]
    got = S.laptop_pairs(rows, {}, runner, fb)
    assert got == {"t187b": one_bet(rows), "t187c": capped_weight(rows, rows, fb), "t188": runner}


def test_a_bet_the_other_machine_opened_first_does_not_count_here():
    """T187b mira el conjunto: sin la fila ajena, la de la portátil pasa a ser la primera."""
    rows = [row(1, weight=1.0, hour=3), row(2, weight=0.5, hour=3)]
    assert [p.cf for p in one_bet(rows)][1] == 0.0
    got = S.laptop_pairs(rows, {"L1": OTHER}, [], fb)["t187b"]
    assert [p.key for p in got] == ["L2"] and got[0].cf == got[0].actual != 0.0


def test_the_weight_history_is_also_the_laptop_alone():
    """T187c: 30 cierres buenos del otro equipo respaldan el peso en el central, no aquí."""
    past = [row(i, r=0.5 + i % 2 / 10, day=0, hour=1) for i in range(30)]
    now = row(99, r=-1.0, weight=2.0, day=3)
    rows = [*past, now]
    assert capped_weight([now], rows, fb)[0].changed is False
    got = S.laptop_pairs(rows, {f"L{i}": OTHER for i in range(30)}, [], fb)["t187c"]
    assert [(p.key, p.changed) for p in got] == [("L99", True)]


def test_only_what_the_preregistration_measures_enters():
    old = row(1, opened=P.START_MS - 1)
    got = S.laptop_pairs([old, row(2)], {}, [Pair("L1", 0, 0, 0), Pair("L2", 0, 0, 0)], fb)
    assert {k: [p.key for p in v] for k, v in got.items()} == dict.fromkeys(S.BOOK_RULES, ["L2"])


def test_the_report_cuts_at_the_look_and_carries_no_verdict():
    pairs = {r: [Pair("a", 1, 0.0, 1.0), Pair("b", 9, 0.0, -5.0)] for r in S.BOOK_RULES}
    assert S.report(pairs)["rules"]["t188"]["n"] == 2
    rep = S.report(pairs, before_day=9)
    assert rep["decide"] is False
    assert rep["rules"]["t187b"]["n"] == 1 and rep["rules"]["t187b"]["delta"] == 1.0
    assert all(set(v) == {"n", "days", "delta", "ci"} for v in rep["rules"].values())
