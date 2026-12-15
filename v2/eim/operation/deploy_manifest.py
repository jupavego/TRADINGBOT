"""Archivos de despliegue versionados (T197): lo que un cambio necesita al llegar a `main`.

Cada PR que necesite algo más que traer el código declara un `v2/deploy/<tarea>.json` en lugar de
dejar un guion `aplicar_*.cmd` en la raíz. El despliegue automático (`deploy.py`) aplica cada
archivo **una vez por equipo** (lo anota en `data/operation/deploy/applied.json`), así que sus
pasos deben poder repetirse sin daño (un equipo nuevo los aplica todos). Formato:

    {
      "task": "T197",
      "summary": "qué trae, en llano",
      "build_web": false,            # compila la web aunque no haya cambiado eim/web/
      "restart": "none",            # none | api | vigilante (con la API) | all: en ventana
                                     # tranquila (T198); «all» corta la captura unos segundos
      "steps": [                     # en orden; se para en el primero que falla
        {"kind": "python", "args": ["-m", "eim.algo", "sub"], "host": "todos", "timeout_s": 600},
        {"kind": "retire_root"},     # aparta los guiones viejos de la raíz
        {"kind": "drill"}            # simulacro de fallo del despliegue (se ve en el mapa)
      ],
      "checks": [                    # tras los pasos; todas deben pasar
        {"kind": "http", "path": "/v2/health", "timeout_s": 180},
        {"kind": "file", "path": "data/x.json", "max_age_s": 3600},
        {"kind": "python", "args": ["-m", "eim.algo", "check"], "timeout_s": 300}
      ]
    }

Seguridad: solo se ejecuta `python -m eim.…` con el intérprete del propio EIM (nunca un programa
cualquiera ni una línea de shell), y las rutas son relativas a `v2/` sin salir de ella.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

DIR = "deploy"                         # relativo a v2/
HOSTS = ("todos", "laptop", "juanpablo-cpu")
RESTARTS = ("none", "api", "vigilante", "all")
STEP_KINDS = ("python", "retire_root", "drill")
CHECK_KINDS = ("http", "file", "python")
MAX_TIMEOUT_S = 3_600


class ManifestError(ValueError):
    """Archivo de despliegue mal formado (el despliegue lo cuenta como fallo, no lo salta)."""


@dataclass(frozen=True)
class Action:
    kind: str
    args: tuple[str, ...] = ()
    path: str = ""
    host: str = "todos"
    timeout_s: int = 600
    max_age_s: int = 0

    def text(self) -> str:
        if self.kind == "python":
            return "python " + " ".join(self.args)
        if self.kind in ("http", "file"):
            return f"{self.kind} {self.path}"
        return self.kind


@dataclass(frozen=True)
class Manifest:
    name: str                              # nombre del archivo sin .json (p. ej. «T197»)
    task: str
    summary: str = ""
    build_web: bool = False
    restart: str = "none"
    steps: tuple[Action, ...] = field(default_factory=tuple)
    checks: tuple[Action, ...] = field(default_factory=tuple)


def _safe_rel(p: str) -> str:
    pp = PurePosixPath(p.replace("\\", "/"))
    if not p or pp.is_absolute() or ".." in pp.parts or ":" in p:
        raise ManifestError(f"ruta no permitida: {p!r} (relativa a v2/, sin «..»)")
    return str(pp)


def _action(raw: object, kinds: tuple[str, ...], where: str) -> Action:
    if not isinstance(raw, dict):
        raise ManifestError(f"{where}: cada elemento es un objeto")
    kind = raw.get("kind")
    if kind not in kinds:
        raise ManifestError(f"{where}: tipo {kind!r} (admitidos: {', '.join(kinds)})")
    host = raw.get("host", "todos")
    if host not in HOSTS:
        raise ManifestError(f"{where}: equipo {host!r}")
    timeout = raw.get("timeout_s", 600)
    if not isinstance(timeout, int) or not 0 < timeout <= MAX_TIMEOUT_S:
        raise ManifestError(f"{where}: timeout_s entre 1 y {MAX_TIMEOUT_S}")
    args: tuple[str, ...] = ()
    if kind == "python":
        a = raw.get("args")
        if not (isinstance(a, list) and len(a) >= 2 and all(isinstance(x, str) for x in a)
                and a[0] == "-m" and a[1].startswith("eim.")):
            raise ManifestError(f"{where}: python solo admite [\"-m\", \"eim.…\", …]")
        args = tuple(a)
    path = ""
    if kind in ("http", "file"):
        raw_path = raw.get("path")
        if not isinstance(raw_path, str):
            raise ManifestError(f"{where}: falta «path»")
        if kind == "http":
            if not raw_path.startswith("/v2/"):
                raise ManifestError(f"{where}: http solo pide rutas GET de la API local (/v2/…)")
            path = raw_path
        else:
            path = _safe_rel(raw_path)
    max_age = raw.get("max_age_s", 0)
    if not isinstance(max_age, int) or max_age < 0:
        raise ManifestError(f"{where}: max_age_s")
    return Action(kind, args, path, host, timeout, max_age)


def parse(name: str, data: object) -> Manifest:
    """Valida un archivo de despliegue ya leído; lanza ManifestError con el motivo."""
    if not isinstance(data, dict):
        raise ManifestError(f"{name}: el archivo es un objeto JSON")
    task = data.get("task")
    if not isinstance(task, str) or not task:
        raise ManifestError(f"{name}: falta «task»")
    restart = data.get("restart", "none")
    if restart not in RESTARTS:
        raise ManifestError(f"{name}: restart {restart!r} ({' | '.join(RESTARTS)})")
    steps, checks = data.get("steps", []), data.get("checks", [])
    if not isinstance(steps, list) or not isinstance(checks, list):
        raise ManifestError(f"{name}: «steps» y «checks» son listas")
    return Manifest(
        name=name, task=task, summary=str(data.get("summary", ""))[:300],
        build_web=bool(data.get("build_web", False)), restart=restart,
        steps=tuple(_action(s, STEP_KINDS, f"{name}.steps[{i}]") for i, s in enumerate(steps)),
        checks=tuple(_action(c, CHECK_KINDS, f"{name}.checks[{i}]")
                     for i, c in enumerate(checks)))


def load(path: Path) -> Manifest:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ManifestError(f"{path.name}: no se pudo leer ({exc})") from exc
    return parse(path.stem, data)


def available(root: Path) -> list[Path]:
    """Archivos de despliegue presentes en `v2/deploy/`, por nombre."""
    d = root / DIR
    return sorted(d.glob("*.json")) if d.is_dir() else []


def for_host(actions: tuple[Action, ...], role: str) -> tuple[Action, ...]:
    return tuple(a for a in actions if a.host in ("todos", role))
