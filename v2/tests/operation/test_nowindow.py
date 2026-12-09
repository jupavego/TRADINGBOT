"""Sin pestañas negras: los hijos de consola de un proceso sin consola van ocultos (2026-12-09).

Con Windows Terminal como consola predeterminada, cada `git` que lanzaba la pasada del orquestador
(`pythonw … tick --publish`, cada 5 min desde el icono) abría y cerraba una pestaña negra.
"""

from __future__ import annotations

import subprocess

from eim.operation import nowindow, orchestrator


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
