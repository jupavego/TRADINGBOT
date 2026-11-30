"""T228: cuánto falta o falla un dato, medido en TIEMPO y en una ventana reciente fija.

Antes, `microstructure` y `liquidations` contaban **velas tocadas**: un segundo de hueco marcaba la
vela entera, y la vela de 4 h tiene cuatro veces más exposición que la de 1 h (y en `liquidations`
la ventana eran 24 velas: 4 días en 4 h, uno en 1 h). Con la misma captura, 4 h salía `degraded`
casi siempre y 1 h casi nunca (`PLAN/notas/T228_veto_4h.md`). Aquí se mide la fracción del tiempo
reciente sin datos o con huecos: el mismo patrón de huecos da la misma cifra en cualquier marco.

Funciones puras sobre tramos `(inicio, fin)` en ms, semiabiertos `[inicio, fin)`.
"""

from __future__ import annotations

Span = tuple[int, int]
HOUR_MS = 3_600_000
DAY_MS = 86_400_000


def merge(spans: list[Span]) -> list[Span]:
    """Une los tramos que se solapan o se tocan; devuelve una lista ordenada y disjunta."""
    out: list[Span] = []
    for a, b in sorted(s for s in spans if s[1] > s[0]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def widen(spans: list[Span], min_ms: int) -> list[Span]:
    """Un hueco anotado sin duración (un instante de reconexión) cuenta como `min_ms`: perdió
    algo, pero no se sabe cuánto. Los tramos con duración se dejan como están."""
    return [(a, max(b, a + min_ms)) for a, b in spans]


def clip(spans: list[Span], start: int, end: int) -> list[Span]:
    return [(max(a, start), min(b, end)) for a, b in spans if b > start and a < end]


def length(spans: list[Span]) -> int:
    return sum(b - a for a, b in merge(spans))


def bar_step(ts: list[int]) -> int | None:
    """El paso de la rejilla: la menor diferencia positiva entre marcas consecutivas."""
    diffs = [b - a for a, b in zip(ts, ts[1:], strict=False) if b > a]
    return min(diffs) if diffs else None


def empty_slots(grid: list[int], have: set[int], step: int) -> list[Span]:
    """Las velas de la rejilla sin ningún dato: tiempo entero sin datos."""
    return [(t, t + step) for t in grid if t not in have]


def missing_fraction(gaps: list[Span], empty: list[Span], start: int, end: int,
                     instant_ms: int) -> float | None:
    """Fracción de `[start, end)` sin datos (velas vacías) o en hueco; None si la ventana es
    vacía. El tiempo que cae a la vez en un hueco y en una vela vacía cuenta una vez."""
    if end <= start:
        return None
    return length(clip(widen(gaps, instant_ms) + empty, start, end)) / (end - start)
