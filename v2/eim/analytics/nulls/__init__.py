"""Las tres nulidades (T216): ruido, permutación y placebo temporal. Puro.

Una medida que llega a un informe o sostiene una decisión tiene que **no** ver señal cuando se le
dan datos que no la tienen. Hace falta comprobarlo: el método con que T212 §5 juzgó el signo de
las puertas —promediar el retorno a 24 h de todas las velas de cada tramo— veía «señal» en 10 de
12 caminatas aleatorias puras, y vivió tres días como doctrina en la skill `eim-auditoria` sin
que nada lo detectara (`PLAN/T216.md`, `PLAN/notas/T215_sesgo_direccional.md` §6).

Cada nulidad recibe la serie, las etiquetas o la señal **reales** y una función
`detect(datos) -> bool` que dice si la medida declara señal; la repite `reps` veces sobre datos
sin señal y devuelve cuántas veces la vio, frente al nivel declarado:

- `noise_fpr`: series sintéticas con la volatilidad de la real (normales o remuestreando sus
  propios cambios sin su media, si se quieren sus colas).
- `permutation_fpr`: las etiquetas (lado, estado de la puerta, régimen, variante/oficial)
  barajadas, por bloques cuando las observaciones de un bloque no son independientes.
- `placebo_fpr`: la señal desplazada en el tiempo, lejos de donde está.

La tolerancia no es a ojo: una medida pasa si sus falsos positivos caben en el percentil 99 de
una binomial con su nivel y sus repeticiones (`max_hits`): con 400 repeticiones al 5 % se admiten
hasta 31 (7,75 %); con 1 000, hasta 67 (6,7 %); con 100, hasta 11.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence
from dataclasses import asdict, dataclass

import numpy as np
from scipy.stats import binom

NULLS = ("ruido", "permutacion", "placebo")
CONFIDENCE = 0.99           # la tolerancia: percentil de la binomial bajo el nivel declarado


def max_hits(level: float, reps: int, confidence: float = CONFIDENCE) -> int:
    """Falsos positivos admisibles: el percentil `confidence` de Binomial(reps, level)."""
    return int(binom.ppf(confidence, reps, level)) if reps > 0 else 0


@dataclass(frozen=True)
class NullResult:
    """Lo que devuelve una nulidad: cuántas veces la medida vio señal donde no la hay."""

    null: str
    reps: int
    hits: int
    level: float

    @property
    def rate(self) -> float:
        return self.hits / self.reps if self.reps else float("nan")

    @property
    def max_hits(self) -> int:
        return max_hits(self.level, self.reps)

    @property
    def tolerance(self) -> float:
        """Lo que la tasa puede pasar del nivel sin que se lea como sesgo de la medida."""
        return self.max_hits / self.reps - self.level if self.reps else float("nan")

    @property
    def passed(self) -> bool:
        return self.reps > 0 and self.hits <= self.max_hits

    def as_dict(self) -> dict:
        return {**asdict(self), "rate": self.rate, "max_hits": self.max_hits,
                "tolerance": self.tolerance, "passed": self.passed}


# ── generadores de datos sin señal ────────────────────────────────────────────────────────────

def noise(series: Sequence[float], rng: np.random.Generator, *, prices: bool = True,
          fat_tails: bool = False) -> np.ndarray:
    """Una serie sin señal con la volatilidad de `series`, del mismo largo.

    Con `prices`, la volatilidad es la de sus retornos logarítmicos y se devuelve un precio que
    arranca donde el real; si no, la de sus valores, y se devuelve una muestra de media cero (el
    «sin ventaja» de un bruto o de una diferencia). `fat_tails` remuestrea los cambios reales,
    sin su media, en vez de sacarlos de una normal: conserva las colas y destruye el orden, que
    es donde viviría la señal.
    """
    x = np.asarray(series, dtype=float)
    base = np.diff(np.log(x)) if prices else x
    base = base[np.isfinite(base)]
    if base.size < 2:
        raise ValueError("la nulidad de ruido necesita al menos dos cambios finitos")
    size = x.size - 1 if prices else x.size
    if fat_tails:
        steps = rng.choice(base - base.mean(), size=size, replace=True)
    else:
        steps = rng.normal(0.0, float(base.std(ddof=1)), size)
    if not prices:
        return steps
    return x[0] * np.exp(np.concatenate([[0.0], np.cumsum(steps)]))


def permute(labels: Sequence, rng: np.random.Generator,
            blocks: Sequence[Hashable] | None = None) -> np.ndarray:
    """Las etiquetas barajadas; los datos no se tocan.

    Sin `blocks`, una permutación de todas. Con `blocks` (una clave por observación) las de un
    mismo bloque se mueven juntas: en cada bloque se intercambian las dos etiquetas con
    probabilidad ½. Es la permutación válida cuando un bloque no son observaciones independientes
    —las ideas de una misma vela, o las dos mesas de un mismo par— y exige etiquetas binarias.
    """
    lab = np.asarray(labels)
    if blocks is None:
        return rng.permutation(lab)
    if len(blocks) != lab.size:
        raise ValueError("hace falta un bloque por etiqueta")
    vals = np.unique(lab)
    if vals.size > 2:
        raise ValueError("la permutación por bloques solo admite etiquetas binarias")
    if vals.size < 2:
        return lab.copy()
    ids: dict[Hashable, int] = {}
    inv = np.array([ids.setdefault(b, len(ids)) for b in blocks], dtype=int)
    swap = (rng.random(len(ids)) < 0.5)[inv]
    out = lab.copy()
    out[swap] = np.where(lab[swap] == vals[0], vals[1], vals[0])
    return out


def placebo(signal: Sequence, shift: int, n: int | None = None) -> np.ndarray:
    """La señal desplazada `shift` posiciones en el tiempo, circularmente.

    Con `n`, `signal` son índices de eventos en [0, n) (p. ej. los minutos de apertura) y se
    mueven todos juntos; si no, es una serie alineada con los datos y se rota.
    """
    s = np.asarray(signal)
    if n is None:
        return np.roll(s, shift)
    return (s.astype(np.int64) + int(shift)) % int(n)


# ── las tres nulidades ────────────────────────────────────────────────────────────────────────

def fpr(null: str, make: Callable[[np.random.Generator], object], detect: Callable,
        reps: int, level: float = 0.05, seed: int = 0) -> NullResult:
    """El bucle común: `reps` conjuntos sin señal hechos por `make`, y cuántos «ve» `detect`.

    Lo usan las tres de abajo; un caso con un generador propio (velas hechas de su propio
    camino, por ejemplo) lo llama directamente con el nombre de su nulidad.
    """
    if null not in NULLS:
        raise ValueError(f"nulidad desconocida: {null!r}")
    if reps <= 0 or not 0 < level < 1:
        raise ValueError("hacen falta repeticiones y un nivel entre 0 y 1")
    rng = np.random.default_rng(seed)
    hits = sum(1 for _ in range(reps) if detect(make(rng)))
    return NullResult(null, reps, hits, level)


def noise_fpr(series: Sequence[float], detect: Callable[[np.ndarray], bool], *, reps: int,
              level: float = 0.05, seed: int = 0, prices: bool = True,
              fat_tails: bool = False) -> NullResult:
    """Ruido: la medida sobre `reps` series sintéticas con la volatilidad de la real."""
    return fpr("ruido", lambda rng: noise(series, rng, prices=prices, fat_tails=fat_tails),
                detect, reps, level, seed)


def permutation_fpr(labels: Sequence, detect: Callable[[np.ndarray], bool], *, reps: int,
                    level: float = 0.05, seed: int = 0,
                    blocks: Sequence[Hashable] | None = None) -> NullResult:
    """Permutación: la medida con las etiquetas barajadas `reps` veces y los datos intactos."""
    return fpr("permutacion", lambda rng: permute(labels, rng, blocks), detect, reps, level,
                seed)


def placebo_fpr(signal: Sequence, detect: Callable[[np.ndarray], bool], *, reps: int,
                level: float = 0.05, seed: int = 0, n: int | None = None,
                min_shift: int = 1) -> NullResult:
    """Placebo temporal: la señal desplazada al azar, al menos `min_shift` posiciones de su
    sitio por los dos lados (el desplazamiento es circular)."""
    size = int(n) if n is not None else len(signal)
    if size <= 2 * min_shift:
        raise ValueError("no cabe un desplazamiento de al menos min_shift posiciones")
    return fpr("placebo",
                lambda rng: placebo(signal, int(rng.integers(min_shift, size - min_shift + 1)), n),
                detect, reps, level, seed)
