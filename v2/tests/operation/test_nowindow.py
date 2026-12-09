"""Sin pestañas negras: los hijos de consola de un proceso sin consola van ocultos (2026-12-09).

Con Windows Terminal como consola predeterminada, cada `git` que lanzaba la pasada del orquestador
(`pythonw … tick --publish`, cada 5 min desde el icono) abría y cerraba una pestaña negra.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from eim.operation import nowindow, orchestrator

win = pytest.mark.skipif(sys.platform != "win32", reason="consolas de Windows")
CREATE_NO_WINDOW, DETACHED = 0x08000000, 0x00000008


def _has_console(creationflags: int) -> str:
    """Respuesta de `has_console()` en un proceso lanzado así, sin el lanzador del venv de por
    medio (desligado, ese abriría una consola con ventana para el Python real)."""
    code = f"import runpy; print(runpy.run_path({nowindow.__file__!r})['has_console']())"
    return subprocess.run([sys._base_executable, "-c", code], capture_output=True, text=True,
                          timeout=60, check=True, creationflags=creationflags).stdout.strip()


@win
@pytest.mark.parametrize(("creationflags", "expected"),
                         [(CREATE_NO_WINDOW, "True"), (DETACHED, "False")])
def test_una_consola_sin_ventana_cuenta_como_consola(creationflags, expected):
    """`GetConsoleWindow()` da 0 en los dos casos; solo el segundo abriría una ventana."""
    assert _has_console(creationflags) == expected


def test_sin_consola_pide_create_no_window(monkeypatch):
    monkeypatch.setattr(nowindow, "has_console", lambda: False)
    assert nowindow.flags() == nowindow.CREATE_NO_WINDOW == 0x08000000


def test_con_consola_el_hijo_la_hereda(monkeypatch):
    """En una terminal o en la consola oculta de un servicio, nada cambia: se ve la salida."""
    monkeypatch.setattr(nowindow, "has_console", lambda: True)
    assert nowindow.flags() == 0


def test_flags_es_valido_en_este_sistema():
    subprocess.run(["git", "--version"], capture_output=True, check=False,
                   creationflags=nowindow.flags())


def test_el_orquestador_no_lanza_procesos_desligados_de_consola(monkeypatch, tmp_path):
    """DETACHED_PROCESS dejaba al hijo sin consola, y cada nieto (git, python) abría una ventana."""
    seen = {}

    def fake_popen(argv, **kw):
        seen.update(kw)

    monkeypatch.setattr(orchestrator.subprocess, "Popen", fake_popen)
    entry = next(e for e in orchestrator.REGISTRY if not e.heavy)
    assert orchestrator.default_launcher(entry, ("python", "-V"), tmp_path)
    detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    assert not seen["creationflags"] & detached
