"""T206: la interfaz también se vigila, aparte de los cinco servicios de datos.

El 2026-11-25 Vite murió a las 16:27 UTC y nadie la levantó en siete horas: los cinco servicios
estaban vivos y el vigilante decía «ok» en cada pasada. Aquí todo es simulado (latidos falsos,
sonda falsa, lanzador de mentira); no se toca ningún proceso ni ningún puerto de verdad.
"""

from __future__ import annotations

import json

import pytest

from eim.operation import fleet_watch, fleet_web
from tests.operation.test_fleet_watch import T0, Lanzador, _beats, _usage


def pasada(tmp_path, now_s, lz, escucha):
    """Una pasada con los cinco servicios latiendo: lo único caído es la pantalla."""
    _beats(tmp_path, now_s)
    _usage(tmp_path, now_s)
    return fleet_watch.check(tmp_path, now_s=now_s, launcher=lz, notify=False, ops=[],
                             web_probe=lambda: escucha)


def eventos(tmp_path):
    return [json.loads(ln) for f in (tmp_path / "operation" / "logs").glob("*.jsonl")
            for ln in f.read_text(encoding="utf-8").splitlines()]


def test_con_los_cinco_vivos_y_la_interfaz_caida_se_levanta(tmp_path):
    lz = Lanzador()
    assert pasada(tmp_path, T0, lz, False)["interfaz"] == "esperar"      # aún no toca
    assert lz.calls == 0
    out = pasada(tmp_path, T0 + fleet_web.DOWN_S, lz, False)
    assert out["action"] == "ok" and out["interfaz"] == "levantar" and lz.calls == 1
    assert any(e["event"] == "interfaz_levantar" for e in eventos(tmp_path))


def test_cuando_vuelve_se_avisa_y_se_olvida(tmp_path):
    lz = Lanzador()
    pasada(tmp_path, T0, lz, False)
    pasada(tmp_path, T0 + fleet_web.DOWN_S, lz, False)
    out = pasada(tmp_path, T0 + fleet_web.DOWN_S + 300, lz, True)
    assert out["interfaz"] == "recuperada" and out["interfaz_down_s"] >= fleet_web.DOWN_S
    assert pasada(tmp_path, T0 + 2 * fleet_web.DOWN_S, lz, True).get("interfaz") is None


def test_una_sonda_que_no_sabe_no_levanta_nada(tmp_path):
    lz = Lanzador()
    for i in range(4):
        assert pasada(tmp_path, T0 + i * fleet_web.DOWN_S, lz, None).get("interfaz") is None
    assert lz.calls == 0


def test_no_gasta_los_intentos_de_los_cinco_ni_al_reves(tmp_path):
    """La cuenta de la interfaz es suya: cuatro intentos de pantalla no rinden a la captura."""
    lz = Lanzador()
    pasada(tmp_path, T0, lz, False)                  # la primera pasada solo empieza a contar
    t = T0 + fleet_web.DOWN_S
    for espera in fleet_web.BACKOFF_S:
        t += espera
        pasada(tmp_path, t, lz, False)
    estado = json.loads((tmp_path / "operation" / "fleet_watch.json").read_text(encoding="utf-8"))
    assert estado["web_tries"] == fleet_web.MAX_TRIES and estado["tries"] == 0
    assert lz.calls == fleet_web.MAX_TRIES
    t += fleet_web.BACKOFF_S[-1]
    assert pasada(tmp_path, t, lz, False)["interfaz"] == "rendirse"     # y deja de intentarlo
    assert lz.calls == fleet_web.MAX_TRIES


def test_la_variable_de_entorno_la_deja_fuera(tmp_path, monkeypatch):
    monkeypatch.setenv(fleet_web.ENV, "0")
    lz = Lanzador()
    assert pasada(tmp_path, T0 + 10 * fleet_web.DOWN_S, lz, False).get("interfaz") is None
    assert lz.calls == 0


