"""T65: el subproceso no hereda claves, órdenes acotadas, versión fijada y freno ante bloqueo."""

from __future__ import annotations

import math
import shutil
import struct
import sys
import wave
from pathlib import Path

import pytest

from eim.data.video import isolated as I

BASE = {"PATH": "/usr/bin", "SYSTEMROOT": r"C:\Windows", "EIM_YOUTUBE_API_KEY": "falsa",
        "BINANCE_TESTNET_SECRET": "s", "GITHUB_TOKEN": "t", "EIM_DATA_DIR": "data",
        "HTTP_PROXY": "http://x", "ANTHROPIC_API_KEY": "k", "HOME": "/home/yo"}


def test_entorno_limpio_sin_claves(tmp_path):
    env = I.clean_env(BASE, tmp_path)
    assert not [k for k in env if I.SECRETISH.search(k) or k.startswith("EIM_")]
    assert "HTTP_PROXY" not in env and env["YTDLP_NO_PLUGINS"] == "1"
    assert env["HOME"] == str(tmp_path) and env["APPDATA"] == str(tmp_path)


def test_el_hijo_no_ve_las_claves(tmp_path, monkeypatch):
    monkeypatch.setenv("EIM_YOUTUBE_API_KEY", "falsa")
    monkeypatch.setenv("OTRO_SECRET", "x")
    code = "import os; print(sorted(os.environ))"
    ran = I.run_isolated([sys.executable, "-I", "-c", code], tmp_path / "w", 60, 1 << 20)
    assert "EIM_YOUTUBE_API_KEY" not in ran.stdout and "OTRO_SECRET" not in ran.stdout
    assert "YTDLP_NO_PLUGINS" in ran.stdout


def test_orden_de_ytdlp_solo_audio_y_sin_ajenos():
    cmd = I.ytdlp_command("yt-dlp", "dQw4w9WgXcQ", 200)
    assert "--ignore-config" in cmd and "--no-cookies" in cmd and "--no-playlist" in cmd
    assert cmd[cmd.index("-f") + 1].startswith("bestaudio")
    assert not set(cmd) & set(I.FORBIDDEN_ARGS)
    with pytest.raises(I.ToolRefused):
        I.ytdlp_command("yt-dlp", "x; rm -rf /", 200)


def test_argumentos_prohibidos(tmp_path):
    for bad in ("-U", "--cookies-from-browser=chrome", "--proxy"):
        with pytest.raises(I.ToolRefused):
            I.run_isolated(["yt-dlp", bad], tmp_path, 5, 1 << 20)


def test_tope_de_tamano_borra(tmp_path):
    code = "open('grande.bin','wb').write(b'0' * 5000)"
    with pytest.raises(I.ToolRefused, match="tope"):
        I.run_isolated([sys.executable, "-I", "-c", code], tmp_path / "w", 60, 1000)
    assert not (tmp_path / "w").exists()


def _fake_ytdlp(tmp: Path, version: str, stderr: str = "") -> str:
    if sys.platform == "win32":
        p = tmp / "fake-ytdlp.cmd"
        p.write_text(f'@echo off\r\nif "%1"=="--version" (echo {version}& exit /b 0)\r\n'
                     f"echo {stderr} 1>&2\r\nexit /b 1\r\n", encoding="utf-8")
    else:
        p = tmp / "fake-ytdlp"
        p.write_text(f'#!/bin/sh\n[ "$1" = "--version" ] && echo {version} && exit 0\n'
                     f'echo "{stderr}" 1>&2\nexit 1\n', encoding="utf-8")
        p.chmod(0o755)
    return str(p)


def test_busca_primero_en_su_propio_entorno(tmp_path, monkeypatch):
    """La cola no activa el entorno de motores: su `Scripts\\` no está en el PATH del trabajo."""
    exe = Path(_fake_ytdlp(tmp_path, I.YTDLP_VERSION))
    name = exe.stem if sys.platform == "win32" else exe.name
    monkeypatch.setattr(I.sys, "executable", str(tmp_path / "python.exe"))
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("EIM_YTDLP", raising=False)
    assert Path(I.which(name, "EIM_YTDLP")).resolve() == exe.resolve()
    monkeypatch.setenv("EIM_YTDLP", "otro")
    assert I.which(name, "EIM_YTDLP") == "otro"


def test_version_distinta_no_se_usa(tmp_path):
    exe = _fake_ytdlp(tmp_path, "2025.01.01")
    with pytest.raises(I.ToolRefused, match="distinto del fijado"):
        I.fetch_audio("dQw4w9WgXcQ", tmp_path / "w", max_mb=10, timeout_s=30, exe=exe)


def test_bloqueo_frena(tmp_path):
    exe = _fake_ytdlp(tmp_path, I.YTDLP_VERSION, "ERROR: Sign in to confirm you are not a bot")
    with pytest.raises(I.SourceBlocked):
        I.fetch_audio("dQw4w9WgXcQ", tmp_path / "w", max_mb=10, timeout_s=30, exe=exe)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sin ffmpeg en este equipo")
def test_ffmpeg_trocea_solo_audio(tmp_path):
    src = tmp_path / "tono.wav"
    with wave.open(str(src), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 10)))
                               for i in range(8000 * 3)))
    chunks = I.split_audio(src, tmp_path / "w", 1.0, timeout_s=60, max_bytes=10 << 20)
    assert len(chunks) == 3 and all(c.suffix == ".wav" for c in chunks)
    assert abs(I.probe_duration(src) - 3.0) < 0.05
