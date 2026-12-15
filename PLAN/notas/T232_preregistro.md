# T232 — Pre-registro (2026-12-09)

Fijado **antes de cualquier cálculo** de T232 y antes de escribir su código. Cambiar algo de aquí
después de ver un resultado = documento nuevo (`T232_preregistro_v2.md`); este archivo no se
reescribe. **Modo SIMULADO**: lo que se mide aquí no abre, cierra, veta ni cambia probabilidades;
como mucho levanta una ◆ para el usuario.

Lo que se sabe hoy, sin haber mirado nada de T232: T54 (2026-10-19, historia **reconstruida**):
las 9 versiones de la familia `literatura` EN OBSERVACIÓN (36 operaciones fuera de muestra, ningún
IC95 % excluye 0) y `lit_tilt_v1` apagado. T155 (2026-11-11, libro vivo, 250 operaciones):
respaldadas −0,110 R (IC −0,236…+0,016), **ninguna contradicha**. Lo esperable a priori es lo
mismo: que nada pase.

## 0. Qué cuenta (decisión del usuario: nada de reconstruir backtest)
Solo operaciones y pronósticos **vividos hacia adelante**, leídos del libro fijo (`paper_ledger`,
solo adición, `origin = vivo`, sin `retro`) y del almacén de pronósticos persistidos (sin los de
`backfill`). Nunca `python -m eim.paper backtest` ni `forecast/backfill.py`. Símbolo: BTCUSDT (los
equipos operan solo BTCUSDT, decisión del 2026-11-18). El libro es el central (T196: todos los
equipos); una fila se cuenta una vez (`ledger_id`).

`T0` = **2026-12-09T00:00:00Z** (1 796 774 400 000 ms), fecha de este documento.

## 1. Las tres medidas

### M1 · `t232_respaldo_contra` — respaldadas frente a contradichas (la de T155)
- **Muestra**: filas del universo oficial (`universe.counts_as_result`: perfil, vivas, sin `retro`,
  cerradas, con R) cerradas en `exit_t ≥ T0`. Las anteriores ya las vio T155 y **no deciden**: se
  publican aparte como «acumulado desde el inicio (incluye lo visto en T155)», descriptivo.
- **Postura de cada operación**: la de su traza (`learning.trace`, la de T155: signo de la suma de
  veredictos de los conceptos de entrada) tal como quedó registrada en `trace.jsonl` por la tarea
  diaria; si una operación aún no tiene traza, la misma función con la base vigente. Cada traza
  nueva guarda la huella de la base de conocimiento (`kb`); el informe dice cuántas huellas hay en
  la muestra.
- **Unidad**: la **idea** (`idea_id`), no la operación: los perfiles que toman la misma idea no son
  observaciones independientes. R de la idea = media del R de sus filas. Una idea con posturas
  distintas entre sus filas se excluye y se cuenta.
- **Grupos**: postura +1 (respaldada) y −1 (contradicha); la neutral (0) se informa y no entra.
- **Estadístico**: diferencia de medias (respaldada − contradicha) con IC de Welch (t) al nivel
  1 − α_mirada.
- **Muestra mínima**: 30 ideas en **cada** grupo.

### M2 · `t232_regla_neta` — R neto por regla de los libros (la de T54, ahora hacia adelante)
- **Muestra**: filas `scope = sombra` (la idea evaluada sola, en R neto de costos) de la familia
  `literatura`, `origin = vivo`, sin `retro`, cerradas, con R, BTCUSDT. Las reglas no están en los
  perfiles (T54 §A), así que su único carril vivido es la sombra: esta es la desviación declarada
  respecto del «universo oficial» de T144, que solo recoge operaciones de perfil. Ninguna de estas
  filas se ha medido nunca (T54 midió historia reconstruida): cuentan todas las vividas, no solo
  desde `T0`.
- **Unidad**: la operación, por versión `estrategia@marco@versión` (como T49): cada estrategia
  lleva una sola operación a la vez por marco (sombra de T47), así que son secuenciales.
- **Estadístico**: R neto medio por versión con IC t de Student. Corrección múltiple: Bonferroni
  sobre `m` = número de versiones de la familia con alguna fila (como mínimo 9, las de T54).
  Nivel de cada IC: 1 − α_mirada / m.
