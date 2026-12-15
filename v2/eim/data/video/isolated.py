"""Proceso aislado para herramientas externas de T65 (`yt-dlp`, `ffmpeg`): I/O.

Postura de YouTube (`docs/SEGURIDAD.md`): entorno limpio **sin claves** (lista blanca de
variables; nada de `*_KEY`, `*_SECRET`, `*_TOKEN`, ni ninguna `EIM_*`), directorio propio que
también hace de `HOME`/`APPDATA` (así no se lee configuración ni cookies del usuario),
`YTDLP_NO_PLUGINS=1`, tiempo y tamaño acotados. `yt-dlp` va con la versión fijada en T62, con
`--ignore-config`, sin `-U` y sin cookies; solo audio, nunca el archivo de video.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from eim.operation.nowindow import flags as no_window_flags

YTDLP_VERSION = "2026.10.26"      # aprobada en T62; otra versión no se ejecuta
KEEP = ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "NUMBER_OF_PROCESSORS",
        "PROCESSOR_ARCHITECTURE", "LANG", "LC_ALL", "TZ")
SECRETISH = re.compile(r"KEY|SECRET|TOKEN|PASSW|CREDENTIAL|COOKIE|AUTH|SESSION", re.I)
# señales de bloqueo o de puerta: se frena y se avisa, nunca se intenta sortear
BLOCKED = re.compile(r"HTTP Error 429|Too Many Requests|confirm you.?re not a bot|Sign in to "
                     r"confirm|age[- ]restricted|inappropriate for some users|"
                     r"IP.{0,40}(has been )?blocked|YouTube is blocking", re.I)
FORBIDDEN_ARGS = ("-U", "--update", "--update-to", "--cookies", "--cookies-from-browser",
                  "--proxy", "--geo-bypass", "--username", "--password", "--netrc",
                  "--plugin-dirs", "--exec")


class ToolRefused(Exception):
    """La herramienta no se puede usar (no instalada, otra versión, orden prohibida)."""


class SourceBlocked(Exception):
    """YouTube bloqueó o puso una puerta (edad, «no eres un bot», 429): frenar y avisar."""


@dataclass(frozen=True)
class Ran:
    rc: int
    stdout: str
    stderr: str
    bytes_out: int


def clean_env(base: Mapping[str, str] | None = None, home: Path | None = None) -> dict[str, str]:
    """Lista blanca: solo lo imprescindible para arrancar el ejecutable."""
    base = os.environ if base is None else base
    env = {k: v for k, v in base.items()
           if k.upper() in KEEP and not SECRETISH.search(k)}
    if home is not None:
        for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME",
                  "XDG_CACHE_HOME", "TEMP", "TMP"):
            env[k] = str(home)
    env["YTDLP_NO_PLUGINS"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    return env


def dir_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in Path(path).rglob("*") if p.is_file())


def run_isolated(cmd: list[str], workdir: Path, timeout_s: float, max_bytes: int,
                 base_env: Mapping[str, str] | None = None) -> Ran:
    """Ejecuta `cmd` en `workdir` con entorno limpio; si se pasa de tamaño, borra y falla."""
    bad = [a for a in cmd if a.split("=", 1)[0] in FORBIDDEN_ARGS]
    if bad:
        raise ToolRefused(f"argumentos prohibidos por la postura de YouTube: {bad}")
    workdir.mkdir(parents=True, exist_ok=True)
    try:
        p = subprocess.run(cmd, cwd=workdir, env=clean_env(base_env, workdir), timeout=timeout_s,
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, check=False, creationflags=no_window_flags())
    except subprocess.TimeoutExpired as e:
        raise ToolRefused(f"{Path(cmd[0]).name} superó {timeout_s:.0f} s") from e
    except OSError as e:
        raise ToolRefused(f"{Path(cmd[0]).name} no arrancó: {e}") from e
    size = dir_bytes(workdir)
    if size > max_bytes:
        shutil.rmtree(workdir, ignore_errors=True)
        raise ToolRefused(f"salida de {size / 1e6:.0f} MB, por encima del tope "
                          f"{max_bytes / 1e6:.0f} MB")
    return Ran(p.returncode, p.stdout[-4000:], p.stderr[-4000:], size)


def which(name: str, env_var: str) -> str | None:
    """`env_var`, luego el del propio entorno de Python y luego el `PATH`. La cola de trabajos
    no activa el entorno de motores, así que su `Scripts\\` no está en el `PATH` del trabajo."""
    own = shutil.which(name, path=str(Path(sys.executable).parent)) if sys.executable else None
    return os.environ.get(env_var) or own or shutil.which(name)


def ytdlp_command(exe: str, video_id: str, max_mb: int) -> list[str]:
    """Solo el mejor audio, sin configuración ajena, sin caché, sin listas, sin cookies."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ToolRefused(f"id de YouTube no válido: {video_id!r}")
    return [exe, "--ignore-config", "--no-cache-dir", "--no-playlist", "--no-cookies",
            "--no-progress", "--no-mtime", "--no-write-thumbnail", "--no-write-info-json",
            "-f", "bestaudio[ext=m4a]/bestaudio", "--max-filesize", f"{max_mb}M",
            "-o", "audio.%(ext)s", "--", f"https://www.youtube.com/watch?v={video_id}"]


