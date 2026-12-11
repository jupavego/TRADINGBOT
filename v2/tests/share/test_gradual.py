"""Unión poco a poco sobre una base en uso (2026-12-11, `share_gradual`): deja lo mismo que la de
una vez, pero sin retener el cerrojo de la base, y el servicio de líderes no pierde el latido."""

from __future__ import annotations

import asyncio
import json
import shutil
import threading

import pytest

from eim.data import share_gradual
from eim.data.leader_service import HEARTBEAT, LeaderService
from eim.data.leader_store import LeaderStore
from eim.data.share_auto import Live, ShareAgent
from eim.data.share_gradual import Gradual, unite
from eim.data.share_import import discover
from eim.data.share_retry import FIRST_S, Retry
from eim.data.share_spec import LEADERS, specs_of
from tests.leaders.helpers import FakeInfo
from tests.share.helpers import LID, T0, build, fill, publish

JOURNAL = "INSERT INTO copy_journal VALUES (?,?,?,?,?,?,?,?)"


@pytest.fixture
def small(monkeypatch):
    """Tandas de 2–3 filas y sin descansos: muchas en una prueba pequeña."""
    real = Gradual.__init__
    monkeypatch.setattr(Gradual, "__init__", lambda self, lock, **kw: real(
        self, lock, **({"read_rows": 3, "write_rows": (2, 2), "sleep": lambda s: None} | kw)))


def _machines(tmp_path):
    """`a` (la nuestra) y lo que exporta `b`, con de todo: nuevas, repetidas y en conflicto."""
    a = build(tmp_path, "a", fills=range(1, 8), photos=[T0, T0 + 1], journal=["x", "y"], recon=2)
    b = build(tmp_path, "b", fills=range(5, 20), photos=range(T0 + 1, T0 + 9),
              journal=["x", "z", "w"], recon=5)
    ls = LeaderStore(b / LEADERS)
    ls.query("UPDATE leader_fills SET price = 1 WHERE tid IN (5, 6)")      # conflicto de verdad
    for sym in (None, "BTC"):
        ls.query("INSERT INTO leader_gaps VALUES (?,?,?,?,?,?,?,?,?)",
                 [LID, sym, T0, T0 + 1, "ws", "", T0 + 2, 0, "b"])
    ls.close()
    publish(b, tmp_path / "cloud", "b")
    return a, discover(tmp_path / "cloud", "a")[0]


def _tables(store: LeaderStore) -> dict[str, list]:
    out = {}
    for sp in specs_of(LEADERS):
        cols = "* EXCLUDE (seq)" if sp.kind == "counter" else "*"
        out[sp.name] = sorted(map(repr, store.query(f"SELECT {cols} FROM {sp.name}")))
    out["origin"] = sorted(store.query("SELECT tbl, key, machine FROM share_origin "
                                       "WHERE tbl <> 'copy_journal'"))
    out["conflicts"] = sorted(store.query("SELECT tbl, key, src_machine, differs, "
                                          "remote_row::VARCHAR FROM share_conflicts"))
    return out


def test_gradual_leaves_the_same_as_at_once(tmp_path, small):
    a, exports = _machines(tmp_path)
    got = {}
    for how in (False, True):
        d = tmp_path / f"copia_{how}"
        shutil.copytree(a, d)
        st = LeaderStore(d / LEADERS)
        live = Live(*st.connection, gradual=how)
        first = [r.to_json() for r in unite(live, LEADERS, exports, "i1", 1, "a")]
        tables = _tables(st)
        again = unite(live, LEADERS, exports, "i2", 2, "a")
        assert sum(r.new for r in again) == 0, "unir dos veces = una"
        got[how] = (first, tables)
        st.close()
    assert got[True][0] == got[False][0]
    assert got[True][1] == got[False][1]
    by = {r["tbl"]: r for r in got[True][0]}
    assert by["leader_fills"] | {"note": ""} == {
        "tbl": "leader_fills", "src": "b", "new": 12, "dup": 1, "conflict": 2,
        "incompatible": 0, "note": ""}
    assert by["leader_gaps"]["new"] == 2 and by["leader_recon"]["new"] == 5


def test_a_conflict_is_noted_once(tmp_path, small):
    a, exports = _machines(tmp_path)
    st = LeaderStore(a / LEADERS)
    for n in range(3):
        unite(Live(*st.connection, gradual=True), LEADERS, exports, f"i{n}", n, "a")
    assert st.query("SELECT count(*) FROM share_conflicts") == [(2,)]
    assert len(st.query("SELECT * FROM import_log WHERE n_conflict = 2")) == 3   # y cada vez
    st.close()


