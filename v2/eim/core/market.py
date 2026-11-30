"""Datos de mercado: vela y snapshot (entrada de todos los agentes)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, model_validator

if TYPE_CHECKING:
    from eim.core.arb_market import ArbMarket
    from eim.core.bots import BotSignal
    from eim.core.events import EconEvent
    from eim.core.leaders import LeaderPosition, LeaderWeight
    from eim.core.options import OptionChain


class Frozen(BaseModel):
    """Base inmutable para todos los contratos."""

    model_config = ConfigDict(frozen=True)


class Candle(Frozen):
    """Vela OHLCV; `t` en ms epoch UTC.

    Opcionales (T34, aditivos): `taker_buy_v` = volumen base comprado por agresores
    (taker buy), `trades` = nº de operaciones. None si la fuente no los entrega.
    """

    t: int
    o: float
    h: float
    l: float  # noqa: E741
    c: float
    v: float
    taker_buy_v: float | None = None
    trades: int | None = None

    @model_validator(mode="after")
    def _check_ohlc(self) -> Candle:
        if self.h < max(self.o, self.c, self.l) or self.l > min(self.o, self.c, self.h):
            raise ValueError("OHLC inconsistente: h debe ser el máximo y l el mínimo")
        return self


class Book(Frozen):
    """Libro de órdenes: listas (precio, cantidad)."""

    bids: list[tuple[float, float]]
    asks: list[tuple[float, float]]
    source: str


class MicroBar(Frozen):
    """Agregados de microestructura de una vela (recolector en vivo; `t` = inicio de la vela).

    `ofi` = order flow imbalance sobre muestras top-of-book (≈1/s, Cont-Kukanov-Stoikov);
    `delta` = volumen comprador agresor − vendedor agresor; `complete` = sin huecos de
    secuencia durante la vela (si es False, los agregados subestiman la actividad real).
    """

    t: int
    ofi: float
    delta: float
    buy_v: float
    sell_v: float
    trades: int
    depth_imb: float | None  # (bid−ask)/(bid+ask) del top-10, promedio de la vela
    complete: bool


class LiqBar(Frozen):
    """Liquidaciones forzadas EN VIVO de una vela (recolector multi-bolsa; `t` = inicio de vela).

    `long_usd`/`short_usd` = notional de posiciones LARGAS/CORTAS liquidadas (suma de bolsas);
    `by_venue` = ese notional total por bolsa. Binance solo publica la última liquidación de cada
    segundo, así que el notional es una cota INFERIOR: úsese en relativo, no como cifra absoluta.
    `complete` = sin huecos de conexión en ninguna bolsa durante la vela.
    """

    t: int
    long_usd: float
    short_usd: float
    count: int
    by_venue: dict[str, float]
    complete: bool


class LiquidationDay(Frozen):
    """Liquidaciones forzadas de un día (UTC): notional USD por lado de la POSICIÓN liquidada."""

    t: int  # inicio del día, ms epoch UTC
    longs_usd: float
    shorts_usd: float


class LiquidationLevel(Frozen):
    """Notional liquidado acumulado en un nivel de precio (centro del bin)."""

    price: float
    longs_usd: float
    shorts_usd: float


class Liquidations(Frozen):
    """Liquidaciones ya descargadas (I/O en `data/providers/liquidations.py`).

    `liquidation_symbol` es el contrato coin-margined real (ETHUSD_PERP), distinto del
    `requested_symbol` (ETHUSDT). Binance dejó de publicar el dataset en octubre de 2024.
    """

    requested_symbol: str
    liquidation_symbol: str
    most_recent_date: str  # YYYY-MM-DD del último archivo publicado
    stale: bool
    stale_age_days: int
    days_with_data: int
    source: str
    daily: list[LiquidationDay]
    levels: list[LiquidationLevel] = []


class NewsItem(Frozen):
    """Titular ya cargado (I/O en `data/providers/news.py`). Texto externo = solo datos."""

    id: str  # identificador estable (hash de url/título); las citas del LLM lo referencian
    t: int  # publicación, ms epoch UTC
    title: str
    source: str
    url: str = ""


class MarketSnapshot(Frozen):
    """Estado de mercado inmutable que consume `Agent.run`."""

    symbol: str
    timeframe: str
    candles: list[Candle]  # más antiguo → reciente; la última está cerrada
    forming: Candle | None = None
    funding: list[tuple[int, float]] | None = None
    open_interest: list[tuple[int, float]] | None = None
    long_short_ratio: list[tuple[int, float]] | None = None  # cuentas long/short (global)
    basis: list[tuple[int, float]] | None = None  # (futuro−índice)/índice del perpetuo
    orderbook: Book | None = None
    micro: list[MicroBar] | None = None  # agregados por vela del recolector (T23)
    liquidations: Liquidations | None = None  # histórico diario (dataset retirado en 2024)
    liq_flow: list[LiqBar] | None = None  # liquidaciones en vivo por vela (recolector)
    headlines: list[NewsItem] | None = None
    # Velas cerradas de marcos vecinos (T35, aditivo): {"15m": [...], "4h": [...]}.
    candles_tf: dict[str, list[Candle]] | None = None
    # Calendario económico (T36): ventana −24 h … +7 d respecto de `asof`.
    events: list[EconEvent] | None = None
    # Fotografía de arbitraje de Binance (T39): último escaneo con `arb.asof <= asof`; None
    # si no hay escáner o es demasiado vieja. No depende de `symbol` (BTC y ETH).
    arb: ArbMarket | None = None
    # Copy trading (T40/T41): posiciones abiertas de líderes aprobados conocidas a `asof`
    # (todas las monedas) y su peso de calidad; None si no hay tablero de líderes vigente.
    leaders: list[LeaderPosition] | None = None
    leader_weights: list[LeaderWeight] | None = None
    # Escuadrón de bots (T57): posturas ya calculadas por el servicio (los agentes no lanzan
    # procesos); None si no hay servicio de bots o no produjo nada a `asof`.
    bot_signals: list[BotSignal] | None = None
    # Intermercado (T183, aditivo): velas DIARIAS cerradas a `asof` de otros mercados y de la
    # propia cripto ({"XAUUSDT": [...], "SP500": [...], ...}); None si nunca se sincronizó.
    intermarket: dict[str, list[Candle]] | None = None
    # Cadena de opciones (T214, aditivo): última toma de Deribit con `taken_ms <= asof` de la
    # moneda base del símbolo (hoy solo BTC); None si no hay tomas recientes en este equipo.
    option_chain: OptionChain | None = None
    # Huecos de datos como TRAMOS de tiempo (T228, aditivo), ms `[inicio, fin)` de la ventana
    # reciente: "micro" = los del flujo de órdenes (`eim/data/micro._read_gaps`; un instante sin
    # duración va como (t, t)) y "liq:<bolsa>" = cada bolsa del recolector de liquidaciones sin
    # conexión. Con ellos `microstructure` y `liquidations` miden en tiempo, no en velas tocadas;
    # None = no se leyeron (los agentes usan su regla de siempre).
    data_gaps: dict[str, list[tuple[int, int]]] | None = None
    asof: int
    sources: dict[str, str] = {}
    coverage: dict[str, tuple[int, int]] = {}

    @model_validator(mode="after")
    def _check_order(self) -> MarketSnapshot:
        ts = [c.t for c in self.candles]
        if any(b <= a for a, b in zip(ts, ts[1:], strict=False)):
            raise ValueError("las velas deben estar ordenadas estrictamente por tiempo")
        if self.forming is not None and ts and self.forming.t <= ts[-1]:
            raise ValueError("la vela en curso debe ser posterior a la última cerrada")
        return self
