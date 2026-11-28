"""T225: por qué `canal_op` gana sin señal, y el simulador honesto que no.

Caminos hechos a mano. Canal de las 3 primeras velas: alto 101, bajo 99, medio 100 (el stop) y
objetivo 103 en largo. Cada prueba señala la línea de `apertura.py` que da el resultado imposible.
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from eim.analytics import apertura as A
from eim.analytics import apertura_base as B
from eim.analytics import apertura_sim as S
from eim.analytics.nulls import cases as C
from eim.analytics.nulls import cases_apertura as P

K, V, T = 3, A.VENTANA_LLENADO, A.TOPE_MIN
CANAL = [(100.0, 101.0, 99.0, 100.5), (100.5, 100.8, 99.5, 100.0), (100.0, 100.6, 99.2, 100.4)]


def _velas(*mins: tuple[float, float, float, float], n: int = 300) -> A.Bars:
    rows = list(CANAL) + list(mins)
    last = rows[-1][3]
    rows += [(last, last, last, last)] * (n - len(rows))
    o, h, lo, c = (np.array(x, dtype=float) for x in zip(*rows, strict=True))
    return A.Bars(np.arange(n, dtype=np.int64) * A.MIN_MS, o, h, lo, c)


def _bps(sal: float, ent: float) -> float:
    return 1e4 * (sal / ent - 1.0)


def _v1(b: A.Bars) -> dict:
    return A.canal_op(b, 0, K, "ruptura", V, T, 0.0)


def _nuevo(b: A.Bars, minuto: str = "orden", desliz: float = 0.0) -> dict:
    return S.ruptura_op(b, 0, K, V, T, 0.0, desliz, minuto)


def test_entra_a_un_precio_que_nadie_cruzo_si_la_vela_abre_por_encima_del_borde():
    # apertura.py:188 `fill = (i, +1.0, alto)`: compra a 101 en un minuto que no bajó de 101,4.
    b = _velas((101.5, 102.0, 101.4, 101.8), (101.8, 103.2, 101.7, 103.1))
    v1, nuevo = _v1(b), _nuevo(b)
    assert v1["entrada"] == 101.0 < b.low[3]
    assert v1["bruto_bps"] == pytest.approx(_bps(103, 101))
    assert nuevo["entrada"] == 101.5 and nuevo["hueco_entrada"]
    assert nuevo["bruto_bps"] == pytest.approx(_bps(103, 101.5))


def test_sale_por_el_stop_a_un_precio_que_nadie_cruzo_si_la_vela_salta_por_debajo():
    # apertura.py:149 `return stop, ...`: vende a 100 en un minuto cuyo máximo fue 99,6.
    b = _velas((100.5, 101.2, 100.4, 101.1), (99.5, 99.6, 99.3, 99.4))
    v1, nuevo = _v1(b), _nuevo(b)
    assert v1["motivo"] == "stop" and v1["bruto_bps"] == pytest.approx(_bps(100, 101))
    assert nuevo["motivo"] == "stop" and nuevo["bruto_bps"] == pytest.approx(_bps(99.5, 101))


def test_dentro_del_minuto_el_salto_no_se_ve_en_la_vela_y_solo_lo_cubre_el_deslizamiento():
    # El mecanismo que domina sobre ruido: el precio salta de 100,95 a 101,6 dentro del minuto.
    # La orden de ruptura se llena a 101,6, pero la vela (100,8 / 101,7 / 100,8 / 101,7) es la
    # misma que la de un camino que pasa por 101. El simulador no puede saberlo: llena a 101.
    camino = [100.8, 100.95, 101.6, 101.7]
    vela = (camino[0], max(camino), min(camino), camino[-1])
    b = _velas(vela, (101.7, 103.2, 101.6, 103.1))
    real = next(p for p in camino if p > 101.0)
    assert _v1(b)["entrada"] == 101.0 < real
    assert _nuevo(b)["entrada"] == 101.0                      # sin deslizamiento, igual de ciego
    assert _nuevo(b, desliz=1.0)["entrada"] == pytest.approx(101.0 * (1 + 1e-4))


def test_no_ve_el_stop_que_se_toca_en_el_minuto_de_la_ruptura():
    # apertura.py:200 `_salida(bars, i + 1, ...)`: el minuto de la entrada no se mira. Aquí sube a
    # 101,3 (entra a 101), baja a 99,9 (toca el stop, 100) y cierra en 100,8: v1 no lo ve y cuenta
    # el objetivo del minuto siguiente.
    b = _velas((100.9, 101.3, 99.9, 100.8), (100.8, 103.2, 100.7, 103.1))
    assert _v1(b)["motivo"] == "objetivo"
    assert _nuevo(b, "ciego")["motivo"] == "objetivo"
    orden, peor = _nuevo(b, "orden"), _nuevo(b, "peor")
    assert orden["motivo"] == peor["motivo"] == "stop" and orden["en_minuto_ruptura"]
    assert orden["bruto_bps"] == pytest.approx(_bps(100, 101))


def test_el_minimo_de_antes_de_la_ruptura_no_es_un_stop_salvo_en_la_cota_pesimista():
    # Abre en 100,0, baja a 99,9 y sube a 101,3: el toque del 100 fue ANTES de entrar.
    b = _velas((100.0, 101.3, 99.9, 101.2), (101.2, 103.2, 101.1, 103.1))
    assert _nuevo(b, "orden")["motivo"] == "objetivo" == _v1(b)["motivo"]
    assert _nuevo(b, "peor")["motivo"] == "stop"


def test_si_cierra_mas_alla_del_stop_es_stop_en_el_mismo_minuto():
    b = _velas((100.9, 101.2, 99.6, 99.7), (99.7, 99.8, 99.5, 99.6))
    assert _nuevo(b, "orden")["motivo"] == "stop" and _nuevo(b, "orden")["dur_min"] == 0
    assert _v1(b)["bruto_bps"] == pytest.approx(_nuevo(b, "orden")["bruto_bps"])


def test_ciego_y_sin_deslizamiento_es_exactamente_canal_op():
    rng = np.random.default_rng(7)
    n = 0
    for _ in range(150):
        b = C.opening_window(rng)
        v1 = A.canal_op(b, C.OPEN_AT, K, "ruptura", V, T, 0.0)
        nuevo = S.ruptura_op(b, C.OPEN_AT, K, V, T, 0.0, 0.0, "ciego")
        assert v1["lleno"] == nuevo["lleno"]
        if v1["lleno"]:
            n += 1
            assert nuevo["bruto_bps"] == pytest.approx(v1["bruto_bps"], abs=1e-9)
            assert nuevo["motivo"] == v1["motivo"] and nuevo["dur_min"] == v1["dur_min"]
            peor = S.ruptura_op(b, C.OPEN_AT, K, V, T, 0.0, 1.0, "orden")
            assert peor["bruto_bps"] <= S.ruptura_op(b, C.OPEN_AT, K, V, T, 0.0, 0.0,
                                                     "orden")["bruto_bps"]
    assert n > 140


def test_rechaza_un_modo_de_minuto_desconocido():
    with pytest.raises(ValueError):
        _nuevo(_velas((100.9, 101.3, 99.9, 100.8)), "optimista")


def test_el_deslizamiento_del_caso_nulo_es_el_rebase_de_su_mercado():
    assert P.DESLIZ_NULO == pytest.approx(0.5826 * 6.0 / np.sqrt(10), rel=1e-3)


def test_sobre_ruido_v1_gana_y_el_honesto_no():
    rng = np.random.default_rng(225)
    v1, nuevo = [], []
    for _ in range(900):
        b = C.opening_window(rng)
        a = A.canal_op(b, C.OPEN_AT, K, "ruptura", V, T, 0.0)
        if a and a["lleno"]:
            v1.append(a["bruto_bps"])
            nuevo.append(S.ruptura_op(b, C.OPEN_AT, K, V, T, 0.0, P.DESLIZ_NULO,
                                      "orden")["bruto_bps"])
    sv, sn = A.resumen(v1), A.resumen(nuevo)
    assert sv["media_bps"] > 0.8 and sv["t"] > 2.5
    assert abs(sn["t"]) < 2.0


def _dias(n_dias: int, seed: int = 3) -> A.Bars:
    t0 = int(datetime(2025, 1, 6, tzinfo=UTC).timestamp() * 1000)            # lunes
    n = n_dias * 1440
    rng = np.random.default_rng(seed)
    c = 60_000.0 * np.exp(np.cumsum(rng.normal(0.0, 6e-4, n)))
    o = np.concatenate([[60_000.0], c[:-1]])
    w = np.abs(rng.normal(0.0, 3e-4, (2, n)))
    return A.Bars(t0 + np.arange(n, dtype=np.int64) * A.MIN_MS, o,
                  np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) * (1 - w[1]), c)


def test_la_linea_base_mide_lo_mismo_que_el_registro_de_t211():
    from eim.analytics import apertura_report as R

    bars, pr = _dias(10), A.load_prereg()
    filas, _ = R.medir(bars, pr, int(bars.t[0]))
    res = B.correr(bars, pr, offs=[-120, 180])
    for z in pr["zonas"]:
        mias = [f["canal_ruptura_bruto"] for f in filas
                if f["zona"] == z["id"] and f.get("canal_ruptura_bruto") is not None]
        assert res["linea_base"][z["id"]]["v1"].get("n", 0) == len(mias)
        if mias:
            assert res["linea_base"][z["id"]]["v1"]["bruto_bps"] == pytest.approx(
                np.mean(mias), abs=1e-3)
    assert set(res["placebo"]["londres"]) == {"-120", "180"}
    assert "## 2. Placebo temporal" in B.markdown(res)


def test_el_placebo_no_cuenta_operaciones_cerca_de_una_apertura():
    bars = _dias(3)
    idx = np.array([600, 2040, 3480])
    cerca = B.cerca_de_apertura(bars, idx)
    assert cerca[600 - 45] and cerca[600 + 45] and not cerca[600 + 46]
    assert all(abs(s) >= 60 for s in B.desplazamientos()) and 1440 // 15 - 6 <= len(
        B.desplazamientos()) <= 1440 // 15 + 1


def test_la_consola_corre_por_plazas_y_las_junta(tmp_path, capsys):
    import json

    import pandas as pd

    bars = _dias(6)
    pq = tmp_path / "velas.parquet"
    pd.DataFrame({"t": bars.t, "o": bars.o, "h": bars.h, "l": bars.low, "c": bars.c}).to_parquet(pq)
    out = tmp_path / "out"
    assert B.main([str(pq), "--out", str(out), "--zonas", "tokio"]) == 0
    assert B.main([str(pq), "--out", str(out), "--zonas", "cme,londres"]) == 0
    (js,) = out.glob("linea_base_t225_*.json")
    res = json.loads(js.read_text(encoding="utf-8"))
    assert list(res["linea_base"]) == ["tokio", "londres", "cme"]             # orden del prereg
    assert res["velas"] == 6 * 1440 and "Línea base por plaza" in capsys.readouterr().out
    assert B.main([str(pq), "--out", str(out), "--zonas", "marte"]) == 2
