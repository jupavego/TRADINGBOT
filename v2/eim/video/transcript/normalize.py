"""Tiempos monótonos y dentro de la duración (T65, puro).

Toda transcripción (subtítulos o ASR, tramo a tramo) pasa por aquí antes de guardarse: inicios
no decrecientes, fin ≥ inicio, sin solapes (el fin de un tramo se recorta al inicio del
siguiente) y nada fuera de `[0, duración]`. Así el enlace `?t=<s>` de cada segmento es único.
"""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Raw:
    t0: float
    t1: float
    text: str
    confidence: float | None = None
    no_speech: float | None = None


def timeline(items: list[Raw], duration_s: float | None) -> list[Raw]:
    out: list[Raw] = []
    cap = float("inf") if duration_s is None else float(duration_s)
    for r in sorted(items, key=lambda x: (x.t0, x.t1)):
        text = " ".join(r.text.split())
        t0 = max(0.0, r.t0)
        if not text or t0 >= cap:
            continue
        t1 = min(max(t0, r.t1), cap)
        if out:
            prev = out[-1]
            t0 = max(t0, prev.t0)
            if prev.t1 > t0:
                out[-1] = replace(prev, t1=t0)
        out.append(replace(r, t0=t0, t1=max(t0, t1), text=text))
    return out


def shift(items: list[Raw], offset_s: float) -> list[Raw]:
    """Tiempos de un tramo de audio → tiempos del video."""
    return [replace(r, t0=r.t0 + offset_s, t1=r.t1 + offset_s) for r in items]