- **Muestra mínima**: 30 operaciones por versión (la lectura honesta de T54 con n < 30: «no hay
  muestra para juzgar»).

### M3 · `t232_ajuste_escenarios` — mejora de calibración del ajuste `lit_tilt_v1`
- **Muestra**: pronósticos persistidos en vivo de BTCUSDT 1 h con horizonte 25 (el de la API),
  sin aviso de `backfill`, hechos desde el **2026-10-19T00:00:00Z** (k = 0,5 quedó fijo ese día; el
  ajuste nunca se midió sobre pronósticos vivos). Neto por escenario = el del informe del agente
  `literature` guardado y vigente en el origen (`Forecaster._literature_net`); sin informe, neto 0
  (cuenta como inactivo, igual que `no_data` en T54). Resultado = `calibration.evaluate_forecast`.
  **Sin solape**: en orden cronológico se toma un pronóstico y el siguiente solo si su origen está
  al menos 25 velas después (T54 §B).
- **Estadístico y criterio**: `literature.tilt_eval.evaluate_tilt` con la configuración
  `lit_tilt_v1` sin tocar (k 0,5; T1 ≥ 300 pronósticos y ≥ 100 activos; T2 Brier y T3 log-loss con
  IC95 % por bloques de día que excluye 0; T4 ECE; T5 bandas; T6 las dos mitades). «Cumple» =
  veredicto `ACEPTA`.
- **Muestra mínima**: la de T1. Limitación declarada: el pronóstico vivo lleva la deriva de la
  síntesis (T20); la evidencia es del pronóstico vivo, no de la línea base de T19.
- Fuera de la API (consola con un libro exportado) no hay almacén de pronósticos: M3 sale «no
  disponible fuera de la API», sin cifra.

## 2. Miradas y nivel (la cadencia semanal NO es una mirada)
Recalcular cada semana y decidir cada semana inflaría los falsos positivos. Por eso las miradas
que pueden levantar una ◆ las fija el **tamaño de muestra**, no el calendario:

- M1 y M2: tres miradas, cuando la muestra (el grupo menor en M1, la versión en M2) alcanza por
  primera vez **30, 60 y 120**. α_mirada = **0,05 / 3** en cada una (Bonferroni sobre las tres).
- M3: tres miradas, cuando los pronósticos sin solape alcanzan **300, 600 y 1 200** (T1 exige
  además ≥ 100 activos); el criterio de `lit_tilt_v1` no cambia (exige T1–T6 a la vez, mucho más
  estricto que un solo IC).
- Una mirada se hace **una vez**: si la semana en que se cruza el umbral el informe ya la hizo, la
  siguiente semana es descriptiva. Entre miradas el informe semanal publica las cifras rotuladas
  «descriptiva: no es una mirada» y no puede levantar nada.

## 3. Criterio de «hay evidencia»
En una mirada, el IC (M1, M2) **excluye 0** —o el veredicto de M3 es `ACEPTA`— **y** la medida
tiene su **nulidad pasada** (T216): está en `eim/analytics/nulls/registry.py`, su última corrida
(`reports/nulls/nulidad_<fecha>.json`) la da por pasada y su huella de código no cambió desde
entonces. Sin eso sale **«sin nulidad»** y no levanta nada aunque el IC excluya 0.

Signo: en M1 y M2 cuenta cualquier signo, rotulado (en M2, «positivo» = candidata a activar;
«negativo» = confirma que la regla pierde, informativo). En M3 solo `ACEPTA`.

### Nulidades (T216), declaradas con la medida
- M1 · **permutación**: posturas barajadas entre ideas, con R de la forma de la escalera (fase 24);
  nivel 0,05/3.
- M2 · **ruido**: R de media cero con la forma de la escalera para las 9 versiones con su muestra
  mínima; «ve señal» si algún IC excluye 0; nivel 0,05/3 (la familia entera en una mirada).
- M3 · **permutación**: el neto de cada pronóstico barajado entre pronósticos (sin información
  sobre el resultado); nivel 0,025.

