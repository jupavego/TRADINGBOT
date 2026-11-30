"""T228: los huecos de datos como TRAMOS de tiempo, para que los agentes midan en tiempo (sin red).

`MarketSnapshot.data_gaps` lleva la ventana reciente de cada fuente:
- `"micro"`: los tramos de hueco del flujo de órdenes, los mismos que marcan velas incompletas
  (`eim.data.micro._read_gaps`, con o sin `EIM_MICRO_IGNORE_LIQ_GAPS`): los de la captura HFT con
  su duración y los instantes de `micro/gaps` como `(t, t)`.
- `"liq:<bolsa>"`: el tiempo que cada bolsa del recolector de liquidaciones estuvo sin conexión.
  El recolector solo apunta el instante de cada fallo (`liq:<bolsa>` en `micro/gaps`), pero late
  cada `ALIVE_MS` por bolsa conectada (`alive:<bolsa>` en `micro/liqs`): una caída dura desde el
  fallo hasta la marca de vida siguiente de esa bolsa, y un silencio de marcas de más de
  `SILENCE_MS` también es caída (el proceso entero parado no apunta fallos).
"""

from __future__ import annotations

from bisect import bisect_right
from pathlib import Path

from eim.data import liq_flow, micro

DAY_MS = 86_400_000
MICRO_SPAN_MS = 8 * DAY_MS      # la ventana del agente (7 d) y un día de margen
LIQ_SPAN_MS = 2 * DAY_MS        # la del agente (24 h) y otro día
VENUES = ("binance", "bybit", "okx")   # las de `eim/data/collectors/liq_ws.WS` (un test lo vigila)
ALIVE_MS = 30_000               # `liq_ws.ALIVE_SECS`
SILENCE_MS = 3 * ALIVE_MS       # sin marca de vida en 90 s: la bolsa no estaba conectada

Span = tuple[int, int]


def read_micro_gaps(root: str | Path, symbol: str, end: int,
                    span_ms: int = MICRO_SPAN_MS) -> list[Span]:
    """Tramos de hueco del flujo de órdenes que tocan `[end − span_ms, end)`, recortados."""
    start = end - span_ms
    spans = micro._read_gaps(Path(root), symbol, start, end)
    return sorted((max(a, start), min(b, end)) for a, b in spans if b >= start and a < end)


def downtime(gaps: list[tuple[int, str]], alive: list[tuple[int, str]], start: int,
             end: int, venues: tuple[str, ...] = VENUES) -> dict[str, list[Span]]:
    """Tramos sin conexión por bolsa en `[start, end)` (función pura).

    gaps: (t, bolsa) de cada fallo · alive: (t, bolsa) de cada marca de vida. Una bolsa sin ninguna
    marca ni fallo en la ventana estuvo fuera toda la ventana."""
    out: dict[str, list[Span]] = {}
    for v in venues:
        marks = sorted(t for t, w in alive if w == v)
        spans: list[Span] = []
        for g in sorted(t for t, w in gaps if w == v):
            i = bisect_right(marks, g)
            spans.append((g, marks[i] if i < len(marks) else end))
        spans += [(a + ALIVE_MS, b) for a, b in zip(marks, marks[1:], strict=False)
                  if b - a > SILENCE_MS]
        if marks and end - marks[-1] > SILENCE_MS:
            spans.append((marks[-1] + ALIVE_MS, end))
        if not marks and not spans:
            spans.append((start, end))
        out[f"liq:{v}"] = sorted((max(a, start), min(b, end)) for a, b in spans
                                 if b > start and a < end)
    return out


def read_liq_downtime(root: str | Path, symbol: str, end: int,
                      span_ms: int = LIQ_SPAN_MS) -> dict[str, list[Span]]:
    """`downtime` de las bolsas en `[end − span_ms, end)`; {} si el recolector no dejó nada en la
    ventana (sin recolector, el agente ya se queda sin datos)."""
    root, start = Path(root), end - span_ms
    gaps = [(t, s.split(":", 1)[1]) for t, s in liq_flow._read(
        root, "gaps", symbol, "t, stream", "stream LIKE 'liq:%'", start, end)]
    alive = [(t, v.split(":", 1)[1]) for t, v in liq_flow._read(
        root, "liqs", symbol, "t, venue", "venue LIKE 'alive:%'", start, end)]
    if not gaps and not alive:
        return {}
    return downtime(gaps, alive, start, end)


def read_data_gaps(root: str | Path, symbol: str, end: int, *, with_micro: bool,
                   with_liq: bool) -> dict[str, list[Span]] | None:
    """Lo que va en `MarketSnapshot.data_gaps` para las fuentes presentes; None si ninguna."""
    out: dict[str, list[Span]] = {}
    if with_micro:
        out["micro"] = read_micro_gaps(root, symbol, end)
    if with_liq:
        out |= read_liq_downtime(root, symbol, end)
    return out or None
