"""Lo que el despliegue automático (T197) hace en el equipo: git, web, API, pasos y comprobaciones.

Todo devuelve `(ok, texto)` y no lanza: un paso que falla queda escrito en el resultado y el
despliegue se para ahí. `Host` agrupa lo que toca el sistema para que las pruebas lo sustituyan
(sin red, sin npm, sin procesos de verdad).
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from eim.operation.deploy_manifest import Action
from eim.operation.nowindow import flags as no_window_flags

# Guiones manuales de antes de T197 que se apartan de la raíz (no se borran).
ROOT_PATTERNS = ("aplicar_*.cmd", "reparar_*.cmd", "continuar_*.cmd", "corregir_*.cmd",
                 "reiniciar_*.cmd", "simulacro_*.cmd", "_t*_resultado.txt")
RETIRED = "operation/deploy/retirados"
STATE = "operation/deploy.json"
API_MARK = "eim.api.main:app"
BELOW_NORMAL = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def _run(argv: list[str], cwd: Path, timeout_s: int) -> tuple[int, str]:
    try:
        p = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=timeout_s,
                           creationflags=no_window_flags() | BELOW_NORMAL)
    except subprocess.TimeoutExpired:
        return -1, f"tiempo agotado ({timeout_s} s)"
    except OSError as exc:
        return -1, f"no se pudo lanzar: {exc}"
    out = (p.stdout + p.stderr).decode("utf-8", errors="replace").strip()
    return p.returncode, out[-600:]


class Host:
    """El equipo de verdad. Las pruebas heredan y sustituyen lo que necesitan."""

    def __init__(self, root: Path, port: int = 8000):
        self.root = root                       # carpeta v2/
        self.repo = root.parent                # checkout (raíz del repo)
        self.port = port

    # --- git ---------------------------------------------------------------------------------
    def git(self, *args: str) -> tuple[int, str]:
        return _run(["git", "-C", str(self.repo), *args], self.repo, 120)

    def head(self) -> str:
        rc, out = self.git("rev-parse", "HEAD")
        return out.strip() if rc == 0 else ""

    def resolve(self, ref: str) -> str:
        rc, out = self.git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return out.strip() if rc == 0 else ""

    def changed(self, old: str, new: str) -> list[str] | None:
        rc, out = self.git("diff", "--name-only", old, new)
        return [ln.strip() for ln in out.splitlines() if ln.strip()] if rc == 0 else None

    def tracked(self, rel: str) -> bool:
        rc, out = self.git("ls-files", "--error-unmatch", rel)
        return rc == 0

    # --- web ---------------------------------------------------------------------------------
    def npm(self, *args: str, timeout_s: int = 900) -> tuple[bool, str]:
        exe = shutil.which("npm")
        if not exe:
            return False, "npm no está instalado en este equipo"
        rc, out = _run([exe, *args], self.root / "eim" / "web", timeout_s)
        return rc == 0, out if rc else "bien"

    # --- API ---------------------------------------------------------------------------------
    def api_pids(self) -> list[int]:
        """PIDs de la API de este equipo (uvicorn de `eim.api.main:app` en su puerto)."""
        if sys.platform != "win32":
            return []
        from eim.operation import usage_win
        try:
            pid = usage_win.listeners({self.port}).get(self.port)
            cmd = usage_win.command_line(pid) if pid else None
        except Exception:                      # noqa: BLE001 — sin acceso: como si no corriera
            return []
        if not pid:
            return []
        # Sin permiso para leer su línea de órdenes, el dueño del puerto de la API se da por ella.
        return [pid] if cmd is None or API_MARK in cmd else []

    def stop(self, pid: int) -> bool:
        try:
            os.kill(pid, signal.SIGTERM)       # en Windows: TerminateProcess
            return True
        except OSError:
            return False

    def http_ok(self, path: str) -> tuple[bool, str]:
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=10) as r:   # noqa: S310 (solo bucle local)
                return 200 <= r.status < 300, f"HTTP {r.status}"
        except urllib.error.HTTPError as exc:
            return False, f"HTTP {exc.code}"
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            return False, f"sin respuesta ({exc})"

    def python(self, args: tuple[str, ...], timeout_s: int) -> tuple[bool, str]:
        rc, out = _run([sys.executable, *args], self.root, timeout_s)
        return rc == 0, f"rc {rc}" + (f": {out[-300:]}" if rc else "")

    # --- reinicio escalonado (T198): lo que el despliegue necesita saber ----------------------
    def window(self) -> list[str]:
        """Por qué ahora no es buen momento para reiniciar (`restart_host` lo mira de verdad)."""
        return []

    def deps_outdated(self) -> list[str]:
        """Versiones del lock que el entorno en marcha no cumple."""
        from eim.operation.restart_env import outdated
        return outdated(self.root)

    def sleep(self, s: float) -> None:
        time.sleep(s)

    def now(self) -> float:
        return time.time()


def restart_api(h: Host) -> tuple[bool | None, str]:
    """Para la API para que el vigilante la relance con el código nuevo. None = no corría."""
    pids = h.api_pids()
    if not pids:
        return None, "la API no está en marcha: toma el código nuevo al arrancar el servicio"
    if all(h.stop(p) for p in pids):
        return True, "API reiniciada con el código nuevo (la relanza el vigilante)"
    return False, "no se pudo parar la API para reiniciarla"


def wait_http(h: Host, path: str, timeout_s: int, step_s: float = 5.0) -> tuple[bool, str]:
    end, last = h.now() + timeout_s, ""
    while True:
        ok, last = h.http_ok(path)
        if ok or h.now() >= end:
            return ok, f"GET {path}: {last}"
        h.sleep(step_s)


def file_fresh(root: Path, a: Action, now_s: float) -> tuple[bool, str]:
    p = root / a.path
    try:
        age = now_s - p.stat().st_mtime
    except OSError:
        return False, f"{a.path}: no existe"
    if a.max_age_s and age > a.max_age_s:
        return False, f"{a.path}: tiene {int(age)} s (máx. {a.max_age_s})"
    return True, f"{a.path}: bien"


def retire_root(h: Host, data_dir: Path, today: str | None = None) -> tuple[bool, str, list[str]]:
    """Aparta (no borra) los guiones manuales sin versionar de la raíz del repo."""
    day = today or datetime.now(UTC).strftime("%Y%m%d")
    dest = data_dir / RETIRED / day
    moved: list[str] = []
    for pat in ROOT_PATTERNS:
        for p in sorted(h.repo.glob(pat)):
            if not p.is_file() or h.tracked(p.name):
                continue
            try:
                dest.mkdir(parents=True, exist_ok=True)
                target = dest / p.name
                if target.exists():
                    target = dest / f"{p.stem}_{int(h.now())}{p.suffix}"
                shutil.move(str(p), str(target))
                moved.append(p.name)
            except OSError as exc:
                return False, f"no se pudo apartar {p.name}: {exc}", moved
    if not moved:
        return True, "la raíz ya estaba limpia", moved
    return True, f"{len(moved)} guiones apartados a data/{RETIRED}/{day}", moved


def write_json(p: Path, d: dict, tries: int = 10) -> None:
    """Escritura atómica. Windows niega el reemplazo mientras otro lee el archivo: se reintenta."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    for i in range(tries):
        try:
            tmp.replace(p)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.1)


def read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}

