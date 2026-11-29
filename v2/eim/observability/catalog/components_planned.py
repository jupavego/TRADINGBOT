"""Catálogo: módulos PLANEADOS (aún sin código). Entran como punteado en el mapa (T75).

Cada fila apunta a su tarea en `PLAN/STATUS.md`; un test exige que esa tarea no esté hecha.
Al construirlos, la misma tarea cambia `built` a «construido» y declara la instrumentación.
"""

from __future__ import annotations

from eim.observability.catalog.model import Component, c

_P = {"built": "planeado"}

PLANNED: tuple[Component, ...] = (
    c("leaders.copy_testnet", "leaders", "ejecucion", "service", "leaders", "T46",
      "Copia en testnet", "Replicará a los líderes aprobados en la testnet con un asignador de "
      "capital y la puerta de riesgo. Aún no existe.", consumes=(("leaders.copy_sim", "copy_trade"),),
      produces=("fill",), **_P),
    # T64: construido (solo con EIM_VIDEO=1; latido en data/video/heartbeat.json, aún sin
    # eventos del observatorio: sin evento nunca es «sin datos», no alerta; BACKLOG T64 (4))
    c("video.watcher", "video", "datos", "service", "video", "T64", "Vigilancia de canales",
      "Vigila canales de YouTube elegidos (solo metadatos, Data API v3) y ordena los videos "
      "por relevancia con un tope diario. Opcional: solo corre con EIM_VIDEO=1.",
      cadence="cada hora", cadence_s=3600, produces=("video_queue",), switch="video"),
    # T65: construido (a demanda o por la cola de trabajos: `python -m eim.video transcribe|
    # transcribe-queue`; sin eventos del observatorio todavía, como T64 y T66)
    c("video.transcribe", "video", "datos", "service", "video", "T65", "Transcripción",
      "Obtiene el texto del video con marcas de tiempo: subtítulos primero y voz local si "
      "faltan o son malos, con la calidad medida. Se usa a demanda.",
      consumes=(("video.watcher", "video_queue"),), produces=("transcript",)),
    # T66: construido (a demanda: `python -m eim.video.visual`; sin eventos del observatorio
    # todavía, como T64; solo con material permitido y la muestra ◆ pendiente)
    c("video.scenes", "video", "datos", "service", "video", "T66", "Escenas y gráficos",
      "Elige fotogramas de un video aportado y lee cifras, titulares, niveles e indicadores, "
      "cada uno validado contra los datos reales. Se usa a demanda.",
      consumes=(("video.watcher", "video_queue"),), produces=("frames",)),
    c("video.claims", "video", "analisis", "engine", "video", "T67", "Afirmaciones",
      "Convertirá lo que dice el analista en afirmaciones concretas, cada una con su minuto. "
      "Aún no existe.", consumes=(("video.transcribe", "transcript"), ("video.scenes", "frames")),
      produces=("claims",), **_P),
    c("video.verify", "video", "analisis", "engine", "video", "T68", "Verificación contra datos",
      "Comprobará cada afirmación contra los datos reales y marcará contradicciones. "
      "Aún no existe.", consumes=(("video.claims", "claims"), ("data.store", "candles")),
      produces=("verified_claims",), **_P),
    c("video.reputation", "video", "validacion", "gate", "video", "T69", "Reputación de analistas",
      "Calibrará cuánto acertó cada analista antes de darle peso. Aún no existe.",
      consumes=(("video.verify", "verified_claims"),), produces=("reputation",), **_P),
    c("agent.video_intel", "agent", "analisis", "agent", "api", "T70", "Agente de videos",
      "Resumirá lo verificable de los videos como un analista más. Aún no existe.",
      cadence="cada cierre de vela", cadence_s=3600,
      consumes=(("video.verify", "verified_claims"), ("video.reputation", "reputation")),
      produces=("agent_report",), **_P),
    c("observability.map", "observability", "validacion", "view", "web", "T75",
      "Mapa del flujo de trabajo", "Vista que dibuja este mismo catálogo y marca en vivo qué "
      "corre, qué falla y qué no tiene datos.",
      cadence="a demanda", consumes=(("observability.indexer", "obs_index"),)),
    c("observability.traces", "observability", "validacion", "view", "web", "T76",
      "Trazas y calidad de la evidencia", "Reconstruye paso a paso qué ocurrió con una vela o "
      "decisión y marca cuáles se tomaron con datos viejos, agentes críticos degradados o "
      "errores. Solo informa.",
      cadence="a demanda", consumes=(("observability.indexer", "obs_index"),)),
)
