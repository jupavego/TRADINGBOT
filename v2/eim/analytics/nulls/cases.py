"""El caso de nulidad de cada medida registrada (T216): `(reps, semilla) -> NullResult`.

Cada caso arma una base sintética con la **forma** de los datos reales —su volatilidad, su
solapamiento, su agrupación, sus tamaños de muestra— y llama a la **función real** de la medida,
sin copiarla: si alguien cambia la medida, su nulidad cambia con ella y el gate lo ve. Las cifras
de forma salen de lo medido en noviembre (citadas junto a cada constante); los casos de
calibración viven en `cases_calib.py`. Sin red ni disco, salvo el pre-registro congelado de
T211, que es parte de la regla.
"""

from __future__ import annotations

from collections import namedtuple

import numpy as np

from eim.analytics import apertura as A
from eim.analytics.audit import build, levers, sides
from eim.analytics.nulls import NullResult, fpr, noise_fpr, permutation_fpr

H_MS = 3_600_000
NOW_MS = 1_800_000_000_000
SIGMA_1H = 0.005            # volatilidad horaria del orden de la de BTC en el disco (≈ 0,5 %)

#: Lo único que leen `sides.gate_sign` y `HtfTrend` de una vela (las pydantic son 3× más lentas).
Bar = namedtuple("Bar", "t c")


def walk(rng: np.random.Generator, n: int, sigma: float, start: float = 60_000.0) -> np.ndarray:
    """Caminata aleatoria geométrica sin deriva: la base de todo caso de ruido de precios."""
    return start * np.exp(np.concatenate([[0.0], np.cumsum(rng.normal(0.0, sigma, n - 1))]))


def bars(closes, bar_ms: int = H_MS) -> list[Bar]:
    return [Bar(i * bar_ms, float(c)) for i, c in enumerate(closes)]


# ── T215 · el signo de cada puerta (ruido) ────────────────────────────────────────────────────

GATE_BARS = 98 * 24         # los 98 días de velas de 1 h con que T215 juzgó las puertas


def _gate_spec() -> tuple[int, int]:
    from eim.paper.params import ExecParams

    _, fast, slow = ExecParams().htf["15m"]     # la única puerta con giros suficientes
    return int(fast), int(slow)


def gate_detect(closes) -> bool:
    """¿`gate_sign` declara que la puerta distingue dirección (a favor o al revés)?"""
    fast, slow = _gate_spec()
    cs = bars(closes)
    return sides.gate_sign(cs, cs, H_MS, fast, slow)["verdict"].startswith("distingue")


def gate_case(reps: int, seed: int) -> NullResult:
    base = walk(np.random.default_rng(seed), GATE_BARS, SIGMA_1H)
    return noise_fpr(base, gate_detect, reps=reps, seed=seed + 1)


# ── T215 · los dos lados contrastados en la sombra (permutación por vela) ──────────────────────

CON_CANDLES = 300           # velas con ideas en 7 días (240 + 318 grupos el 2026-11-26)
CON_EXTRA = 2.6             # ideas por vela además de la primera (1 087 ideas en esa ventana)
CON_LONG = 0.4              # velas cuyo lado dominante es largo (39 % de largos en la sombra)
CON_DOMINANT = 0.85         # ideas de una vela que van con su lado dominante
CON_CLUSTER_SD = 0.45       # lo que comparten las ideas de una vela (R)
CON_IDIO_SD = 0.35          # lo propio de cada idea (R)
SIDE_SIGNAL = ("el lado largo rinde peor", "el lado corto rinde peor")


