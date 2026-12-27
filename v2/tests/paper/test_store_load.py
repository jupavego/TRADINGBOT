"""`PaperStore.load` por lotes: lo mismo que contexto a contexto, compartiendo los nombres."""

import pytest

from eim.data import paper_store
from eim.data.paper_store import PaperStore


@pytest.mark.parametrize("n", [0, 1, 3, 4, 7])        # vacío, resto, lote justo y varios lotes
def test_load_returns_every_context_in_order_with_its_origin(monkeypatch, n):
    monkeypatch.setattr(paper_store, "LOAD_BATCH", 3)
    st = PaperStore(":memory:")
    ctxs = [{"t": 1000 * i, "regime": "rango, \"ñ\" [x]", "nat": {"a": [i, None, 0.1]}}
            for i in range(n)]
    origins = ["vivo" if i % 2 else "backtest" for i in range(n)]
    for c, o in reversed(list(zip(ctxs, origins, strict=True))):
        assert st.save("BTCUSDT", "1h", c, o, 1)
    want = [{**c, "origin": o} for c, o in zip(ctxs, origins, strict=True)]
    assert st.load("BTCUSDT", "1h") == want
    assert st.load("BTCUSDT", "1h", start=2000) == want[2:]
    st.close()


def test_the_field_names_are_shared_between_contexts():
    st = PaperStore(":memory:")
    for i in range(2):
        st.save("BTCUSDT", "1h", {"t": i, "campo_largo": i}, "vivo", 1)
    a, b = st.load("BTCUSDT", "1h")
    key = {id(k) for d in (a, b) for k in d if k == "campo_largo"}
    assert len(key) == 1
    st.close()
