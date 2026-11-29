"""Órdenes de transcripción (T65) de `python -m eim.video`:

    transcribe --file ARCHIVO [--video-id ID] [--lang es] [--subs F.vtt --subs-kind auto]
               [--reference REF.txt] [--set EIM_LOCALAI_ASR=faster-whisper …]
        archivo local que aporta el usuario: se extrae solo el audio (temporal, se borra)
    transcribe --video-id ID       video del catálogo (canal de la lista de T64): subtítulos de
                                   YouTube y, si faltan o son malos, audio con yt-dlp aislado
    transcribe-queue [--max 5] [--pace-s 60]   la cola de T64, con ritmo bajo y reintentos
    find "consulta" [--video ID] [-k 10] [--degraded]   segmentos con enlace al segundo
    transcript VIDEO_ID [--segments 20]        corridas, calidad medida y primeros segmentos

Pesado (ASR): por la cola de trabajos, con el Python de `EIM_LOCALAI_DIR`. El texto completo
vive solo en `data/video/transcripts.duckdb` (no git, no T61, no copias).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from eim.data.video.transcripts import TranscriptStore, transcripts_path
from eim.video.transcript.search import clock, find


def _env(sets: list[str] | None) -> dict[str, str]:
    env = dict(os.environ)
    for kv in sets or []:
        k, _, v = kv.partition("=")
        if not k.startswith("EIM_LOCALAI_") or not _:
            raise SystemExit(f"--set solo admite EIM_LOCALAI_*=valor (recibido {kv!r})")
        env[k] = v
    return env


def _local_id(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return "local-" + h.hexdigest()[:12]


def add_parsers(sub) -> None:
    t = sub.add_parser("transcribe")
    t.add_argument("--file", type=Path)
    t.add_argument("--video-id")
    t.add_argument("--lang")
    t.add_argument("--duration", type=float)
    t.add_argument("--subs", type=Path)
    t.add_argument("--subs-kind", choices=("human", "auto"), default="human")
    t.add_argument("--subs-lang")
    t.add_argument("--reference", type=Path)
    t.add_argument("--set", action="append", dest="sets")
    q = sub.add_parser("transcribe-queue")
    q.add_argument("--max", type=int, default=5)
    q.add_argument("--pace-s", type=float, default=60.0)
    q.add_argument("--set", action="append", dest="sets")
    f = sub.add_parser("find")
    f.add_argument("query")
    f.add_argument("--video")
    f.add_argument("-k", type=int, default=10)
    f.add_argument("--degraded", action="store_true")
    s = sub.add_parser("transcript")
    s.add_argument("video_id")
    s.add_argument("--segments", type=int, default=20)


def _print_outcome(o) -> None:
    print(f"{o.video_id}: {o.status} · fuente {o.source or '—'} · {o.segments} segmentos · "
          f"cómputo {o.compute_s:.0f} s · audio borrado: {o.audio_deleted}")
    for line in o.tried:
        print(f"  probado → {line}")
    if o.reasons:
        print(f"  motivos: {', '.join(o.reasons)}")
    if o.metrics:
        print("  calidad: " + json.dumps(o.metrics, ensure_ascii=False, default=str))


def _ai(sets):
    from eim.localai.facade import LocalAI

    return LocalAI.from_env(_env(sets))


def cmd_transcribe(a) -> int:
    from eim.data.video.transcribe import LocalFile, Transcriber, YouTubeAudio
    from eim.data.video.transcribe_queue import FileSubtitles, YouTubeSubtitles

    data = Path(a.data_dir)
    if a.file is None and not a.video_id:
        raise SystemExit("hace falta --file (archivo aportado) o --video-id (del catálogo)")
    if a.file is None:
        _require_listed(data, a)
    vid = a.video_id or _local_id(a.file)
    subs = (FileSubtitles(a.subs, a.subs_kind, a.subs_lang) if a.subs
            else None if a.file else YouTubeSubtitles())
    audio = LocalFile(a.file) if a.file else YouTubeAudio()
    ref = a.reference.read_text(encoding="utf-8") if a.reference else None
    store = TranscriptStore(transcripts_path(data))
    ai = _ai(a.sets)
    try:
        t0 = time.time()
        out = Transcriber(store, subs=subs, audio=audio, ai=ai,
                          tmp_root=data / "video" / "tmp").transcribe(
            vid, duration_s=a.duration, lang=a.lang, reference=ref)
        _print_outcome(out)
        print(f"  tiempo real: {time.time() - t0:.0f} s")
    finally:
        ai.close()
        store.close()
    return 0 if out.status == "ok" else 2 if out.status == "degraded" else 1


def _require_listed(data: Path, a) -> None:
    from eim.data.video.catalog import VideoCatalog
    from eim.data.video.pipeline import catalog_path
    from eim.video import watchlist as W

    wl = W.load(a.watchlist)
    cat = VideoCatalog(catalog_path(data))
    try:
        vers = cat.versions(a.video_id)
    finally:
        cat.close()
    if not vers or wl.channel(vers[-1]["channel_id"]) is None:
        raise SystemExit("solo videos del catálogo de canales de la lista de T64 "
                         "(postura de YouTube); para otro material usa --file")
    if a.duration is None:
        a.duration = vers[-1]["duration_s"]
    a.lang = a.lang or vers[-1]["language"]


def cmd_queue(a) -> int:
    from eim.data.video.catalog import VideoCatalog
    from eim.data.video.pipeline import catalog_path
    from eim.data.video.transcribe import Transcriber, YouTubeAudio
    from eim.data.video.transcribe_queue import YouTubeSubtitles, alert_sink, process_queue
    from eim.video import watchlist as W

    data = Path(a.data_dir)
    wl = W.load(a.watchlist)
    store, cat, ai = TranscriptStore(transcripts_path(data)), VideoCatalog(catalog_path(data)), \
        _ai(a.sets)
    try:
        tr = Transcriber(store, subs=YouTubeSubtitles(), audio=YouTubeAudio(), ai=ai,
                         tmp_root=data / "video" / "tmp")
        res = process_queue(cat, store, tr, allowed_channels={c.channel_id for c in wl.channels},
                            max_videos=a.max, pace_s=a.pace_s, alert=alert_sink(data))
    finally:
        ai.close()
        cat.close()
        store.close()
    print(f"hechos {len(res.done)} · degraded {len(res.degraded)} · a reintentar "
          f"{len(res.retry)} · fallidos {len(res.failed)} · omitidos {len(res.skipped)}")
    for line in res.skipped:
        print(f"  omitido: {line}")
    if res.blocked:
        print(f"FRENADO: YouTube bloqueó ({res.blocked}); aviso enviado, no se reintenta hoy")
        return 3
    return 0


def cmd_find(a) -> int:
    store = TranscriptStore(transcripts_path(a.data_dir))
    try:
        rows = store.search_rows(video_id=a.video, include_degraded=a.degraded)
    finally:
        store.close()
    if not rows:
        print("Sin transcripciones" + (" usables (prueba --degraded)" if not a.degraded else ""))
        return 1
    for h in find(rows, a.query, a.k):
        where = h.link or f"{h.video_id} @ {clock(h.t_ini)}"
        flag = "" if h.status == "ok" else f" [{h.status}]"
        print(f"{h.score:6.2f}  {clock(h.t_ini)}–{clock(h.t_fin)}  {where}{flag}\n        "
              f"{h.text}")
    return 0


def cmd_transcript(a) -> int:
    store = TranscriptStore(transcripts_path(a.data_dir))
    try:
        runs = store.runs(a.video_id)
        cur = store.current(a.video_id)
        segs = store.segments(cur["run_id"]) if cur else []
    finally:
        store.close()
    if not runs:
        print("Sin transcripciones de ese video.")
        return 1
    for r in runs:
        print(f"{r['run_id']}  {r['status']:<9} {r['source']:<19} {r['engine'] or '—'} "
              f"{r['model'] or ''}  cómputo {r['compute_s'] or 0:.0f} s  audio borrado: "
              f"{r['audio_deleted']}  {', '.join(r['reasons'])}")
        if r["metrics"]:
            print("    " + json.dumps(r["metrics"], ensure_ascii=False, default=str))
    print(f"vigente: {cur['run_id'] if cur else '—'} · {len(segs)} segmentos")
    for s in segs[: a.segments]:
        q = f" conf {s['quality']:.2f}" if s["quality"] is not None else ""
        print(f"  {clock(s['t_ini'])}–{clock(s['t_fin'])}{q}  {s['text']}")
    return 0


COMMANDS = {"transcribe": cmd_transcribe, "transcribe-queue": cmd_queue, "find": cmd_find,
            "transcript": cmd_transcript}