def _shadow(seed: int) -> tuple[list[dict], np.ndarray, list[int]]:
    rng = np.random.default_rng(seed)
    rows, labels, blocks = [], [], []
    for j in range(CON_CANDLES):
        dom = 1 if rng.random() < CON_LONG else -1
        shared = rng.normal(0.0, CON_CLUSTER_SD)
        for _ in range(1 + rng.poisson(CON_EXTRA)):
            labels.append(dom if rng.random() < CON_DOMINANT else -dom)
            blocks.append(j)
            rows.append({"scope": sides.SHADOW, "symbol": "BTCUSDT", "timeframe": "15m",
                         "opened_t": NOW_MS - (j + 1) * 1_800_000,
                         "r": float(shared + rng.normal(0.0, CON_IDIO_SD))})
    return rows, np.array(labels), blocks


def contrast_case(reps: int, seed: int, *, grouped: bool = True) -> NullResult:
    """El veredicto de `sides.contrast` con el lado barajado por vela de apertura.

    Las ideas de una vela comparten resultado y casi siempre lado, así que la permutación válida
    mueve el lado de toda la vela junta. `grouped=False` juzga por idea, la versión que T215
    descartó por inflar la muestra: es el control sesgado de las pruebas.
    """
    rows, labels, blocks = _shadow(seed)

    def detect(lab) -> bool:
        c = sides.contrast([r | {"side": int(s)} for r, s in zip(rows, lab, strict=True)],
                           NOW_MS)
        if grouped:
            return c["verdict"] in SIDE_SIGNAL
        d = c["diff"]
        return bool(c["reads"] and d["diff"] is not None and abs(d["diff"]) > (d["mdd"] or 0))

    return permutation_fpr(labels, detect, reps=reps, seed=seed + 1, blocks=blocks)


# ── T175 · el bruto por estrategia con Holm (ruido con la forma de la escalera) ────────────────

STRAT_N = (37, 32, 32, 29, 29, 28, 28, 25, 25, 22, 22, 21, 20)   # las 13 legibles del 11-16
COST_R = 0.126              # costo medio por operación (auditorías de noviembre)
WIN_RATE = 0.724            # acierto del libro el 11-16


def ladder(rng: np.random.Generator, n: int) -> np.ndarray:
    """Bruto por operación con la forma de la escalera: muchas ganancias pequeñas, pocas
    pérdidas de casi 1 R (bruto medio ≈ +0,02, desviación ≈ 0,6 como el libro)."""
    win = rng.random(n) < WIN_RATE
    return np.where(win, rng.normal(0.365, 0.15, n), rng.normal(-0.90, 0.20, n))


def holm_detect(gross) -> bool:
    """¿`levers.strategy_opps` lleva al usuario alguna estrategia «peor que el azar en bruto»?"""
    by, i = {}, 0
    for j, n in enumerate(STRAT_N):
        x = np.asarray(gross[i:i + n], dtype=float)
        i += n
        m, sd = float(x.mean()), float(x.std(ddof=1))
        e, half = m - COST_R, 1.96 * sd / np.sqrt(n)
        by[f"s{j:02d}"] = {"n": n, "readable": True, "gross_r": m, "gross_sd": sd, "e_r": e,
                           "e_r_ci": [e - half, e + half], "pnl_usdt": 10.0 * e * n}
    return any(o["id"].startswith("estrategia_") for o in levers.strategy_opps(by))


def holm_case(reps: int, seed: int) -> NullResult:
    base = ladder(np.random.default_rng(seed), sum(STRAT_N))
    return noise_fpr(base, holm_detect, reps=reps, seed=seed + 1, prices=False, fat_tails=True)


# ── T175 · la variante frente a la oficial, emparejada (permutación dentro del par) ────────────

PAIRED_N = 115              # operaciones comunes el 2026-11-16
PAIRED_SAME = 0.85          # pares que solo difieren en el costo (sd de la diferencia ≈ 0,06 R)


