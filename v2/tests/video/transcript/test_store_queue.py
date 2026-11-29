"""T65: almacén point-in-time sin duplicados, cola con reintentos, freno y derechos."""

from __future__ import annotations

from eim.core.video import TranscriptSegment
from eim.data.video.catalog import VideoCatalog
from eim.data.video.isolated import SourceBlocked
from eim.data.video.transcribe import Outcome
from eim.data.video.transcribe_queue import process_queue
from eim.data.video.transcripts import TranscriptStore, transcripts_path
from eim.video.models import VideoMeta
from eim.video.transcript.params import RunParams

CH = "UCtestAAAAAAAAAAAAAAAAAA"
T0 = 1_795_000_000_000


def _seg(vid: str, i: int, text: str = "hola") -> TranscriptSegment:
    return TranscriptSegment(video_id=vid, seg_id=i, t_ini=i * 5.0, t_fin=i * 5 + 4.0, text=text,
                             source="asr", engine="fake", model="m", weights_sha="sha",
                             quality=0.9)


def test_guardar_dos_veces_no_duplica_y_es_point_in_time(tmp_path):
    st = TranscriptStore(tmp_path / "t.duckdb")
    run, resumed = st.open_run("v1", "asr", "archivo", "t65-v1", T0)
    assert not resumed
    assert st.save_chunk(run, 0, 0, 10, [_seg("v1", 0), _seg("v1", 1)], "sha", 1, T0, "v1") == 2
    assert st.save_chunk(run, 0, 0, 10, [_seg("v1", 0), _seg("v1", 1)], "sha", 1, T0, "v1") == 0
    st.finish(run, "ok", T0 + 1000)
    assert st.search_rows(asof=T0 + 500) == []            # aún no existía terminada
    assert len(st.search_rows(asof=T0 + 1000)) == 2
    run2, _ = st.open_run("v1", "asr", "archivo", "t65-v1", T0 + 2000)
    assert run2 != run                                     # terminó bien: corrida nueva
    st.save_chunk(run2, 0, 0, 10, [_seg("v1", 0, "otra")], "sha", 1, T0 + 2000, "v1")
    st.finish(run2, "degraded", T0 + 3000)
    assert st.current("v1")["run_id"] == run               # la buena sigue vigente
    assert len(st.search_rows(include_degraded=True)) == 2


def test_las_transcripciones_no_viajan():
    """Política de derechos: solo en data/video, fuera de las copias y de la mezcla T61."""
    from eim.data import backup_dbs

    p = transcripts_path("data")
    assert p.parts[:2] == ("data", "video") and p.name == "transcripts.duckdb"
    assert p.name not in {backup_dbs.DB_NAME, backup_dbs.PAPER, backup_dbs.LEADERS,
                          backup_dbs.OBS_NAME}


class _Tr:
    """Transcriptor simulado que registra una corrida por llamada."""

    def __init__(self, st: TranscriptStore, script: list, clock) -> None:
        self.st, self.script, self.clock, self.calls = st, list(script), clock, []

    def transcribe(self, vid, *, duration_s=None, lang=None):
        self.calls.append(vid)
        item = self.script.pop(0) if self.script else "ok"
        if isinstance(item, Exception):
            raise item
        now = int(self.clock() * 1000)
        run, _ = self.st.open_run(vid, "asr", "youtube", "t65-v1", now)
        self.st.finish(run, item, now, reasons=[] if item == "ok" else ["motor caído"])
        return Outcome(vid, item, "asr", run, reasons=[] if item == "ok" else ["motor caído"])


def _setup(tmp_path, n=2, channel=CH):
    cat = VideoCatalog(":memory:")
    metas = [VideoMeta(video_id=f"vid{i:08d}", channel_id=channel, title=f"v{i}",
                       published_at=T0, duration_s=600, language="es", source="youtube_api")
             for i in range(n)]
    cat.record_videos(metas, T0, "v2", "h")
    for i, m in enumerate(metas):
        cat.queue_put(m.video_id, "pendiente", [], 1.0 - i / 10, {}, 100, "vivo", "d", T0,
                      "v2", "h")
    return cat, TranscriptStore(tmp_path / "t.duckdb")


