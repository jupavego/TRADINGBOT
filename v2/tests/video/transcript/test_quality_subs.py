"""T65: subtítulos (rodar del formato), calidad medida, WER, tiempos y enlaces."""

from __future__ import annotations

import random

from eim.video.transcript.normalize import Raw, timeline
from eim.video.transcript.quality import measure_asr, measure_subtitles, wer
from eim.video.transcript.search import find, link
from eim.video.transcript.subtitles import parse_timed_text, prepare
from tests.video.transcript.helpers import FIX


def _subs(name: str, duration: float):
    cues, counts = prepare(parse_timed_text((FIX / name).read_text("utf-8")), duration)
    raws = timeline([Raw(c.start, c.end, c.text) for c in cues], duration)
    return raws, counts


def test_vtt_humano_limpio_y_ok():
    raws, counts = _subs("human.vtt", 12.0)
    assert [r.text for r in raws][1] == "El soporte está en 64.000 dólares."
    assert counts.raw == 4 and counts.empty == 0 and counts.desync == 0
    assert measure_subtitles(raws, counts, 12.0).status == "ok"


def test_automaticos_que_ruedan_se_pliegan():
    raws, counts = _subs("auto.vtt", 8.0)
    assert [r.text for r in raws] == ["hola a todos", "hoy hablamos de bitcoin",
                                      "el soporte está en 64.000"]
    assert counts.dup == 0 and counts.empty == 0
    q = measure_subtitles(raws, counts, 8.0)
    assert q.status == "ok", q.reasons


def test_subtitulos_malos_quedan_degraded_con_motivo():
    raws, counts = _subs("bad.srt", 10.0)
    q = measure_subtitles(raws, counts, 10.0)
    assert q.status == "degraded"
    assert {"muchos_vacios", "desfase", "repeticiones"} <= set(q.reasons)
    assert all(r.t1 <= 10.0 for r in raws)


def test_wer():
    assert wer("el soporte está en 64000", "el soporte esta en 64000") == 0.0
    assert wer("uno dos tres cuatro", "uno tres cuatro cinco") == 0.5
    assert wer("", "algo") is None


def test_ruido_no_pasa_por_bueno():
    """Datos sin señal: un ASR de confianza baja y silencio probable (alucinación) o en bucle
    no sale `ok` (la nulidad del umbral de calidad, T216)."""
    rng = random.Random(7)
    for _ in range(50):
        noise = [Raw(i * 5.0, i * 5.0 + 4, f"palabra{rng.randint(0, 9)} gracias por ver",
                     rng.uniform(0.05, 0.35), rng.uniform(0.6, 1.0)) for i in range(40)]
        assert measure_asr(noise, 200.0).status == "degraded"
    loop = [Raw(i * 5.0, i * 5.0 + 4, "suscríbete al canal ahora", 0.9, 0.0) for i in range(40)]
    assert "repeticiones" in measure_asr(loop, 200.0).reasons


def test_wer_con_referencia_decide():
    hyp = [Raw(0, 5, "el soporte está en sesenta mil", 0.9, 0.0)]
    q = measure_asr(hyp, 10.0, reference="la resistencia quedó en setenta y dos mil")
    assert q.status == "degraded" and "wer_alto" in q.reasons and q.metrics["wer"] > 0.3


def test_timeline_aleatoria_monotona():
    rng = random.Random(3)
    for _ in range(100):
        items = [Raw(rng.uniform(-5, 120), rng.uniform(-5, 130), rng.choice(["a b", "", "c"]))
                 for _ in range(30)]
        out = timeline(items, 100.0)
        assert all(0 <= r.t0 <= r.t1 <= 100.0 and r.text for r in out)
        assert all(a.t0 <= b.t0 and a.t1 <= b.t0 for a, b in zip(out, out[1:], strict=False))


def test_enlace_al_segundo():
    assert link("dQw4w9WgXcQ", 83.9) == "https://youtu.be/dQw4w9WgXcQ?t=83"
    assert link("local-0123456789ab", 10) is None


def test_busqueda_devuelve_segmento_con_enlace():
    rows = [{"video_id": "dQw4w9WgXcQ", "seg_id": i, "t_ini": i * 10.0, "t_fin": i * 10 + 9.0,
             "text": t, "source": "asr"} for i, t in enumerate(
                 ["hola a todos", "el soporte de bitcoin está en 64.000", "gracias"])]
    hits = find(rows, "soporte bitcoin")
    assert hits[0].seg_id == 1 and hits[0].link == "https://youtu.be/dQw4w9WgXcQ?t=10"
