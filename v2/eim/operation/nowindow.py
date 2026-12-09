"""Hijos de consola sin ventana cuando el proceso que los lanza no tiene consola (2026-12-09).

En Windows, un proceso sin consola (`pythonw.exe`, o uno lanzado con `DETACHED_PROCESS`) que
lanza un programa de consola (`git`, `python`, `powershell`) le hace abrir una consola propia.
Con Windows Terminal como consola predeterminada, eso es una pestaña negra que se abre y se cierra
sola: pasaba cada 5 min con la pasada del orquestador que lanza el icono de la bandeja
(`pythonw -m eim.operation.orchestrator tick --publish`), que publica el espejo con varios `git`.

`flags()` devuelve `CREATE_NO_WINDOW` solo en ese caso. Con consola (una terminal, o la oculta de
un servicio lanzado con `-WindowStyle Hidden`) devuelve 0 y el hijo la hereda como siempre: en una
terminal se sigue viendo su salida. Fuera de Windows, 0 (lo único que admite `subprocess` ahí).
"""

from __future__ import annotations

import subprocess
import sys

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def has_console() -> bool:
    """True si este proceso tiene una consola (visible u oculta) que sus hijos heredarían."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        return bool(ctypes.windll.kernel32.GetConsoleWindow())
    except (AttributeError, OSError):
        return True


def flags() -> int:
    """`creationflags` para lanzar un programa de consola sin que abra una ventana."""
    return 0 if has_console() else CREATE_NO_WINDOW
