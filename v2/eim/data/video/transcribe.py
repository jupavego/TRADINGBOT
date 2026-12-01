"""Obtención de texto con tiempo (T65, I/O), en este orden: (a) subtítulos humanos, (b)
subtítulos automáticos, (c) ASR local de T63 sobre el audio. Se queda con el primero cuya
calidad medida pase; si ninguno pasa, guarda el mejor como `degraded` (T67 lo excluye).

- Fuente de subtítulos tras `TranscriptSource` (intercambiable: el acceso a YouTube es frágil).
- Audio tras `AudioSource`: un archivo local que aporta el usuario o `yt-dlp` aislado
  (`isolated.py`). Se trocea en tramos (`RunParams.chunk_s`) en `data/video/tmp/<video>/` y esa
  carpeta **se borra al terminar, bien o mal**; el borrado queda registrado (`audio_deleted`).
- Cada tramo hecho es un checkpoint: un reintento reanuda la corrida sin repetir tramos.
- Ningún fallo sale como excepción hacia el servicio, salvo `SourceBlocked` (YouTube bloqueó):
  la cola la usa para frenar y avisar, nunca para sortear el bloqueo.
"""

from __future__ import annotations

import hashlib
import shutil
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from eim.core.video import TranscriptSegment
from eim.data.video import isolated
from eim.data.video.isolated import SourceBlocked, ToolRefused
from eim.data.video.transcripts import TranscriptStore
from eim.video.transcript.normalize import Raw, shift, timeline
from eim.video.transcript.params import (
    DEFAULT_QUALITY,
    DEFAULT_RUN,
    QualityParams,
    RunParams,
)
from eim.video.transcript.quality import Quality, measure_asr, measure_subtitles
from eim.video.transcript.subtitles import Cue, prepare

CALLER = "video.transcribe"
SUB_SOURCE = {"human": "subtitulos_humanos", "auto": "subtitulos_auto"}


@dataclass(frozen=True)
class SubtitleTrack:
    kind: str                 # human | auto
    lang: str | None
    cues: list[Cue]
    origin: str               # p. ej. «youtube-transcript-api 1.2.3» o «archivo»


class TranscriptSource(Protocol):
    name: str

    def fetch(self, video_id: str, langs: Sequence[str], kind: str) -> SubtitleTrack | None:
        """La pista de ese tipo o None si no existe; `SourceBlocked` si YouTube bloquea."""
        ...


class AudioSource(Protocol):
    origin: str               # youtube | archivo

    def prepare(self, video_id: str, workdir: Path) -> Path:
        """Archivo con la pista de audio (en `workdir` si se bajó)."""
        ...


@dataclass(frozen=True)
class LocalFile:
    """Archivo que aporta el usuario: se lee en su sitio (no se copia); solo se extrae audio."""

    path: Path
    origin: str = "archivo"

    def prepare(self, video_id: str, workdir: Path) -> Path:
        if not Path(self.path).is_file():
            raise ToolRefused(f"no existe el archivo {self.path}")
        return Path(self.path)


@dataclass(frozen=True)
class YouTubeAudio:
    """Respaldo: solo el audio con `yt-dlp` aislado y fijado (postura de YouTube de T62)."""

    params: RunParams = DEFAULT_RUN
    origin: str = "youtube"

    def prepare(self, video_id: str, workdir: Path) -> Path:
        return isolated.fetch_audio(video_id, workdir, max_mb=self.params.max_audio_mb,
                                    timeout_s=self.params.download_timeout_s)


@dataclass
class Outcome:
    video_id: str
    status: str                               # ok | degraded | fallido
    source: str | None = None
    run_id: str | None = None
    metrics: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    tried: list[str] = field(default_factory=list)
    segments: int = 0
    compute_s: float = 0.0
    audio_deleted: bool | None = None


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def video_langs(lang: str | None, defaults: Sequence[str]) -> list[str]:
    """Idiomas de pista a pedir. Si se sabe el del video, solo ese y su base (`en-US` → `en`,
    que es como YouTube etiqueta la pista): una pista de otro idioma es una traducción, y YouTube
    publica sus traducciones automáticas como pistas «automáticas». Si no, los de la lista."""
    if not lang:
        return list(defaults)
    return list(dict.fromkeys([lang, lang.split("-")[0]]))