def test_solo_el_arranque_de_la_interfaz_pide_conweb(monkeypatch):
    """El guion es el mismo; `-ConWeb` solo va cuando lo que falta es la pantalla (T148)."""
    vistas = []

    class Fin:
        returncode, stdout, stderr = 0, "", ""

    monkeypatch.setattr(fleet_watch.subprocess, "run",
                        lambda cmd, **k: (vistas.append(cmd), Fin())[1])
    fleet_watch.launch("D:/datos")
    fleet_watch.launch("D:/datos", con_web=True)
    assert "-ConWeb" not in vistas[0] and vistas[1][-1] == "-ConWeb"


@pytest.mark.parametrize("escucha", [True, False, None, fleet_web.ROTA])
def test_la_decision_es_pura_y_no_toca_nada(escucha):
    from eim.operation.fleet_state import State

    d = fleet_web.decide(escucha, State(), 1_700_000_000_000)
    assert d.action in ("ok", "esperar") and not d.lift


# ------------------------------------- 2026-12-18: escucha, pero con esbuild muerto (error 500)

OK = (200, '{"eim_web":"ok"}')
ROTA_503 = (503, '{"eim_web":"rota","error":"Error: The service is no longer running"}')
PAGINA = (200, "<!doctype html><html>…</html>")   # un Vite anterior al punto de salud


@pytest.mark.parametrize(("escucha", "respuesta", "esperado"), [
    (False, OK, False),                    # sin escuchar no se pregunta nada
    (None, OK, None),
    (True, None, None),                    # escucha pero no contesta a tiempo: no se sabe
    (True, OK, True),
    (True, ROTA_503, fleet_web.ROTA),
    (True, PAGINA, True),                  # sin el punto de salud, escuchar basta (como antes)
    (True, (500, "<html>Internal Server Error</html>"), True),   # sin la marca no se para
    (True, (503, '{"otro":"rota"}'), True),
])
def test_la_sonda_solo_da_rota_con_la_marca_del_punto_de_salud(escucha, respuesta, esperado):
    pedidas = []

    def fetch(url, timeout_s):
        pedidas.append(url)
        return respuesta

    assert fleet_web.probe(5173, lambda p: escucha, fetch) == esperado
    assert pedidas == ([f"http://127.0.0.1:5173{fleet_web.HEALTH}"] if escucha is True else [])


def test_una_interfaz_rota_se_reinicia_con_conweb_y_se_dice_por_que(tmp_path):
    lz = Lanzador()
    assert pasada(tmp_path, T0, lz, fleet_web.ROTA)["interfaz"] == "esperar"
    out = pasada(tmp_path, T0 + fleet_web.DOWN_S, lz, fleet_web.ROTA)
    assert out["interfaz"] == "levantar" and out["interfaz_motivo"] == fleet_web.WHY_ROTA
    assert lz.calls == 1 and out["action"] == "ok"            # los cinco siguen sin tocarse
    ev = [e for e in eventos(tmp_path) if e["event"] == "interfaz_levantar"]
    assert ev and ev[-1]["motivo"] == fleet_web.WHY_ROTA
    out = pasada(tmp_path, T0 + fleet_web.DOWN_S + 300, lz, True)
    assert out["interfaz"] == "recuperada"


def test_el_aviso_dice_esbuild_y_no_puerto_cerrado():
    rota = fleet_web.WebDecision("levantar", 900.0, 1, why=fleet_web.ROTA)
    cerrada = fleet_web.WebDecision("levantar", 900.0, 1)
    assert "esbuild" in fleet_web.alert(rota, 0, 0).detail
    assert "sin escuchar" in fleet_web.alert(cerrada, 0, 0).detail


def test_vite_el_guion_y_la_sonda_usan_el_mismo_punto_y_la_misma_marca():
    """Tres lados que no se ven entre sí: si uno cambia la ruta o la marca, la sonda se queda
    diciendo «sana» para siempre sin que nada falle."""
    from pathlib import Path

    v2 = Path(fleet_web.__file__).resolve().parents[2]
    vite = (v2 / "eim" / "web" / "vite.config.ts").read_text(encoding="utf-8")
    guion = (v2 / "scripts" / "servicio_continuo.ps1").read_text(encoding="utf-8")
    assert f"'{fleet_web.HEALTH}'" in vite and f"eim_web: '{fleet_web.ROTA}'" in vite
    assert f'{fleet_web.HEALTH}"' in guion
    assert f'"eim_web"\\s*:\\s*"{fleet_web.ROTA}"' in guion