def paired_case(reps: int, seed: int) -> NullResult:
    """El IC de `build.paired` con las etiquetas oficial/variante intercambiadas dentro de cada
    par: es el «la variante no cambia nada» exacto, y conserva lo que tienen en común."""
    rng = np.random.default_rng(seed)
    off = ladder(rng, PAIRED_N) - COST_R
    delta = np.where(rng.random(PAIRED_N) < PAIRED_SAME, rng.normal(0.006, 0.01, PAIRED_N),
                     rng.normal(0.0, 0.15, PAIRED_N))
    vals = np.column_stack([off, off + delta]).ravel()
    labels = np.array(["oficial", "variante"] * PAIRED_N)
    blocks = [j for j in range(PAIRED_N) for _ in (0, 1)]

    def detect(lab) -> bool:
        side = {"oficial": [], "variante": []}
        for v, name, b in zip(vals, lab, blocks, strict=True):
            side[str(name)].append({"profile": "p", "idea_id": f"i{b}", "r": float(v)})
        res = build.paired(side["oficial"], side["variante"])
        lo, hi = res.get("d_r_ci") or (0.0, 0.0)
        return lo > 0 or hi < 0

    return permutation_fpr(labels, detect, reps=reps, seed=seed + 1, blocks=blocks)


# ── T211 · el patrón de apertura (ruido con velas hechas de su propio camino) ──────────────────

OPEN_N = 900                # aperturas por repetición: por encima de la n mínima agrupada (650)
OPEN_WIN = 300              # minutos de cada una: k + llenado 30 + tope 240, con margen
OPEN_AT = 10                # minuto de la apertura dentro de su ventana
SUBSTEPS = 10               # sub-pasos por minuto: alto y bajo salen del camino, como en una vela
SIGMA_1M = 0.0006           # volatilidad por minuto del orden de la de BTC (≈ 6 pb)
_OPEN_T = np.arange(OPEN_WIN, dtype=np.int64) * A.MIN_MS


def opening_window(rng: np.random.Generator) -> A.Bars:
    """`OPEN_WIN` minutos de caminata pura cuyas velas salen de su propio camino.

    Importa cómo se hace la vela: con alto y bajo sacados al azar alrededor de apertura y cierre
    el simulador de `canal_op` parece neutro (+0,10 pb, t 0,43 en 2 903 aperturas); con alto y bajo
    del camino que de verdad recorre el minuto, como en una vela real, gana +1,21 pb (t 5,71) sin
    ninguna señal (T216, nota `PLAN/notas/T216_nulidad.md`).
    """
    path = np.cumsum(rng.normal(0.0, SIGMA_1M / np.sqrt(SUBSTEPS), OPEN_WIN * SUBSTEPS))
    path = path.reshape(OPEN_WIN, SUBSTEPS)
    px = 60_000.0 * np.exp(np.column_stack([np.concatenate([[0.0], path[:-1, -1]]), path]))
    return A.Bars(_OPEN_T, px[:, 0], px.max(axis=1), px.min(axis=1), px[:, -1])


def apertura_case(reps: int, seed: int, level: float = 0.025) -> NullResult:
    """La regla congelada de `prereg_apertura_v1` (candidata `canal_ruptura`, t >= 2,0 con la n
    mínima) sobre aperturas sin ningún patrón, **sin costo**: lo más favorable a un falso
    positivo. Su nivel es el de esa t de una cola (≈ 2,3 %). El placebo temporal de verdad
    —la regla en horas que no son aperturas, con las velas reales— es de T225."""
    pr = A.load_prereg()
    rule, k = pr["regla_de_veredicto"], int(pr["k"])

    def detect(windows: list[A.Bars]) -> bool:
        xs = []
        for b in windows:
            op = A.canal_op(b, OPEN_AT, k, "ruptura", A.VENTANA_LLENADO, A.TOPE_MIN, 0.0)
            if op and op.get("lleno"):
                xs.append(op["neto_bps"])
        v = A.veredicto(A.resumen(xs), {"n_minima": rule["n_minima_agrupada"]},
                        float(rule["umbral_t"]))
        return v.startswith("PASA")

    return fpr("ruido", lambda rng: [opening_window(rng) for _ in range(OPEN_N)], detect, reps,
               level, seed + 1)
