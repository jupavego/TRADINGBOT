"""Sensibilidad declarada de T187–T188: el mismo cálculo solo con la portátil.

La fija `PLAN/notas/T196_enmienda_preregistros.md`: desde que el libro es central, las miradas se
hacen con los dos equipos, y al lado se informa la cifra de la portátil sola. **No decide**: por
eso no lleva estado (ni PASA ni NO PASA), solo muestra, diferencia e intervalo.

- «La portátil» es lo que escribió ella (`paper.provenance`). Solo se puede calcular allí: en el
  otro equipo, una vela que vivieron los dos figura como suya, y faltarían operaciones.
- T187c mira los cierres previos de cada estrategia; aquí, solo los de la portátil.
- T189 no tiene esta cifra: sus ideas salen de la vista de la mesa, no del libro fijo, y no llevan
  el equipo.

Puro: sin red, sin disco y sin estado.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from eim.paper import provenance
from eim.paper.asym.loss_side import Pair, capped_weight, measured, one_bet
from eim.paper.asym.verdict import judge_book
from eim.paper.params import FeedbackParams

BOOK_RULES = ("t187b", "t187c", "t188")
LABEL = "solo la portátil (sensibilidad declarada en la enmienda de T196; no decide)"
ELSEWHERE = ("se calcula en la portátil: aquí una vela que vivieron los dos figura como de este "
             "equipo")
NO_MAKER = "T189 no la tiene: sus ideas salen de la vista de la mesa, que no guarda el equipo"
FIGURES = ("n", "days", "delta", "ci")


def laptop_pairs(counted: Sequence[Mapping], where: Mapping[str, str], runner: Sequence[Pair],
                 feedback: Callable[[str], FeedbackParams]) -> dict[str, list[Pair]]:
    """Las parejas de cada regla con las filas de este equipo (`counted`: las oficiales de T144).

    `runner` son las de T188 ya medidas: cada una depende solo de su operación, así que basta con
    quedarse con las de aquí."""
    own = provenance.keep(provenance.annotate(counted, where), provenance.ONLY_LOCAL)
    rows = measured(own)
    ids = {str(r.get("ledger_id")) for r in rows}
    return {"t187b": one_bet(rows), "t187c": capped_weight(rows, own, feedback),
            "t188": [p for p in runner if p.key in ids]}


def report(pairs: Mapping[str, Sequence[Pair]], before_day: int | None = None) -> dict:
    """Las cifras de cada regla, sin estado: con `before_day`, solo los días anteriores."""
    rules = {}
    for rule in BOOK_RULES:
        kept = [(p.day, p.delta) for p in pairs[rule] if before_day is None or p.day < before_day]
        v = judge_book(kept, None, rule)
        rules[rule] = {k: v[k] for k in FIGURES}
    return {"label": LABEL, "decide": False, "rules": rules, "t189": NO_MAKER}


def unavailable(why: str) -> dict:
    return {"label": LABEL, "decide": False, "rules": {}, "why": why}
