"""Caso de nulidad de T187–T189: el IC por bloques de día con que el vigía da sus veredictos.

La medida es `eim.paper.asym.verdict.day_block_ci`, y se juzga **como se usa**: a través de
`judge_book` y `judge_maker`, en las tres miradas del pre-registro `t187_asimetria_v1` (28, 56 y
84 días, IC al 98,33 %), con los mismos pares acumulándose de una mirada a la siguiente y con el
primer veredicto que no es EN CURSO como definitivo. Un falso positivo es un **PASA** de una
regla que no cambia nada en media: lo que el pre-registro deja adoptar sin preguntar.

- **Nivel: 2,5 % por regla.** El pre-registro reparte α = 0,05 entre tres miradas con un IC de dos
  colas y solo la cola de arriba es un PASA: 3 × (0,05 / 3) / 2.
- **Entre reglas no corrige nada.** El caso del registro juzga la regla automática que **más**
  falla; cuántas veces PASA «alguna de las cinco» lo cuenta `false_passes` (admisible:
  5 × 2,5 % = 12,5 %) y lo dicen la declaración y `PLAN/notas/T187_nulidad.md`.

Sin señal quiere decir sin media: cada regla conserva la forma de sus diferencias —cuántas hay al
día, cuántas son 0, sus colas, qué comparten las de una vela y cuánto se parecen dos días
seguidos— y se le resta su media. La forma sale de datos **anteriores al 2026-11-19**, que el
pre-registro deja fuera (`scripts/t187_nulidad_real.py`); de la ventana que se mide solo se
leyeron conteos (cuántas operaciones y cuántos días), nunca una diferencia.

Lo que más pesa en el resultado es T189 a 1 h, y por dos motivos que por eso están en la base:
**los días no son independientes** —el ahorro de una orden límite va sobre el riesgo de la idea,
que es menor los fines de semana y en las rachas de poca volatilidad, y el bootstrap de días
sueltos no lo ve— y **unas pocas ideas mandan** —las que acaban distinto con límite que a mercado
son unas cuatro velas al mes, y un tramo sin ellas parece ahorro sin precio—.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

import numpy as np

from eim.analytics.nulls import NullResult
from eim.paper.asym import prereg as P
from eim.paper.asym.maker_live import halves_same_sign
from eim.paper.asym.verdict import PASS, RUNNING, judge_book, judge_maker

LOOKS = P.CHECKPOINT_DAYS               # (28, 56, 84): acumulados, no tres muestras
DAYS = LOOKS[-1]
LEVEL_RULE = round((1.0 - P.LEVEL) * len(LOOKS) / 2.0, 6)   # 0,025: el PASA de una regla
LEVEL_FAMILY = LEVEL_RULE * len(P.AUTO_RULES)               # 0,125: alguna de las cinco
FIRST_DOW = 3                           # el 2026-11-19 fue jueves (0 = lunes)

# El libro de los perfiles. Conteos del 19-nov al 10-dic (22 días): 666 operaciones en 281 velas,
# 131 repetidas (T187b) y 147 con peso > 1 (T187c).
BK_CANDLES, BK_CANDLES_SHAPE = 12.8, 3.0    # velas con entradas al día, muy desiguales (3 a 37)
BK_EXTRA = 1.37                             # operaciones de más en cada vela
BK_PROFILES = 3                             # perfiles que operan (el conservador, ninguna)
BK_W = ((0.25, 0.30), (1.0, 0.48))          # (peso, proporción); el resto, por encima de 1
BK_HEAVY = 0.14                             # ese peso, 1 + U(0, 0,14): media 1,07
BK_SHARED = 0.77                            # dos operaciones de una vela: correlación 0,60
# El R de la escalera antes del 19-nov (529 operaciones): (proporción, media, sd); la última, las
# ganadoras grandes, uniforme entre 0,4 y 2,95 R.
BK_R = ((0.204, -1.15, 0.06), (0.036, -0.17, 0.10), (0.715, 0.12, 0.07))
BK_BIG = (0.4, 2.95)

# T188, la mitad que corre: peso × 0,5 × (R del corredor − R de la escalera), 10 % de ceros.
RN_ZERO = 0.10
RN_TAIL, RN_TAIL_MEAN = 0.24, 0.50          # lo que corre de verdad (asimetría ≈ +2,3)
RN_CORE = (-0.13, 0.14)                     # lo demás: devuelve algo de lo que la escalera cerró
RN_DAY_SD, RN_DAY_PHI = 0.17, 0.5           # lo que comparte un día y pasa al siguiente


class Maker(NamedTuple):
    """La forma de Δ = límite − mercado en un marco (`scripts/t187_nulidad_real.py`)."""

    per_day: float          # ideas emparejadas al día (conteo de la ventana)
    shape: float            # forma de la gamma de ese conteo
    saving: float           # ahorro medio de costo por idea, en R
    weekend: float          # cuántas veces mayor es sábado y domingo
    day_sd: float           # sd del log del ahorro de un día (la volatilidad, común a los marcos)
    idea_sd: float          # sd del log del ahorro entre ideas de un día
    rare: float             # ideas en que las dos entradas acaban distinto (no llenada, otro SL)
    rare_size: float        # ideas de una vela que acaban distinto a la vez
    rare_neg: float         # de esas, en contra de la límite
    rare_r: tuple[float, float]     # R medio cuando va en contra y a favor


MAKER = {
    "15m": Maker(49.8, 16.0, 0.094, 1.94, 0.20, 0.45, 0.0081, 2.7, 0.74, (-1.67, 0.98)),
    "1h": Maker(20.2, 5.0, 0.039, 1.75, 0.25, 0.40, 0.0072, 2.3, 0.63, (-1.10, 1.20)),
    "4h": Maker(7.3, 2.9, 0.019, 1.20, 0.30, 0.28, 0.0013, 1.4, 0.18, (-0.79, 0.92)),
}
MAKER_PHI = 0.6             # cuánto del ahorro de un día pasa al siguiente (0,51 a 0,80 medido)


class Pair(NamedTuple):
    """Lo que `halves_same_sign` y los jueces leen de un par."""

    day: int
    t: int
    idea_id: int
    delta: float
    saving: float = 0.0


def _counts(rng: np.random.Generator, mean: float, shape: float) -> np.ndarray:
    return np.maximum(1, rng.poisson(rng.gamma(shape, mean / shape, DAYS)))


def _ar1(rng: np.random.Generator, sd: float, phi: float) -> np.ndarray:
    e = rng.normal(0.0, sd * np.sqrt(1.0 - phi ** 2), DAYS)
    x = np.empty(DAYS)
    x[0] = rng.normal(0.0, sd)
    for i in range(1, DAYS):
        x[i] = phi * x[i - 1] + e[i]
    return x


def _pairs(day: np.ndarray, delta: np.ndarray, saving: np.ndarray | None = None) -> list[Pair]:
    sv = np.zeros(day.size) if saving is None else saving
    return [Pair(d, d, i, x, s) for i, (d, x, s) in enumerate(
        zip(day.tolist(), delta.tolist(), sv.tolist(), strict=True))]


# ── las diferencias de cada regla, sin señal ──────────────────────────────────────────────────

def ladder_r(rng: np.random.Generator, n: int) -> np.ndarray:
    """R por operación con la forma del libro, **sin su media** (la escalera no gana ni pierde)."""
    cut = np.cumsum([s for s, _, _ in BK_R])
    k = np.searchsorted(cut, rng.random(n))
    out = rng.uniform(*BK_BIG, n)
    for j, (_, m, sd) in enumerate(BK_R):
        out = np.where(k == j, rng.normal(m, sd, n), out)
    mean = sum(s * m for s, m, _ in BK_R) + (1.0 - cut[-1]) * sum(BK_BIG) / 2.0
    return out - mean


def book(rng: np.random.Generator) -> dict[str, list[Pair]]:
    """T187b y T187c sobre el mismo libro: lo que quita cada una es R de media cero."""
    per_day = _counts(rng, BK_CANDLES, BK_CANDLES_SHAPE)
    ops = 1 + rng.poisson(BK_EXTRA, int(per_day.sum()))
    candle = np.repeat(np.arange(ops.size), ops)
    day = np.repeat(np.repeat(np.arange(DAYS), per_day), ops)
    n = day.size
    r = np.where(rng.random(n) < BK_SHARED, ladder_r(rng, ops.size)[candle], ladder_r(rng, n))
    profile = rng.integers(0, BK_PROFILES, n)
    first = np.zeros(n, dtype=bool)
    first[np.unique(candle * BK_PROFILES + profile, return_index=True)[1]] = True
    u = rng.random(n)
    light, one = BK_W[0][1], BK_W[0][1] + BK_W[1][1]
    w = np.where(u < light, BK_W[0][0], np.where(u < one, BK_W[1][0],
                                                 1.0 + rng.uniform(0.0, BK_HEAVY, n)))
    return {"t187b": _pairs(day, np.where(first, 0.0, -r * w)),
            "t187c": _pairs(day, np.where(w > 1.0, -r * (w - 1.0), 0.0))}


def runner(rng: np.random.Generator) -> list[Pair]:
    """T188: pocas operaciones que corren mucho, y días que se parecen al anterior."""
    per_day = _counts(rng, BK_CANDLES * (1.0 + BK_EXTRA), BK_CANDLES_SHAPE)
    day = np.repeat(np.arange(DAYS), per_day)
    n = day.size
    tail = rng.random(n) < RN_TAIL
    own = np.where(tail, rng.exponential(RN_TAIL_MEAN, n), rng.normal(*RN_CORE, n))
    own -= RN_TAIL * RN_TAIL_MEAN + (1.0 - RN_TAIL) * RN_CORE[0]
    d = own + _ar1(rng, RN_DAY_SD, RN_DAY_PHI)[day]
    return _pairs(day, np.where(rng.random(n) < RN_ZERO, 0.0, d))


def maker(rng: np.random.Generator, tf: str, vol: np.ndarray) -> list[Pair]:
    """T189 en un marco: ahorro de costo que persiste de un día al otro, unas pocas ideas que
    acaban distinto, y todo ello menos su media. `vol` es la volatilidad de cada día (sd 1)."""
    m = MAKER[tf]
    per_day = _counts(rng, m.per_day, m.shape)
    day = np.repeat(np.arange(DAYS), per_day)
    n = day.size
    weekend = (FIRST_DOW + np.arange(DAYS)) % 7 >= 5
    level = np.where(weekend, m.weekend, 1.0) * 7.0 / (5.0 + 2.0 * m.weekend)
    level = level * np.exp(m.day_sd * vol - m.day_sd ** 2 / 2.0)
    saving = m.saving * level[day] * np.exp(rng.normal(-m.idea_sd ** 2 / 2.0, m.idea_sd, n))
    d = saving - m.saving
    # las ideas de una misma vela acaban distinto a la vez: van seguidas
    hits = np.flatnonzero(rng.random(n) < m.rare / m.rare_size)
    for i in hits.tolist():
        size = 1 + rng.poisson(m.rare_size - 1.0)
        neg = rng.random() < m.rare_neg
        d[i:i + size] += rng.normal(m.rare_r[0 if neg else 1], 0.4)
    d -= m.rare * (m.rare_neg * m.rare_r[0] + (1.0 - m.rare_neg) * m.rare_r[1])
    return _pairs(day, d, saving)


def panel(rng: np.random.Generator) -> dict[str, list[Pair]]:
    """Las seis reglas con veredicto, 84 días, sin ningún efecto."""
    out = book(rng) | {"t188": runner(rng)}
    vol = _ar1(rng, 1.0, MAKER_PHI)     # el ahorro de 15 m y el de 1 h van juntos (corr. 0,96)
    return out | {f"t189_{tf}": maker(rng, tf, vol) for tf in P.MAKER_TIMEFRAMES}


# ── el vigía, mirada a mirada, con las funciones reales ───────────────────────────────────────

def judge(rule: str, pairs: list[Pair], look: int) -> dict:
    """El veredicto de una mirada, como `AsymWatch.judge`: los pares de antes de su fecha."""
    seen = [p for p in pairs if p.day < LOOKS[look]]
    xs = [(p.day, p.delta) for p in seen]
    if not rule.startswith("t189_"):
        return judge_book(xs, look, rule)
    drop = sum(p.saving for p in seen) / len(seen) if seen else 0.0
    return judge_maker(xs, drop, halves_same_sign(seen), look, rule)


def settled(rule: str, pairs: list[Pair]) -> tuple[str, int]:
    """(veredicto, mirada): el primero que no es EN CURSO queda escrito y no se revisa."""
    for look in range(len(LOOKS)):
        state = judge(rule, pairs, look)["state"]
        if state != RUNNING:
            return state, look
    raise AssertionError("la tercera mirada siempre decide")


def watch(rng: np.random.Generator) -> dict[str, tuple[str, int]]:
    """Un pre-registro entero sin ninguna señal: lo que el vigía acabaría escribiendo."""
    return {rule: settled(rule, ps) for rule, ps in panel(rng).items()}


@lru_cache(maxsize=4)
def simulate(reps: int, seed: int) -> tuple[dict[str, tuple[str, int]], ...]:
    rng = np.random.default_rng(seed)
    return tuple(watch(rng) for _ in range(reps))


def false_passes(reps: int, seed: int) -> dict[str, int]:
    """Cuántas veces PASA cada regla sin efecto, y «alguna» de las que se adoptan solas."""
    runs = simulate(reps, seed)
    out = {r: sum(v[r][0] == PASS for v in runs) for r in P.VERDICT_RULES}
    return out | {"alguna": sum(any(v[r][0] == PASS for r in P.AUTO_RULES) for v in runs)}


def rule_case(reps: int, seed: int, level: float = LEVEL_RULE) -> NullResult:
    """La regla automática que más veces PASA sin efecto: si una no pasa, la medida no pasa."""
    hits = false_passes(reps, seed)
    return NullResult("ruido", reps, max(hits[r] for r in P.AUTO_RULES), level)

