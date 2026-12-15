"""Piezas simuladas de T65: subtítulos, audio troceado y ASR (sin red ni pesos)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from eim.data.video.transcribe import SubtitleTrack, Transcriber
from eim.data.video.transcripts import TranscriptStore
from eim.localai.fake import FakeBackend, fake_localai
from eim.localai.results import Segment
from eim.video.transcript.subtitles import parse_timed_text

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "video" / "transcript"


class FakeSubs:
    name = "simulada"

    def __init__(self, **tracks: str | Exception | None) -> None:
        self.tracks, self.calls, self.langs = tracks, [], []

    def fetch(self, video_id: str, langs: Sequence[str], kind: str) -> SubtitleTrack | None:
        self.calls.append(kind)
        self.langs.append(list(langs))
        t = self.tracks.get(kind)
        if isinstance(t, Exception):
            raise t
        if t is None:
            return None
        return SubtitleTrack(kind, "es", parse_timed_text((FIX / t).read_text("utf-8")),
                             "simulada")


class FakeAudio:
    origin = "youtube"

    def __init__(self, fail: Exception | None = None) -> None:
        self.fail, self.calls, self.workdirs = fail, 0, []

    def prepare(self, video_id: str, workdir: Path) -> Path:
        self.calls += 1
        self.workdirs.append(workdir)
        if self.fail:
            raise self.fail
        workdir.mkdir(parents=True, exist_ok=True)
        p = workdir / "audio.m4a"
        p.write_bytes(b"\0" * 1000)
        return p


def fake_split(n: int):
    def split(src: Path, workdir: Path, chunk_s: float, **_) -> list[Path]:
        out = workdir / "chunks"
        out.mkdir(parents=True, exist_ok=True)
        paths = []
        for i in range(n):
            p = out / f"chunk_{i:04d}.wav"
            p.write_bytes(b"RIFF" + bytes([i]) * 100)
            paths.append(p)
        return paths
    return split


def speech(n: int = 4, conf: float = 0.85, step: float = 20.0, text: str = "frase número"):
    """Un tramo de ASR: `n` segmentos de `step` s con confianza `conf`."""
    return [Segment(t_start=i * step, t_end=i * step + step - 1, text=f"{text} {i} del tramo",
                    confidence=conf, no_speech=0.05) for i in range(n)]


def make(tmp: Path, *, subs=None, audio=None, asr_script=None, chunks: int = 3,
         chunk_s: float = 100.0, store: TranscriptStore | None = None):
    from eim.video.transcript.params import RunParams

    store = store or TranscriptStore(tmp / "t.duckdb")
    asr = FakeBackend("asr", asr_script if asr_script is not None else [speech()])
    ai = fake_localai(asr=asr)
    tr = Transcriber(store, subs=subs, audio=audio, ai=ai, tmp_root=tmp / "tmp",
                     run=RunParams(chunk_s=chunk_s), split=fake_split(chunks),
                     probe=lambda p: None, clock=_Clock())
    return tr, store, asr


class _Clock:
    def __init__(self, start: float = 1_795_000_000.0) -> None:
        self.t = start

    def __call__(self) -> float:
        self.t += 1.0
        return self.t
