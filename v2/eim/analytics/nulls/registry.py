"""Registro de medidas (T216): cada estadístico que llega a un informe o sostiene una decisión.

Cada medida declara su nombre, su módulo y su función, la nulidad que le aplica, su nivel, su
mínimo detectable, qué decide y con qué oportunidades de la auditoría sale. La prueba
`tests/analytics/test_t216_nulls.py` recorre el registro y **falla** si una medida no declara
nulidad o si la que dice pasarla la pasa con más falsos positivos que su nivel más su tolerancia.

Una medida que **no** pasa no se esconde: se registra con `passes=False` y la tarea que la
arregla (`fix`), y la prueba exige que siga sin pasar, para que la declaración no se quede vieja.
Hasta que pase, el informe la marca «sin nulidad» y, por regla escrita, no puede sostener una
decisión ni cerrar una tarea. Cambiarla por lo que diga su nulidad es una tarea propia.

    python -m eim.analytics.nulls [--reps N] [--solo id,id] [--out reports/nulls]
"""

from __future__ import annotations

import hashlib
import importlib
import inspect
from collections.abc import Callable
from dataclasses import dataclass

from eim.analytics.nulls import NULLS, NullResult
from eim.analytics.nulls import cases as C
from eim.analytics.nulls import cases_apertura as P
from eim.analytics.nulls import cases_asym as A
from eim.analytics.nulls import cases_biblioteca as B
from eim.analytics.nulls import cases_calib as K
from eim.analytics.nulls import cases_regime as G
from eim.analytics.nulls import cases_salidas as S
from eim.analytics.nulls import cases_utility as U

SEED = 216
RULE = ("Una cifra sin nulidad pasada —o cuya nulidad no pasa, o cuya medida cambió desde que la "
        "pasó— no sostiene una decisión ni cierra una tarea (T216).")


@dataclass(frozen=True)
class Measure:
    id: str
    name: str
    task: str
    module: str
    function: str
    null: str               # ruido | permutacion | placebo
    level: float            # tasa de falsos positivos que la medida promete
    mdd: str                # mínimo detectable, con su cifra cuando se conoce
    decides: str            # qué sostiene y dónde se publica
    case: Callable[[int, int], NullResult] | None
    opps: tuple[str, ...] = ()      # ids de oportunidad (o prefijos acabados en «_»)
    reps: int = 400         # repeticiones de la corrida que se publica
    gate_reps: int = 100    # repeticiones en el gate
    passes: bool = True
    fix: str = ""           # si no pasa: la tarea que la arregla


