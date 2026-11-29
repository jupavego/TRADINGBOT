"""Umbrales de calidad de T65, fijados ANTES de medir y versionados (cambiar = versión nueva).

Por qué estas cifras:
- `low_conf` = e^-1 ≈ 0,37: es el `log_prob_threshold = -1.0` con que el propio faster-whisper
  considera fallida una decodificación; un segmento por debajo es dudoso.
- `no_speech` = 0,6: el `no_speech_threshold` por defecto de whisper. Un segmento con
  probabilidad de silencio alta **y** confianza baja es la firma de una alucinación.
- Los topes de proporción (25 % dudosos, 10 % alucinaciones, 20 % vacíos, 30 % repetidos, 5 %
  con desfase, cobertura ≥ 25 % de la duración) son deliberadamente holgados: un video que no
  los cumple no es «algo peor», es inservible para citar un segundo (T67).
- `max_wer` = 0,30: con la muestra corregida a mano; T62 midió el WER de `small` sobre voz
  sintética, así que el umbral se revisa cuando exista la muestra real (BACKLOG T62 (12)–(13)).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

VERSION = "t65-v1"


@dataclass(frozen=True)
class QualityParams:
    version: str = VERSION
    low_conf: float = 0.3679          # e^-1: log_prob_threshold de whisper
    no_speech: float = 0.6            # no_speech_threshold de whisper
    min_mean_conf: float = 0.5        # confianza media ponderada por duración (ASR)
    max_low_conf_share: float = 0.25  # proporción (por duración) de segmentos dudosos
    max_hallucination_share: float = 0.10
    max_empty_share: float = 0.20     # subtítulos: cues vacías o solo anotaciones
    max_dup_share: float = 0.30       # repetidos consecutivos (subtítulos o bucle del ASR)
    max_desync_share: float = 0.05    # fuera de orden, fin < inicio o fuera de la duración
    min_coverage: float = 0.25        # segundos con texto / duración del video
    max_wer: float = 0.30             # solo si hay transcripción de referencia


@dataclass(frozen=True)
class RunParams:
    chunk_s: float = 300.0            # tramo de audio = unidad de reanudación
    max_attempts: int = 3             # luego `fallido` con motivo
    backoff_s: float = 1800.0         # espera base entre intentos (se duplica en cada fallo)
    max_audio_mb: int = 200           # tope del audio bajado (yt-dlp `--max-filesize`)
    download_timeout_s: float = 900.0
    langs: tuple[str, ...] = ("es", "en")


DEFAULT_QUALITY = QualityParams()
DEFAULT_RUN = RunParams()


def as_dict(p: QualityParams | RunParams) -> dict:
    return asdict(p)
