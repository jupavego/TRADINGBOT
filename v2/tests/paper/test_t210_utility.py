"""T210: la utilidad por perfil, con su potencia — camino, no ventaja.

Fija con las cifras del diagnóstico del 2026-11-23 (`PLAN/notas/T210_utilidad_perfiles.md`) que:
la dmd de un ΔE[R] semanal es ≈ 0,12 R/op con operaciones independientes y pide 1 388 por lado
para ver el «giro» W46 → W47; la potencia en la dmd es del 80 %; la agrupación por día la agranda;
una pérdida que se distingue de 0 no se esconde como «ruido»; y la partición topes / resto, el lado
y la correlación diaria salen bien contados.
"""

from __future__ import annotations

import math
import random
import statistics

import pytest

from eim.paper import accounting
from eim.paper import utility_read as ur
from eim.paper.utility_book import daily_corr, equity_curve, sides

DAY = ur.DAY_MS
T0 = 1_800_000_000_000 - (1_800_000_000_000 % DAY)


def shaped(n: int, mean: float, sd: float) -> list[float]:
    """n valores con media y desviación típica (muestral) exactas."""
    base = [(i % 7) - 3.0 + (i % 3) * 0.5 for i in range(n)]
    m, s = statistics.fmean(base), statistics.stdev(base)
    return [mean + sd * (x - m) / s for x in base]


def row(r: float, pnl: float, *, day: int = 0, profile: str = "moderado", reason: str = "SLD",
        side: int = -1) -> dict:
    return {"r": r, "pnl_usdt": pnl, "exit_t": T0 + day * DAY + 3_600_000, "profile": profile,
            "reason": reason, "side": side}


# --- 1. potencia ----------------------------------------------------------------------------

def test_la_dmd_del_giro_w46_w47_es_la_del_diagnostico():
    # W46 → W47: 217 y 233 operaciones, sd ≈ 0,456 R; el «giro» observado fue +0,0485 R/op
    d = ur.diff_read(shaped(217, -0.10, 0.456), shaped(233, -0.10 + 0.0485, 0.456))
    assert d["mde"] == pytest.approx(0.1205, abs=5e-4)
    assert d["diff"] == pytest.approx(0.0485)
    assert d["ci95"][0] < 0 < d["ci95"][1]
    assert d["below_mde"] and d["verdict"] == ur.BELOW
    assert d["n_needed"] == 1388                       # por lado, para ver +0,0485
    assert d["periods_needed"] == pytest.approx(12.3, abs=0.1)


def test_la_agrupacion_por_dia_agranda_la_dmd():
    a, b = shaped(217, -0.1, 0.456), shaped(233, -0.05, 0.456)
    iid, day = ur.diff_read(a, b), ur.diff_read(a, b, 3.08, 3.08)
    assert day["mde"] == pytest.approx(iid["mde"] * math.sqrt(3.08))
    assert day["mde_iid"] == pytest.approx(iid["mde"])
    assert day["mde"] == pytest.approx(0.2115, abs=1e-3)


def test_la_potencia_en_la_dmd_es_el_80_por_ciento():
    rng, n, sd, reps = random.Random(210), 200, 0.5, 1500
    dmd = ur.Z_MDE * sd * math.sqrt(2 / n)
    hits = 0
    for _ in range(reps):
        a = [rng.gauss(0.0, sd) for _ in range(n)]
        b = [rng.gauss(dmd, sd) for _ in range(n)]
        ci = ur.diff_read(a, b)["ci95"]
        hits += ci[0] > 0
    assert hits / reps == pytest.approx(ur.POWER, abs=0.04)


def test_el_er_frente_a_0_no_esconde_una_perdida():
    # n = 100, sd = 1: dmd 0,280, medio IC 0,196
    assert ur.mean_read(shaped(100, 0.30, 1.0))["verdict"] == ur.ER_ABOVE
    assert ur.mean_read(shaped(100, -0.30, 1.0))["verdict"] == ur.ER_ABOVE
    fragile = ur.mean_read(shaped(100, -0.25, 1.0))
    assert fragile["verdict"] == ur.ER_FRAGILE and fragile["below_mde"]
    assert fragile["ci95_day"][1] < 0                  # la pérdida se ve, aunque sea frágil
    assert ur.mean_read(shaped(100, 0.10, 1.0))["verdict"] == ur.ER_ZERO
    assert ur.mean_read([0.5])["verdict"] == ur.NO_SAMPLE
    assert ur.mean_read([0.5, 0.5, 0.5])["mde_r"] is None


def test_icc_y_efecto_de_diseno():
    shock = [row(d % 3 - 1.0, 0.0, day=d) for d in range(6) for _ in range(5)]
    assert ur.icc_by_day(shock)["icc"] == pytest.approx(1.0)
    flat = [row(x, 0.0, day=d) for d in range(6) for x in (-1.0, 0.0, 1.0)]
    assert ur.icc_by_day(flat)["icc"] == 0.0
    assert ur.icc_by_day(flat[:6])["icc"] == 0.0       # 2 días: sin corrección
    ten = [row(0.1, 0.0, day=d) for d in range(2) for _ in range(5)]
    assert ur.design_effect(ten, 0.5) == pytest.approx(3.0)
    assert ur.design_effect(ten, 0.0) == 1.0


def test_dmd_del_cambio_de_un_acumulado():
    dmd = ur.cumulative_mde(0.5, 400, 1210)
    assert dmd == pytest.approx(810 / 1210 * ur.Z_MDE * 0.5 * math.sqrt(1 / 810 + 1 / 400))
    assert ur.cumulative_mde(0.5, 400, 401) is None


# --- 2. partición, lado y correlación ---------------------------------------------------------

