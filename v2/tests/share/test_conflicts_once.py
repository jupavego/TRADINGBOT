"""Incidente del 2026-12-11: cada importación volvía a apuntar en `share_conflicts` todos los
conflictos ya resueltos, con su fila entera; en 9 días eran el 88 % de `paper.duckdb`."""

import duckdb

from eim.data.share_merge import prune_conflicts
from tests.share.helpers import M15, T0, apply, build, publish, rows
from tests.share.test_auto import Clock, machine

Q = "SELECT import_id, tbl, key, src_machine, remote_row FROM share_conflicts ORDER BY ALL"


def _pair(tmp_path):
    a = build(tmp_path, "a", asofs=[T0 + i * M15 for i in range(1, 4)], conflict_at=T0 + 3 * M15)
    b = build(tmp_path, "b", asofs=[T0 + i * M15 for i in range(2, 6)])
    return a, b


def test_a_known_conflict_is_not_registered_again(tmp_path):
    a, b = _pair(tmp_path)
    shared = tmp_path / "cloud"
    publish(b, shared, "b")
    apply(a, shared, "a", now_ms=T0)
    first = rows(a, "paper.duckdb", Q)
    assert len(first) == 1
    rep = apply(a, shared, "a", now_ms=T0 + 3_600_000)
    assert rows(a, "paper.duckdb", Q) == first                    # ni una fila más…
    assert rep.totals()["paper_ctx"]["conflict"] == 1             # …y se sigue informando
    log = rows(a, "paper.duckdb", "SELECT n_conflict FROM import_log WHERE tbl = 'paper_ctx'")
    assert log == [(1,), (1,)]


def test_a_new_remote_version_of_the_conflict_is_registered(tmp_path):
    a, b = _pair(tmp_path)
    shared = tmp_path / "cloud"
    publish(b, shared, "b")
    apply(a, shared, "a", now_ms=T0)
    con = duckdb.connect(str(b / "paper.duckdb"))
    con.execute("UPDATE paper_ctx SET ctx = '{\"v\":1,\"x\":7}' WHERE asof_ms = ?",
                [T0 + 3 * M15])
    con.close()
    for p in (shared / "b").iterdir():                            # solo la exportación nueva
        for f in p.iterdir():
            f.unlink()
        p.rmdir()
    publish(b, shared, "b")
    apply(a, shared, "a", now_ms=T0 + 3_600_000)
    got = rows(a, "paper.duckdb", Q)
    assert len(got) == 2 and sum('\\"x\\":7' in r[4] for r in got) == 1


def _dirty(con) -> None:
    con.execute("CREATE TABLE IF NOT EXISTS share_conflicts (import_id VARCHAR, tbl VARCHAR, "
                "key VARCHAR, src_machine VARCHAR, differs VARCHAR, remote_row VARCHAR)")
    con.execute("INSERT INTO share_conflicts SELECT 'imp' || i, 'paper_ctx', 'k' || k, 'b', "
                "'ctx ', 'fila ' || k FROM range(1, 6) a(i), range(3) b(k)")
    con.execute("INSERT INTO share_conflicts VALUES ('imp9','paper_ctx','k0','b','ctx ','otra'),"
                "('imp9','paper_ctx','k0','c','ctx ','fila 0')")


def test_prune_removes_only_exact_repeats(tmp_path):
    con = duckdb.connect(str(tmp_path / "x.duckdb"))
    assert prune_conflicts(con) == 0                              # base sin la tabla
    _dirty(con)
    assert prune_conflicts(con) == 12                             # 3 conflictos × 4 de más
    left = con.execute("SELECT import_id, key, src_machine, remote_row FROM share_conflicts "
                       "ORDER BY ALL").fetchall()
    assert left == [("imp1", "k0", "b", "fila 0"), ("imp1", "k1", "b", "fila 1"),
                    ("imp1", "k2", "b", "fila 2"), ("imp9", "k0", "b", "otra"),
                    ("imp9", "k0", "c", "fila 0")]
    assert prune_conflicts(con) == 0
    con.close()


def test_a_failed_cleanup_does_not_stop_the_import(tmp_path):
    con = duckdb.connect(str(tmp_path / "x.duckdb"))
    con.execute("CREATE TABLE share_conflicts (otra INT)")        # no se puede limpiar
    assert prune_conflicts(con) == 0
    con.close()


def test_the_next_automatic_import_cleans_what_had_piled_up(tmp_path):
    a, b = _pair(tmp_path)
    shared = tmp_path / "cloud"
    publish(b, shared, "b")
    with machine(a, shared, "a", Clock()) as (ps, _, _, api, _):
        con, lock = ps.connection
        _dirty(con)
        with lock:                                   # no necesita el cerrojo de la base
            assert prune_conflicts(con) == 12
        _dirty(con)
        api.tick()
        assert api.error == ""
        assert len(ps.execute("SELECT * FROM share_conflicts")) == 5 + 1
    copy = next((tmp_path / "a" / "bk").glob("pre-import_*")) / "paper.duckdb"
    n = duckdb.connect(str(copy), read_only=True).execute(
        "SELECT count(*) FROM share_conflicts").fetchone()
    assert n == (5,)                                 # la copia previa ya sale limpia