REGISTRY: tuple[Measure, ...] = (
    Measure("t215_signo_puerta", "Signo de cada puerta (retorno a 24 h desde el giro)", "T215",
            "eim.analytics.audit.sides", "gate_sign", "ruido", 0.05,
            "la mitad del IC 95 % de alcista − bajista: ±1,157 % con los 40 giros de la puerta "
            "rápida en 98 d (T215 §6)",
            "«la puerta distingue / no distingue dirección» (auditoría §6, `puerta_sin_signo`)",
            C.gate_case, ("puerta_sin_signo",)),
    Measure("t215_contraste_lados", "Los dos lados en la sombra, agrupados por vela", "T215",
            "eim.analytics.audit.sides", "contrast", "permutacion", 0.05,
            "la mitad del IC 95 % de largo − corto por vela: ±0,204 R con 240 y 318 velas "
            "(2026-11-26)",
            "«el lado largo/corto rinde peor» o «dentro del ruido» (`contraste_lados`)",
            C.contrast_case, ("contraste_lados",)),
    Measure("t175_bruto_holm", "Bruto por estrategia contra el azar, con Holm", "T175",
            "eim.analytics.audit.levers", "strategy_opps", "ruido", 0.05,
            "≈ 0,35 R de bruto por estrategia con n = 25, sd 0,6 y Holm entre 13 (familia al 5 %)",
            "«peor que el azar en bruto» → ◆ de catálogo (`estrategia_*`)",
            C.holm_case, ("estrategia_", "estrategias_por_costo"), gate_reps=200),
    Measure("t175_emparejada", "La variante frente a la oficial, emparejada por idea", "T175",
            "eim.analytics.audit.build", "paired", "permutacion", 0.05,
            "la mitad del IC 95 % de la diferencia emparejada: ±0,011 R/op con 115 pares "
            "(2026-11-16)",
            "ΔR emparejado de la variante t143 (`variante`, ◆ de adopción)",
            C.paired_case, ("variante",), gate_reps=200),
    Measure("calib_muestra_efectiva", "Sesgo de escenario con su muestra efectiva", "T175 · T160",
            "eim.analytics.audit.levers", "calibration_opps", "ruido", 0.05,
            "máx(5 pp, 2 errores típicos con n efectiva = n / horizonte): 17 pp con n efectiva 30",
            "«escenario descalibrado» (`calib_sesgo_*`)",
            K.bias_case, ("calib_sesgo_",)),
    Measure("calib_brier_skill", "Brier skill frente a la caminata («mejoran» si su IC 95 % "
            "por bloques de un horizonte excluye el 0)",
            "T19 · T160 · T224", "eim.forecast.calib_null", "skill_ci", "permutacion", 0.025,
            "con n efectiva 30, un pronóstico con la información de una deriva diaria de 0,0008 "
            "por vela «mejora» en ≈ 55 % de las muestras y con 0,0004 en ≈ 23 % (T224)",
            "«las probabilidades mejoran a la caminata aleatoria» (pestaña de calibración); en la "
            "auditoría, la cifra de `calib_sin_skill`",
            K.skill_case, ("calib_sin_skill", "calib_sin_skill_"), reps=1000, gate_reps=200),
    Measure("calib_ece", "ECE frente a su nulidad (p95 del ECE de un pronóstico perfecto con las "
            "mismas probabilidades y la misma muestra)", "T184 · T19 · T224",
            "eim.forecast.calib_watch", "assess", "ruido", 0.05,
            "con n efectiva 30, un sesgo de +15 pp en «bull» se ve en ≈ 55 % de las muestras y uno "
            "de +20 pp en ≈ 73 %; con n efectiva 120, +10 pp en ≈ 58 % y +15 pp en ≈ 98 % (T224)",
            "«vigilar» del vigía de calibración (T184) y «calibración imperfecta» de la pestaña",
            K.ece_case),
    Measure("t211_apertura", "Bruto de `canal_ruptura` (simulador `canal_op`) y su t ≥ 2,0",
            "T211", "eim.analytics.apertura", "canal_op", "ruido", 0.025,
            "n mínima agrupada congelada 650; llena al nivel exacto la entrada por ruptura y el "
            "stop, así que gana lo que esas órdenes se deslizan de verdad: +1,21 pb por operación "
            "con 6 pb por minuto y 10 saltos por minuto (t 5,71 en 2 963 aperturas); cae como "
            "1/√(saltos por minuto) y en un camino continuo queda en +0,13 pb (T225)",
            "nada desde el 2026-11-28: la línea de apertura se cerró con T225 (◆ del usuario); "
            "queda registrada como la trampa de llenar órdenes de tipo stop al nivel exacto",
            C.apertura_case, reps=100, gate_reps=10, passes=False,
            fix="T225: línea cerrada, usar `apertura_sim`"),
    Measure("t225_ruptura_honesta", "Bruto de `canal_ruptura` con el simulador honesto "
            "(stops con deslizamiento, minuto de la ruptura en su orden) y su t ≥ 2,0",
            "T225", "eim.analytics.apertura_sim", "ruptura_op", "ruido", 0.025,
            "≈ 1 pb por operación (t = 2 con 900 aperturas y sd ≈ 15 pb); exige declarar el "
            "deslizamiento de las órdenes de tipo stop, que las velas de 1 m no muestran",
            "cualquier bruto de rupturas de 1 m que se mida; con él se cerró la línea de apertura "
            "(T225)",
            P.honesta_case, reps=100, gate_reps=10),
    Measure("t221_pesos_regimen", "IC 95 % por bloques de 30 días del ΔIC de la síntesis por "
            "régimen frente a la plana (excluye el 0 por abajo)", "T221",
            "eim.analytics.regime_weights", "block_delta", "ruido", 0.025,
            "MDE = 2,80 × su error típico: 0,0034 de IC con la mitad de prueba de T221 "
            "(n = 4 146, error típico 0,0012 en descubrimiento, 2026-11-29). Con 24 bloques "
            "el bootstrap subestima el error típico ≈ 9 % (200 series sin señal: 0,0034 frente "
            "a 0,0038) y su IC 95 % excluye el 0 el 7 % de las veces: MDE real ≈ 0,0038",
            "las dos puertas de T221: MDE ≤ 0,01 (con su error típico) y ΔIC ≥ +0,01 con IC 95 % "
            "que excluya el 0; veredicto «no se adopta» y `regime_weights` = {}",
            G.regime_case, reps=100, gate_reps=10),
    Measure("t232_respaldo_contra", "Respaldadas − contradichas por la literatura, por idea (IC "
            "de Welch al 1 − 0,05/3 de cada mirada)", "T232", "eim.library.learn.measures",
            "backed_vs_contra", "permutacion", 0.05 / 3,
            "con 120 respaldadas y 30 contradichas de la forma de la escalera (sd ≈ 0,6 R), la "
            "mitad del IC es ≈ 0,33 R: solo una diferencia de ese orden se ve en la 1.ª mirada",
            "aviso ◆ «la literatura anticipa (o engaña sobre) el resultado» de la re-medición "
            "semanal (`reports/literature/aprende_*`); nunca activa nada",
            B.respaldo_case),
    Measure("t232_regla_neta", "R neto por regla de los libros en la sombra vivida (bootstrap-t "
            "al 1 − 0,05/(3·m), Bonferroni sobre las m ≥ 9 versiones)", "T232",
            "eim.library.learn.measures", "rule_net", "ruido", 0.05 / 3,
            "con 30 operaciones por versión y sd ≈ 0,6 R, la mitad del IC es ≈ 0,4 R; con 120, "
            "≈ 0,2 R. El IC t de Student no pasaba (4,25 % con nivel 1,67 %, anexo 1)",
            "aviso ◆ «la regla gana / pierde hacia adelante» (camino a T49 y a los perfiles, "
            "solo con la decisión del usuario)",
            B.regla_case, gate_reps=60),
    Measure("t232_ajuste_escenarios", "Veredicto `ACEPTA` de `lit_tilt_v1` (T1–T6) sobre "
            "pronósticos vivos sin solape", "T232 · T54", "eim.library.learn.measures",
            "tilt_forward", "permutacion", 0.025,
            "T2 y T3 exigen a la vez Brier y log-loss con IC 95 % por bloques de día sobre 0, "
            "más ECE, bandas y las dos mitades: con 300 pronósticos solo una mejora clara de las "
            "probabilidades lo cumple",
            "aviso ◆ para encender el ajuste (`lit_tilt_state.json`), nunca el encendido",
            B.ajuste_case, reps=100, gate_reps=20),
    Measure("t135_veredicto", "Veredicto del A/B de M8 (regla congelada: ΔE[R] > 0 y el IC 95 % "
            "por días contiene +0,0493 de T134)", "T135", "eim.paper.exits.ab_live", "verdict",
            "permutacion", 0.05,
            "con 29 días y una sd de las medias por día de 0,080 R, la mitad del IC es ≈ 0,028 R: "
            "a una M8 sin efecto la regla le dice PASA el 10 % de las veces sobre los pares reales "
            "(40 de 400, `reports/t135_ab/nulidad_real.json`) y el 23 % sobre la base sintética",
            "nada: el PASA de T135 (2026-12-07) queda escrito y no se revisa, pero no se cita "
            "para decidir; M8 no se adopta (◆ del usuario)",
            S.verdict_case, gate_reps=60, passes=False,
            fix="T135: regla congelada, no se arregla; se cita `t135_ic_dias` con su p exacta"),
    Measure("t135_ic_dias", "IC 95 % por bloques de día del ΔE[R] emparejado de M8 frente a M0 "
            "(excluye el 0 por abajo)", "T135", "eim.paper.exits.stats", "paired_ci",
            "permutacion", 0.025,
            "≈ 2,8 × 0,0148 = 0,041 R con 29 días (sd del ΔE[R] medio con el signo de cada día "
            "barajado, pares reales). Algo estrecho con 5 000 remuestreos de 29 días: excluye el 0 "
            "el 3,75 % de las veces sobre los pares reales y el 3,25 % sobre la base sintética",
            "«M8 mejora a M0 en datos nuevos» (T135, `t135_delta_m8`): +0,0266 R, IC [+0,0002, "
            "+0,0554], p exacta por días 0,036 a una cola; no adopta nada",
            S.ci_case, gate_reps=60),
    Measure("t187_veredicto", "PASA de T187–T189: IC 98,33 % por bloques de día sobre 0, en las "
            "tres miradas (la regla automática que más falla)", "T187 · T188 · T189",
            "eim.paper.asym.verdict", "day_block_ci", "ruido", A.LEVEL_RULE,
            "la mitad del IC en la 1.ª mirada: 0,029 R (T187b), 0,002 R (T187c), 0,077 R (T188) y "
            "0,022 / 0,018 / 0,006 R (T189 a 15 m, 1 h y 4 h); en la 3.ª, ≈ 0,6 veces. Sin efecto "
            "PASA el 7,4 % de las veces T189 a 1 h, el 3,9 % T187c, el 3,8 % T189 a 15 m, el 2,9 % "
            "T187b y nunca T189 a 4 h (3 000 pre-registros; con datos de antes del 19-nov, 7,6 / "
            "5,5 / 4,0 / 1,1 / 0 %); alguna de las cinco, el 15,4 % (admisible 12,5 %)",
            "el «PASA» del vigía `paper.asymmetry` en sus miradas (2026-12-17, 2027-01-14 y "
            "2027-02-11). Por esta nulidad ya no adopta nada solo (◆ 2026-12-11): se lleva al "
            "usuario con esta cifra al lado",
            A.rule_case, reps=1000, gate_reps=200, passes=False,
            fix="T187: pre-registro congelado, no se arregla; el vigía solo avisa (◆ 2026-12-11)"),
    Measure("t210_giro_semana", "ΔE[R] de una semana frente a la anterior por encima de su dmd "
            "(80 % de potencia, 5 % bilateral, error típico con la agrupación por día)", "T210",
            "eim.paper.utility_read", "diff_read", "ruido", 0.05,
            "con dos semanas de ~230 operaciones y la ICC por día del libro (0,091 el "
            "2026-12-14), ≈ 0,24 R/op (W46 → W47: ±0,237); sin la agrupación eran 0,121 R/op "
            "(T210 §4) y sobre ruido con choque diario esa dmd ve un giro el 18 % de las veces",
            "«por encima / por debajo de la dmd» del ΔE[R] por perfil y total (informe semanal, "
            "auditoría §1); por debajo se lee «dentro del ruido» y no es un giro",
            U.delta_case, gate_reps=60),
    Measure("t210_er_cero", "E[R] de un perfil (o del libro) distinto de 0: IC 95 % por días, "
            "con su dmd al lado", "T210", "eim.paper.utility_read", "mean_read", "ruido", 0.05,
            "≈ 0,09–0,11 R/op por perfil con 284–524 operaciones y 1,5–1,9 de efecto de diseño; "
            "0,078 R/op en el libro entero (1 220 operaciones, efecto de diseño 3,1)",
            "«se distingue / no se distingue de 0» o «cifra frágil» junto a cada E[R] de perfil "
            "(informe semanal, auditoría, panel); no decide nada por sí sola",
            U.mean_case, gate_reps=100),
)


