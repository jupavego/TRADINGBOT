# La biblioteca aprende — re-medición del 2026-12-09 (T232)

**Modo SIMULADO.** Solo lo vivido hacia adelante (nada de backtest). Pre-registro: `PLAN/notas/T232_preregistro.md`. Una mirada solo ocurre al cruzar su umbral de muestra; lo demás es descriptivo y no levanta nada. **Esta lectura no es una mirada de ninguna medida ni consume ninguna**: es descriptiva de punta a punta.

> BIBLIOTECA (T232): M1 0 respaldadas / 0 contradichas desde 2026-12-09 · M2 108 op. de sombra en 8 versiones (máx. 38 en una) · M3 solo en la API · ◆ ninguna

## M1 · Respaldadas frente a contradichas (por idea)

Desde 2026-12-09: 0 ideas (0 operaciones); respaldadas 0 (R medio —), contradichas 0 (R medio —), neutrales 0. Diferencia — R, IC 0.9833 —. **descriptiva: no es una mirada**. siguiente mirada con 30: sin fecha al ritmo actual.
Nulidad: permutacion · 6/400 falsos positivos (1.5%), admisibles ≤ 13 · pasada 2026-12-09.
Ninguna operación contradicha por la literatura: con la base actual el grupo de comparación no se forma y la medida no puede llegar a muestra.
Acumulado desde el inicio (incluye lo visto en T155: descriptivo, no decide): respaldadas 312 (R -0.099), contradichas 1.

## M2 · R neto por regla de los libros (sombra vivida)

108 operaciones; Bonferroni sobre m = 9 versiones (nivel 0.99815 por IC). Carril de sombra: las reglas no están en los perfiles (T54 §A).

| Versión | n | R neto | IC | Acierto | Estado | Próxima |
|---|---|---|---|---|---|---|
| `lit_canal_4sem@4h@2f5cb35499f7` | 8 | +0.244 | — | 62% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 103 días |
| `lit_envolvente@1h@7732efe3f30a` | 38 | -0.181 | [-0.758, +0.596] | 45% | descriptiva: no es una mirada | mirada de 30 pendiente: la hace la tarea automática |
| `lit_envolvente@4h@7255262277e8` | 9 | -0.544 | — | 33% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 98 días |
| `lit_estrella_3v@1h@962616e7015e` | 2 | -1.197 | — | 0% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 784 días |
| `lit_rsi_recruce@1h@7b168664735f` | 28 | -0.066 | — | 46% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 3 días |
| `lit_rsi_recruce@4h@a52edd3c9da6` | 5 | -0.287 | — | 40% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 175 días |
| `lit_vela_cola@1h@363f39b584dc` | 15 | -0.418 | — | 27% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 42 días |
| `lit_vela_cola@4h@0aefca808ceb` | 3 | -0.761 | — | 33% | descriptiva: no es una mirada | siguiente mirada con 30: ≈ 756 días |

Nulidad: ruido · 0/400 falsos positivos (0.0%), admisibles ≤ 13 · pasada 2026-12-09.

## M3 · Ajuste de escenarios `lit_tilt_v1` (pronósticos vivos)

no disponible fuera de la API (sin almacén de pronósticos). Nulidad: permutacion · 0/100 falsos positivos (0.0%), admisibles ≤ 7 · pasada 2026-12-09.

## Avisos ◆

Ninguno: ninguna mirada cumplió el criterio (IC que excluye 0 y nulidad pasada). Nada cambia en la síntesis, la proyección ni el riesgo.
