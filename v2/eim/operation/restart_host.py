"""Lo que el reinicio escalonado (T198) hace en el equipo: parar, lanzar, mirar latidos y git.

Parar y lanzar van por los guiones de siempre (`detener_servicio.ps1` y `servicio_continuo.ps1`,
con `-Solo`): una sola forma de arrancar cada servicio. Todo devuelve `(ok, texto)` y no lanza; las
pruebas heredan de `Host` y sustituyen lo que toca el sistema.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
from pathlib import Path

from eim.operation import deploy_steps as S
from eim.operation.nowindow import flags as no_window_flags
from eim.operation.restart_services import Service

NET_PROBE = ("fapi.binance.com", 443)      # lo que necesitan la captura y el bróker simulado
LOG = "operation/logs/reinicio.log"


class Host(S.Host):
    def __init__(self, root: Path, data_dir: Path, port: int = 8000):
        super().__init__(root, port)
        self.data = data_dir

    # --- servicios ---------------------------------------------------------------------------
    def _script(self, name: str, timeout_s: int, *args: str) -> tuple[int, str]:
        """Corre un guion. Su salida va a un archivo y no a una tubería: los servicios que lanza la
        heredarían abierta y la espera no acabaría nunca."""
        log = self.data / LOG
        log.parent.mkdir(parents=True, exist_ok=True)
        argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                "-WindowStyle", "Hidden", "-File", str(self.root / "scripts" / name), *args,
                "-DataDir", str(self.data), "-Puerto", str(self.port)]
        try:
            with log.open("wb") as out:
                p = subprocess.Popen(argv, cwd=self.root, stdin=subprocess.DEVNULL, stdout=out,
                                     stderr=subprocess.STDOUT, creationflags=no_window_flags())
                rc = p.wait(timeout_s)
        except subprocess.TimeoutExpired:
            p.kill()
            return 124, f"{name} no terminó en {timeout_s} s"
        except OSError as exc:
            return 127, f"no se pudo lanzar {name}: {exc}"
        text = log.read_bytes().decode("utf-8", errors="replace").strip()
        return rc, text[-400:]

    def busy(self, s: Service) -> bool:
        """En marcha = tiene su cerrojo de instancia. Se ve desde cualquier sesión de Windows."""
        from eim.operation.restart_window import lock_busy
        return lock_busy(self.data / s.lock)

    def stop_services(self, ids: list[str]) -> tuple[bool, str]:
        rc, text = self._script("detener_servicio.ps1", 180, "-Solo", ",".join(ids))
        return rc == 0, text

    def launch(self, ids: list[str]) -> tuple[bool, str]:
        name = "servicio_continuo.ps1"
        # De vuelta a una versión anterior a T198, su lanzador no conoce `-Solo`: lanza lo que falte
        try:
            knows = "[string]$Solo" in (self.root / "scripts" / name).read_text("utf-8-sig")
        except OSError as exc:
            return False, f"no se pudo leer {name}: {exc}"
        rc, text = self._script(name, 600, *(["-Solo", ",".join(ids)] if knows else []))
        return rc == 0, text

    def beat(self, rel: str) -> dict:
        """El latido tal cual ({} si no se puede leer)."""
        try:
            d = json.loads((self.data / rel).read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def window(self) -> list[str]:
        from eim.operation.restart_window import reasons
        return reasons(self.data, sleep=self.sleep, now=self.now)

    def network_ok(self) -> bool:
        try:
            with socket.create_connection(NET_PROBE, timeout=8):
                return True
        except OSError:
            return False

    # --- versión anterior ---------------------------------------------------------------------
    def show(self, ref: str, path: str) -> str:
        rc, out = self.git_raw("show", f"{ref}:{path}")
        return out if rc == 0 else ""

    def git_raw(self, *args: str) -> tuple[int, str]:
        try:
            p = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True,
                               timeout=120, creationflags=no_window_flags())
        except (OSError, subprocess.SubprocessError) as exc:
            return -1, str(exc)
        return p.returncode, p.stdout.decode("utf-8", errors="replace")

    def back_to(self, good: str) -> tuple[bool, str]:
        """Devuelve `main` a `good` sin perder nada: solo si lo que se deja está entero en GitHub y
        no hay cambios sin confirmar (`reset --keep` se niega, además, si pisara alguno)."""
        rc, branch = self.git("rev-parse", "--abbrev-ref", "HEAD")
        if rc != 0 or branch.strip() != "main":
            return False, f"el checkout no está en main ({branch.strip()[:60]})"
        if self.git("merge-base", "--is-ancestor", "HEAD", "origin/main")[0] != 0:
            return False, "main tiene commits que no están en GitHub"
        if self.git("merge-base", "--is-ancestor", good, "HEAD")[0] != 0:
            return False, f"{good[:7]} no es anterior a lo desplegado"
        rc, dirty = self.git("status", "--porcelain", "--untracked-files=no")
        if rc != 0 or dirty.strip():
            return False, "hay cambios sin confirmar en el checkout"
        rc, out = self.git("reset", "--keep", "--quiet", good)
        return rc == 0, f"main de vuelta en {good[:7]}" if rc == 0 else f"git no pudo: {out[-200:]}"

    def undo_config(self, ids: list[int], why: str) -> tuple[bool, str]:
        """Las variables de esas migraciones (T199) vuelven a su valor anterior."""
        from eim.operation import hostconf
        from eim.operation.hostconf_win import Machine
        return hostconf.undo(self.data, ids, why, Machine(self.root))

    # --- dependencias -------------------------------------------------------------------------
    def env_state(self) -> tuple[str, str]:
        from eim.operation import restart_env as E
        return E.state(self.root, self.data)

    def build_env(self, since: str) -> tuple[bool, str]:
        """Encola la preparación del entorno nuevo y sigue: tarda y va en IDLE (T127)."""
        from eim.operation import restart_env as E
        E.note(self.root, self.data, E.BUILDING, "en la cola de trabajos pesados", new_try=True)
        argv = [sys.executable, "-m", "eim.operation.jobs", "--data-dir", str(self.data), "submit",
                "--name", "entorno-nuevo", "--cwd", str(self.root), "--", sys.executable, "-m",
                "eim.operation.restart", "--data-dir", str(self.data), "build", "--from", since]
        try:
            subprocess.Popen(argv, cwd=self.root, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True, "entorno nuevo en la cola"
        except OSError as exc:
            E.note(self.root, self.data, E.FAILED, f"no se pudo encolar: {exc}")
            return False, f"no se pudo encolar: {exc}"

    def swap_env(self) -> tuple[bool, str]:
        from eim.operation import restart_env as E
        return E.swap(self.root)

    def unswap_env(self) -> tuple[bool, str]:
        from eim.operation import restart_env as E
        return E.unswap(self.root)