def test_la_particion_topes_resto_cuadra():
    rows = ([row(-1.1, -60.0, reason="SL") for _ in range(2)]
            + [row(0.2, 10.0, reason="SLD") for _ in range(12)] + [row(-0.3, -5.0, reason="BE")])
    s = ur.stops_split(rows)
    assert s["stops"] == {"n": 2, "pnl_usdt": -120.0}
    assert s["rest"] == {"n": 13, "pnl_usdt": 115.0}
    assert s["stops"]["n"] + s["rest"]["n"] == len(rows)
    assert s["wins_per_stop"] == pytest.approx(6.0)    # un tope borra seis ganancias
    assert "SL" in s["definition"]


def test_lado_y_correlacion_diaria_entre_perfiles():
    rows = []
    for d in range(12):
        x = 10.0 if d % 2 else -10.0
        rows += [row(0.1, x, day=d, profile="a"), row(0.1, 2 * x, day=d, profile="b"),
                 row(0.1, -x, day=d, profile="c", side=1)]
    rows.append(row(0.1, 5.0, day=0, profile="d"))      # pocos días: no entra en la media
    s = sides(rows)
    assert (s["n"], s["short"], s["long"]) == (37, 25, 12)
    c = daily_corr(rows, ["a", "b", "c", "d"])
    rho = {(p["a"], p["b"]): p["rho"] for p in c["pairs"]}
    assert rho[("a", "b")] == pytest.approx(1.0) and rho[("a", "c")] == pytest.approx(-1.0)
    assert c["eligible"] == ["a", "b", "c"] and c["n_days"] == 12
    assert c["mean_rho"] == pytest.approx(-1 / 3)
    assert c["n_eff"] == pytest.approx(3 / (1 + 2 * (-1 / 3)))


def test_curva_oficial_y_su_drawdown():
    rows = [row(0.1, 100.0, day=0), row(-1.0, -300.0, day=1), row(0.1, 50.0, day=1)]
    e = equity_curve(rows, 1000.0)
    assert e["dd"]["usdt"] == 300.0 and e["dd"]["pct"] == pytest.approx(300 / 1100)
    assert [v for _, v in e["curve"]] == [1100.0, 850.0]      # un punto por día UTC


# --- 3. guardia: ningún E[R] ni ΔE[R] por perfil sin su dmd -----------------------------------

def _walk(x, path=""):
    if isinstance(x, dict):
        yield path, x
        for k, v in x.items():
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _walk(v, f"{path}[{i}]")


def assert_every_figure_has_its_dmd(obj) -> int:
    """Toda Δ publicada lleva `mde` y su lectura; todo E[R] por perfil lleva `mde_r` y partición."""
    seen = 0
    for path, d in _walk(obj):
        if "diff" in d:
            assert "mde" in d and "verdict" in d, f"ΔE[R] sin dmd en {path}"
            seen += 1
        elif path.split(".")[-2:-1] == ["by_profile"] and "mean_r" in d:
            assert "mde_r" in d and "split" in d, f"E[R] de perfil sin dmd en {path}"
            seen += 1
    return seen


def book() -> list[dict]:
    rng, rows = random.Random(7), []
    for d in range(21):
        for p in ("moderado", "agresivo", "ppp_btcusdt"):
            for _ in range(4):
                r = rng.choice([0.2, 0.25, 0.3, -1.1])
                rows.append(row(r, r * 50, day=d, profile=p, reason="SL" if r < -1 else "SLD")
                            | {"scope": "perfil", "origin": "vivo", "weight": 1.0, "retro": False})
    return rows


def test_guardia_las_cifras_del_libro_llevan_su_dmd():
    f = accounting.figures(book())
    assert f["mde_r"] is not None and f["verdict"] and f["split"]["stops"]["n"] > 0
    assert f["sides"]["short_share"] == 1.0 and f["daily_corr"]["n_days"] == 21
    assert assert_every_figure_has_its_dmd({"by_profile": f["by_profile"]}) == 3
    for p in f["by_profile"].values():
        assert p["split"]["stops"]["n"] + p["split"]["rest"]["n"] == p["n"]
        assert p["dd"]["base"] and p["curve"] and p["return_pct"] is not None


def test_guardia_la_comparacion_semanal_lleva_su_dmd():
    t1 = T0 + 21 * DAY
    c = ur.compare(book(), (t1 - 7 * DAY, t1), (t1 - 14 * DAY, t1 - 7 * DAY),
                   ("moderado", "agresivo", "ppp_btcusdt"), "semanas")
    assert assert_every_figure_has_its_dmd(c) == 4      # total + tres perfiles
    assert c["total"]["n"] == c["total"]["n_prev"] == 84
    assert c["note"] == ur.POWER_NOTE


def test_la_guardia_falla_si_falta_la_dmd():
    with pytest.raises(AssertionError, match="sin dmd"):
        assert_every_figure_has_its_dmd({"total": {"diff": 0.05}})
    with pytest.raises(AssertionError, match="sin dmd"):
        assert_every_figure_has_its_dmd({"by_profile": {"x": {"mean_r": 0.1}}})


def test_el_panel_declara_la_lente_de_las_fichas():
    # criterio 3: las fichas y la curva salen de la vista y lo dicen; no hay tercera contabilidad
    from eim.paper import balance_lens

    class Broken:
        def execute(self, *_a, **_k):
            raise RuntimeError("base cerrada")

    lens = balance_lens.payload(Broken(), "BTCUSDT", {}, {}, T0, ("15m",))["balance_lens"]
    assert lens["profiles"] == "todo" and set(lens["labels"]) == {"oficial", "todo"}
    assert "Todo lo calculado" in lens["profiles_note"] and "T144" in lens["profiles_note"]
