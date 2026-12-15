"""Qué servicios hay, en qué orden se reinician y a cuáles les toca por un cambio (T198).

«Solo cuando hace falta» se decide con el código que cada servicio importa de verdad: se sigue
desde su módulo de arranque, leyendo los `import` sin ejecutar nada, y de ese conjunto cuenta su
código **propio** (`Service.own`). Lo compartido (`core`, `observability`…) no reinicia a nadie por
sí solo: lo toma cada servicio en su siguiente arranque, y el cambio que lo necesite antes lo pide
con `"restart": "vigilante"` o `"all"` en su archivo de `v2/deploy/`. Medido sobre las 60 fusiones
del 2026-11-28 al 2026-12-15: 3 reinicios del vigilante, 7 de los líderes y **0** de la captura;
contando también lo compartido habrían sido 6, 11 y 6.

La API no está en la tabla: la reinicia el despliegue (T197) con cualquier cambio de Python. Va
con su vigilante, que es quien la lanza.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from eim.operation.deploy_manifest import Manifest


@dataclass(frozen=True)
class Service:
    id: str                         # el nombre que entienden los guiones con `-Solo`
    name: str
    entries: tuple[str, ...]        # módulos de arranque
    own: tuple[str, ...]            # prefijos de su código propio, relativos a v2/
    lock: str                       # cerrojo de instancia, relativo a data/: ocupado = en marcha
    beat: str = ""                  # latido, relativo a data/ ("" = no tiene: basta el cerrojo)
    timeout_s: int = 300            # cuánto se espera a que vuelva
    cuts: bool = False              # reiniciarlo corta la captura de datos


_OP, _COL = "eim/operation/", "eim/data/collectors/"
_LEADERS = ("eim/leaders/", "eim/copytrading/", "eim/core/leaders", "eim/data/leader_",
            "eim/data/copy_", "eim/data/hl_market", "eim/data/share_", "eim/data/providers/leaders")
# En orden: lo que corta la captura, al final. El plazo del vigilante sale de 660 arranques reales
# de la API (nov-dic 2026): hasta su primer ciclo, mediana 38 s, p90 129 s y el peor 863 s.
SERVICES: tuple[Service, ...] = (
    Service("vigilante", "Vigilante y API", ("eim.operation.__main__",), (_OP,),
            "operation/supervisor.lock", "operation/heartbeat.json", 1_200),
    Service("lideres", "Líderes", ("eim.leaders.__main__",), (*_LEADERS, _OP),
            "leaders/supervisor.lock", "leaders/heartbeat.json", 600),
    Service("consumo", "Registro de consumo", ("eim.operation.usage",), (_OP,),
            "usage/usage.lock"),
    Service("video", "Servicio de video", ("eim.video.__main__",),
            ("eim/video/", "eim/data/video/", "eim/localai/", _OP), "video/service.lock"),
    Service("liquidaciones", "Liquidaciones en vivo", ("eim.data.collectors.liq_ws",), (_COL,),
            "micro/liq_collector.lock", cuts=True),
    Service("captura", "Captura HFT", ("eim.data.collectors.hft_supervise",
                                       "eim.data.collectors.hft_ws"), (_COL,),
            "micro_hft/supervisor.lock", "micro_hft/heartbeat.json", cuts=True),
)
BY_ID = {s.id: s for s in SERVICES}
ALL = tuple(BY_ID)


def ordered(ids) -> list[Service]:
    return [s for s in SERVICES if s.id in set(ids)]


def _file(root: Path, module: str) -> Path | None:
    p = root.joinpath(*module.split("."))
    if (p / "__init__.py").is_file():
        return p / "__init__.py"
    f = p.with_suffix(".py")
    return f if f.is_file() else None


def _imports(module: str, f: Path) -> set[str]:
    """Módulos `eim.*` que nombra el archivo, también los importados dentro de una función."""
    try:
        tree = ast.parse(f.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError, ValueError):
        return set()
    pkg = module if f.name == "__init__.py" else module.rpartition(".")[0]
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level:
                parts = pkg.split(".")
                parts = parts[:len(parts) - (n.level - 1)]
                base = ".".join([*parts, *([n.module] if n.module else [])])
            out |= {base, *(f"{base}.{a.name}" for a in n.names)}
    return {m for m in out if m == "eim" or m.startswith("eim.")}


def closure(root: Path, entries: tuple[str, ...]) -> set[str]:
    """Archivos (relativos a `root`, con «/») que alcanza un arranque siguiendo sus `import`."""
    todo, seen, files = list(entries), set(), set()
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        seen.add(m)
        if (f := _file(root, m)) is None:
            continue                                  # un nombre de dentro de un módulo
        files.add(f.relative_to(root).as_posix())
        todo += _imports(m, f)
        if "." in m:
            todo.append(m.rpartition(".")[0])         # su paquete también se ejecuta
    return files


def own_files(root: Path, s: Service) -> set[str]:
    return {f for f in closure(root, s.entries) if f.startswith(s.own)}


def affected(root: Path, changed: list[str]) -> list[str]:
    """Servicios cuyo código propio cambió (`changed`: rutas del repo, `v2/eim/…`)."""
    py = {c.removeprefix("v2/") for c in changed if c.startswith("v2/eim/") and c.endswith(".py")}
    py = {c for c in py if any(c.startswith(s.own) for s in SERVICES)}
    return [s.id for s in SERVICES if py & own_files(root, s)] if py else []


def wanted(root: Path, changed: list[str], manifests: list[Manifest]) -> list[str]:
    """Lo que hay que reiniciar además de la API: lo afectado y lo que pidan los archivos."""
    asks = {m.restart for m in manifests}
    if "all" in asks:
        return list(ALL)
    ids = set(affected(root, changed)) | ({"vigilante"} if "vigilante" in asks else set())
    return [s.id for s in ordered(ids)]
