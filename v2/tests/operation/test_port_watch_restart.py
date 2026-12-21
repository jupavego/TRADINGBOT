"""El vigilante no confunde el socket del proceso que muere con el del nuevo (2026-12-21).

El 9 y el 21-dic de 2026, tras matar una API colgada por «latido detenido», la siguiente murió por
«puerto sin escuchar 136 s» sin haber escrito nada: el puerto que se vio abierto era el del proceso
anterior, que tardaba en morir con el disco lento, y el nuevo quedó juzgado con 120 s en vez de los
1 200 s de arranque.
"""

from __future__ import annotations

import json

from eim.operation import port_watch
from eim.operation.port_watch import PortWatch
from tests.operation.test_port_watch import Proc, Rig


def test_the_old_socket_is_not_taken_for_the_new_process():
    """Tras un reinicio el puerto sigue abierto un rato por el proceso que muere: no es «visto»,
    y el plazo de arranque cuenta desde que por fin se cierra (9 y 21-dic de 2026)."""
    answers = [True] * 6 + [False] * 30 + [True] + [False] * 5
    clock, script = {"t": 0.0}, iter(answers)
    watch = PortWatch(lambda: next(script), grace_s=1200, lost_s=120, clock=lambda: clock["t"],
                      inherited=True)
    out = []
    for _ in answers:
        clock["t"] += 30
        out.append(watch.check())
    assert out[:-1] == [None] * (len(answers) - 1) and watch.seen
    assert out[-1].startswith("puerto sin escuchar 120 s") and "no llegó" not in out[-1]


def test_waiting_for_a_free_port_never_blocks_on_an_unknown_probe():
    def broken():
        raise RuntimeError("rota")

    clock = {"t": 0.0}
    tick = lambda s: clock.__setitem__("t", clock["t"] + s)  # noqa: E731
    assert port_watch.wait_free(broken, lambda: clock["t"], tick, 180, 15) == (False, 0.0)
    assert port_watch.wait_free(lambda: True, lambda: clock["t"], tick, 60, 15) == (True, 60.0)


def test_a_restart_waits_for_the_dying_process_to_free_the_port(tmp_path, monkeypatch):
    """El relanzado no muere por el socket del proceso que se va: espera a que lo suelte."""
    rig = Rig(tmp_path, monkeypatch, lambda elapsed: elapsed < 200 or elapsed >= 700)
    procs = [Proc(polls=1), Proc(polls=60)]
    rig.wd._spawn = lambda c, e: procs.pop(0)
    rig.wd.run(max_starts=2)
    rows = [json.loads(x) for f in (tmp_path / "logs").glob("*.jsonl")
            for x in f.read_text(encoding="utf-8").splitlines()]
    reasons = [r["reason"] for r in rows if r["event"] == "proceso_reiniciado"]
    assert reasons == ["el proceso terminó (código 0)"] * 2
    [freed] = [r for r in rows if r["event"] == "puerto_liberado"]
    assert 150 <= freed["espera_s"] <= 200