def test_the_lock_is_free_between_batches_and_live_rows_win(tmp_path, small, monkeypatch):
    """Entre tanda y tanda la captura escribe; si guarda lo mismo que aún está por entrar, vale lo
    suyo y la unión sigue."""
    a, exports = _machines(tmp_path)
    st = LeaderStore(a / LEADERS)
    con, lock = st.connection
    free, mine = [], []

    def capture(_s: float) -> None:
        free.append(not lock.locked())
        # Ya comparadas y a medio escribir (en el orden que sea): lo que falta de b entra aquí.
        there = {r[0] for r in st.query("SELECT tid FROM leader_fills")}
        if not mine and max(there) > 7:
            mine.extend(sorted(set(range(1, 20)) - there))
            st.add_fills([fill(t, observed=999) for t in mine])

    real = Gradual.__init__                                   # el de `small`
    monkeypatch.setattr(Gradual, "__init__", lambda self, lk, **kw: real(
        self, lk, read_rows=100, sleep=capture))
    unite(Live(con, lock, gradual=True), LEADERS, exports, "i1", 1, "a")
    assert len(free) > 10 and all(free)
    rows = st.query("SELECT tid, observed_at - t FROM leader_fills ORDER BY tid")
    assert [r[0] for r in rows] == list(range(1, 20))
    assert mine and [r[0] for r in rows if r[1] == 999] == mine
    st.close()


def test_an_interrupted_import_is_resumed(tmp_path, small, monkeypatch):
    a, exports = _machines(tmp_path)
    st = LeaderStore(a / LEADERS)
    live = Live(*st.connection, gradual=True)
    turns = []

    def cut(_s: float) -> None:
        turns.append(1)
        if len(turns) == 4:
            raise RuntimeError("corte")

    real = Gradual.__init__
    with monkeypatch.context() as mp:
        mp.setattr(Gradual, "__init__", lambda self, lk, **kw: real(self, lk, sleep=cut))
        with pytest.raises(RuntimeError, match="corte"):
            unite(live, LEADERS, exports, "i1", 1, "a")
    assert not live.lock.locked()
    unite(live, LEADERS, exports, "i2", 2, "a")
    assert [r[0] for r in st.query("SELECT tid FROM leader_fills ORDER BY 1")] == \
        list(range(1, 20))
    st.close()


def test_imported_journal_never_takes_the_numbers_of_the_live_engine(tmp_path, small):
    """El motor de copia lleva `seq` en memoria y guarda con INSERT OR IGNORE: si la unión usa sus
    números siguientes, sus entradas se pierden sin avisar."""
    a, exports = _machines(tmp_path)
    st = LeaderStore(a / LEADERS)
    unite(Live(*st.connection, gradual=True), LEADERS, exports, "i1", 1, "a")
    assert st.query("SELECT seq, text FROM copy_journal ORDER BY seq") == \
        [(-1, "z"), (0, "w"), (1, "x"), (2, "y")]
    st.query(JOURNAL, [LID, 3, T0 + 99, "orden", "BTC", "ok", "del motor", "{}"])
    assert st.query("SELECT text FROM copy_journal WHERE seq = 3") == [("del motor",)]
    st.close()


@pytest.mark.parametrize("gradual", [False, True])
def test_the_same_photo_in_two_formats_is_not_a_conflict(tmp_path, small, gradual):
    """T178 recodifica las fotos en cada equipo a su ritmo: 11 368 «conflictos» falsos, y el
    INSERT que los apuntaba agotaba la memoria de DuckDB en todas las importaciones."""
    a = build(tmp_path, "a", photos=[T0, T0 + 1])
    b = build(tmp_path, "b", photos=[T0, T0 + 1, T0 + 2])
    ls = LeaderStore(b / LEADERS)
    ls.query("UPDATE leader_positions SET positions = ?",
             [json.dumps({"v": 2, "h": {}, "p": []})])
    ls.close()
    publish(b, tmp_path / "cloud", "b")
    st = LeaderStore(a / LEADERS)
    out = unite(Live(*st.connection, gradual=gradual), LEADERS,
                discover(tmp_path / "cloud", "a")[0], "i1", 1, "a")
    (r,) = [r for r in out if r.tbl == "leader_positions"]
    assert (r.new, r.dup, r.conflict) == (1, 2, 0)
    st.close()


def test_quotes_enter_before_the_fills_they_belong_to():
    """Una unión a medias con ejecuciones y sin sus cotizaciones dejaría que la poda archivara
    esas ejecuciones sin el precio del seguidor, para siempre."""
    names = [s.name for s in specs_of(LEADERS)]
    assert names.index("leader_follow") < names.index("leader_fills")


# --- reintentos ---------------------------------------------------------------------------------
class Clock:
    def __init__(self) -> None:
        self.t = 1_792_000_000.0

    def __call__(self) -> float:
        return self.t


def _agent(d, clock, **kw) -> ShareAgent:
    (d / "cloud").mkdir(parents=True, exist_ok=True)
    return ShareAgent("leaders", d / "data", d / "cloud", "a", {}, clock=clock, **kw)


