"""La biblioteca aprende sola, en el proceso de la API (T232).

Gancho del bróker simulado (`paper.hooks`, hilo propio en prioridad baja), como los vigías de
T184/T187/T191: en cada vuelta mira si toca alguna de las tres tareas (`eim/library/learn/loop.py`)
y la corre con sus marcas de inicio y fin en el diario del orquestador (T205). La investigación
mensual, que consulta registros en línea, va en un hilo aparte para no frenar a los demás ganchos.
Mientras haya una ◆ abierta late en ámbar (`library.learning`).

    GET /v2/library/digital/learning/loop       estado, avisos ◆ abiertos y última re-medición
    GET /v2/library/digital/learning/remeasure  re-medición al vuelo, sin escribir nada

No abre, cierra, veta ni cambia probabilidades: lo que mide levanta, como mucho, una ◆.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter

from eim.core import Mode
from eim.data import library_learn as LL
from eim.data.library_digital import DigitalPaths, load_kb
from eim.library.learn import loop
from eim.library.learn import measures as M
from eim.observability import hooks_service
from eim.operation.orch_journal import journal_run

COMPONENT = "library.learning"
H_MS = 3_600_000
HORIZON = 25
log = logging.getLogger(__name__)


def _now() -> int:
    return int(time.time() * 1000)


def _stamps() -> dict:
    from eim.analytics.audit import nullity
    return nullity.measure_stamps(nullity.load(nullity.DIR))


def tilt_rows(forecaster, symbol: str = M.SYMBOL, tf: str = "1h") -> list:
    """M3: pronósticos vivos persistidos (sin `backfill`), cerrados, sin solape, con el neto de
    `literature` vigente en su origen."""
    from eim.forecast.calibration import IDS, evaluate_forecast
    from eim.literature.tilt_eval import Row

    fcs = forecaster.db.horizon_all(symbol, tf, HORIZON)
    closes = {c.t: c.c for c in forecaster._store.read_candles(symbol, tf)}
    live = [fs for fs in fcs if fs.made_at >= M.TILT_START_MS
            and not any("backfill" in w for w in fs.warnings)]
    outs = [o for fs in M.thin(live, HORIZON * H_MS, made_at=lambda x: x.made_at)
            if (o := evaluate_forecast(fs, closes)) is not None]
    rows = []
    for o in outs:
        net = forecaster._literature_net(symbol, tf, o.made_at)
        rows.append(Row(o, {i: float(net.get(i, 0.0)) for i in IDS}))
    return rows


class LearnLoop:
    def __init__(self, ledger: Callable[[], list[dict]], data_dir: Path, forecaster=None,
                 clock: Callable[[], int] = _now, kb=load_kb, stamps=_stamps,
                 http_factory: Callable | None = None, threaded: bool = True) -> None:
        self.ledger, self.data_dir, self.forecaster = ledger, Path(data_dir), forecaster
        self.clock, self.kb, self.stamps = clock, kb, stamps
        self.http_factory, self.threaded = http_factory, threaded
        self.dp = DigitalPaths(self.data_dir / "library" / "digital")
        self.lp = LL.LearnPaths(self.data_dir / "library" / "learning")
        self.error = ""
        self._lock = threading.Lock()
        self._research: threading.Thread | None = None

    # --- tareas ---------------------------------------------------------------------
    def _rows(self) -> tuple[list[dict], list[dict]]:
        from eim.paper.universe import result_rows
        rows = self.ledger()
        return [dict(r) for r in result_rows(rows)], rows

    def _tilt(self) -> tuple[list | None, object]:
        if self.forecaster is None:
            return None, None
        from eim.forecast.lit_tilt import load_config
        return tilt_rows(self.forecaster), load_config()

    def _done(self, task: str, now: int, ok: bool, note: str = "") -> None:
        with self._lock:
            st = LL.load_state(self.lp)
            st[task] = {"last_ms": now, "ok": ok, "note": note[:300]}
            LL.save_state(self.lp, st)

    def _run(self, task: str, now: int, fn: Callable[[], object]) -> bool:
        try:
            with journal_run(self.data_dir, loop.TASKS[task][0]):
                fn()
            self._done(task, now, True)
            return True
        except Exception as exc:  # noqa: BLE001 — un fallo nunca tumba al bróker
            self.error = f"{task}: {type(exc).__name__}: {exc}"
            log.warning("biblioteca (T232): %s", self.error)
            self._done(task, now, False, self.error)
            return False

    def traces(self, now: int) -> dict:
        counted, _ = self._rows()
        return loop.traces_pass(counted, self.kb(), self.dp, self.lp, now, LL.kb_fingerprint())

    def remeasure(self, now: int, write: bool = True) -> dict:
        counted, rows = self._rows()
        trows, cfg = self._tilt()
        return loop.remeasure_pass(counted, rows, self.dp, self.lp, self.stamps(), now,
                                   tilt_rows=trows, tilt_cfg=cfg, kb=self.kb(), write=write)

    def research(self, now: int) -> dict:
        http = self.http_factory() if self.http_factory else None
        return loop.research_pass(self.dp, self.lp, now, http)

    # --- gancho ---------------------------------------------------------------------
    def maybe_run(self) -> bool:
        now = self.clock()
        st = LL.load_state(self.lp)
        did = False
        if loop.due(st, "traces", now):
            did |= self._run("traces", now, lambda: self.traces(now))
        if loop.due(st, "remeasure", now):
            did |= self._run("remeasure", now, lambda: self.remeasure(now))
        busy = self._research is not None and self._research.is_alive()
        if loop.due(st, "research", now) and not busy:
            job = lambda: self._run("research", now, lambda: self.research(now))  # noqa: E731
            if self.threaded:
                self._research = threading.Thread(target=job, name="eim-lib-research",
                                                  daemon=True)
                self._research.start()
            else:
                did |= job()
        pending = LL.open_decisions(self.lp)
        if pending:
            hooks_service.beat(COMPONENT, status="degraded", mode=Mode.SIMULADO,
                               detail={"hook": "biblioteca", "decisiones": len(pending)})
            return False
        return did

    def payload(self) -> dict:
        last = LL.latest_report(self.lp.reports)
        return {"enabled": True, "mode": "SIMULADO", "state": LL.load_state(self.lp),
                "open_decisions": LL.open_decisions(self.lp),
                "runs": LL.read_jsonl(self.lp.runs)[-10:], "error": self.error,
                "latest": {k: last.get(k) for k in ("date", "line", "decisions")} if last else {},
                "prereg_doc": "PLAN/notas/T232_preregistro.md",
                "schedule": {k: f"{v[1]} {v[2]} UTC" for k, v in loop.TASKS.items()}}


def build_learn_router(lp: LearnLoop | None) -> APIRouter:
    router = APIRouter(prefix="/v2/library/digital/learning")

    @router.get("/loop")
    def learn_loop() -> dict:
        """T232: tareas automáticas de la biblioteca, avisos ◆ abiertos y última re-medición."""
        if lp is None:
            return {"enabled": False, "note": "solo corre con el bróker simulado en vivo"}
        return lp.payload()

    @router.get("/remeasure")
    def learn_remeasure() -> dict:
        """T232: re-medición al vuelo con lo acumulado (no escribe informe, ◆ ni miradas)."""
        if lp is None:
            return {"enabled": False, "note": "solo corre con el bróker simulado en vivo"}
        return lp.remeasure(lp.clock(), write=False)

    return router
