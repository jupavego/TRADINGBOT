"""Pliega lo cumplido solo en los archivos versionados (T203).

    python -m eim.operation.roadmap plegar        # desde v2/ de una rama (un worktree)

Quita de PLAN/CONDICIONANTES.md las filas cuyo condicionante ya se comprobó cumplido (aquí o en el
otro equipo) y añade su entrada a PLAN/BITACORA.md: la regla de CONDICIONANTES.md («al cumplirse,
se borra la fila; queda en la BITÁCORA») sin editar nada a mano. Mientras no se pliega, el Vigía ya
no las muestra (la pasada de cada vuelta las oculta). Nunca en `main`: dejaría el checkout con
cambios sin confirmar y la sincronización del icono se pararía. Lo cumplido se lee de `data/` del
checkout principal, que es donde escribe la pasada.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from eim.operation import conditions as C
from eim.operation.nowindow import flags as no_window_flags


def _git(repo: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                             timeout=60, creationflags=no_window_flags())
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def principal_data(v2: Path) -> Path:
    """`v2/data` del checkout principal (el de la pasada), también desde un worktree."""
    common = _git(v2, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent / "v2" / "data" if common else Path(v2) / "data"


def branch(v2: Path) -> str:
    return _git(v2, "rev-parse", "--abbrev-ref", "HEAD")


def fold(plan: Path, hidden: dict[str, dict], machine: str, today: str) -> list[dict]:
    """Quita las filas cumplidas y anota la entrada en la bitácora. Devuelve las plegadas."""
    from eim.operation.roadmap import load_builder
    B = load_builder(plan)
    cond = Path(plan) / "CONDICIONANTES.md"
    keep, gone = [], []
    for ln in cond.read_bytes().decode("utf-8").splitlines(keepends=True):
        m = B.COND_ROW.match(ln.strip())
        key = B.cond_key(m.group(1), m.group(2), m.group(5)) if m and m.group(5) else ""
        if key in hidden:
            gone.append({**hidden[key], "task": m.group(1), "machine": m.group(2).strip("` "),
                         "text": m.group(3).replace("`", "")})
        else:
            keep.append(ln)
    if not gone:
        return []
    cond.write_bytes("".join(keep).encode("utf-8"))
    nl = "\r\n" if keep and keep[0].endswith("\r\n") else "\n"
    lines = ["", f"## {today} · {machine} · T203 — condicionantes cumplidos solos, plegados", "",
             f"- **Hecho:** {len(gone)} condicionante(s) de `PLAN/CONDICIONANTES.md` se "
             "comprobaron cumplidos solos (`python -m eim.operation.roadmap`) y se quitan de la "
             "tabla con `python -m eim.operation.roadmap plegar`."]
    lines += [f"- **{g['task']}** ({g['machine']}): {g['text'].rstrip('. ')}. Comprobado el "
              f"{g.get('at', '?')} en `{g.get('by', '?')}`: {g.get('detail', '')}." for g in gone]
    bit = Path(plan) / "BITACORA.md"
    text = bit.read_bytes().decode("utf-8") if bit.exists() else ""
    if text and not text.endswith(("\n", "\r\n")):
        text += nl
    bit.write_bytes((text + nl.join(lines) + nl).encode("utf-8"))
    return gone


def run(v2: Path, today: str, machine: str) -> tuple[int, str]:
    """(código, texto) de `plegar`: se niega en `main` y si no hay nada cumplido."""
    if branch(v2) in ("main", "HEAD", ""):
        return 1, ("plegar escribe en archivos versionados: córrelo en una rama (un worktree), "
                   "nunca en main")
    hidden = C.read_hidden(principal_data(v2))
    gone = fold(Path(v2).parent / "PLAN", hidden, machine, today)
    if not gone:
        return 0, "nada que plegar: ningún condicionante de CONDICIONANTES.md está cumplido"
    return 0, (f"{len(gone)} plegado(s): " + ", ".join(g["task"] for g in gone)
               + " (fuera de CONDICIONANTES.md, entrada nueva en BITACORA.md; confírmalo en la "
               "rama)")
