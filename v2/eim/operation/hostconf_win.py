"""Lo que las migraciones de configuración (T199) tocan en Windows: variables y tareas.

Las variables son las del usuario (`HKCU\\Environment`), las mismas que ponía `setx`. Un proceso ya
abierto no las ve cambiar: quien lanza los servicios las relee (`servicio_continuo.ps1`,
`hostconf.refresh_process`). Las pruebas sustituyen `Machine` entera.
"""

from __future__ import annotations

import json
import platform
import re
import subprocess
import sys
from pathlib import Path

from eim.operation import deploy_steps as S
from eim.operation.hostconf_files import WinTask
from eim.operation.nowindow import flags as no_window_flags

PREFIX = "EIM_"
_LIST = (
    "[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false); "
    "$t = @(Get-ScheduledTask -TaskName 'EIM*' -ErrorAction SilentlyContinue | ForEach-Object { "
    "[pscustomobject]@{ name = $_.TaskName; state = \"$($_.State)\"; "
    "args = \"$($_.Actions[0].Execute) $($_.Actions[0].Arguments)\" } }); "
    "ConvertTo-Json -InputObject $t -Compress")


class Machine:
    """Este equipo. `key` solo cambia en los ensayos, para no tocar las variables de verdad."""

    def __init__(self, root: Path, key: str = "Environment"):
        self.root, self.key = Path(root), key

    def pc(self) -> str:
        return platform.node()

    # --- variables de usuario ------------------------------------------------------------------
    def env(self) -> dict[str, str]:
        """Las `EIM_*` del usuario, leídas del registro (no las que heredó este proceso)."""
        if sys.platform != "win32":
            return {}
        import winreg
        out: dict[str, str] = {}
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key) as k:
            for i in range(winreg.QueryInfoKey(k)[1]):
                name, value, _ = winreg.EnumValue(k, i)
                if name.upper().startswith(PREFIX):
                    out[name.upper()] = str(value)
        return out

    def set_env(self, name: str, value: str | None) -> None:
        """Pone (o quita, con None) una variable de usuario. Lanza OSError si no puede."""
        if sys.platform != "win32":
            raise OSError("las variables de usuario solo se gestionan en Windows")
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key, 0, winreg.KEY_SET_VALUE) as k:
            if value is not None:
                winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
                return
            try:
                winreg.DeleteValue(k, name)
            except FileNotFoundError:
                pass

    def announce(self) -> None:
        """Avisa a las ventanas abiertas, como hace `setx`: lo que abra el Explorador después ya
        trae el valor nuevo. Si una no contesta, se sigue."""
        if sys.platform != "win32":
            return
        import ctypes
        try:
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002,
                                                     1000, None)
        except (AttributeError, OSError):
            pass

    # --- tareas programadas --------------------------------------------------------------------
    def _powershell(self, *args: str, timeout_s: int = 120) -> tuple[int, str]:
        argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                *args]
        try:
            p = subprocess.run(argv, cwd=self.root, capture_output=True, timeout=timeout_s,
                               stdin=subprocess.DEVNULL, creationflags=no_window_flags())
        except subprocess.TimeoutExpired:
            return -1, f"tiempo agotado ({timeout_s} s)"
        except OSError as exc:
            return -1, f"no se pudo lanzar PowerShell: {exc}"
        out = p.stdout if p.returncode == 0 else p.stdout + p.stderr
        return p.returncode, out.decode("utf-8", errors="replace").strip()

    def tasks(self) -> dict[str, dict] | None:
        """Tareas «EIM…» de Windows por nombre (`state`, `args`); None si no se pudieron leer."""
        rc, out = self._powershell("-Command", _LIST)
        try:
            rows = json.loads(out) if rc == 0 else None
        except ValueError:
            return None
        return None if rows is None else {r["name"]: r for r in rows}

    def points_here(self, t: WinTask, row: dict) -> bool:
        """¿La tarea lanza el guion de ESTA carpeta? (la carpeta ya se ha mudado de disco)"""
        mine = self.root / "scripts" / t.runs
        for p in re.findall(r'"([^"]+\.ps1)"', str(row.get("args", "")), re.IGNORECASE):
            try:
                if mine.samefile(p):
                    return True
            except OSError:                            # la carpeta de antes ya no existe
                continue
        return False

    def script(self, name: str, *args: str) -> tuple[bool, str]:
        rc, out = self._powershell("-File", str(self.root / "scripts" / name), *args,
                                   timeout_s=180)
        return rc == 0, out[-300:] or f"código {rc}"

    def python(self, args: tuple[str, ...], timeout_s: int) -> tuple[bool, str]:
        return S.Host(self.root).python(args, timeout_s)
