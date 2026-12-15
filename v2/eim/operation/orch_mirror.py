"""Los dos equipos ven el estado del orquestador de ambos (T205), como el espejo de la cantera.

Cada equipo publica su foto (`state.json` resumido) en la rama `orquestador/<equipo>` del repo
privado de la experiencia compartida (el de T117/T196 y el espejo de la cantera: un commit raíz y
`push --force`, el servidor solo guarda la última foto) y trae las de los demás a
`data/operation/orchestrator/peers.json`; la foto lleva también los condicionantes que el equipo
comprobó cumplidos (T203). Como mucho una vez cada `EIM_ORCH_MIRROR_S` segundos
(900 por defecto). `EIM_ORCH_MIRROR=0` lo apaga. Un fallo (sin red, sin permiso) queda en
`mirror.error` de `peers.json` y se reintenta en la pasada siguiente: nunca tumba al orquestador.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping
from pathlib import Path

from eim.nursery.mirror import DEFAULT_URL, MirrorError, MirrorGit
from eim.operation.nowindow import flags as no_window_flags

PREFIX = "orquestador/"
FILE = "orquestador.json"
PEERS = "operation/orchestrator/peers.json"
EVERY_S = 900.0
KEEP = ("id", "name", "task", "host", "level", "reason", "reason_es", "last_ms", "trigger")


def compact(state: dict, now_ms: int) -> dict:
    return {"machine": state["machine"], "beat_ms": state["beat_ms"], "level": state["level"],
            "counts": state.get("counts", {}), "act": state.get("act", False),
            "items": [{k: i.get(k) for k in KEEP} for i in state["items"]
                      if i["reason"] != "otro_equipo"],
            "mirror": {"machine": state["machine"], "published_ms": int(now_ms)}}


def _git(url: str, base: Path, machine: str) -> MirrorGit:
    return MirrorGit(url, base, branch=PREFIX + machine, file=FILE, label="estado del orquestador")


def remote_machines(url: str, timeout: float = 60.0) -> list[str]:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    try:
        out = subprocess.run(["git", "ls-remote", "--heads", url, PREFIX + "*"],
                             capture_output=True, text=True, env=env, timeout=timeout,
                             encoding="utf-8", errors="replace", creationflags=no_window_flags())
    except (OSError, subprocess.SubprocessError) as exc:
        raise MirrorError(f"git ls-remote: {exc}") from exc
    if out.returncode != 0:
        raise MirrorError(f"git ls-remote: {(out.stderr or out.stdout).strip()[:300]}")
    refs = (ln.split("\t", 1)[-1] for ln in out.stdout.splitlines() if "\t" in ln)
    return sorted(r.removeprefix("refs/heads/" + PREFIX) for r in refs)


def _read(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sync(data_dir: str | Path, state: dict, now_ms: int, env: Mapping[str, str] | None = None,
         force: bool = False) -> dict:
    """Publica lo de aquí y trae lo de los demás, si toca. Devuelve el contenido de `peers.json`."""
    e = os.environ if env is None else env
    data_dir = Path(data_dir)
    path = data_dir / PEERS
    cur = _read(path)
    if e.get("EIM_ORCH_MIRROR", "1") == "0":
        return cur
    every = float(e.get("EIM_ORCH_MIRROR_S", EVERY_S))
    last = (cur.get("mirror") or {}).get("tried_ms") or 0
    if not force and now_ms - last < every * 1000:
        return cur
    url = e.get("EIM_ORCH_MIRROR_URL") or e.get("EIM_NURSERY_MIRROR_URL") or DEFAULT_URL
    base = data_dir / "orchestrator_mirror"
    me = state["machine"]
    peers, err = dict(cur.get("peers") or {}), ""
    try:
        payload = compact(state, now_ms)
        # T203: los condicionantes que este equipo comprobó cumplidos, para que el otro también
        # los quite de su hoja de ruta (`conditions.peers_fulfilled`).
        from eim.operation.conditions import local_fulfilled
        payload["conditions"] = local_fulfilled(data_dir)
        _git(url, base, me).publish(payload)
        for m in remote_machines(url):
            if m != me:
                peers[m] = _git(url, base, m).fetch()
    except (MirrorError, ValueError, OSError) as exc:
        err = str(exc)[:300]
    out = {"peers": peers, "mirror": {"tried_ms": now_ms, "error": err,
                                      "ok_ms": now_ms if not err else
                                      (cur.get("mirror") or {}).get("ok_ms")}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
