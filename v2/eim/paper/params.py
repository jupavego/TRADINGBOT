"""Parámetros del bróker simulado: ejecución, retroalimentación y los 3 perfiles (sin números
mágicos en la lógica)."""

from __future__ import annotations

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    model_serializer,
    model_validator,
)

from eim.backtest.params import CostParams
from eim.paper.adaptive_params import AdaptiveParams
from eim.paper.caps import CapParams, phase2_caps, with_loss_limits
from eim.paper.ladder_params import SYMBOL_SPECS, LadderParams, SymbolSpec, spec_for  # noqa: F401

FAMILIES: dict[str, str] = {
    "consenso": "Consenso de agentes",
    "sugerencias": "Operaciones sugeridas",
    "escenarios": "Escenarios proyectados",
    "agentes": "Agentes individuales",
    "indicadores": "Indicadores técnicos",
    "literatura": "Literatura (reglas de los libros, T54)",
    "contrarias": "Contrarias",
    "base": "Posición base (mínimo de abiertas)",
    "ppp": "Entradas propias de la escalera (PPP)",
    "control": "Control aleatorio",
}


class ExecParams(BaseModel):
    """Mecánica de la simulación. Costos: tarifa regular de Binance (`CostParams`)."""

    model_config = ConfigDict(frozen=True)

    costs: CostParams = CostParams()
    timeframes: tuple[str, ...] = ("15m", "1h", "4h")   # marcos de decisión (T48)
    # T143 (3): puerta de marcos por costo. Un marco cuyo costo medio en R llegue a
    # `tf_max_cost_r` deja de operar en los perfiles (la sombra sigue midiéndolo, así que vuelve
    # solo si abarata). Con menos de `tf_cost_min_n` operaciones de sombra en ese marco se usa la
    # medición de T136. Ver `eim/paper/tf_gate.py`. **Apagada por defecto (None)**: el valor por
    # defecto es la configuración de T31, que no cambia hasta su cierre (◆ 2026-11-10); la corrida
    # aparte de T143 la enciende (`eim/paper/t143_config.py`).
    tf_max_cost_r: float | None = None
    tf_cost_min_n: int = 50
    # T179 (◆ 2026-11-17): la puerta decide por perfil y marco, con la sombra que cada perfil
    # aceptaría calibrada con su libro (`eim/paper/tf_gate_profile.py`), y un marco cerrado solo
    # deja de abrir posiciones nuevas. No entra en `exec_fingerprint` (no cambia la sombra).
    # Apagada por defecto (T31 intacta); la enciende la corrida aparte de T143.
    tf_gate_by_profile: bool = False
    # T143 (1b): la entrada a mercado pasa a orden límite al precio pedido, vigente
    # `maker_entry_bars` velas: comisión de creador (2 pb) en vez de tomador (5 pb). Medido
    # emparejado en `reports/t143_maker.md` (costo −0,0432 R, neto +0,0422 R [IC95 % +0,0417,
    # +0,0427]) solo en 1 h y 4 h: el banco no tiene operaciones de 15 m. Entra en
    # `exec_fingerprint`: cambia la sombra, así que la evidencia anterior no se mezcla. Vacío por
    # defecto (T31 intacta); la corrida aparte de T143 pone ("1h", "4h").
    maker_entry_timeframes: tuple[str, ...] = ()
    maker_entry_bars: float = 1.0
    # T189 (fase 3, regla del usuario: el costo se adapta solo): marcos con entrada límite
    # ADOPTADA tras su veredicto, cada uno con su instante (UTC, ms). A diferencia de
    # `maker_entry_timeframes`, solo convierte las ideas posteriores a ese instante: la sombra y
    # los libros no se reescriben hacia atrás. Lo fija la mesa desde `data/paper/asym/adopted.json`
    # (`eim/paper/asym/adoption.py`). No entra en `exec_fingerprint` (como `live_first_from_ms`):
    # la columna `kind` del libro fijo dice, operación a operación, cómo se entró.
    maker_from_ms: tuple[tuple[str, int], ...] = ()
    # T194 (◆ del usuario 2026-11-18): desde este instante (UTC, ms) se encienden solos, para las
    # decisiones posteriores, el riesgo con costos y el freno gradual en lugar del todo o nada
    # (`ProfileParams.phase2_from_ms`, que la mesa copia de aquí). La API lo fija al cierre de
    # T31 (`EIM_PAPER_PHASE2_FROM`). None = apagado. No entra en `exec_fingerprint`.
    phase2_from_ms: int | None = None
    # T233 (◆ del usuario 2026-12-22): desde este instante, límites de pérdida diaria y semanal en
    # los perfiles (`caps.with_loss_limits`), solo para lo posterior. La API lo lee de
    # `data/paper/loss_limits.json` (`eim/paper/loss_limits.py`). No entra en `exec_fingerprint`.
    loss_limits_from_ms: int | None = None
    # T182 (◆ del usuario 2026-11-18): lo vivo manda. Encendido, (1) los libros de los perfiles
    # (capital, balance, Historial) solo toman ideas decididas en tiempo real (`origin = vivo`);
    # (2) lo reconstruido solo pesa en el aprendizaje como opinión inicial acotada a `prior_cap`
    # operaciones, que se diluye con cada cierre vivo (`eim/paper/prior.py`); y (3) el servicio se
    # pone al día solo con las velas que falten (`service.catch_up`), sin botón. No entra en
    # `exec_fingerprint` (no cambia la sombra). Apagado por defecto: el valor por defecto es la
    # configuración de T31, que no cambia hasta su cierre (2026-11-27). `live_first_from_ms` lo
    # enciende SOLO desde ese instante (UTC, ms) sin reiniciar nada: la API lo fija al cierre de
    # T31 (`EIM_PAPER_LIVE_FIRST_FROM`, `api/config.py`). None = solo con `live_first`.
    live_first: bool = False
    live_first_from_ms: int | None = None
    prior_cap: float = Field(8.0, ge=0.0)

    def live_first_on(self, now_ms: int) -> bool:
        """¿Manda lo vivo en este instante? (T182)"""
        return self.live_first or (self.live_first_from_ms is not None
                                   and now_ms >= self.live_first_from_ms)
    path_tf: str = "15m"             # camino del precio para llenar y salir
    min_risk_frac: float = 0.001     # SL a menos de 0,1 % del precio = geometría inválida
    funding_8h_assumed: float = 0.0001   # solo donde falta el funding real
    cooldown_bars: int = 1           # velas de espera tras cerrar antes de reentrar
    # Break-even+ (T48b): tras avanzar `be_trigger_r` R, desde la vela siguiente el SL pasa a
    # entrada + costo estimado + `be_lock_r` R (la salida queda en ganancia neta). 0 lo desactiva.
    # Evidencia (simulación exacta, 4.034 ops): acierto 1 h 37 → 44 %, 4 h 38 → 48 %, con R medio
    # igual o mejor; en 15 m empeora la expectativa → solo en `be_timeframes`.
    be_trigger_r: float = 1.0
    be_lock_r: float = 0.1
    be_cover_costs: bool = True
    be_timeframes: tuple[str, ...] = ("1h", "4h")
    est_cost_frac: float = 0.0016    # costo ida y vuelta estimado (fracción del precio)
    # Tendencia del marco mayor por marco de decisión: (marco, EMA rápida, EMA lenta). En 4 h se
    # usa el propio 4 h con EMAs largas (≈ tendencia diaria). Evidencia: a favor rinde mejor en 3/3.
    htf: dict[str, tuple[str, int, int]] = {"15m": ("1h", 21, 55), "1h": ("4h", 21, 55),
                                            "4h": ("4h", 50, 200)}


