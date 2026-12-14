"""Con qué intérprete corre un trabajo de la cola y sobre qué código (T217).

**Intérprete.** El 2026-11-26 un gate encolado desde un worktree con `python -m pytest` corrió con
el Python del sistema (`No module named pytest`): en un worktree no hay `.venv` y `python` resolvía
al del sistema. Ahora una orden que empieza por `python`, `python3`, `pytest` o `ruff` se lanza
con el intérprete del proyecto, buscado por este orden:

1. `EIM_PYTHON`, si está definida (un entorno fuera del repositorio: otro equipo, la nube);
2. el `.venv` de la carpeta del trabajo, o de una de encima dentro de su repositorio;
3. lo mismo en el checkout principal, si la carpeta es un worktree;
4. el Python que encola, si es de un entorno virtual.

Si nada de eso existe, **el encolado se rechaza** (`Unresolved`) en vez de lanzarlo con el del
sistema. Una ruta explícita (`C:\\...\\python.exe`) se respeta tal cual.

**Huella del código (`tree`).** El gate prueba `eim/`, `tests/` y `pyproject.toml`, y sus pruebas
leen `docs/` (la tabla de variables, por ejemplo); `PLAN/` queda fuera a propósito, porque el cierre
de la tarea lo edita después del gate. La huella sale
del contenido y no del commit: con cambios sin confirmar se calcula con un índice temporal (el de
git no se toca), así que es la misma antes y después de confirmarlos tal cual, y un commit que
solo toca `PLAN/` no la cambia. Es lo que liga un veredicto con el código que se va a fusionar.
"""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path

from eim.operation import nowindow
from eim.operation.jobs_proc import console_python

CODE = ("eim", "tests", "docs", "pyproject.toml")    # lo que prueba (y lee) el gate
PYTHONS = {"python", "python3"}
TOOLS = {"pytest", "ruff"}                  # del mismo entorno que el intérprete


class Unresolved(ValueError):
    """No hay intérprete del proyecto para la carpeta del trabajo: no se encola."""


def _run(cwd: Path, args: tuple[str, ...], env: Mapping[str, str] | None = None) -> str | None:
    """Salida de `git args` (sin espacios al final); None si falló."""
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120,
                           encoding="utf-8", errors="replace", check=False, env=env,
                           creationflags=nowindow.flags())
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _git(cwd: Path, *args: str, env: Mapping[str, str] | None = None) -> str:
    return _run(cwd, args, env) or ""


# --- intérprete -------------------------------------------------------------------------------
def venv_python(venv: Path) -> Path | None:
    for rel in ("Scripts/python.exe", "bin/python"):
        if (p := venv / rel).is_file():
            return p
    return None


def _folders(cwd: Path) -> list[Path]:
    """La carpeta, las de encima dentro de su repositorio y sus gemelas del checkout principal."""
    out = [cwd]
    if not (top := _git(cwd, "rev-parse", "--show-toplevel")):
        return out
    t = Path(top).resolve()
    out += [p for p in cwd.parents if p == t or t in p.parents]
    common = _git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    main = Path(common).resolve().parent if common else t
    if main != t:
        out += [main / p.relative_to(t) for p in list(out) if p == t or t in p.parents]
    return out


def interpreter(cwd: Path, env: Mapping[str, str] | None = None,
                launcher: str | None = None) -> tuple[Path | None, list[str]]:
    """El Python del proyecto para `cwd` (None si no hay) y dónde se buscó."""
    env = os.environ if env is None else env
    if raw := env.get("EIM_PYTHON", "").strip():
        return (Path(raw) if Path(raw).is_file() else None), [f"EIM_PYTHON={raw}"]
    looked = []
    for d in _folders(Path(cwd).resolve()):
        looked.append(str(d / ".venv"))
        if (p := venv_python(d / ".venv")) is not None:
            return p, looked
    if launcher is None:
        launcher = console_python() if sys.prefix != sys.base_prefix else ""
    looked.append("el Python que encola (no es de un entorno virtual)")
    return (Path(launcher) if launcher else None), looked