def test_cola_reintenta_con_retroceso_y_luego_fallido(tmp_path):
    cat, st = _setup(tmp_path, n=1)
    t = [T0 / 1000]
    clock = lambda: t[0]  # noqa: E731
    tr = _Tr(st, ["fallido", "fallido", "fallido"], clock)
    p = RunParams(max_attempts=3, backoff_s=100)
    kw = dict(allowed_channels={CH}, p=p, clock=clock, sleep=lambda s: None)
    r1 = process_queue(cat, st, tr, **kw)
    assert r1.retry == ["vid00000000"] and cat.queue_get("vid00000000")["state"] == "pendiente"
    r2 = process_queue(cat, st, tr, **kw)                 # dentro del retroceso: no se toca
    assert tr.calls == ["vid00000000"] and "retroceso" in r2.skipped[0]
    t[0] += 101
    process_queue(cat, st, tr, **kw)
    t[0] += 201                                            # el retroceso se duplica
    r4 = process_queue(cat, st, tr, **kw)
    assert len(tr.calls) == 3 and r4.failed == ["vid00000000"]
    q = cat.queue_get("vid00000000")
    assert q["state"] == "fallido" and "3 intentos fallidos" in q["reasons"][0]


def test_bloqueo_frena_la_pasada_y_avisa(tmp_path):
    cat, st = _setup(tmp_path, n=2)
    sent = []
    tr = _Tr(st, [SourceBlocked("IpBlocked")], lambda: T0 / 1000)
    r = process_queue(cat, st, tr, allowed_channels={CH}, clock=lambda: T0 / 1000,
                      sleep=lambda s: None, alert=lambda title, d: sent.append(title))
    assert r.blocked and tr.calls == ["vid00000000"] and sent
    assert cat.queue_get("vid00000000")["state"] == "pendiente"
    assert cat.queue_get("vid00000001")["state"] == "pendiente"   # no se intentó


def test_un_fallo_no_bloquea_y_canal_ajeno_se_omite(tmp_path):
    cat, st = _setup(tmp_path, n=2)
    tr = _Tr(st, [RuntimeError("inesperado"), "ok"], lambda: T0 / 1000)
    pauses = []
    r = process_queue(cat, st, tr, allowed_channels={CH}, clock=lambda: T0 / 1000,
                      sleep=pauses.append, pace_s=60)
    assert r.done == ["vid00000001"] and r.retry == ["vid00000000"] and pauses == [60]
    assert cat.queue_get("vid00000001")["state"] == "hecho"
    cat2, st2 = _setup(tmp_path / "b", n=1, channel="UCotroAAAAAAAAAAAAAAAAAA")
    r2 = process_queue(cat2, st2, _Tr(st2, [], lambda: 0), allowed_channels={CH})
    assert "fuera de la lista" in r2.skipped[0]


def test_whisper_da_confianza_medida(monkeypatch):
    from types import SimpleNamespace

    from eim.localai.backends import whisper

    b = whisper.WhisperBackend.__new__(whisper.WhisperBackend)
    b.params = {"beam_size": 5}
    segs = [SimpleNamespace(start=0.0, end=2.0, text=" hola ", avg_logprob=-0.2,
                            no_speech_prob=0.01),
            SimpleNamespace(start=2.0, end=3.0, text="x", avg_logprob=float("nan"),
                            no_speech_prob=None)]
    b._m = SimpleNamespace(transcribe=lambda *a, **k: (iter(segs), None))
    out = b.transcribe(None, "es", 10)
    assert abs(out[0].confidence - 0.8187) < 1e-3 and out[0].no_speech == 0.01
    assert out[1].confidence is None and out[1].no_speech is None


def test_video_a_medias_tras_un_corte_vuelve_a_la_cola(tmp_path):
    cat, st = _setup(tmp_path, n=1)
    cat.queue_transition("vid00000000", "en_curso", T0)
    tr = _Tr(st, ["ok"], lambda: T0 / 1000)
    r = process_queue(cat, st, tr, allowed_channels={CH}, clock=lambda: T0 / 1000,
                      sleep=lambda s: None)
    assert r.done == ["vid00000000"] and cat.queue_get("vid00000000")["state"] == "hecho"


def test_base_nueva_legible_por_duckdb_15(tmp_path, monkeypatch):
    """La escribe el entorno de motores (DuckDB 2.x) y la lee el principal (1.5)."""
    import duckdb

    from eim.data import duck

    seen = {}
    real = duckdb.connect
    monkeypatch.setattr(duckdb, "connect", lambda p, **kw: seen.update(kw) or real(p, **kw))
    TranscriptStore(tmp_path / "t.duckdb").close()
    assert seen["config"] == {"storage_compatibility_version": duck.STORAGE_COMPAT}
