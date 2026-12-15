"""Incidente 2026-12-10: un índice dañado de `obs.duckdb` abortaba la API entera en bucle."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from eim.api.obs import build_observatory
from eim.api.reports_db import ReportStore
from eim.observability import repair as R
from eim.observability.indexer import Indexer
from eim.observability.store import ObsStore
from tests.observability.helpers import candle_trace, write

V2 = Path(__file__).resolve().parents[2]


@pytest.fixture
def db(tmp_path):
    """Base cerrada con la traza de una vela indexada (11 eventos, 1 decisión)."""
    path = tmp_path / "obs" / "obs.duckdb"
    write(path.parent / "spool" / "api.20251001.1.jsonl", candle_trace())
    store = ObsStore(path)
    ix = Indexer(store, path.parent / "spool")
    ix._last_purge_ms = 2**62
    ix.run_once()
    store.close()
    return path


def damaged(db: Path) -> list[Path]:
    return sorted(db.parent.glob("obs.duckdb.corrupto-*"))


def counts(db: Path) -> dict[str, int]:
    store = ObsStore(db)
    try:
        return store.counts()
    finally:
        store.close()


def die_mid_pass(db: Path) -> None:
    """Un proceso de verdad que muere sin avisar a mitad de una pasada (como el aborto nativo)."""
    code = ("import os, sys\n"
            "from eim.observability.indexer import Indexer\n"
            "from eim.observability.repair import PassGuard\n"
            "ix = Indexer(None, '.', guard=PassGuard(sys.argv[1]))\n"
            "ix._pass = lambda: os._exit(9)\n"
            "ix.run_once()\n")
    assert subprocess.run([sys.executable, "-c", code, str(db)], cwd=V2).returncode == 9


def test_un_proceso_que_muere_a_mitad_de_pasada_deja_rastro_y_al_tercero_se_repara(db):
    for n in range(1, R.STRIKES + 1):
        die_mid_pass(db)
        assert R.PassGuard(db).needs_repair() is (n == R.STRIKES)


def test_una_pasada_completa_borra_el_rastro(db):
    guard = R.PassGuard(db)
    for _ in range(R.STRIKES - 1):
        guard.enter()
    store = ObsStore(db)
    Indexer(store, db.parent / "spool", guard=guard).run_once()
    store.close()
    assert not guard.path.exists() and not guard.needs_repair()


def test_un_error_fatal_queda_anotado_aunque_la_pasada_siguiente_vaya_bien(db):
    """El 2026-12-10 hubo pasadas buenas tras el FATAL: las filas dañadas no salían en ellas."""
    store, guard = ObsStore(db), R.PassGuard(db)
    ix = Indexer(store, db.parent / "spool", guard=guard)
    real = store.con

    class Dañada:
        def execute(self, *a, **k):
            raise duckdb.FatalException("FATAL Error: Failed to delete all rows from index. "
                                        "Only deleted 0 out of 209 rows.")

        def close(self):
            real.close()

    store.con = Dañada()
    ix.run_once()
    assert guard.needs_repair()
    ix.run_once()
    assert ix.last_error is None and guard.needs_repair()
    store.close()


def test_rehacer_conserva_todas_las_filas_y_deja_indices_que_sirven(db, tmp_path):
    before = counts(db)
    new = tmp_path / "nueva.duckdb"
    rows = R.rebuild(db, new)
    assert {t: rows[t] for t in before} == before and rows["spool_files"] == 1
    store = ObsStore(new)
    try:
        ix = Indexer(store, db.parent / "spool")
        assert ix.run_once()["new"] == 0 and ix.last_error is None   # recuerda el offset
        with pytest.raises(duckdb.ConstraintException):              # la clave primaria está
            store.con.execute("INSERT INTO decisions (trace_id) "
                              "SELECT trace_id FROM decisions LIMIT 1")
    finally:
        store.close()


def test_reparar_rehace_y_aparta_la_danada_sin_borrarla(db):
    before, size = counts(db), db.stat().st_size
    assert R.repair(db) == "rehecha"                       # subproceso real
    assert [p.stat().st_size for p in damaged(db)] == [size]
    assert counts(db) == before
    assert not db.with_name("obs.duckdb.nueva").exists()


def test_si_rehacer_tambien_aborta_se_empieza_de_cero_y_se_reindexa_el_spool(db):
    assert R.repair(db, run=lambda src, dst: 3221226505) == "vacía"
    assert len(damaged(db)) == 1 and not db.exists()
    store = ObsStore(db)
    try:
        assert Indexer(store, db.parent / "spool").run_once()["new"] == 11
    finally:
        store.close()


def test_en_uso_por_otro_proceso_no_se_toca_nada(db):
    holder = subprocess.Popen(
        [sys.executable, "-c", "import duckdb, sys\nc = duckdb.connect(sys.argv[1])\n"
         "print('abierta', flush=True)\nsys.stdin.read()", str(db)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "abierta"
        guard = R.PassGuard(db)
        guard.mark_fatal()
        assert guard.repair_if_needed() == "en uso"
        assert db.exists() and not damaged(db) and guard.needs_repair()   # se reintenta
    finally:
        holder.communicate()


def test_si_no_se_puede_apartar_la_base_su_wal_vuelve_a_su_sitio(db, monkeypatch):
    wal = db.with_name("obs.duckdb.wal")
    wal.write_bytes(b"pendiente")
    real = Path.rename

    def rename(self, target):
        if self.name == "obs.duckdb":
            raise PermissionError("en uso")
        return real(self, target)
    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(PermissionError):
        R.repair(db, run=lambda src, dst: R.OK)
    assert wal.read_bytes() == b"pendiente" and db.exists() and not damaged(db)


def test_el_arranque_de_la_api_repara_solo_si_hace_falta(db, tmp_path):
    reports = ReportStore(tmp_path / "reports.duckdb")
    try:
        store, _, _ = build_observatory(tmp_path, reports)
        assert store.counts()["events"] == 11 and not damaged(db)
        store.close()
        R.PassGuard(db).mark_fatal()
        store, ix, _ = build_observatory(tmp_path, reports)
        assert len(damaged(db)) == 1 and store.counts()["events"] == 11
        assert ix.guard is not None and not ix.guard.needs_repair()
        store.close()
    finally:
        reports.close()


def test_un_guarda_ilegible_cuenta_como_corte_y_nunca_lanza(db):
    guard = R.PassGuard(db)
    guard.path.write_bytes(b"\0" * 8)                      # NTFS tras un apagón
    assert not guard.needs_repair()
    guard.enter()
    guard.enter()
    assert guard.needs_repair()
    guard.clear()
    assert not guard.path.exists()


def test_por_consola_rehace_la_base(db):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    p = subprocess.run([sys.executable, "-m", "eim.observability.repair", str(db)], cwd=V2,
                       env=env, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0 and "rehecha" in p.stdout and len(damaged(db)) == 1