## 4. Lo que hace cada tarea (cadencia)
| Tarea | Cuándo (UTC) | Qué deja |
|---|---|---|
| Trazas | cada día, 00:20 | traza de cada operación cerrada nueva del universo oficial en `data/library/digital/trace.jsonl` (solo adición, idempotente por `ledger_id`) y una línea por pasada en `data/library/learning/trazas.jsonl` con los cierres y las trazas añadidas; si alguna operación que cuenta queda sin traza, la pasada falla |
| Re-medición | cada lunes, 02:00 (antes de la auditoría de las 03:00) | `reports/literature/aprende_<fecha>.{md,json}` con M1–M3, la muestra de cada una, cuándo se estima la siguiente mirada y una línea en el informe semanal de la auditoría |
| Investigación | cada mes, día 1, 05:00 | pasada por la cola de `research` **sin `--full`** (resúmenes y textos legales ya descargados) → `data/library/learning/investigacion_<fecha>.json` + `reports/literature/investigacion_<fecha>.md` |

Las tres corren en el proceso de la API (ganchos del bróker, como los vigías T184/T187/T191), en
los dos equipos, cada una con su fila en `eim/operation/orch_registry.py` y sus marcas de inicio y
fin en el diario del orquestador (T205).

**La investigación no cambia la base de conocimiento**: sus posturas nuevas son hipótesis y
quedan en `data/` (no en `eim/library/digital/cards.json`, que es versionado); pasar una postura a
las fichas es un commit propio. Así la postura de M1 no se mueve sola entre miradas.

## 5. Aviso de decisión, nunca activación
Cuando una mirada cumple §3, la re-medición añade una entrada a `data/library/learning/
decisiones.jsonl` (solo adición; una por medida, sujeto y mirada) con: qué regla o ajuste, la
cifra, su IC, la nulidad, el comando exacto para re-derivarla y la entrada propuesta para
`v2/reports/cifras/inventario.json` (el inventario es versionado: se añade al cerrar esa ◆). El
gancho late en ámbar mientras haya una ◆ abierta. **Nada entra en la síntesis, la proyección ni el
riesgo sin esa ◆** (como en T187–T189): ni pesos de `literature`, ni reglas en perfiles, ni
`lit_tilt_state.json`.

Estimación de la próxima mirada: ritmo = muestra nueva de los últimos 28 días / 28; días que
faltan = (umbral − muestra) / ritmo; sin ritmo, «sin fecha al ritmo actual».

## 6. Lo que NO se hará
Reconstruir backtest; cambiar los criterios de T49 ni los de `lit_tilt_v1`; activar reglas, el
ajuste o pesos sin ◆; encender la consulta con modelo de lenguaje (T55); tocar la cantera sin la
◆ del estudio del punto 7; descargar texto completo que no sea de acceso legal ya verificado.

## Anexo 1 — Corrección de método de M2 (2026-12-09, antes de cualquier cálculo con datos reales)
Al escribir el caso de nulidad de M2 (§3, ruido: R de media cero con las colas de la escalera,
9 versiones con 30 operaciones, «ve señal» si algún IC Bonferroni excluye el 0), el **IC t de
Student no pasa**: 17 falsos positivos de 400 (4,25 %) frente a 13 admisibles al nivel 0,05/3, y
**todos al alza** (la escalera tiene muchas ganancias pequeñas y pocas pérdidas de casi 1 R: con
30 operaciones, una muestra con pocas pérdidas sale con media alta y desviación baja). Con 60 por
versión tampoco pasa (21 de 400); con 120, sí (11). Es justo el error que T216 existe para cazar.

Corrección, sin ningún dato real mirado: el IC de M2 pasa a ser **bootstrap-t (studentizado)**,
10 000 remuestreos con semilla fija (232 + rótulo de la versión), al mismo nivel 1 − α_mirada / m.
Su nulidad: 0 falsos positivos de 400. Nada más cambia: ni la muestra, ni las miradas, ni m, ni
M1 (el IC de Welch sí pasa su permutación: 6 de 400, admisibles 13) ni M3 (0 de 100, admisibles 7).

## Anexo 2 — Lectura inicial (2026-12-09)
La primera re-medición con datos reales de esta sesión se hace sobre una foto exportada del libro
central (`data/share_repo/view/<equipo>/<foto>/paper_ledger.parquet`) y es **descriptiva**: no es
una mirada de ninguna medida ni consume ninguna (`--inicial`). Las miradas las hacen las tareas
automáticas de la API, cada una una vez por umbral; así ninguna se hace dos veces con casi los
mismos datos (una aquí y otra en el equipo).
