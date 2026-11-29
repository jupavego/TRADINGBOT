"""Calidad MEDIDA de una transcripción (T65, puro). Nada se supone: si no se puede medir, no
pasa (`calidad_no_medida`), y un video que no pasa queda `degraded` y T67 lo excluye.

- ASR: confianza por segmento del motor (media ponderada por duración, proporción dudosa,
  alucinaciones = silencio probable con confianza baja), repeticiones en bucle, cobertura y, si
  hay transcripción corregida a mano, el WER contra ella.
- Subtítulos: proporción de tramos vacíos, repetidos y con desfase, y cobertura.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from eim.library.bm25 import words
from eim.video.transcript.normalize import Raw
from eim.video.transcript.params import DEFAULT_QUALITY, QualityParams
from eim.video.transcript.subtitles import SubCounts


@dataclass(frozen=True)
class Quality:
    status: str                      # ok | degraded
    metrics: dict = field(default_factory=dict)
    reasons: tuple[str, ...] = ()


def wer(reference: str, hypothesis: str) -> float | None:
    """Tasa de error por palabra (sustituciones + borrados + inserciones) / palabras de la
    referencia, sin tildes ni signos. `None` si la referencia está vacía."""
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        return None
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1] / len(ref)


def repeats(texts: list[str]) -> int:
    """Tramos (≥ 3 palabras) cuyo texto ya salió en alguno de los 3 anteriores: bucle del ASR o
    subtítulo duplicado."""
    seen = [words(t) for t in texts]
    return sum(1 for i, w in enumerate(seen)
               if len(w) >= 3 and any(w == p for p in seen[max(0, i - 3):i]))


def _dur(r: Raw) -> float:
    return max(0.0, r.t1 - r.t0)


def _coverage(segs: list[Raw], duration_s: float | None) -> float | None:
    if not duration_s:
        return None
    return min(1.0, sum(_dur(r) for r in segs) / duration_s)


def measure_asr(segs: list[Raw], duration_s: float | None, reference: str | None = None,
                p: QualityParams = DEFAULT_QUALITY) -> Quality:
    total = sum(_dur(r) for r in segs)
    rated = [r for r in segs if r.confidence is not None]
    wtot = sum(_dur(r) for r in rated) or 0.0

    def share(pred) -> float | None:
        if not rated or wtot <= 0:
            return None
        return sum(_dur(r) for r in rated if pred(r)) / wtot

    m: dict = {
        "segments": len(segs), "speech_s": round(total, 2),
        "coverage": _coverage(segs, duration_s),
        "mean_conf": (sum(r.confidence * _dur(r) for r in rated) / wtot) if wtot else None,
        "low_conf_share": share(lambda r: r.confidence < p.low_conf),
        "hallucination_share": share(lambda r: r.confidence < p.low_conf
                                     and (r.no_speech or 0.0) > p.no_speech),
        "dup_share": repeats([r.text for r in segs]) / len(segs) if segs else None,
        "wer": wer(reference, " ".join(r.text for r in segs)) if reference else None,
        "wer_reference": bool(reference), "params": p.version,
    }
    why: list[str] = []
    if not segs:
        why.append("sin_texto")
    elif m["mean_conf"] is None and m["wer"] is None:
        why.append("calidad_no_medida")
    if m["mean_conf"] is not None and m["mean_conf"] < p.min_mean_conf:
        why.append("confianza_baja")
    if (m["low_conf_share"] or 0.0) > p.max_low_conf_share:
        why.append("muchos_segmentos_dudosos")
    if (m["hallucination_share"] or 0.0) > p.max_hallucination_share:
        why.append("alucinaciones")
    if (m["dup_share"] or 0.0) > p.max_dup_share:
        why.append("repeticiones")
    if m["coverage"] is not None and segs and m["coverage"] < p.min_coverage:
        why.append("cobertura_baja")
    if m["wer"] is not None and m["wer"] > p.max_wer:
        why.append("wer_alto")
    return Quality("degraded" if why else "ok", m, tuple(why))


def measure_subtitles(segs: list[Raw], counts: SubCounts, duration_s: float | None,
                      p: QualityParams = DEFAULT_QUALITY) -> Quality:
    raw = max(1, counts.raw)
    m: dict = {
        "segments": len(segs), "raw_cues": counts.raw,
        "empty_share": counts.empty / raw, "dup_share": counts.dup / max(1, counts.kept),
        "desync_share": counts.desync / raw, "coverage": _coverage(segs, duration_s),
        "params": p.version,
    }
    why: list[str] = []
    if not segs:
        why.append("sin_texto")
    if m["empty_share"] > p.max_empty_share:
        why.append("muchos_vacios")
    if m["dup_share"] > p.max_dup_share:
        why.append("repeticiones")
    if m["desync_share"] > p.max_desync_share:
        why.append("desfase")
    if m["coverage"] is not None and segs and m["coverage"] < p.min_coverage:
        why.append("cobertura_baja")
    return Quality("degraded" if why else "ok", m, tuple(why))
