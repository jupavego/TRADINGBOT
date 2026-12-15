"""Cambio de dependencias de Python sin tocar lo que corre (T198).

Si `main` trae un `requirements-lock.txt` que el entorno en marcha no cumple, se prepara otro
**aparte** y solo se cambia si funciona:

1. `build` (por la cola de trabajos pesados, en IDLE): crea `v2/.venv-nuevo`, instala el lock, lo
   que el entorno actual tenga puesto a mano fuera del lock (p. ej. el extra `stats`) y el propio
   proyecto, pasa `pip check` y corre el **humo** (`restart_smoke.py`) con ese Python.
2. `swap`, en la ventana tranquila: `.venv` pasa a `.venv-anterior` y `.venv-nuevo` a `.venv`. Son
   dos cambios de nombre: milisegundos, y Windows los permite con los servicios corriendo desde la
   carpeta (siguen con lo que ya tenían cargado hasta que el reinicio escalonado los relanza).
3. `unswap`: la vuelta atrás, también dos cambios de nombre.

Los `Scripts/*.exe` que genera pip llevan dentro la ruta del intérprete con que se instalaron:
`relocate` la cambia por la definitiva antes del cambio.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import sys
import time
from collections.abc import Callable
from importlib import metadata
from pathlib import Path

from eim.operation.deploy_steps import _run, read_json, write_json

CUR, NEW, OLD, TRASH = ".venv", ".venv-nuevo", ".venv-anterior", ".venv-borrar-"
LOCK = "requirements-lock.txt"
RESULT = "operation/restart/env.json"
BUILD_MAX_S = 6 * 3_600                  # una preparación más vieja que esto se dio por muerta
MAX_BUILDS = 2                           # la primera y un reintento por cada lock
FREE_GB = 5
READY, BUILDING, FAILED, MISSING = "listo", "preparando", "fallo", "falta"
_PIN = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*([^\s;#]+)")

Run = Callable[[list[str], Path, int], tuple[int, str]]


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def pins(text: str) -> dict[str, str]:
    return {norm(m[1]): m[2] for ln in text.splitlines() if (m := _PIN.match(ln))}


def lock_text(root: Path) -> str:
    try:
        return (root / LOCK).read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def lock_id(root: Path) -> str:
    """Huella de las versiones pedidas: los comentarios y el orden no la cambian."""
    p = pins(lock_text(root))
    return hashlib.sha256(repr(sorted(p.items())).encode()).hexdigest()[:16] if p else ""


def installed(env: Path) -> dict[str, str]:
    """Lo instalado en un entorno virtual, leído de sus metadatos (sin lanzar su Python). Carpeta
    a carpeta: `metadata.distributions` recuerda lo leído de una ruta, y aquí la ruta cambia."""
    site = env / "Lib" / "site-packages"
    if not site.is_dir():
        site = next(iter(env.glob("lib/python*/site-packages")), site)
    out = {}
    for info in site.glob("*.dist-info"):
        d = metadata.Distribution.at(info)
        if name := d.metadata["Name"]:
            out[norm(name)] = d.version
    return out


def outdated(root: Path) -> list[str]:
    """Versiones del lock que el `.venv` en marcha no cumple (vacío: no hay nada que cambiar)."""
    want, have = pins(lock_text(root)), installed(root / CUR)
    return sorted(f"{n}=={v}" for n, v in want.items() if have.get(n) != v)


def by_hand(root: Path, old_lock: str) -> list[str]:
    """Lo que el entorno tiene fuera del lock porque alguien lo puso a mano: se conserva. Lo que
    salió del lock a propósito (estaba en el anterior) no; el propio proyecto, tampoco."""
    skip = {*pins(lock_text(root)), *pins(old_lock), "eim", "setuptools", "wheel"}
    return sorted(f"{n}=={v}" for n, v in installed(root / CUR).items() if n not in skip)


def env_python(env: Path) -> Path:
    win = env / "Scripts" / "python.exe"
    return win if win.exists() or sys.platform == "win32" else env / "bin" / "python"


def relocate(env: Path, old: Path, new: Path) -> int:
    """Cambia la ruta del intérprete dentro de los lanzadores de pip. El zip que llevan detrás se
    localiza desde el final del archivo: que la ruta cambie de longitud no lo rompe."""
    n, a, b = 0, str(old).encode(), str(new).encode()
    for exe in (env / "Scripts").glob("*.exe"):
        raw = exe.read_bytes()
        if b"#!" + a in raw or b'#!"' + a in raw:
            exe.write_bytes(raw.replace(a + b"\\Scripts\\", b + b"\\Scripts\\"))
            n += 1
    return n


def state(root: Path, data_dir: Path, now_s: float | None = None) -> tuple[str, str]:
    """Cómo va el entorno nuevo del lock actual: listo | preparando | fallo | falta, y el porqué."""
    d, now = read_json(data_dir / RESULT), time.time() if now_s is None else now_s
    if d.get("lock") != lock_id(root):
        return MISSING, "aún sin preparar"
    got, tries = d.get("status", MISSING), int(d.get("tries", 1))
    if got == READY and not env_python(root / NEW).exists():
        got = MISSING
    stuck = got == BUILDING and now - d.get("at", 0) / 1000 > BUILD_MAX_S
    if (got == FAILED or stuck) and tries < MAX_BUILDS:
        return MISSING, "se repite: " + str(d.get("message", ""))
    return (FAILED, "no terminó") if stuck else (got, str(d.get("message", "")))


def note(root: Path, data_dir: Path, status: str, message: str, *, new_try: bool = False,
         **extra) -> dict:
    """Anota el estado de la preparación y cuántos intentos lleva este mismo lock."""
    prev = read_json(data_dir / RESULT)
    same = prev.get("lock") == lock_id(root)
    tries = int(prev.get("tries", 0)) if same else 0
    d = {"lock": lock_id(root), "at": int(time.time() * 1000), "status": status,
         "message": message[:600], "tries": tries + new_try, **extra}
    write_json(data_dir / RESULT, d)
    return d


def build(root: Path, data_dir: Path, old_lock: str = "", run: Run = _run,
          say: Callable[[str], None] = print) -> bool:
    """Prepara y prueba `.venv-nuevo`. Nunca toca `.venv`. Devuelve si quedó listo."""
    new, base = root / NEW, getattr(sys, "_base_executable", sys.executable)
    note(root, data_dir, BUILDING, "instalando aparte")
    if shutil.disk_usage(root).free < FREE_GB << 30:
        note(root, data_dir, FAILED, f"menos de {FREE_GB} GB libres en el disco")
        return False
    for junk in (new, *root.glob(TRASH + "*")):
        shutil.rmtree(junk, ignore_errors=True)
    py, extra = str(env_python(new)), by_hand(root, old_lock)
    pip = [py, "-m", "pip", "--disable-pip-version-check", "install"]
    kept = [("conservar lo puesto a mano", [*pip, "--no-deps", *extra], 3_600)] if extra else []
    steps = [("crear el entorno", [base, "-m", "venv", str(new)], 900),
             ("instalar el lock", [*pip, "-r", LOCK], 3 * 3_600),
             *kept,
             ("instalar el proyecto", [*pip, "--no-deps", "-e", "."], 900),
             ("pip check", [py, "-m", "pip", "check"], 300),
             ("humo", [py, "-m", "eim.operation.restart_smoke"], 900)]
    for name, argv, limit in steps:
        say(f"{name}…")
        rc, out = run(argv, root, limit)
        if rc != 0:
            say(out)
            note(root, data_dir, FAILED, f"{name}: {out[-400:] or f'rc {rc}'}")
            return False
    if bad := [p for p in pins(lock_text(root)).items() if installed(new).get(p[0]) != p[1]]:
        note(root, data_dir, FAILED, f"el entorno nuevo no cumple el lock: {bad[:3]}")
        return False
    relocate(new, new, root / CUR)
    note(root, data_dir, READY, f"{len(installed(new))} paquetes, humo en verde",
         by_hand=extra)
    return True


def _rename(a: Path, b: Path, tries: int = 5, wait_s: float = 2.0) -> None:
    """Un antivirus o un arranque con un archivo abierto puede negar el cambio un instante."""
    for i in range(tries):
        try:
            a.rename(b)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(wait_s)


def _exchange(root: Path, incoming: str, outgoing: str) -> tuple[bool, str]:
    cur, inc, out = root / CUR, root / incoming, root / outgoing
    if not env_python(inc).exists():
        return False, f"no hay {incoming} que poner"
    try:
        if out.exists():
            _rename(out, root / f"{TRASH}{int(time.time() * 1000)}")
        _rename(cur, out)
    except OSError as exc:
        return False, f"Windows no deja apartar {CUR}: {exc}"
    try:
        _rename(inc, cur)
    except OSError as exc:
        _rename(out, cur)                              # como estaba
        return False, f"Windows no deja poner {incoming}: {exc}"
    return True, f"{incoming} pasa a {CUR}; el de antes queda en {outgoing}"


def swap(root: Path) -> tuple[bool, str]:
    return _exchange(root, NEW, OLD)


def unswap(root: Path) -> tuple[bool, str]:
    """La vuelta atrás; el entorno que falló se borra en la próxima preparación."""
    return _exchange(root, OLD, f"{TRASH}fallido")
