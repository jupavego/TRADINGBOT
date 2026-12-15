"""Decisiones del bróker simulado en el Observatorio (T114): una traza por idea en vivo y perfil.

Para que T76 cuente «por qué se abrió (o se rechazó) esta operación» igual que con el plan de
los agentes, cada decisión de una idea en vivo deja en su traza (`proposal_trace`, una por idea
y perfil) la propuesta (`plan`), la decisión de la autoridad (`risk_decision`, con la fuente,
su versión, los datos usados y el motivo) y, si se abrió, el llenado y el cierre (`fill`).
Las ideas reconstruidas del histórico no se emiten (no son decisiones en tiempo real).

El libro se recalcula entero en cada vista: los `event_id` son deterministas (misma idea, mismo
perfil, misma versión de parámetros, mismo resultado → mismo id), así que recalcular o reiniciar
no duplica en la base; y en el proceso se recuerda lo ya emitido para no reescribir el spool. Al
arrancar no se recuerda nada: se le pregunta a la base (`indexed`) qué tiene ya, y lo anterior a su
retención (`keep_ms`) no se emite, porque la purga lo borraría y volvería a entrar en el siguiente
arranque. Sin eso, cada reinicio reescribía el libro entero (≈ 56 MB, 2026-12-10).
"""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Callable, Iterator

from eim.core import Mode
from eim.core.authority import params_fingerprint
from eim.observability import hooks
from eim.observability.emit import emit
from eim.observability.events import Ref, event_id_for, new_run_id, proposal_trace
from eim.paper.book import ProfileState
from eim.paper.policy import AUTHORITY, PaperDecision

MAX_SEEN = 50_000


def _base(st: ProfileState, d: PaperDecision, fp: str) -> str:
    return f"paper|{st.p.id}|{fp}|{d.o.idea.id}|{'ok' if d.approved else 'no'}"


