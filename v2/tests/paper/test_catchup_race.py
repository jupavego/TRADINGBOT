"""Un contexto reconstruido (`backtest`) nunca sustituye a uno decidido en vivo (`vivo`).

El caso del 2026-12-03: la puesta al día (T182) decide sus velas al empezar el lote; mientras las
calcula, la experiencia compartida (T61) importa esas mismas velas decididas en vivo en el otro
equipo; al terminar, el lote guarda las suyas. Con `INSERT OR REPLACE` pisaba las importadas y las
operaciones abiertas a partir de ellas desaparecían de los libros («inconsistente»)."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from eim.agents.registry import AgentRegistry
from eim.data.paper_store import PaperStore
from eim.data.share_auto import Live, ShareAgent
from eim.data.store import Store
from eim.data.validation_store import ValidationStore
from eim.paper import generate, service
from eim.paper.generate import CtxGenerator, now_ms
from eim.paper.params import ExecParams
from eim.paper.service import LIVE_BARS, DeskService, Job
from tests.share.helpers import M15, build, ctx, publish

SYM, TF = "BTCUSDT", "15m"
LOCAL, REMOTE = 2, 1                 # marca `x` del contexto: calculado aquí / vivido allí


class _Gen(CtxGenerator):
    """El generador real, con agentes de mentira y un gancho justo antes de calcular cada vela."""

    def __init__(self, root, before=lambda _asof: None) -> None:
        super().__init__(Store(root), AgentRegistry(), TF)
        self.before = before

    def ctx_at(self, symbol: str, asof: int) -> dict:
        self.before(asof)
        return ctx(asof, LOCAL)


class _Candles:
    def __init__(self, last: int) -> None:
        self.last = last

    def bounds(self, _sym: str, _tf: str):
        return (0, self.last)


class _Desk(DeskService):
    def __init__(self, pstore: PaperStore, gen: CtxGenerator, last: int) -> None:
        self.ep = ExecParams(timeframes=(TF,), live_first=True)
        self.tfs, self.symbols = (TF,), (SYM,)
        self.store, self.pstore, self.gens = _Candles(last), pstore, {TF: gen}
        self.job, self.catchup_tried = Job(), set()


@pytest.fixture()
def window(monkeypatch) -> tuple[int, list[int]]:
    """(última vela, velas de la puesta al día) con una ventana de un día: un lote de 48 velas."""
    monkeypatch.setattr(service, "CATCHUP_DAYS", 1)
    last = (now_ms() // M15 - 2) * M15
    return last, service.closed_asofs(last, M15, 96)[:-LIVE_BARS]


@pytest.fixture()
def importer(tmp_path):
    """Importa en vivo, sobre la base ya abierta, lo que el otro equipo decidió en `asofs`."""
    def prepare(pstore: PaperStore, asofs: list[int]):
        shared, own = tmp_path / "cloud", tmp_path / "a" / "data"
        own.mkdir(parents=True, exist_ok=True)
        ValidationStore(pstore)              # como en la API: sus tablas viven en la misma base
        publish(build(tmp_path, "b", asofs=asofs), shared, "b")
        return ShareAgent("api", own, shared, "a",
                          {"paper.duckdb": Live(*pstore.connection)}).import_now
    return prepare


def _saved(ps: PaperStore) -> dict[int, tuple[str, int]]:
    return {c["t"]: (c["origin"], c["x"]) for c in ps.load(SYM, TF)}


def test_lo_vivo_importado_a_mitad_del_lote_no_se_pisa(tmp_path, window, importer):
    last, win = window
    lived = win[20:30]
    ps = PaperStore(tmp_path / "paper.duckdb")
    import_now = importer(ps, lived)
    gen = _Gen(tmp_path, lambda asof: import_now() if asof == win[10] else None)
    d = _Desk(ps, gen, last)
    try:
        assert d._catchup_plan() == [(SYM, TF, win)]         # el lote cuenta con todas las velas
        d.catch_up()
        end = time.monotonic() + 30
        while d.job.state == "corriendo" and time.monotonic() < end:
            time.sleep(0.01)
        assert (d.job.state, d.job.error) == ("terminado", "")
        assert _saved(ps) == {a: ("vivo", REMOTE) if a in lived else ("backtest", LOCAL)
                              for a in win}
        assert (d.job.done, d.job.saved) == (len(win), len(win) - len(lived))
    finally:
        ps.close()


def test_el_lote_repartido_entre_procesos_tampoco_pisa(tmp_path, window, importer, monkeypatch):
    """`_run_pool` (varios procesos) guarda por su cuenta; aquí, hilos en lugar de procesos."""
    _, win = window
    asofs, lived = win[:8], win[4:8]
    ps = PaperStore(tmp_path / "paper.duckdb")
    import_now = importer(ps, lived)

    def worker(_symbol: str, asof: int) -> dict:
        if asof == asofs[2]:
            import_now()
        return ctx(asof, LOCAL)

    monkeypatch.setattr(generate, "ProcessPoolExecutor", lambda *_a, **_k: ThreadPoolExecutor(1))
    monkeypatch.setattr(generate, "_worker_ctx", worker)
    try:
        n = _Gen(tmp_path).run(ps, SYM, asofs, lambda _t: "backtest", workers=2)
        assert n == 4
        assert _saved(ps) == {a: ("vivo", REMOTE) if a in lived else ("backtest", LOCAL)
                              for a in asofs}
    finally:
        ps.close()


@pytest.mark.parametrize(("before", "after", "replaced"), [
    (("backtest", 1), ("backtest", 2), True),      # versión nueva de un contexto reconstruido
    (("vivo", 1), ("vivo", 2), True),              # y de uno vivo
    (("backtest", 2), ("vivo", 2), True),          # lo vivo sí sustituye a lo reconstruido
    (("vivo", 2), ("backtest", 2), False),
    (("vivo", 1), ("backtest", 2), False),         # ni aunque lo reconstruido sea más nuevo
])
def test_que_reemplaza_a_que(before, after, replaced):
    ps = PaperStore(":memory:")
    try:
        for k, (origin, v) in enumerate((before, after), 1):
            ps.save(SYM, TF, {"t": M15, "v": v, "x": k}, origin, 100 * k)
        origin, v = after if replaced else before
        k = 2 if replaced else 1
        assert ps.execute("SELECT * FROM paper_ctx") == [
            (SYM, TF, M15, origin, v, 100 * k, f'{{"t":{M15},"v":{v},"x":{k}}}')]
        ps.save(SYM, "1h", ctx(M15), "backtest", 1)            # otra clave: se guarda igual
        assert ps.counts(SYM, "1h") == {"backtest": 1}
    finally:
        ps.close()