def ytdlp_version(exe: str, workdir: Path) -> str:
    return run_isolated([exe, "--version"], workdir, 60, 1 << 20).stdout.strip()


def fetch_audio(video_id: str, workdir: Path, *, max_mb: int, timeout_s: float,
                exe: str | None = None) -> Path:
    """Baja solo el audio a `workdir` con la versión fijada; `SourceBlocked` si YouTube frena."""
    exe = exe or which("yt-dlp", "EIM_YTDLP")
    if not exe:
        raise ToolRefused("yt-dlp no instalado (versión aprobada en T62: "
                          f"{YTDLP_VERSION}; `EIM_YTDLP` o en el PATH)")
    ver = ytdlp_version(exe, workdir)
    if ver != YTDLP_VERSION:
        raise ToolRefused(f"yt-dlp {ver or '?'} distinto del fijado {YTDLP_VERSION}: no se usa")
    ran = run_isolated(ytdlp_command(exe, video_id, max_mb), workdir, timeout_s,
                       max_mb * 1_000_000 + (1 << 20))
    if BLOCKED.search(ran.stderr):
        raise SourceBlocked(ran.stderr.strip().splitlines()[-1][:300])
    found = sorted(p for p in workdir.glob("audio.*") if p.is_file())
    if ran.rc != 0 or not found:
        tail = (ran.stderr.strip().splitlines() or ["sin salida"])[-1][:300]
        raise ToolRefused(f"yt-dlp terminó con {ran.rc}: {tail}")
    return found[0]


def split_audio(src: Path, workdir: Path, chunk_s: float, *, timeout_s: float,
                max_bytes: int, exe: str | None = None) -> list[Path]:
    """Solo la pista de audio, mono 16 kHz, en tramos de `chunk_s` (unidad de reanudación)."""
    exe = exe or which("ffmpeg", "EIM_FFMPEG")
    if not exe:
        raise ToolRefused("ffmpeg no instalado (`EIM_FFMPEG` o en el PATH)")
    out = workdir / "chunks"
    out.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
           "-map", "0:a:0", "-vn", "-sn", "-dn", "-ac", "1", "-ar", "16000",
           "-c:a", "pcm_s16le", "-f", "segment", "-segment_time", f"{chunk_s:g}",
           "-reset_timestamps", "1", str(out / "chunk_%04d.wav")]
    ran = run_isolated(cmd, workdir, timeout_s, max_bytes)
    chunks = sorted(out.glob("chunk_*.wav"))
    if ran.rc != 0 or not chunks:
        tail = (ran.stderr.strip().splitlines() or ["sin salida"])[-1][:300]
        raise ToolRefused(f"ffmpeg terminó con {ran.rc}: {tail}")
    return chunks


def probe_duration(src: Path, exe: str | None = None) -> float | None:
    """Duración en segundos con ffprobe (None si no se puede leer)."""
    exe = exe or which("ffprobe", "EIM_FFPROBE")
    if not exe:
        return None
    try:
        p = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration", "-of",
                            "default=nw=1:nk=1", str(src)], capture_output=True, text=True,
                           timeout=60, env=clean_env(), stdin=subprocess.DEVNULL, check=False,
                           creationflags=no_window_flags())
        return float(p.stdout.strip())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
