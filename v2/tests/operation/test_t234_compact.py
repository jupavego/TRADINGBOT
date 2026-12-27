"""T234: con horas atrasadas, la compactación se repite a los 5 min en vez de a la hora."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from eim.operation import supervisor as sup


@pytest.mark.parametrize(("joined", "wait"), [
    (sup.COMPACT_DIRS, sup.COMPACT_BEHIND_MS),
    (sup.COMPACT_DIRS - 1, sup.COMPACT_EVERY_MS),
    (0, sup.COMPACT_EVERY_MS),
])
def test_a_full_pass_comes_back_sooner(monkeypatch, joined, wait):
    calls = []

    def fake(_root, now, max_dirs):
        calls.append((now, max_dirs))
        return [("d", 2, 3)] * joined
    monkeypatch.setattr(sup, "compact_closed", fake)
    op = SimpleNamespace(_compact_at=0, data_dir="x",
                         log=SimpleNamespace(write=lambda *_a, **_k: None))
    sup.Operation.compact_micro_if_due(op, 1_000)
    assert calls == [(1_000, sup.COMPACT_DIRS)] and op._compact_at == 1_000 + wait
    sup.Operation.compact_micro_if_due(op, 1_000 + wait - 1)
    assert len(calls) == 1
    sup.Operation.compact_micro_if_due(op, 1_000 + wait)
    assert len(calls) == 2


def test_an_error_waits_the_full_hour(monkeypatch):
    def boom(*_a, **_k):
        raise OSError("disco")
    monkeypatch.setattr(sup, "compact_closed", boom)
    op = SimpleNamespace(_compact_at=0, data_dir="x",
                         log=SimpleNamespace(write=lambda *_a, **_k: None))
    sup.Operation.compact_micro_if_due(op, 1_000)
    assert op._compact_at == 1_000 + sup.COMPACT_EVERY_MS