def get(mid: str) -> Measure | None:
    return next((m for m in REGISTRY if m.id == mid), None)


def for_opp(oid: str) -> Measure | None:
    """La medida que sostiene una oportunidad del informe (id exacto o prefijo con «_»)."""
    for m in REGISTRY:
        if any(oid == p or (p.endswith("_") and oid.startswith(p)) for p in m.opps):
            return m
    return None


def target(m: Measure) -> Callable:
    return getattr(importlib.import_module(m.module), m.function)


def problems(m: Measure) -> list[str]:
    """Lo que falta en la declaración; vacío si está completa."""
    out = []
    if m.null not in NULLS:
        out.append(f"no declara nulidad (dice {m.null!r}; valen {', '.join(NULLS)})")
    if m.case is None:
        out.append("no tiene caso de nulidad que correr")
    if not 0 < m.level < 1:
        out.append(f"nivel fuera de (0, 1): {m.level}")
    if not m.mdd.strip():
        out.append("no declara mínimo detectable")
    if not m.passes and not m.fix.strip():
        out.append("no pasa su nulidad y no dice qué tarea la arregla")
    try:
        target(m)
    except (ImportError, AttributeError) as e:
        out.append(f"la función declarada no existe: {e}")
    return out


def source_sha(m: Measure) -> str:
    """Huella de la medida y de su caso: si cambia una de las dos, su nulidad caduca."""
    parts = [inspect.getsource(target(m))]
    if m.case is not None:
        parts.append(inspect.getsource(inspect.getmodule(m.case)))
    raw = "\n".join(parts).replace("\r\n", "\n").encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def verify(m: Measure, reps: int | None = None, seed: int = SEED) -> dict:
    """Corre la nulidad de una medida y dice si el resultado es el que declara."""
    if m.case is None:
        raise ValueError(f"{m.id}: sin caso de nulidad")
    res = m.case(reps or m.reps, seed)
    return {"id": m.id, "name": m.name, "task": m.task, "module": m.module,
            "function": m.function, "null": m.null, "level": m.level, "mdd": m.mdd,
            "decides": m.decides, "opps": list(m.opps), "passes_declared": m.passes,
            "fix": m.fix, "result": res.as_dict(), "consistent": res.passed == m.passes,
            "sha": source_sha(m), "seed": seed}


def run_all(today: str, reps: int | None = None, only: set[str] | None = None,
            seed: int = SEED) -> dict:
    measures = {m.id: verify(m, reps, seed) | {"date": today}
                for m in REGISTRY if only is None or m.id in only}
    return {"generated_at": today, "seed": seed, "rule": RULE, "measures": measures}
