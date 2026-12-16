"""Migraciones de configuración de cada equipo (T199): formato, catálogo de tareas y validación.

Lo que antes pedía correr un guion en un equipo concreto (poner una variable `EIM_*` de usuario,
registrar una tarea de Windows) se declara en `v2/deploy/config/NNNN-nombre.json`. Van numeradas,
como las de una base de datos: cada equipo aplica en orden las suyas que le falten, una sola vez
(`hostconf.py`). No se edita ni se borra una ya fusionada: se añade otra. Formato:

    {
      "task": "T199",
      "host": "juanpablo-cpu",            # laptop | juanpablo-cpu | todos
      "summary": "qué cambia y por qué, en llano",
      "env": {"EIM_NURSERY": "1", "EIM_VIDEO": null},   # null = quitarla
      "restart": ["vigilante"],           # quién la lee (T198); [] si nadie en marcha
      "tasks": ["opciones"],              # tareas de Windows que deben existir (`WIN_TASKS`)
      "remove_tasks": [],                 # y las que sobran
      "steps": [{"kind": "python", "args": ["-m", "eim.algo", "sub"]}]   # repetibles sin daño
    }

Una migración no puede llevar claves (el repositorio no guarda secretos) ni tocar `RESERVED`: el
modo de ejecución, quién puede entrar a la API y la identidad del equipo los decide el usuario.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from eim.operation.deploy_manifest import HOSTS, Action, ManifestError, _action
from eim.operation.restart_services import ALL as SERVICE_IDS

DIR = "deploy/config"                  # relativo a v2/
RESERVED = {
    "EIM_EXECUTION": "el modo de ejecución", "EIM_ARB_EXECUTION": "el modo de ejecución",
    "EIM_ALLOWED_HOSTS": "quién entra a la API", "EIM_CORS_ORIGINS": "quién entra a la API",
    "EIM_MACHINE": "la identidad del equipo", "EIM_ORCH_HOST": "la identidad del equipo",
    "EIM_DATA_DIR": "la carpeta de datos",
}
_FILE = re.compile(r"^(\d{4})-[a-z0-9-]+$")
_NAME = re.compile(r"^EIM_[A-Z0-9_]+$")
_SECRET = re.compile(r"(KEY|SECRET|TOKEN|PASS|PASSWORD)(_|$)")
_FIELDS = {"task", "host", "summary", "env", "restart", "tasks", "remove_tasks", "steps"}


@dataclass(frozen=True)
class WinTask:
    """Tarea del Programador de Windows: la registra y la quita su propio guion de `scripts/`."""
    id: str
    name: str
    script: str                        # el que la registra
    runs: str                          # el que lanza la tarea: dice si apunta a esta carpeta
    install: tuple[str, ...] = ("-Instalar",)
    remove: tuple[str, ...] = ("-Quitar",)
    host: str = "todos"


# «EIM - servicio continuo al encender» no está: registrarla exige una consola de administrador.
WIN_TASKS: dict[str, WinTask] = {t.id: t for t in (
    WinTask("servicio", "EIM - servicio continuo (broker simulado)",
            "instalar_inicio_automatico.ps1", "servicio_continuo.ps1", ()),
    WinTask("vigilante", "EIM - vigilante del conjunto", "instalar_inicio_automatico.ps1",
            "vigilante_conjunto.ps1", ("-Vigilante",), ("-Vigilante", "-Quitar")),
    WinTask("copia_externa", "EIM - copia externa diaria", "instalar_copia_externa.ps1",
            "copia_externa.ps1", ()),
    WinTask("cantera", "EIM - informe mensual de la cantera (T172)",
            "cantera_informe_mensual.ps1", "cantera_informe_mensual.ps1", host="juanpablo-cpu"),
    WinTask("dvol", "EIM - colector DVOL de Deribit (T165)", "dvol_colector.ps1",
            "dvol_colector.ps1", host="juanpablo-cpu"),
    WinTask("opciones", "EIM - colector de opciones de Deribit (T213)", "opciones_colector.ps1",
            "opciones_colector.ps1", host="laptop"),
    WinTask("escaner", "EIM - escaner diario (T95)", "escaner_diario.ps1", "escaner_diario.ps1",
            host="laptop"),
    WinTask("revision_t96", "EIM - revision para decidir T96 (2026-12-29)", "revision_t96.ps1",
            "revision_t96.ps1", host="laptop"),
)}


@dataclass(frozen=True)
class Migration:
    id: int
    name: str                          # nombre del archivo sin .json
    task: str
    host: str
    summary: str
    env: tuple[tuple[str, str | None], ...] = ()
    restart: tuple[str, ...] = ()
    tasks: tuple[str, ...] = ()
    remove_tasks: tuple[str, ...] = ()
    steps: tuple[Action, ...] = ()

    @property
    def label(self) -> str:
        return f"{self.id:04d}"


def is_secret(name: str) -> bool:
    return bool(_SECRET.search(name))


def _env(raw: object, where: str) -> tuple[tuple[str, str | None], ...]:
    if not isinstance(raw, dict):
        raise ManifestError(f"{where}: «env» es un objeto nombre → texto (o null para quitarla)")
    for name, value in raw.items():
        if not _NAME.match(name):
            raise ManifestError(f"{where}: {name!r} no es una variable EIM_* en mayúsculas")
        if is_secret(name):
            raise ManifestError(f"{where}: {name} es una clave: nunca va en el repositorio")
        if name in RESERVED:
            raise ManifestError(f"{where}: {name} fija {RESERVED[name]}: lo decide el usuario")
        if value is not None and (not isinstance(value, str) or not value or "%" in value
                                  or any(ord(ch) < 32 for ch in value)):
            raise ManifestError(f"{where}: {name} necesita un texto no vacío, en una línea y sin "
                                "«%» (null para quitarla)")
    return tuple(raw.items())


def _ids(raw: object, known, where: str) -> tuple[str, ...]:
    if not isinstance(raw, list) or any(x not in known for x in raw):
        raise ManifestError(f"{where}: lista con valores de: {', '.join(known)}")
    return tuple(raw)


def parse(name: str, data: object) -> Migration:
    """Valida una migración ya leída; lanza ManifestError con el motivo."""
    m = _FILE.match(name)
    if not m or int(m.group(1)) == 0:
        raise ManifestError(f"{name}.json: se llama NNNN-nombre.json (0001 en adelante)")
    if not isinstance(data, dict):
        raise ManifestError(f"{name}: el archivo es un objeto JSON")
    if extra := set(data) - _FIELDS:
        raise ManifestError(f"{name}: campos desconocidos: {', '.join(sorted(extra))}")
    for key in ("task", "summary"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ManifestError(f"{name}: falta «{key}»")
    if (host := data.get("host")) not in HOSTS:
        raise ManifestError(f"{name}: equipo {host!r} ({', '.join(HOSTS)})")
    env = _env(data.get("env", {}), name)
    if env and "restart" not in data:
        raise ManifestError(f"{name}: falta «restart»: qué servicios leen la variable ([] si "
                            "ninguno)")
    tasks = _ids(data.get("tasks", []), WIN_TASKS, f"{name}.tasks")
    gone = _ids(data.get("remove_tasks", []), WIN_TASKS, f"{name}.remove_tasks")
    for t in tasks:
        if WIN_TASKS[t].host not in ("todos", host):
            raise ManifestError(f"{name}: la tarea {t!r} es solo de {WIN_TASKS[t].host}")
    if set(tasks) & set(gone):
        raise ManifestError(f"{name}: pone y quita la misma tarea")
    steps = data.get("steps", [])
    if not isinstance(steps, list):
        raise ManifestError(f"{name}: «steps» es una lista")
    if not (env or tasks or gone or steps):
        raise ManifestError(f"{name}: no cambia nada")
    return Migration(
        int(m.group(1)), name, data["task"], host, data["summary"].strip()[:300], env,
        _ids(data.get("restart", []), SERVICE_IDS, f"{name}.restart"), tasks, gone,
        tuple(_action(s, ("python",), f"{name}.steps[{i}]") for i, s in enumerate(steps)))


def available(root: Path) -> tuple[list[Migration], list[str]]:
    """(migraciones en orden, errores). Con un error no se aplica ninguna: el orden importa."""
    out: list[Migration] = []
    bad: list[str] = []
    d = root / DIR
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            m = parse(p.stem, json.loads(p.read_text(encoding="utf-8-sig")))
        except ManifestError as exc:
            bad.append(str(exc))
            continue
        except (OSError, ValueError) as exc:
            bad.append(f"{p.name}: no se pudo leer ({exc})")
            continue
        if out and out[-1].id == m.id:
            bad.append(f"{m.name}: el número {m.label} ya lo tiene {out[-1].name}")
        out.append(m)
    return out, bad