def test_the_wait_starts_when_the_attempt_ends_and_doubles(tmp_path, monkeypatch):
    clock = Clock()
    ag = _agent(tmp_path, clock)

    def slow() -> None:
        clock.t += 685                           # lo que duró el intento del 2026-12-11
        raise MemoryError("sin memoria")

    monkeypatch.setattr(ag, "import_now", slow)
    waits = []
    for _ in range(5):
        ag.tick()
        waits.append(ag.next_import - clock.t)
        assert not ag.due()
        clock.t = ag.next_import
    assert waits == [600, 1200, 2400, 3600, 3600]       # nunca más que la cadencia normal
    monkeypatch.setattr(ag, "import_now", lambda: None)
    monkeypatch.setattr(ag, "export_now", lambda: None)
    ag.tick()
    assert ag.error == "" and ag.next_import == clock.t + 3600 and "fails" not in ag.state


def test_an_attempt_that_killed_the_process_is_not_repeated_on_start(tmp_path, monkeypatch):
    clock = Clock()
    ag = _agent(tmp_path, clock)

    class Killed(BaseException):
        pass

    def die() -> None:
        raise Killed

    monkeypatch.setattr(ag, "import_now", die)
    with pytest.raises(Killed):
        ag.tick()                                # el vigilante mata al proceso a mitad
    clock.t += 5
    new = _agent(tmp_path, clock)                # y lo relanza
    assert not new.due() and new.next_import == clock.t + FIRST_S
    clock.t += 5                                 # otro reinicio sin haberlo intentado: igual
    assert _agent(tmp_path, clock).next_import == clock.t + FIRST_S
    assert _agent(tmp_path / "otro", clock).due()               # sin fallo previo, ya


def test_a_wait_from_a_wrong_clock_is_bounded(tmp_path):
    clock = Clock()
    assert Retry({"retry_at": clock.t + 1e9}, clock, 3600).pending() == clock.t + 3600


# --- servicio de líderes --------------------------------------------------------------------------
def test_sharing_never_stops_the_heartbeat_of_the_leaders_service(tmp_path, monkeypatch):
    """El fallo del 2026-12-11: `extra_jobs` esperaba a `share.tick` (minutos), no terminaba
    ninguna otra tarea, el latido se paraba y el vigilante mataba el servicio 15 veces."""
    store = LeaderStore.at_root(tmp_path)
    svc = LeaderService(store, FakeInfo([]), [], root=tmp_path, clock=lambda: T0, quote_coins=[])
    gate, ran = threading.Event(), []

    class Share:
        pending = True

        def due(self) -> bool:
            return self.pending

        def tick(self) -> None:
            assert gate.wait(10)
            self.pending = False

    svc.share = Share()
    for job in ("score", "prune"):
        async def fake(job=job) -> None:
            ran.append(job)
        monkeypatch.setattr(svc, f"{job}_now", fake)
        svc._next[job] = 0.0
    monkeypatch.setattr("eim.data.leader_service.refresh_portfolios", lambda *a: 0)
    beat = tmp_path / "leaders" / HEARTBEAT

    async def loop() -> None:
        for _ in range(3):                            # tres vueltas con la importación en curso
            beat.unlink(missing_ok=True)
            svc._next["heartbeat"] = 0.0
            await svc._safe("tareas extra", svc.extra_jobs())
            assert beat.exists()
            assert not svc._share_task.done()
        assert ran == []                              # ni evaluación ni poda a la vez que ella
        gate.set()
        await svc._share_task
        await svc.extra_jobs()
        assert ran == ["score", "prune"]

    try:
        asyncio.run(asyncio.wait_for(loop(), 8))
    finally:
        gate.set()
        store.close()


def test_the_leaders_service_imports_little_by_little(tmp_path, monkeypatch):
    """La CLI `run` le pide al agente la unión gradual (es quien comparte el cerrojo con el WS)."""
    from eim.data import share_auto
    from eim.leaders import cli

    class Stop(Exception):
        pass

    def spy(role, data_dir, live, **kw):
        raise Stop(role, live[LEADERS].gradual)

    d = build(tmp_path, "a")
    monkeypatch.setattr(share_auto, "make_agent", spy)
    with pytest.raises(Stop) as got:
        cli.main(["--root", str(d), "run", "--minutes", "0.01"])
    assert got.value.args == ("leaders", True)


def test_batches_adapt_to_the_disk():
    """Una tanda lenta encoge la siguiente y una rápida la agranda, entre los topes."""
    now, naps = [0.0], []
    g = Gradual(threading.Lock(), write_rows=(500, 20_000), clock=lambda: now[0],
                sleep=naps.append)
    sizes = []
    for took in (0.01, 0.01, 0.01, 8.0, 8.0, 0.5):
        with g._turn():
            now[0] += took
        sizes.append(g.rows)
    assert sizes == [1000, 2000, 4000, 2000, 1000, 1000]
    assert naps == pytest.approx([0.05, 0.05, 0.05, 2.0, 2.0, 0.5])
    assert share_gradual.TARGET_S == 0.5
