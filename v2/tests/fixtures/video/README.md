# Respuestas de YouTube para las pruebas de T64

**No son grabaciones reales.** Al hacer T64 (2026-11-10) no había `EIM_YOUTUBE_API_KEY` en el
equipo y el RSS de canal respondía 404 (como en la auditoría T62), así que no se pudo grabar
nada. Estas respuestas se escribieron a mano siguiendo la forma documentada de la Data API v3
(`channels.list`, `playlistItems.list`, `videos.list`, error `quotaExceeded`) y del feed Atom de
canal. Ids, títulos y canal son inventados (`UCtest…`). Cuando haya clave, sustituirlas por
respuestas grabadas (BACKLOG T64).

**Excepción grabada (T229, 2026-11-29):** `api_key_invalid.json` es el cuerpo real que devuelve
`channels.list` con una clave que no es clave: HTTP 400, `errors[0].reason = "badRequest"` y el
motivo concreto en `details[0].reason = "API_KEY_INVALID"`. Se grabó con la clave redactada y no
contiene ninguna.

## `transcript/` (T65)
Subtítulos sintéticos escritos a mano para las pruebas de T65 (no son de ningún video real):
`human.vtt` (limpio, con una línea que «ordena» algo: se guarda como dato), `auto.vtt` (el
formato que «rueda» de los automáticos de YouTube, con etiquetas de tiempo por palabra y
transiciones de 10 ms) y `bad.srt` (vacíos, repeticiones, tiempos al revés y fuera de la
duración). Ninguna transcripción real entra a git (postura de YouTube, punto 1).
