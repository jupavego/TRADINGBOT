"""Prueba de nulidad obligatoria (T216): las tres nulidades, el registro y el sello del informe."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

import numpy as np
import pytest

from eim.analytics.audit import build, nullity, render
from eim.analytics.nulls import (
    NULLS,
    NullResult,
    fpr,
    max_hits,
    noise,
    noise_fpr,
    permutation_fpr,
    permute,
    placebo,
    placebo_fpr,
)
from eim.analytics.nulls import cases as C
from eim.analytics.nulls import registry as R
from eim.analytics.nulls.__main__ import main
from eim.paper.trend import HtfTrend

# ── las tres nulidades ─────────────────────────────────────────────────────────────────────────


def test_el_ruido_tiene_la_volatilidad_de_la_serie_real_y_ninguna_deriva():
    rng = np.random.default_rng(1)
    real = C.walk(rng, 3000, 0.01) * np.exp(np.linspace(0, 0.8, 3000))     # con deriva
    syn = noise(real, rng)
    r_real, r_syn = np.diff(np.log(real)), np.diff(np.log(syn))
    assert syn.size == real.size and syn[0] == pytest.approx(real[0])
    assert r_syn.std() == pytest.approx(r_real.std(), rel=0.08)
    assert abs(r_syn.mean()) < 3 * r_syn.std() / np.sqrt(r_syn.size)     # la deriva no pasa
    # las colas: remuestrea los cambios reales sin su media
    vals = np.array([0.4, 0.4, 0.4, -1.0])
    fat = noise(vals, rng, prices=False, fat_tails=True)
    assert set(np.round(fat, 6)) <= set(np.round(vals - vals.mean(), 6))
    with pytest.raises(ValueError):
        noise([1.0, 2.0], rng)


def test_la_permutacion_por_bloques_mueve_cada_bloque_entero():
    rng = np.random.default_rng(2)
    lab = np.array([1, 1, -1, -1, -1, 1])
    assert sorted(permute(lab, rng)) == sorted(lab)
    blocks = ["a", "a", "b", "b", "c", "c"]
    for _ in range(20):
        out = permute(lab, rng, blocks)
        for b in set(blocks):
            idx = [i for i, x in enumerate(blocks) if x == b]
            same, swapped = all(out[idx] == lab[idx]), all(out[idx] == -lab[idx])
            assert same or swapped                     # el bloque no se parte nunca
    with pytest.raises(ValueError):
        permute([0, 1, 2], rng, [0, 0, 1])
    assert list(permute([1, 1], rng, [0, 1])) == [1, 1]


def test_el_placebo_desplaza_la_senal_sin_tocar_los_datos():
    assert list(placebo([1, 2, 3, 4], 1)) == [4, 1, 2, 3]
    assert list(placebo([0, 5, 9], 3, n=10)) == [3, 8, 2]
    # una señal plantada: en su sitio se ve; desplazada, no
    data = np.zeros(1000)
    events = np.arange(50, 1000, 100)
    data[events] = 1.0
    seen = lambda idx: data[np.asarray(idx)].mean() > 0.5       # noqa: E731
    assert seen(events)
    assert placebo_fpr(events, seen, reps=50, n=1000, min_shift=5).hits == 0
    with pytest.raises(ValueError):
        placebo_fpr(events, seen, reps=5, n=8, min_shift=4)


def test_la_tolerancia_es_la_de_una_binomial_y_la_corrida_es_repetible():
    assert max_hits(0.05, 400) == 31 and max_hits(0.05, 100) == 11
    r = NullResult("ruido", 400, 31, 0.05)
    assert r.passed and r.rate == pytest.approx(0.0775) and r.tolerance == pytest.approx(0.0275)
    assert not NullResult("ruido", 400, 32, 0.05).passed
    always = fpr("ruido", lambda rng: rng.random(), lambda x: True, 60)
    assert always.hits == 60 and not always.passed and always.as_dict()["passed"] is False
    coin = lambda rng: rng.random()                              # noqa: E731
    a = fpr("permutacion", coin, lambda x: x < 0.05, 200, seed=9)
    assert a == fpr("permutacion", coin, lambda x: x < 0.05, 200, seed=9) and a.passed
    with pytest.raises(ValueError):
        fpr("intuicion", coin, lambda x: True, 10)
    assert permutation_fpr([1, -1] * 10, lambda lab: False, reps=10).null == "permutacion"
    assert noise_fpr(C.walk(np.random.default_rng(0), 50, 0.01), lambda s: False,
                     reps=5).null == "ruido"


# ── el registro ────────────────────────────────────────────────────────────────────────────────


def test_el_registro_declara_nulidad_nivel_y_minimo_de_cada_medida():
    ids = [m.id for m in R.REGISTRY]
    assert len(ids) == len(set(ids)) >= 8
    for m in R.REGISTRY:
        assert R.problems(m) == [], (m.id, R.problems(m))
        assert m.null in NULLS and len(R.source_sha(m)) == 16
    # cada oportunidad la sostiene a lo sumo una medida
    for oid in ("puerta_sin_signo", "contraste_lados", "estrategia_x", "estrategias_por_costo",
                "variante", "calib_sesgo_bull_4h", "calib_sin_skill_4h"):
        assert R.for_opp(oid) is not None, oid
    assert R.for_opp("sin_bruto") is None and R.for_opp("marco_caro_15m") is None


def test_una_medida_sin_nulidad_no_entra_en_el_registro():
    bad = R.Measure("x", "x", "T0", "eim.analytics.audit.sides", "no_existe", "", 1.5, " ",
                    "nada", None, passes=False)
    p = " ".join(R.problems(bad))
    for frag in ("no declara nulidad", "no tiene caso",
                 "nivel fuera", "mínimo detectable", "qué tarea la arregla", "no existe"):
        assert frag in p, frag


@pytest.mark.parametrize("m", R.REGISTRY, ids=lambda m: m.id)
def test_cada_medida_da_frente_a_su_nulidad_lo_que_declara(m):
    """El corazón de T216: la que dice pasar no ve más señal que su nivel más su tolerancia, y la
    declarada como fallida sigue sin pasar (si empieza a pasar, hay que moverla, no olvidarla)."""
    r = m.case(m.gate_reps, R.SEED)
    assert r.null == m.null and r.level == m.level and r.reps == m.gate_reps
    assert r.passed == m.passes, (f"{m.id}: {r.hits}/{r.reps} falsos positivos "
                                  f"({r.rate:.1%}), admisibles {r.max_hits}")


# ── las medidas sesgadas a propósito no pasan ──────────────────────────────────────────────────


def _gate_sign_all_candles(closes) -> bool:
    """El método de T212 §5: el retorno a 24 h de TODAS las velas de cada tramo, promediado."""
    fast, slow = C._gate_spec()
    bars = C.bars(closes)
    trend = HtfTrend(bars, C.H_MS, fast, slow)
    stretch: dict[str, list[float]] = {"up": [], "down": []}
    cur, prev = [], 0
    for i, c in enumerate(bars[:-24]):
        d = trend.at(c.t + C.H_MS)
        if d and d != prev and cur:
            stretch["up" if prev > 0 else "down"].append(statistics.fmean(cur))
            cur = []
        if d:
            cur.append(bars[i + 24].c / c.c - 1.0)
            prev = d
    up, down = stretch["up"], stretch["down"]
    if min(len(up), len(down)) < 3:
        return False
    half = 1.96 * np.sqrt(np.var(up, ddof=1) / len(up) + np.var(down, ddof=1) / len(down))
    return abs(statistics.fmean(up) - statistics.fmean(down)) > half


def test_el_metodo_de_t212_que_vivio_tres_dias_como_doctrina_no_pasa_su_nulidad():
    base = C.walk(np.random.default_rng(R.SEED), C.GATE_BARS, C.SIGMA_1H)
    biased = noise_fpr(base, _gate_sign_all_candles, reps=40, seed=1)
    honest = noise_fpr(base, C.gate_detect, reps=40, seed=1)
    assert not biased.passed and biased.rate > 0.5        # 10 de 12 en T215; aquí, la mayoría
    assert honest.passed


def test_el_contraste_por_idea_infla_la_muestra_y_no_pasa():
    assert not C.contrast_case(100, R.SEED, grouped=False).passed
    assert C.contrast_case(100, R.SEED, grouped=True).passed


# ── el informe lo dice ─────────────────────────────────────────────────────────────────────────


def _results() -> dict:
    def rec(mid, hits, reps=100, sha=None):
        m = R.get(mid)
        return {"date": "2026-11-28", "sha": sha or R.source_sha(m),
                "result": NullResult(m.null, reps, hits, m.level).as_dict()}
    return {"generated_at": "2026-11-28", "measures": {
        "t215_contraste_lados": rec("t215_contraste_lados", 4),
        "calib_ece": rec("calib_ece", 38),
        "t175_emparejada": rec("t175_emparejada", 6, sha="0" * 16)}}


def test_cada_cifra_sale_con_su_nulidad_o_marcada_sin_ella():
    st = nullity.measure_stamps(_results())
    assert st["t215_contraste_lados"]["state"] == "pasa" and st["t215_contraste_lados"]["usable"]
    assert "pasada 2026-11-28" in st["t215_contraste_lados"]["text"]
    assert st["calib_ece"]["state"] == "no pasa" and "T224" in st["calib_ece"]["text"]
    assert st["t175_emparejada"]["state"] == "caducada"
    assert st["t215_signo_puerta"]["state"] == "sin corrida"
    assert [s["usable"] for s in st.values()].count(True) == 1
    opps = [{"id": "contraste_lados"}, {"id": "sin_bruto"}, {"id": "variante"}]
    blk = nullity.block(_results(), opps)
    assert opps[0]["nullity"]["usable"] and not opps[1]["nullity"]["usable"]
    assert opps[1]["nullity"]["text"] == "**sin nulidad**"
    assert blk["opps_without"] == ["sin_bruto", "variante"] and "T216" in blk["rule"]
    assert nullity.load(Path("no/existe.json")) == {}


def test_el_informe_publica_la_nulidad_junto_a_cada_oportunidad():
    rows = [{"r": x, "pnl_usdt": 10 * x, "counts_as_result": True, "exit_t": 1_799_000_000_000,
             "strategy": "s", "profile": "p", "timeframe": "1h", "side": -1}
            for x in [0.3] * 20 + [-1.1] * 10]
    a = build.build(rows, 1_800_000_000_000, "2026-11-28T00:00:00Z", nulls=_results())
    a["paths"] = {"md": "x.md", "json": "x.json"}
    assert a["opportunities"] and all("nullity" in o for o in a["opportunities"])
    md = render.markdown(a)
    assert "Nulidad (T216)" in md and "## 7. Nulidad de las medidas (T216)" in md
    assert "**sin nulidad**" in md and R.RULE in md
    line = render.console(a)
    assert f"NULIDAD: 1 de {len(R.REGISTRY)} medidas pasan (corrida 2026-11-28)" in line
    json.dumps(a)                                                 # el informe sigue siendo JSON


def test_la_consola_corre_el_registro_y_conserva_lo_anterior(tmp_path, capsys):
    out = tmp_path / "nulls"
    assert main(["--solo", "t175_bruto_holm", "--reps", "20", "--out", str(out)]) == 0
    assert main(["--solo", "t175_emparejada", "--reps", "20", "--out", str(out)]) == 0
    assert len(list(out.glob("nulidad_*.json"))) == 1            # una por día, con su fecha
    res = nullity.load(out)
    assert list(res["measures"]) == ["t175_bruto_holm", "t175_emparejada"]
    assert res["measures"]["t175_bruto_holm"]["consistent"]
    md = nullity.latest(out).with_suffix(".md").read_text(encoding="utf-8")
    assert "| `t175_bruto_holm`" in md and "Mínimo detectable" in md
    assert main(["--solo", "no_existe", "--out", str(out)]) == 2
    assert "INFORME:" in capsys.readouterr().out
