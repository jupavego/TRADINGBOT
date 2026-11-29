"""La cola de T64 → transcripción (T65, I/O): fuentes de subtítulos, reintentos y freno.

- `YouTubeSubtitles`: `youtube-transcript-api` (aceptado el 2026-11-20 como acceso no oficial),
  sin cookies, sin proxies; un bloqueo o una puerta (edad, «no eres un bot», 429) se convierte en
  `SourceBlocked`. Se importa solo al usarse (extra opcional).
- `FileSubtitles`: subtítulos que aporta el usuario junto a un archivo local.
- `process_queue`: toma los `pendiente` de la cola (solo canales de la lista de T64), con ritmo
  bajo entre videos, reintento con retroceso exponencial y, al agotar los intentos, `fallido`
  con motivo. Un fallo no bloquea la cola. Si YouTube bloquea: el video vuelve a `pendiente`, la
  pasada se FRENA y se avisa (registro + aviso de Windows): nunca se intenta sortear.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from eim.data.video.catalog import VideoCatalog
from eim.data.video.isolated import SourceBlocked
from eim.data.video.transcribe import SubtitleTrack, Transcriber
from eim.data.video.transcripts import TranscriptStore
from eim.video.transcript.params import DEFAULT_RUN, VERSION, RunParams
from eim.video.transcript.subtitles import from_items, parse_timed_text

_BLOCK_NAMES = {"RequestBlocked", "IpBlocked", "TooManyRequests", "AgeRestricted",
                "PoTokenRequired", "YouTubeRequestFailed", "FailedToCreateConsentCookie"}
_ABSENT_NAMES = {"TranscriptsDisabled", "NoTranscriptFound", "NoTranscriptAvailable",
                 "VideoUnavailable", "VideoUnplayable", "InvalidVideoId"}


class YouTubeSubtitles:
    name = "youtube-transcript-api"

    def __init__(self, api_factory: Callable[[], object] | None = None,
                 version: str = "?") -> None:
        self._factory, self.version = api_factory, version
        self._api = None

    def _get(self):
        if self._api is None:
            if self._factory is None:
                from importlib.metadata import version

                from youtube_transcript_api import YouTubeTranscriptApi  # extra opcional

                self._factory, self.version = (YouTubeTranscriptApi,
                                               version("youtube-transcript-api"))
            self._api = self._factory()
        return self._api

    def fetch(self, video_id: str, langs: Sequence[str], kind: str) -> SubtitleTrack | None:
        try:
            tl = self._get().list(video_id)
            find = (tl.find_manually_created_transcript if kind == "human"
                    else tl.find_generated_transcript)
            t = find(list(langs))
            items = t.fetch()
            raw = items.to_raw_data() if hasattr(items, "to_raw_data") else list(items)
        except Exception as e:  # noqa: BLE001 — se traduce por nombre (la API cambia a menudo)
            name = type(e).__name__
            if name in _BLOCK_NAMES:
                raise SourceBlocked(f"{name}: {str(e)[:200]}") from e
            if name in _ABSENT_NAMES:
                return None
            raise
        return SubtitleTrack(kind, getattr(t, "language_code", None),
                             from_items([x if isinstance(x, dict) else dict(x) for x in raw]),
                             f"{self.name} {self.version}")


@dataclass(frozen=True)
class FileSubtitles:
    """Un .vtt/.srt aportado (con su tipo declarado por quien lo aporta)."""

    path: Path
    kind: str = "human"
    lang: str | None = None
    name: str = "archivo"

    def fetch(self, video_id: str, langs: Sequence[str], kind: str) -> SubtitleTrack | None:
        if kind != self.kind:
            return None
        text = Path(self.path).read_text(encoding="utf-8", errors="replace")
        return SubtitleTrack(kind, self.lang, parse_timed_text(text),
                             f"archivo:{Path(self.path).name}")


@dataclass
class QueuePass:
    done: list[str] = field(default_factory=list)
    degraded: list[str] = field(default_factory=list)
    retry: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    blocked: str | None = None


def _wait_s(n_failures: int, p: RunParams) -> float:
    return p.backoff_s * 2 ** max(0, n_failures - 1)


def process_queue(cat: VideoCatalog, store: TranscriptStore, tr: Transcriber, *,
                  allowed_channels: set[str], max_videos: int = 5,
                  pace_s: float = 60.0, p: RunParams = DEFAULT_RUN,
                  clock: Callable[[], float] = time.time,
                  sleep: Callable[[float], None] = time.sleep,
                  alert: Callable[[str, str], None] | None = None) -> QueuePass:
    res = QueuePass()
    now = lambda: int(clock() * 1000)  # noqa: E731
    taken = 0
    for q in cat.queue_rows(state="en_curso"):   # un corte dejó el video a medias: se reanuda
        cat.queue_transition(q["video_id"], "pendiente", now(), "reanudar tras un corte")
    for q in cat.queue_rows(state="pendiente"):
        if taken >= max_videos:
            break
        vid = q["video_id"]
        meta = (cat.versions(vid) or [{}])[-1]
        if meta.get("channel_id") not in allowed_channels:
            res.skipped.append(f"{vid}: canal fuera de la lista")
            continue
        n, last, why = store.failures(vid)
        if n >= p.max_attempts:
            cat.queue_transition(vid, "fallido", now(), f"{n} intentos fallidos: {why}"[:300])
            res.failed.append(vid)
            continue
        if last is not None and now() - last < _wait_s(n, p) * 1000:
            res.skipped.append(f"{vid}: en retroceso tras {n} fallo(s)")
            continue
        if taken:
            sleep(pace_s)   # ritmo bajo entre videos (postura de YouTube)
        taken += 1
        cat.queue_transition(vid, "en_curso", now())
        try:
            out = tr.transcribe(vid, duration_s=meta.get("duration_s"),
                                lang=meta.get("language"))
        except SourceBlocked as e:
            cat.queue_transition(vid, "pendiente", now(), f"bloqueo de YouTube: {e}"[:300])
            res.blocked = f"{vid}: {e}"
            if alert:
                alert("YouTube bloqueó la transcripción", f"{vid}: {e}"[:300])
            break
        except Exception as e:  # noqa: BLE001 — último recurso: el servicio sigue
            out = None
            why = f"{type(e).__name__}: {e}"[:300]
            run, _ = store.open_run(vid, "error", "cola", VERSION, now())
            store.finish(run, "fallido", now(), reasons=[why])   # cuenta como intento
        if out is not None and out.status in ("ok", "degraded"):
            note = "ok" if out.status == "ok" else "degraded: " + ", ".join(out.reasons)
            cat.queue_transition(vid, "hecho", now(), f"{out.source} {note}"[:300])
            (res.done if out.status == "ok" else res.degraded).append(vid)
            continue
        n, _, why2 = store.failures(vid)
        why = why2 or (why if out is None else "; ".join(out.reasons))
        if n >= p.max_attempts:
            cat.queue_transition(vid, "fallido", now(), f"{n} intentos fallidos: {why}"[:300])
            res.failed.append(vid)
        else:
            cat.queue_transition(vid, "pendiente", now(), f"reintento {n}/{p.max_attempts}: "
                                 f"{why}"[:300])
            res.retry.append(vid)
    return res


def alert_sink(data_dir: Path) -> Callable[[str, str], None]:
    """Aviso por el canal de T31: registro JSONL en `data/video/logs` + aviso de Windows."""
    from eim.operation.alerts import CRITICAL, Alert
    from eim.operation.notify import JsonLog, WindowsToast

    log, toast = JsonLog(Path(data_dir) / "video" / "logs"), WindowsToast()

    def send(title: str, detail: str) -> None:
        a = Alert(int(time.time() * 1000), "video_bloqueo", CRITICAL, title, detail,
                  key="video:youtube_bloqueo")
        log.alert_sink(a)
        try:
            toast(a)
        except Exception:  # noqa: BLE001, S110 — el registro ya quedó
            pass

    return send