class Transcriber:
    def __init__(self, store: TranscriptStore, *, subs: TranscriptSource | None = None,
                 audio: AudioSource | None = None, ai=None, tmp_root: Path,
                 run: RunParams = DEFAULT_RUN, quality: QualityParams = DEFAULT_QUALITY,
                 clock: Callable[[], float] = time.time,
                 split: Callable[..., list[Path]] = isolated.split_audio,
                 probe: Callable[[Path], float | None] = isolated.probe_duration) -> None:
        self.store, self.subs, self.audio, self.ai = store, subs, audio, ai
        self.tmp_root, self.run, self.q, self._clock = Path(tmp_root), run, quality, clock
        self._split, self._probe = split, probe

    def _now(self) -> int:
        return int(self._clock() * 1000)

    def transcribe(self, video_id: str, *, duration_s: float | None = None,
                   lang: str | None = None, reference: str | None = None) -> Outcome:
        tried: list[str] = []
        best: Outcome | None = None
        langs = video_langs(lang, self.run.langs)
        for kind in ("human", "auto") if self.subs else ():
            name = SUB_SOURCE[kind]
            try:
                track = self.subs.fetch(video_id, langs, kind)
            except SourceBlocked:
                raise
            except Exception as e:  # noqa: BLE001 — una fuente rota no tumba la cola
                tried.append(f"{name}: {type(e).__name__}: {e}"[:200])
                continue
            if track is None:
                tried.append(f"{name}: no hay")
                continue
            out = self._from_subs(video_id, track, name, duration_s)
            tried.append(f"{name}: {out.status} {' '.join(out.reasons)}".strip())
            if out.status == "ok":
                return self._done(out, tried)
            best = best or out
        if self.audio is not None and self.ai is not None:
            base = lang.split("-")[0] if lang else None   # whisper no admite `en-US`
            out = self._from_asr(video_id, duration_s, base, reference)
            tried.append(f"asr: {out.status} {' '.join(out.reasons)}".strip())
            if out.status == "ok" or best is None:   # si no, el mejor subtítulo (degraded)
                return self._done(out, tried)
        elif best is None:
            tried.append("asr: sin audio o sin motor configurado")
        if best is not None:
            return self._done(best, tried)
        return self._done(self._nothing(video_id, tried), tried)

    @staticmethod
    def _done(out: Outcome, tried: list[str]) -> Outcome:
        out.tried = list(tried)
        return out

    def _nothing(self, video_id: str, tried: list[str]) -> Outcome:
        now = self._now()
        run_id, _ = self.store.open_run(video_id, "ninguna", "ninguna", self.q.version, now)
        self.store.finish(run_id, "fallido", now, reasons=["sin_texto", *tried])
        return Outcome(video_id, "fallido", None, run_id, reasons=["sin_texto"])

    # --- (a)/(b) subtítulos ----------------------------------------------------------
    def _from_subs(self, video_id: str, track: SubtitleTrack, source: str,
                   duration_s: float | None) -> Outcome:
        now = self._now()
        cues, counts = prepare(track.cues, duration_s)
        raws = timeline([Raw(c.start, c.end, c.text) for c in cues], duration_s)
        q = measure_subtitles(raws, counts, duration_s, self.q)
        digest = _sha("\n".join(f"{c.start}|{c.end}|{c.text}" for c in track.cues))
        run_id, _ = self.store.open_run(video_id, source, "youtube", self.q.version, now,
                                        duration_s=duration_s, lang=track.lang)
        segs = [TranscriptSegment(video_id=video_id, seg_id=i, t_ini=r.t0, t_fin=r.t1,
                                  text=r.text, source=source, engine=track.origin,
                                  model=f"{track.kind}:{track.lang or '?'}", weights_sha=digest,
                                  lang=track.lang) for i, r in enumerate(raws)]
        self.store.save_chunk(run_id, 0, 0.0, duration_s or (raws[-1].t1 if raws else 0.0),
                              segs, digest, 0.0, now, video_id)
        return self._finish(run_id, video_id, source, q, now, engine=track.origin,
                            model=f"{track.kind}:{track.lang or '?'}", weights_sha=digest,
                            n=len(segs))

    def _finish(self, run_id: str, video_id: str, source: str, q: Quality, now: int, *,
                n: int, compute_s: float = 0.0, audio_deleted: bool | None = None,
                **info) -> Outcome:
        self.store.finish(run_id, q.status, now, metrics=q.metrics, reasons=list(q.reasons),
                          compute_s=compute_s, audio_deleted=audio_deleted, **info)
        return Outcome(video_id, q.status, source, run_id, q.metrics, list(q.reasons),
                       segments=n, compute_s=compute_s, audio_deleted=audio_deleted)

    # --- (c) ASR local ---------------------------------------------------------------
    def _from_asr(self, video_id: str, duration_s: float | None, lang: str | None,
                  reference: str | None) -> Outcome:
        now = self._now()
        work = self.tmp_root / "".join(ch if ch.isalnum() or ch in "-_" else "_"
                                       for ch in video_id)
        version = f"{self.q.version}/tramo{self.run.chunk_s:g}s"   # reanudar = mismos tramos
        run_id, _ = self.store.open_run(video_id, "asr", self.audio.origin, version,
                                        now, duration_s=duration_s, lang=lang)
        compute, engine, failure, blocked = 0.0, {}, None, False
        try:
            shutil.rmtree(work, ignore_errors=True)
            src = self.audio.prepare(video_id, work)
            duration_s = duration_s or self._probe(src)
            chunks = self._split(src, work, self.run.chunk_s,
                                 timeout_s=self.run.download_timeout_s,
                                 max_bytes=self.run.max_audio_mb * 10 * 1_000_000)
            done = self.store.done_chunks(run_id)
            for i, chunk in enumerate(chunks):
                if i in done:
                    continue
                failure, el, engine = self._chunk(run_id, video_id, i, chunk, duration_s, lang,
                                                  set(done.values()))
                compute += el
                if failure:
                    break
        except SourceBlocked:
            blocked = True   # no es un intento: la corrida queda en_curso para reanudar
            raise
        except Exception as e:  # noqa: BLE001 — se registra como fallo, no se propaga
            failure = f"{type(e).__name__}: {e}"[:300]
        finally:
            shutil.rmtree(work, ignore_errors=True)
            deleted = not work.exists()
            if failure and not blocked:
                abandon = "pesos distintos" in failure   # otra corrida, no se reanuda esta
                self.store.finish(run_id, "fallido", self._now(), reasons=[failure],
                                  compute_s=self.store.chunk_compute(run_id),
                                  audio_deleted=deleted, duration_s=duration_s,
                                  metrics={"abandoned": True} if abandon else {}, **engine)
        if failure:
            return Outcome(video_id, "fallido", "asr", run_id, reasons=[failure],
                           compute_s=compute, audio_deleted=deleted)
        rows = self.store.segments(run_id)
        raws = [Raw(r["t_ini"], r["t_fin"], r["text"], r["quality"], r["no_speech"])
                for r in rows]
        q = measure_asr(raws, duration_s, reference, self.q)
        if not engine and rows:
            engine = {"engine": rows[0]["engine"], "model": rows[0]["model"],
                      "weights_sha": rows[0]["weights_sha"]}
        return self._finish(run_id, video_id, "asr", q, self._now(), n=len(rows),
                            compute_s=self.store.chunk_compute(run_id),
                            audio_deleted=deleted, duration_s=duration_s,
                            **engine)

    def _chunk(self, run_id: str, video_id: str, i: int, chunk: Path,
               duration_s: float | None, lang: str | None,
               done_shas: set[str]) -> tuple[str | None, float, dict]:
        t0 = i * self.run.chunk_s
        end = t0 + self.run.chunk_s if duration_s is None else min(duration_s,
                                                                   t0 + self.run.chunk_s)
        r = self.ai.asr.transcribe(chunk, language=lang, caller=CALLER)
        p = r.provenance
        engine = {"engine": p.engine_id, "model": p.model, "weights_sha": p.weights_sha}
        if not r.ok:
            return f"asr tramo {i}: {r.outcome} {r.reason}"[:300], p.elapsed_s, engine
        if done_shas and done_shas != {p.weights_sha}:
            return (f"asr tramo {i}: pesos distintos a los de los tramos ya hechos",
                    p.elapsed_s, engine)
        raws = timeline(shift([Raw(s.t_start, s.t_end, s.text, s.confidence, s.no_speech)
                               for s in r.data], t0), end)
        raws = [x for x in raws if x.t0 >= t0]
        segs = [TranscriptSegment(video_id=video_id, seg_id=i * 10_000 + j, t_ini=x.t0,
                                  t_fin=x.t1, text=x.text, source="asr", engine=p.engine_id,
                                  model=p.model, weights_sha=p.weights_sha or "", lang=lang,
                                  quality=x.confidence, no_speech=x.no_speech, chunk=i)
                for j, x in enumerate(raws)]
        self.store.save_chunk(run_id, i, t0, end, segs, p.weights_sha or "", p.elapsed_s,
                              self._now(), video_id)
        return None, p.elapsed_s, engine
