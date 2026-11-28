"""T224: el ECE contra su nulidad y el Brier skill con su error: potencia, sin falsos positivos.

Las bases son las del caso de nulidad de T216 (`nulls/cases_calib.py`): un pronosticador que
conoce la deriva diaria, así que sus probabilidades son perfectas por construcción.
"""

from __future__ import annotations

import numpy as np
import pytest

from eim.analytics.nulls import cases_calib as K
from eim.forecast import calib_null as N
from eim.forecast.calib_watch import ALERT, WatchParams, assess
from eim.forecast.calibration import Outcome, summarize


def _tilt(probs: list[dict], d: float) -> list[dict]:
    """El mismo pronóstico con `d` de probabilidad pasada de «bear» a «bull»: descalibrado."""
    out = []
    for p in probs:
        bull, bear = min(0.98, p["bull"] + d), max(0.01, p["bear"] - d)
        out.append({"bull": bull, "neutral": 1 - bull - bear, "bear": bear})
    return out


def _sample(seed: int, d: float = 0.0, n: int = K.CAL_N, drift: float = K.CAL_DRIFT):
    old_n, old_d = K.CAL_N, K.CAL_DRIFT
    K.CAL_N, K.CAL_DRIFT = n, drift
    try:
        mu = K.drift(seed)
        probs = K.forecasts(mu)
        z = np.random.default_rng(seed + 7).normal(0.0, K.CAL_SIGMA, mu.size)
        return K.outcomes(z, mu, _tilt(probs, d) if d else probs)
    finally:
        K.CAL_N, K.CAL_DRIFT = old_n, old_d


def test_la_nulidad_del_ece_es_reproducible_y_crece_con_menos_muestra():
    outs = _sample(1)
    a, b = N.ece_null(outs, K.CAL_H), N.ece_null(outs, K.CAL_H)
    assert a == b and a["p99"] > a["p95"] > a["mean"] > 0
    corta = N.ece_null(outs[:250], K.CAL_H)                     # muestra efectiva 10
    assert corta["p95"] > a["p95"]


def test_un_pronostico_perfecto_puede_pasar_el_005_fijo_sin_pasar_su_nulidad():
    # Lo que T216 midió: el 0,05 fijo ve «calibración imperfecta» donde no la hay (aquí, 7 de 40
    # muestras perfectas); contra su nulidad, cerca del 5 % que declara o menos (0 de 40).
    fijo = nuevo = 0
    for seed in range(40):
        rep = summarize(_sample(seed), K.CAL_H)
        fijo += rep["ece"] > 0.05
        imperfecta = any(v.startswith("Calibración imperfecta") for v in rep["verdict"])
        assert imperfecta == N.exceeds(rep["ece"], rep["ece_null"])
        nuevo += imperfecta
    assert fijo >= 5 and nuevo <= 2, (fijo, nuevo)


def test_con_probabilidades_constantes_el_ece_no_ve_nada_y_no_alerta_por_redondeo():
    outs = [Outcome(made_at=i, realized=("bull", "neutral", "bear")[i % 3], ret=0.0,
                    probs={"bull": 1 / 3, "neutral": 1 / 3, "bear": 1 / 3}, top="neutral",
                    brier=0.66, brier_rw=0.66, pinball=None, pinball_rw=None, dir_pred=0,
                    dir_real=0) for i in range(300)]
    rep = summarize(outs, 25)
    assert rep["ece_null"]["p95"] == pytest.approx(0.0, abs=1e-12)
    assert not N.exceeds(rep["ece"], rep["ece_null"])


def test_potencia_un_pronostico_descalibrado_de_verdad_si_se_ve():
    rep = summarize(_sample(3, d=0.25), K.CAL_H)
    a = assess(rep, WatchParams())
    assert a["state"] == ALERT and a["reasons"][0].startswith("error de calibración")
    assert any(v.startswith("Calibración imperfecta") for v in rep["verdict"])
    # con muestra efectiva 120, un sesgo de 15 pp se ve casi siempre (39 de 40 al medirlo)
    hits = sum(N.exceeds(*(lambda r: (r["ece"], r["ece_null"]))(summarize(
        _sample(100 + s, d=0.15, n=3000), K.CAL_H))) for s in range(12))
    assert hits >= 10


def test_el_skill_lleva_su_ic_y_mejoran_exige_que_excluya_el_cero():
    sin_info = _sample(5)
    moved = sin_info[::-1]                                       # probabilidades de otro día
    flat = [Outcome(made_at=o.made_at, realized=o.realized, ret=o.ret, probs=m.probs, top=m.top,
                    brier=sum((m.probs[k] - (k == o.realized)) ** 2 for k in m.probs),
                    brier_rw=o.brier_rw, pinball=None, pinball_rw=None, dir_pred=0, dir_real=0)
            for o, m in zip(sin_info, moved, strict=True)]
    ci = N.skill_ci(flat, K.CAL_H)
    assert ci["lo"] <= 0 and ci["verdict"] != "mejora" and ci["blocks"] == 30
    assert not any(v.startswith("Las probabilidades mejoran")
                   for v in summarize(flat, K.CAL_H)["verdict"])
    fuerte = summarize(_sample(6, drift=0.002), K.CAL_H)         # mucha información
    c = fuerte["brier_skill_ci"]
    assert c["lo"] > 0 and c["lo"] < c["skill"] < c["hi"]
    assert any(v.startswith("Las probabilidades mejoran") and "IC 95 %" in v
               for v in fuerte["verdict"])


def test_sin_muestra_no_hay_nulidad_ni_ic():
    assert N.ece_null([], 25) is None and N.skill_ci([], 25) is None
    assert N.skill_ci(_sample(7)[:20], 25) is None              # menos de dos bloques
