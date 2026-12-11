"""Incidente del 2026-12-11: la copia diaria dejaba la API sin responder y no terminaba.

Con el ciclo de operación retenido durante todo el volcado de `reports.duckdb` (1,4 GB en un disco
lento), el latido se paraba y a los 900 s el vigilante mataba la API con la copia a medias.
"""

import threading

import duckdb

from eim.api.obs import LiveObs
from eim.data import backup as B
from eim.data import backup_dbs
from eim.observability.store import ObsStore
from eim.operation.watchdog import heartbeat_t
from tests.data.backup_helpers import T0, data
from tests.operation.helpers import Market, Rig


class Slow:
    """Una función de la copia que se queda parada en `name` hasta que se le deja (disco lento)."""

    def __init__(self, monkeypatch, owner, func: str, name: str) -> None:
        self.started, self.go, real = threading.Event(), threading.Event(), getattr(owner, func)

        def wait(*args):
            if args[-1].name == name:
                self.started.set()
                assert self.go.wait(30)
            return real(*args)

        monkeypatch.setattr(owner, func, wait)


def test_cycle_and_heartbeat_go_on_while_reports_is_dumped(tmp_path, monkeypatch):
    rig = Rig(tmp_path, Market())
    op = rig.build()
    op.backup_dir, op.backup_in_thread = tmp_path / "bk", True
    slow = Slow(monkeypatch, backup_dbs, "count_file", B.DB_NAME)   # fin del volcado
    try:
        op.step()                                       # toca la copia: arranca el hilo
        assert slow.started.wait(30)
        rig.advance(60_000)
        t = threading.Thread(target=lambda: (op.step(), op.heartbeat()))
        t.start()
        t.join(15)
        assert not t.is_alive()                         # antes: esperaba a que acabase el volcado
        assert heartbeat_t(op.root / "heartbeat.json") == op.clock()
        assert B.listing(op.backup_dir) == []           # y la copia sigue en curso
        slow.go.set()
        op._backup_thread.join(30)
        (out,) = B.listing(op.backup_dir)
        assert B.verify(out) == [] and B.summary(out)["absent"] == {}
    finally:
        slow.go.set()
        rig.close()


def test_state_and_reports_are_of_the_same_instant(tmp_path, monkeypatch):
    """Lo que se escriba durante el volcado no entra: ni en la base ni en el estado."""
    d = data(tmp_path)
    con = duckdb.connect(str(d / B.DB_NAME))
    lock, hold = threading.Lock(), threading.RLock()
    slow = Slow(monkeypatch, backup_dbs.HotCopy, "write", B.DB_NAME)
    res: list = []
    t = threading.Thread(target=lambda: res.append(B.create(
        d, tmp_path / "bk", con=con, lock=lock, hold=hold, clock=lambda: T0)))
    t.start()
    try:
        assert slow.started.wait(30)
        assert hold.acquire(timeout=5)                  # nadie retiene ya el ciclo…
        hold.release()
        with lock:                                      # …ni a los escritores
            con.execute("INSERT INTO t VALUES (99, 'posterior')")
            con.execute("UPDATE t SET s = 'cambiada' WHERE x = 0")
        (d / "operation" / "state_paper.json").write_text('{"cursor": 2}', encoding="utf-8")
        (d / "operation" / "logs").mkdir()
        (d / "operation" / "logs" / "op.jsonl").write_text("{}", encoding="utf-8")
        slow.go.set()
        t.join(30)
        (out,) = res
        got = duckdb.connect(str(out / B.DB_NAME), read_only=True)
        assert got.execute("SELECT * FROM t ORDER BY x").fetchall() == [
            (0, "fila 0"), (1, "fila 1"), (2, "fila 2")]
        got.close()
        state = out / "state" / "operation"
        assert (state / "state_paper.json").read_text(encoding="utf-8") == '{"cursor": 1}'
        assert (state / "logs" / "op.jsonl").exists()   # los registros siguen entrando
        assert B.verify(out) == []
    finally:
        slow.go.set()
        t.join(30)
        con.close()


def test_one_hot_copy_at_a_time(tmp_path):
    con = duckdb.connect()
    con.execute("CREATE TABLE t AS SELECT 1 AS x")
    t = threading.Thread(target=B.copy_db_hot, args=(con, None, tmp_path / "c.duckdb"))
    with backup_dbs._HOT_LOCK:                          # otra copia en curso
        t.start()
        t.join(0.3)
        assert t.is_alive() and not (tmp_path / "c.duckdb").exists()
        con.execute("INSERT INTO t VALUES (2)")         # posterior a la instantánea
    t.join(10)
    con.close()
    assert backup_dbs.count_file(tmp_path / "c.duckdb") == {"t": 1}


def test_a_failing_base_does_not_take_the_others_down(tmp_path):
    d = data(tmp_path)
    dead = duckdb.connect(str(d / "obs" / B.OBS_NAME))
    dead.close()
    out = B.create(d, tmp_path / "bk", clock=lambda: T0,
                   extra_dbs={B.OBS_NAME: (dead, threading.Lock())})
    s = B.summary(out)
    assert set(s["absent"]) == {B.OBS_NAME} and "closed" in s["absent"][B.OBS_NAME]
    assert set(s["dbs"]) == {B.DB_NAME, B.PAPER, B.LEADERS}
    assert B.verify(out) == [] and not (out / B.OBS_NAME).exists()


def test_backup_uses_the_current_connection_of_the_observatory(tmp_path):
    d = data(tmp_path)
    (d / "obs" / B.OBS_NAME).unlink()
    store = ObsStore(d / "obs" / B.OBS_NAME)
    live = LiveObs(store)
    store.reconnect()                                   # tras un error fatal de DuckDB
    try:
        out = B.create(d, tmp_path / "bk", extra_dbs={B.OBS_NAME: live}, clock=lambda: T0)
    finally:
        store.close()
    s = B.summary(out)
    assert s["absent"] == {} and s["dbs"][B.OBS_NAME]["via"] == "caliente"