class DecisionEmitter:
    def __init__(self, max_seen: int = MAX_SEEN, *,
                 indexed: Callable[[list[str]], set[str]] | None = None,
                 keep_ms: int | None = None, clock: Callable[[], float] = time.time) -> None:
        self._seen: OrderedDict[str, None] = OrderedDict()
        self.max_seen = max_seen
        self.indexed, self.keep_ms, self.clock = indexed, keep_ms, clock
        self._born = int(clock() * 1000)     # lo posterior no puede estar ya en la base
        self._since = 0                      # antes de aquí no se emite

    def _done(self, key: str, queued: bool) -> bool:
        """Recuerda `key` solo si su evento quedó en cola: lo descartado (cola llena, disco) se
        reintenta en el próximo cálculo, y como el `event_id` es fijo no se duplica."""
        if queued:
            self._seen[key] = None
            while len(self._seen) > self.max_seen:
                self._seen.popitem(last=False)
        return queued

    def emit_books(self, books: dict[str, ProfileState]) -> int:
        """Emite lo nuevo de todos los perfiles; devuelve cuántos eventos salieron."""
        n = 0
        if self.keep_ms is not None:
            self._since = int(self.clock() * 1000) - self.keep_ms
        if self.indexed is not None:
            self._recall(books, self.indexed)
        for st in books.values():
            fp = params_fingerprint(st.p)
            closed = {t["id"]: t for t in st.trades} if st.decisions else {}
            for d in st.decisions:
                n += self._emit(st, d, fp, closed.get(d.o.idea.id))
        return n

    def _recall(self, books: dict[str, ProfileState],
                indexed: Callable[[list[str]], set[str]]) -> None:
        """Da por emitido lo que la base ya tiene (solo lo anterior a este proceso)."""
        want = {key: ids for st in books.values() if st.decisions
                for key, t, ids in self._pending(st) if t < self._born}
        if not want:
            return
        try:
            have = indexed([i for ids in want.values() for i in ids])
        except Exception:  # noqa: BLE001 - con la base caída se emite: el spool es lo que la rehace
            return
        for key, ids in want.items():
            if have.issuperset(ids):
                self._done(key, True)

    def _pending(self, st: ProfileState) -> Iterator[tuple[str, int, list[str]]]:
        """(clave, instante, `event_id`) de lo que tocaría emitir de un perfil."""
        fp, closed = params_fingerprint(st.p), {t["id"]: t for t in st.trades}
        for d in st.decisions:
            i, base, out = d.o.idea, _base(st, d, fp), closed.get(d.o.idea.id)
            ends = [(base + "|fill", d.o.fill_t)] if d.approved else []
            if out is not None:
                ends.append((base + "|exit", out["exit_t"]))
            if i.t >= self._since and base not in self._seen:
                yield base, i.t, [event_id_for(i.t, base + "|plan"),
                                  event_id_for(i.t + 1, base + "|decision")]
            for key, t in ends:
                if t is not None and t >= self._since and key not in self._seen:
                    yield key, t, [event_id_for(max(t, i.t + 2), f"{key}|{t}")]

    def _emit(self, st: ProfileState, d: PaperDecision, fp: str, closed: dict | None) -> int:
        i, p = d.o.idea, st.p
        base = _base(st, d, fp)
        tid, n = None, 0
        if i.t >= self._since and base not in self._seen:
            rec = d.as_record(p)
            tid = proposal_trace(rec.proposal, scope=p.id)
            rid = new_run_id()
            ok = emit("plan", AUTHORITY, run_id=rid, trace_id=tid, mode=Mode.SIMULADO,
                      ts_utc=i.t, event_key=base + "|plan",
                      inputs=hooks.proposal_refs(rec.proposal),
                      outputs=[Ref(type="plan", id=i.id[:120])],
                      detail={"side": i.side, "entry": i.entry, "sl": i.sl, "rr": round(i.rr, 2),
                              "status": "PROPUESTA", "strategy": i.sid,
                              "source": "paper.strategies", "profile": p.id,
                              "confidence": i.conf, "symbol": i.symbol,
                              "timeframe": i.timeframe, "expires_at": i.t + i.fill_ms})
            hooks.remember(f"plan:{i.id}", rid)
            ok = bool(hooks.risk_decided(rec, always=True, key=base + "|decision", ts=i.t + 1,
                                         trace_id=tid)) and ok
            n += 2 * self._done(base, ok)
        o = d.o
        if (d.approved and o.fill_t is not None and o.fill_t >= self._since
                and base + "|fill" not in self._seen):
            n += self._fill_event(st, d, base + "|fill", tid, o.fill_t,
                                  "entrada (posición abierta)", o.fill)
        if (closed is not None and closed["exit_t"] >= self._since
                and base + "|exit" not in self._seen):
            n += self._fill_event(st, d, base + "|exit", tid, closed["exit_t"],
                                  f"cierre por {closed['reason']}", closed["exit"],
                                  pnl=closed["pnl"], r=closed["r"])
        return n

    def _fill_event(self, st: ProfileState, d: PaperDecision, key: str, tid: str | None, t: int,
                    what: str, price: float | None, **extra) -> int:
        """Llenado o cierre. Una orden a mercado se llena en la apertura que sigue al cierre de
        la decisión (mismo ms): el evento va al menos 2 ms después, para que la traza respete
        la causalidad; el instante real queda en `detail.t`."""
        i = d.o.idea
        if tid is None:
            tid = proposal_trace(i.as_proposal(), scope=st.p.id)
        ok = emit("fill", AUTHORITY, run_id=new_run_id(), trace_id=tid, mode=Mode.SIMULADO,
                  ts_utc=max(t, i.t + 2), event_key=f"{key}|{t}",
                  inputs=[Ref(type="plan", id=i.id[:120])],
                  detail={"what": what, "qty": d.qty, "price": price, "t": t, "profile": st.p.id,
                          "symbol": i.symbol, "timeframe": i.timeframe, **extra})
        return int(self._done(key, ok))
