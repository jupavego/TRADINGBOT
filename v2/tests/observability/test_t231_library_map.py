"""T231: el mapa dice la verdad de la biblioteca — consulta pausada con su motivo, un evento por
consulta (sin texto), la biblioteca como fuente fija y la flecha hacia el agente de los libros
como origen (copia en código), nunca como desvío."""

from __future__ import annotations

import json
import shutil

from eim.data.library import CARDS_DIR
from eim.observability import catalog as C
from eim.observability import store_probes as P
from eim.observability import switches as S


def test_library_query_is_paused_until_both_variables_are_set():
    assert C.get("library.query").switch == "library_llm"
    off = S.off_reason("library_llm", env={})
    assert off and "EIM_LIBRARY_LLM=1" in off and "ANTHROPIC_API_KEY" in off
    assert S.off_reason("library_llm", env={"EIM_LIBRARY_LLM": "1"})          # falta la clave
    assert S.off_reason("library_llm", env={"ANTHROPIC_API_KEY": "sk-x"})     # falta encenderla
    assert "sk-x" not in S.off_reason("library_llm", env={"ANTHROPIC_API_KEY": "sk-x"})
    assert S.off_reason("library_llm", env={"EIM_LIBRARY_LLM": "1",
                                            "ANTHROPIC_API_KEY": "sk-x"}) is None


def test_literature_edge_is_an_origin_and_the_query_edge_is_not():
    assert ("library.cards", "agent.literature") in C.origin_edges()
    assert ("library.cards", "library.query") not in C.origin_edges()
    assert not C.problems()


def test_cards_probe_reports_a_fixed_source_that_loads():
    P._cache.clear()
    out = P.probe("library.cards", now=0.0)
    assert out["ok"] and out["items"] > 0 and out["files"] >= 1 and out["updated_ms"]
    assert out["summary_es"].startswith("Fuente fija") and "fichas" in out["summary_es"]
    assert P.probe("library.query") is None and P.probe("agent.literature") is None


def test_broken_cards_are_a_fault_never_an_exception(tmp_path):
    shutil.copytree(CARDS_DIR, tmp_path / "cards")
    f = next((tmp_path / "cards").glob("*.json"))
    data = json.loads(f.read_text(encoding="utf-8"))
    data["book_id"] = "otro_libro"                          # rompe la guarda del archivo
    f.write_text(json.dumps(data), encoding="utf-8")
    out = P.library_cards(tmp_path / "cards")
    assert not out["ok"] and out["summary_es"].startswith("Avería")
    empty = P.library_cards(tmp_path / "vacia")
    assert not empty["ok"] and empty["items"] == 0


def test_probe_is_cached_and_survives_a_failing_check(monkeypatch):
    P._cache.clear()
    calls = []
    monkeypatch.setitem(P.PROBES, "library.cards", lambda: calls.append(1) or {"ok": True})
    P.probe("library.cards", now=0.0)
    P.probe("library.cards", now=10.0)
    assert len(calls) == 1
    P.probe("library.cards", now=P.TTL_S + 1)
    assert len(calls) == 2

    def boom():
        raise RuntimeError("x")
    monkeypatch.setitem(P.PROBES, "library.cards", boom)
    P._cache.clear()
    assert P.probe("library.cards", now=0.0)["ok"] is False
    P._cache.clear()


def test_components_and_graph_show_the_truth(tmp_path):
    import threading

    import duckdb
    from fastapi import FastAPI

    from eim.api.obs import build_obs_router
    from eim.observability.indexer import Indexer
    from eim.observability.store import ObsStore
    from tests.local_client import LocalClient

    P._cache.clear()
    store = ObsStore(tmp_path / "obs.duckdb")
    app = FastAPI()
    app.include_router(build_obs_router(store, Indexer(store, tmp_path / "spool"),
                                        (duckdb.connect(), threading.Lock())))
    with LocalClient(app) as c:
        by = {x["id"]: x for x in c.get("/v2/obs/components").json()["items"]}
        cards, query = by["library.cards"], by["library.query"]
        assert cards["fixed"]["ok"] and not cards["idle"] and not cards["no_data"]
        assert query["off_reason"] and not query["idle"] and not query["no_data"]
        g = c.get("/v2/obs/graph").json()
        lit = next(e for e in g["edges"]
                   if e["source"] == "library.cards" and e["target"] == "agent.literature")
        assert lit["origin"] is True
        assert {"source": "library.cards", "target": "agent.literature"} \
            not in g["deviations"]["unseen"]
    store.close()


def test_each_question_emits_one_event_without_text(monkeypatch):
    import eim.api.library as L
    out = []
    monkeypatch.setattr(L, "service_event",
                        lambda comp, what, **kw: out.append((comp, what, kw)))
    L._record({"status": "ok", "puntos": [{"texto": "secreto", "fuente": "a#1"}],
               "passages_sent": 2, "dropped": 1, "resumen": "texto del libro"})
    L._record({"status": "no_data", "puntos": [], "passages_sent": 0, "dropped": 0})
    L._record({"status": "raro"})
    assert [o[0] for o in out] == ["library.query"] * 3
    assert [o[2]["status"] for o in out] == ["ok", "no_data", "degraded"]
    assert out[0][2]["detail"] == {"answer_status": "ok", "points": 1, "passages_sent": 2,
                                   "dropped": 1}
    assert "secreto" not in json.dumps(out) and "texto del libro" not in json.dumps(out)