class FeedbackParams(BaseModel):
    """Retroalimentación: expectativa en R contraída hacia 0 y con decaimiento.

    m = Σ wᵢ·rᵢ / (Σ wᵢ + prior_n), wᵢ = 0,5^(antigüedad/half_life). Peso = 1 + gain·m acotado.
    Pausa si m + z_pause·se < 0 con muestra ≥ n_min (claramente negativa); mientras la muestra es
    menor que n_min la estrategia está «en observación» con peso `observe_w`.
    """

    model_config = ConfigDict(frozen=True)

    prior_n: float = 10.0
    half_life: float = 40.0
    n_min: int = 8
    gain: float = 1.5
    w_min: float = 0.25
    w_max: float = 2.0
    z_pause: float = 1.0
    observe_w: float = 0.5


class ProfileParams(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    description: str
    initial_equity: float = 10_000.0
    # Suelo de la cuenta (T107): con el capital REALIZADO en esta fracción del inicial o por
    # debajo, el perfil queda AGOTADO: deja de abrir y mantiene lo abierto hasta su cierre. Por
    # debajo de ese suelo el riesgo por operación no alcanza para nada negociable. Sin recargas.
    min_equity_frac: float = Field(0.01, ge=0.0, lt=1.0)
    risk_pct: float                  # fracción del capital arriesgada hasta el SL (× peso)
    max_leverage: int
    max_open: int                    # posiciones + órdenes abiertas a la vez
    min_conf: float
    min_rr: float
    families: frozenset[str]
    allow_hedge: bool                # largo y corto a la vez (subcuentas por estrategia)
    follow_synthesis: bool           # exige ir a favor del sesgo de la síntesis
    min_syn_bias: float = 0.1
    liq_buffer: float = 2.0          # distancia a liquidación ≥ liq_buffer × distancia al SL
    # T48b: costo estimado ida y vuelta (taker 0,05 % ×2 + deslizamiento típico ≈ 0,03 % ×2) y
    # máximo que se acepta pagar en R. Evidencia (4.034 ops): costo < 0,1 R → −0,10 R/op;
    # > 0,3 R → −0,63 R/op. En 15 m el costo medio era 0,48 R por operación.
    est_cost_frac: float = 0.0016
    max_cost_r: float = 0.2
    # T136 (1) / T143 (2): el riesgo presupuestado incluye el costo de ida y vuelta, así que la
    # pérdida al SL inicial es exactamente `risk_pct` del capital. Sin esto, quien declara 1 %
    # arriesga `1 % · (1 + costo en R)` —0,1734 R de media en el banco de T131, ≈ 17 % de más—, y
    # un riesgo declarado que no es el real hace que todos los topes (`caps`, apalancamiento,
    # colchón de liquidación) midan otra cosa. La corrección es **por operación**
    # (`risk_budget.budget_distance`), no un multiplicador plano: con el stop lejos apenas encoge
    # la cantidad y con el stop pegado la encoge mucho. Apagado en los perfiles de T31 hasta su
    # cierre (◆ 2026-11-10); encendido en la corrida aparte de T143 (`eim/paper/t143_config.py`).
    risk_includes_costs: bool = False
    require_htf: bool = False        # exige ir a favor de la tendencia del marco mayor
    min_risk_fill: float = 0.25      # si el margen no alcanza para ≥ 25 % del riesgo: rechazo
    # Mínimo de operaciones abiertas: si hay menos de `min_open` posiciones, la primera señal a
    # mercado que solo incumpla filtros BLANDOS (confianza, R:B ≥ `floor_min_rr`, síntesis,
    # «solo lo probado», costo ≤ `floor_max_cost_r`) entra con riesgo × `floor_weight`. Pausas,
    # tendencia mayor, cupo, cobertura y margen siguen siendo vetos duros. Queda marcada
    # «mínimo» en el libro. 0 lo desactiva.
    min_open: int = 0
    # Lo mismo para las órdenes de entrada pendientes (límites sin llenar): con menos de
    # `min_pending`, la primera idea LÍMITE que solo incumpla filtros blandos se coloca.
    min_pending: int = 0
    floor_weight: float = 0.5
    floor_min_rr: float = 1.0
    floor_max_cost_r: float = 0.3    # costo ida y vuelta máximo (en R) que tolera el mínimo
    # Salida: "tp" (SL/TP/BE/tiempo de la sombra) o "ladder" (SL dinámico por escalones, sin TP
    # ni tiempo; se simula en el libro porque los escalones dependen de la cantidad en USDT). Desde
    # T109 los cuatro perfiles salen con "ladder"; el modo sigue siendo un parámetro para poder
    # medir cada salida por separado (T111) y para la elección dinámica de ◆1 (T113/T114).
    # T135: "adaptativo" lleva al libro una política de T132 (`adaptive.py`). Ningún perfil lo usa.
    exit_mode: Literal["tp", "ladder", "adaptativo"] = "tp"
    ladder: LadderParams | None = None
    adaptive: AdaptiveParams | None = None
    symbols: tuple[str, ...] | None = None   # None = todos los símbolos de la mesa
    feedback: FeedbackParams = FeedbackParams()
    caps: CapParams = CapParams()    # topes de riesgo (apagados por defecto)
    # T194 (fase 2): desde este instante, riesgo con costos y freno gradual en lugar del todo o
    # nada, solo para las decisiones posteriores. Lo copia la mesa de `ExecParams.phase2_from_ms`.
    # T187 (fase 3): reglas de riesgo adoptadas tras su veredicto, (regla, instante): "t187b" una
    # idea un solo riesgo, "t187c" el peso no sube por rasguños. Ninguno de los dos entra en el
    # volcado que firma `params_fingerprint` (ver `_without_unused_exit`): el instante es la
    # frontera, como el de «lo vivo manda» (T182), y queda escrito en la bitácora y en
    # `data/paper/asym/adopted.json`.
    phase2_from_ms: int | None = None
    asym_from_ms: tuple[tuple[str, int], ...] = ()
    loss_limits_from_ms: int | None = None   # T233: lo copia la mesa; fuera de la firma

    @model_validator(mode="after")
    def _coherent(self) -> ProfileParams:
        if self.exit_mode == "ladder" and self.ladder is None:
            raise ValueError(f"{self.id}: exit_mode 'ladder' exige parámetros de escalera")
        if (self.exit_mode == "adaptativo") != (self.adaptive is not None):
            raise ValueError(f"{self.id}: exit_mode 'adaptativo' y `adaptive` van juntos: una "
                             "política sin su modo, o el modo sin política, no significa nada")
        if self.adaptive is not None and self.ladder is not None:
            raise ValueError(f"{self.id}: una sola salida por perfil (escalera o adaptativa)")
        if self.ladder is not None or self.adaptive is not None:
            for s in self.symbols or ():
                spec_for(s)          # falla aquí, al construir el perfil, no al operar
        return self

    @field_serializer("families", when_used="json")
    def _families_in_order(self, v: frozenset[str]) -> list[str]:
        """Siempre en el mismo orden: el de un `frozenset` cambia en cada proceso, y con él
        cambiaba la huella del perfil. Los `event_id` que la llevan eran otros en cada arranque de
        la API y el Observatorio guardó cada decisión una vez por reinicio (2026-12-10)."""
        return sorted(v)

    @model_serializer(mode="wrap")
    def _without_unused_exit(self, handler):
        """Sin salida adaptativa, `adaptive` no aparece en el volcado.

        `params_fingerprint` y el Observatorio firman este volcado: con un `"adaptive": null` nuevo
        cambiaría la versión de los cuatro perfiles sin que hubiera cambiado nada en ellos.
        """
        data = handler(self)
        if data.get("adaptive") is None:
            data.pop("adaptive", None)
        # T194/T187: instantes de encendido, fuera de la firma (la frontera es el instante)
        data.pop("phase2_from_ms", None)
        data.pop("asym_from_ms", None)
        data.pop("loss_limits_from_ms", None)
        return data

    # --- T194 (fase 2) y T187 (fase 3): lo que vale en el instante de cada decisión --------
    def phase2_on(self, t: int) -> bool:
        return self.phase2_from_ms is not None and t >= self.phase2_from_ms

    def costs_in_risk(self, t: int) -> bool:
        """¿Incluye el riesgo el costo de ida y vuelta para una decisión en `t`?"""
        return self.risk_includes_costs or self.phase2_on(t)

    def caps_at(self, t: int) -> CapParams:
        """Topes vigentes en `t`: desde la fase 2, el freno gradual en lugar del todo o nada; desde
        T233, además, los límites de pérdida diaria y semanal."""
        caps = phase2_caps(self.caps) if self.phase2_on(t) else self.caps
        if self.loss_limits_from_ms is not None and t >= self.loss_limits_from_ms:
            caps = with_loss_limits(caps, self.risk_pct, self.loss_limits_from_ms)
        return caps

    def adopted(self, rule: str, t: int) -> bool:
        """¿Está adoptada la regla `rule` (T187) para una decisión en `t`?"""
        return any(r == rule and t >= since for r, since in self.asym_from_ms)

    @property
    def stop_driven(self) -> bool:
        """¿Gestiona la posición el stop de su salida (escalera o adaptativa), y no la sombra?"""
        return self.exit_mode != "tp"

    @property
    def fine_tf(self) -> str | None:
        """Marco de las velas finas que este perfil necesita, si necesita alguno."""
        src = self.ladder or self.adaptive
        return src.fine_tf if src is not None else None


# Escalera por perfil (T108). Los umbrales van en R (◆6 de T106) porque en USDT los tres perfiles
# no son comparables: con 10.000 USDT de capital, +5 USDT son 0,100 R en el Conservador (riesgo
# 0,5 %) pero +15 USDT son solo 0,075 R en el Agresivo (riesgo 2 %), así que el Agresivo
# protegería ANTES que el Conservador. Estos valores son la traducción exacta a R de los
# 5/2,5 · 10/5 · 15/7,5 USDT del encargo, con el capital inicial: son el punto de partida del
# experimento, no un óptimo. T111 mide la sensibilidad (0,1 · 0,25 · 0,5 · 1,0 R) y decide.
# `be_with_ladder=True` por ◆3: BE+ y escalones conviven (el stop vigente es el mejor de los dos).
# T109 los enciende (`exit_mode="ladder"`) sin cambiar sus entradas: ni el veto de una posición
# por vela y lado ni el freno propio del control (cada perfil conserva sus mínimos y sus `caps`).
_AS_PROFILE = {"basis": "r", "be_with_ladder": True, "one_per_bar": False, "brake": False}
LADDER_BY_PROFILE: dict[str, LadderParams] = {
    "conservador": LadderParams(first_r=0.100, step_r=0.050, **_AS_PROFILE),
    "moderado": LadderParams(first_r=0.100, step_r=0.050, **_AS_PROFILE),
    "agresivo": LadderParams(first_r=0.075, step_r=0.0375, **_AS_PROFILE),
}


# Evidencia en sombra (BTC y ETH, 3–21 oct 2026, reports/profile_caps.md): con tope 3 % + freno 5 %
# el Agresivo en BTC pasa de −52 % a −14 % (ETH +12 % → +9 %); el Moderado de −11 % a −10 %.
PROFILE_CAPS = CapParams(max_dir_risk=0.03, dd_brake=0.05)

PROFILES: tuple[ProfileParams, ...] = (
    ProfileParams(
        id="conservador", name="Conservador",
        description="Solo lo ya probado (≥ 10 operaciones con expectativa positiva), a favor "
                    "de la síntesis y de la tendencia mayor, costo ≤ 0,12 R; 0,5 % de riesgo, "
                    "hasta 3x. Mantiene al menos 1 posición abierta y 1 orden pendiente (riesgo "
                    "reducido). Sale solo por su stop: inicial o dinámico por escalones.",
        risk_pct=0.005, max_leverage=3, max_open=3, min_conf=0.3, min_rr=1.5,
        min_open=1, min_pending=1,
        families=frozenset({"consenso", "sugerencias", "escenarios", "agentes", "indicadores",
                            "base"}),
        allow_hedge=False, follow_synthesis=True, max_cost_r=0.12, require_htf=True,
        # solo lo ya probado: sin peso en observación y pausa ante expectativa negativa
        exit_mode="ladder", ladder=LADDER_BY_PROFILE["conservador"],
        feedback=FeedbackParams(gain=1.0, w_min=0.25, w_max=1.5, n_min=10, z_pause=0.0,
                                observe_w=0.0)),
    ProfileParams(
        id="moderado", name="Moderado",
        description="Todas las familias direccionales salvo las contrarias, a favor de la "
                    "tendencia mayor, costo ≤ 0,15 R; 1 % de riesgo, hasta 5x. Mantiene al menos 2 "
                    "posiciones abiertas y 1 orden pendiente. Tope de riesgo abierto del 3 % por "
                    "dirección y freno de entradas si cae 5 % desde el máximo. Sale solo por su "
                    "stop: inicial o dinámico por escalones.",
        risk_pct=0.01, max_leverage=5, max_open=6, min_conf=0.15, min_rr=1.3,
        min_open=2, min_pending=1,
        families=frozenset({"consenso", "sugerencias", "escenarios", "agentes", "indicadores",
                            "base"}),
        allow_hedge=True, follow_synthesis=False, max_cost_r=0.15, require_htf=True,
        exit_mode="ladder", ladder=LADDER_BY_PROFILE["moderado"],
        feedback=FeedbackParams(z_pause=0.0, observe_w=0.25), caps=PROFILE_CAPS),
    ProfileParams(
        id="agresivo", name="Agresivo",
        description="Todo el abanico (incluidas las contrarias) a favor de la tendencia mayor; "
                    "2 % de riesgo, hasta 10x, explora más y refuerza rápido lo que gana. Mantiene "
                    "al menos 3 posiciones abiertas y 2 órdenes pendientes. Tope de riesgo abierto "
                    "del 3 % por dirección y freno de entradas si cae 5 % desde el máximo. Sale "
                    "solo por su stop: inicial o dinámico por escalones.",
        risk_pct=0.02, max_leverage=10, max_open=10, min_conf=0.0, min_rr=1.1,
        min_open=3, min_pending=2,
        families=frozenset({"consenso", "sugerencias", "escenarios", "agentes", "indicadores",
                            "base", "contrarias"}),
        allow_hedge=True, follow_synthesis=False, max_cost_r=0.2, require_htf=True,
        exit_mode="ladder", ladder=LADDER_BY_PROFILE["agresivo"],
        feedback=FeedbackParams(gain=2.5, w_min=0.25, w_max=3.0, half_life=20, n_min=6,
                                z_pause=0.0, observe_w=0.5), caps=PROFILE_CAPS),
)


PPP_ID = "ppp_btcusdt"
PROFILES = PROFILES + (
    ProfileParams(
        id=PPP_ID, name="Progressive Profit Protection — BTCUSDT",
        description="BTCUSDT, simulado. SL inicial por riesgo (0,5 % del capital) y, al llegar a "
                    "+10 USDT netos, SL dinámico por escalones de +5 USDT que nunca retrocede. "
                    "Sin TP final ni cierre por tiempo: cierra solo al tocar el SL vigente. "
                    "A favor de la síntesis y de la tendencia mayor; hasta 2 posiciones, 5x.",
        risk_pct=0.005, max_leverage=5, max_open=2, min_conf=0.3, min_rr=1.3,
        families=frozenset({"consenso", "sugerencias", "escenarios", "agentes", "indicadores",
                            "ppp"}),
        allow_hedge=False, follow_synthesis=True, max_cost_r=0.15, require_htf=True,
        exit_mode="ladder", ladder=LadderParams(), symbols=("BTCUSDT",),
        # aprende de SUS PROPIOS cierres (`ladder_book.LadderRisk`), no de la sombra con TP:
        # peso fijo 1 (jamás sube el tamaño tras una pérdida) y pausa si una estrategia o
        # contexto rinde con expectativa claramente negativa en la escalera
        feedback=FeedbackParams(gain=0.0, w_min=1.0, w_max=1.0, n_min=8, z_pause=0.0,
                                observe_w=1.0)),
)


def check_profiles(profiles: tuple[ProfileParams, ...], symbols: tuple[str, ...]) -> None:
    """Comprobación de arranque (T108): falla fuerte y con el motivo exacto.

    La llama la mesa al construirse, así que una configuración insegura impide arrancar la API y
    el servicio en vez de degradarlos: identificadores repetidos, perfil en modo escalera sin
    parámetros y símbolo de la mesa sin ficha de instrumento para un perfil con escalera.
    """
    ids = [p.id for p in profiles]
    if len(set(ids)) != len(ids):
        raise ValueError(f"perfiles con identificador repetido: {sorted(ids)}")
    for p in profiles:
        if p.exit_mode == "ladder" and p.ladder is None:
            raise ValueError(f"{p.id}: exit_mode 'ladder' exige parámetros de escalera")
        if p.ladder is None and p.adaptive is None:
            continue
        for s in p.symbols or symbols:
            try:
                spec_for(s)
            except ValueError as e:
                raise ValueError(f"{p.id}: {e}") from None
