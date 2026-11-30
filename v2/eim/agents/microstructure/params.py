"""Parámetros del agente `microstructure`."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class MicrostructureParams(BaseModel):
    model_config = ConfigDict(frozen=True)

    window: int = 6  # velas recientes que forman la señal (OFI, delta, divergencia)
    min_bars: int = 24  # velas con datos de recolección mínimas (historia para el z-score)
    min_window_bars: int = 3  # velas de la ventana con datos para emitir señal
    vol_window: int = 48  # velas para volatilidad realizada
    vol_long_window: int = 200  # referencia para detectar expansión de volatilidad
    vol_expansion: float = 1.5  # razón corta/larga que se advierte
    # Fracción que degrada el reporte. T228: con los tramos de hueco en el snapshot
    # (`data_gaps["micro"]`) es la del TIEMPO de los últimos `gap_window_days` sin datos o en
    # hueco, igual en todos los marcos; sin ellos, la de siempre (velas con algún hueco).
    max_incomplete: float = 0.3
    gap_window_days: float = 7.0  # ventana reciente fija de la medida en tiempo (T228)
    gap_instant_ms: int = 1000  # un hueco anotado sin duración cuenta 1 s (T228)
    w_ofi: float = 0.4
    w_delta: float = 0.3
    w_depth: float = 0.15
    w_divergence: float = 0.15
    z_scale: float = 2.0  # tanh(z / z_scale): z=2 ≈ 76 % del peso
    price_move: float = 0.0005  # |retorno| mínimo para evaluar divergencia precio/CVD
    max_confidence: float = 0.6  # señal de corto plazo: nunca alta confianza
    horizon_bars: int = 3