def resolve_cmd(cmd: list[str], cwd: Path, env: Mapping[str, str] | None = None,
                launcher: str | None = None) -> list[str]:
    """`cmd` con su intérprete del proyecto; `Unresolved` si lo necesita y no lo hay."""
    head = cmd[0]
    stem = head.lower().removesuffix(".exe")
    if Path(head).name != head or stem not in PYTHONS | TOOLS:
        return list(cmd)                              # ruta explícita u otro programa
    py, looked = interpreter(cwd, env, launcher)
    if py is not None and stem in PYTHONS:
        return [str(py), *cmd[1:]]
    for tool in (py.parent / f"{stem}.exe", py.parent / stem) if py is not None else ():
        if tool.is_file():
            return [str(tool), *cmd[1:]]
    raise Unresolved(
        f"`{head}` no se lanza con el del sistema y no encuentro el del proyecto para {cwd} "
        f"(busqué: {'; '.join(looked)}). Crea el venv (`ONBOARDING.md` §3), define EIM_PYTHON "
        "o pasa la ruta del intérprete")


# --- código -----------------------------------------------------------------------------------
def _tree_with_changes(cwd: Path) -> str:
    """Árbol de git con lo que hay en disco en `CODE`, con un índice temporal."""
    index = _git(cwd, "rev-parse", "--path-format=absolute", "--git-path", "index")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_index = Path(tmp) / "index"
        try:
            shutil.copyfile(index, tmp_index)     # con su caché: solo relee lo cambiado
        except OSError:
            pass
        env = {**os.environ, "GIT_INDEX_FILE": str(tmp_index)}
        here = [p for p in CODE if (cwd / p).exists()]
        gone = [p for p in CODE if p not in here]
        if here and _run(cwd, ("add", "-A", "--", *here), env) is None:
            return ""
        if gone and _run(cwd, ("rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", *gone),
                         env) is None:
            return ""
        return _git(cwd, "write-tree", env=env)


def code_tree(cwd: Path, dirty: bool | None = None) -> str:
    """Huella del contenido de `CODE` en `cwd` ("" fuera de git)."""
    cwd = Path(cwd).resolve()
    if not _git(cwd, "rev-parse", "--verify", "-q", "HEAD"):
        return ""
    if dirty is None:
        dirty = bool(_git(cwd, "status", "--porcelain", "--", *CODE))
    tree = _tree_with_changes(cwd) if dirty else "HEAD"
    if not tree:
        return ""
    prefix = _git(cwd, "rev-parse", "--show-prefix")
    parts = [f"{p}={_git(cwd, 'rev-parse', '-q', '--verify', f'{tree}:{prefix}{p}')}"
             for p in CODE]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def identity(cwd: Path) -> dict:
    """Commit, rama, huella del código y si había cambios sin confirmar en `CODE`."""
    cwd = Path(cwd)
    dirty = bool(_git(cwd, "status", "--porcelain", "--", *CODE))
    return {"commit": _git(cwd, "rev-parse", "HEAD"),
            "branch": _git(cwd, "rev-parse", "--abbrev-ref", "HEAD"),
            "tree": code_tree(cwd, dirty), "dirty": dirty}


def machine(data_dir: Path, env: Mapping[str, str] | None = None) -> dict:
    """Equipo: el nombre de Windows y la identidad del EIM (`EIM_MACHINE` o `data/machine_id`)."""
    env = os.environ if env is None else env
    ident = env.get("EIM_MACHINE", "").strip()
    if not ident:
        try:
            ident = (Path(data_dir) / "machine_id").read_text(encoding="utf-8").strip()
        except OSError:
            ident = ""
    return {"host": platform.node(), "machine": ident}


def main_twin(path: Path) -> Path:
    """La misma carpeta en el checkout principal (ella misma si no es un worktree)."""
    path = Path(path).resolve()
    top = _git(path, "rev-parse", "--show-toplevel")
    common = _git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not top or not common:
        return path
    try:
        return Path(common).resolve().parent / path.relative_to(Path(top).resolve())
    except ValueError:
        return path
