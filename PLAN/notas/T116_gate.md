# T116 — Gate estable y reproducible: cierre (2026-10-24)

Equipo de las mediciones: el del colaborador (Windows 11, 8 hilos, 16 GB, ~4 GB libres) con los
servicios continuos en marcha (API + operación en papel de T31, líderes, recolectores de
microestructura, HFT y liquidaciones, `vite`). **Sin Ollama** (no está instalado aquí): su carga se
sustituyó por 4 procesos al 100 % de CPU (la mitad de los hilos).

## Qué hacía inestable el gate

1. **La suite usaba la red.** El ciclo de operación real (`eim/operation/cycle.py::_sync_extras`)
   sincroniza por su cuenta liquidaciones (30 descargas diarias de `data.binance.vision`) y
   titulares RSS. Cada prueba que construye un `Rig` y da un paso las descargaba de nuevo: ~20 s por
   prueba (perfilado: `liquidations._download_day` ×30 = 20 s de 45 s), un tiempo que dependía de la
   conexión del equipo. Es la causa principal de los «> 25 min».
2. **El p95 del observatorio se medía con 20 muestras sin calentamiento**: `quantiles(n=20)[-1]`
   es casi la máxima, y una sola llamada lenta decidía. En la corrida base falló otra vez
   (`/v2/obs/health`: p95 122 ms con los servicios en marcha).
3. **Las pruebas heredaban el entorno del equipo**: `EIM_MACHINE` (la prueba de migración de
   líderes), y en general cualquier `EIM_*` (`EIM_CONTEXT_LLM=local` llamaría a Ollama,
   `EIM_DUCKDB_*`, `EIM_OBS`, carpetas de datos…). `EIM_NOTIFY` sin fijar hacía que los supervisores
   de prueba lanzaran avisos de escritorio reales en Windows.

## Qué se cambió (solo `tests/` y `pyproject.toml`; ningún umbral)

- `tests/conftest.py`: antes de importar ninguna prueba retira **todas** las `EIM_*` del equipo y
  fija `EIM_OBS=off`, `EIM_NOTIFY=0`, `EIM_DUCKDB_MEMORY=1GB`, `EIM_DUCKDB_THREADS=2` (los de
  producción). Las variables que activan a propósito una prueba opcional (motores reales de
  Freqtrade/Passivbot, `EIM_LEGACY_DIR`) se copian antes en `tests/opt_in.py`, para que esas pruebas
  sigan activándose igual que antes.
- `tests/offline.py`: la suite **no tiene red** salvo el bucle local; resolver o conectar a otro host
  falla al instante, como en un equipo desconectado (el código ya trata «red caída»).
- `tests/perf.py` (`measure`): llamadas de calentamiento descartadas, ≥ 100 muestras y el mismo índice
  de percentil `int(q·n)` que usaban las pruebas (ni la máxima ni más laxo); el fallo trae
  p50/p95/p99/máx. Usado en el observatorio (100 000 eventos), `emit()`, el sobrecosto del ciclo y el
  coste de decisión HFT.
- Marca `perf` (registrada en `pyproject.toml`) en las 10 pruebas que comparan tiempo de reloj contra
  un umbral; **siguen en el gate**: `-m "not perf"` solo sirve para aislarlas al diagnosticar.
- `tests/share/test_leaders.py`: aísla `EIM_MACHINE` (`monkeypatch.delenv`), además del conftest.
- `tests/test_suite_env.py`: fija lo anterior (sin `EIM_*` del equipo, red rechazada, bucle local ok).

Barrido: ninguna prueba usa rutas absolutas ni `USERPROFILE`; las que leen el reloj real lo hacen
siempre relativo a «ahora» (`T0 = ahora − 1 h`, `old = ahora − retención − margen`); las fechas que
formatea el código son UTC. Las que leían `EIM_*` del entorno eran las opcionales (ahora vía
`tests/opt_in.py`) y la de migración de líderes.

## Mediciones (gate completo: `ruff` + `pytest -q`, 2373 pruebas, 7 saltadas = opcionales/POSIX)

| Corrida | Condición | Resultado | Tiempo |
|---|---|---|---|
| base (código anterior) | servicios en marcha | **1 fallo** (p95 122 ms) | 25 min 29 s |
| cargada-1 | servicios + 4 procesos al 100 % + `EIM_*` hostiles¹ | verde | 20 min 22 s |
| cargada-2 | ídem | verde | 19 min 12 s |
| cargada-3 | ídem | verde | 19 min 19 s |
| servicios-1 | servicios en marcha, sin carga añadida | verde | 11 min 05 s |
| servicios-2 | ídem | verde | 11 min 18 s |
| servicios-3 | ídem | verde | 11 min 30 s |

¹ `EIM_MACHINE=juanpablo-cpu`, `EIM_CONTEXT_LLM=local`, `EIM_OBS=on`, `EIM_DATA_DIR` inexistente,
`EIM_DUCKDB_MEMORY=64MB`, `EIM_NOTIFY=1`, `EIM_OPERATE=1`, `EIM_EXECUTION=testnet`,
`EIM_SHARED_DIR` inexistente: el resultado no cambió.

Las 10 más lentas (servicios-1 · cargada-2):

| Prueba | Sin carga | Cargada |
|---|---|---|
| `legacy/test_golden::test_matches_golden[frm_brm_irm]` | 37,7 s | 77,2 s |
| `backtest/test_backtest_e2e::test_full_pipeline_report_is_reproducible` | 36,2 s | 71,9 s |
| `backtest/test_vrm::test_metrics_match_legacy` | 34,0 s | 75,6 s |
| `legacy/test_golden::test_frm_reproduces_csv_historical_columns` | 33,6 s | 65,4 s |
| `api/test_obs_api::test_queries_over_100k_events_stay_within_the_threshold` | 25,2 s | 36,2 s |
| `bots/test_jesse_examples::test_no_lookahead_truncating_future_candles_keeps_the_stance` | 14,4 s | 41,9 s |
| `agents/calendar/test_event_study::test_report_cli` | 13,4 s | 18,1 s |
| `calibration/test_calibration::test_nested_optimizes_only_on_training` | 9,8 s | 20,1 s |
| `bots/test_scorer::test_compute_persists_and_latest_reads_without_recomputing` | 9,7 s | 17,2 s |
| `api/test_paper_api::test_backtest_requires_confirm_and_runs` | 9,5 s | — |

Antes, la más lenta era `observability/test_instrument::test_cycle_survives_broken_emitter` (75 s,
casi todo descargas); ahora 4 s.

**Más de un minuto:** ninguna sin carga. Con la CPU a medias, las cuatro primeras pasan de 60 s:
son el oráculo del legado (T02: FRM/BRM/IRM sobre el CSV de 1000 velas, que es lo que se compara
contra el golden) y la reproducibilidad del backtest de extremo a extremo; su coste es cálculo puro
(no red ni disco) y escala con la CPU libre. Recortarlas exige otro fixture: queda en
`PLAN/BACKLOG.md` (T116 (4)), igual que `pytest-xdist` (fuera de alcance sin medir antes).

## Lo que queda

- **Equipo descargado y Ollama real** (entregable 6, segunda condición): no se pudo aquí. Ollama no
  está instalado, y parar los servicios rompe la corrida de 4 semanas de T31 y la de 72 h de T78
  (hasta el 2026-10-27 07:23 UTC). Se hicieron 3 corridas cargadas (carga sintética) y 3 con solo los
  servicios. Falta: tres corridas seguidas con los servicios parados y tres con Ollama generando, en
  el equipo de referencia.
- El corte de red no alcanza a los subprocesos (hoy ninguno usa la red) y el ciclo no permite
  inyectar los fetchers de liquidaciones/titulares → `PLAN/BACKLOG.md` T116 (2)(3).

## 2026-11-02 · `juanpablo-cpu` · el gate en IDLE por la cola (T127)

Desde T127 el gate corre por la cola de trabajos pesados, en IDLE, para no quitarle CPU a la
captura de T78. Con el equipo al 40–75 %, dos gates de T127/T128 fallaron en una prueba `perf`
cada uno: `test_emit::test_cycle_overhead_within_budget_even_if_disk_fails` (68 ms > 50) y
`test_obs_api::test_queries_over_100k_events_stay_within_the_threshold` (p95 120 ms > 100;
p99 919 ms). Aisladas pasaban: el reloj medía cuánto deja Windows esperar a un proceso IDLE, no
lo que tarda el código.

- **Prioridad:** cada prueba `perf` sube el proceso a NORMAL mientras corre y luego lo devuelve a
  su prioridad (`tests/perf.py::normal_priority`, autouse en `tests/conftest.py`). NORMAL sigue por
  debajo de la captura (ABOVE_NORMAL): las pruebas `perf` duran segundos y no le quitan nada.
- **Mediana de rondas:** `measure` hace 3 rondas de ≥ 100 muestras y entrega la de p95 mediano (la
  «mediana de varias repeticiones» del entregable 1). Una pausa de la cola o un pico ajeno en una
  ronda ya no decide. Mismos umbrales y mismo índice de percentil.
- **Esperas, no requisitos:** `test_service_heartbeats` corre cada bucle hasta ver sus eventos (tope
  120 s) en vez de 0,15–1,4 s fijos. `test_paper_api` repite hasta tener la vista al día (la ruta
  espera `VIEW_WAIT_S` = 10 s y si no da 503 o la anterior) y espera el backtest hasta 300 s, no 30.
  `test_emit::test_two_processes_do_not_corrupt_lines` espera a sus dos procesos hasta 300 s, no 60.
  Sin carga terminan igual de rápido.

**Medido con carga sintética** (3 procesos ocupando CPU en BELOW_NORMAL, la prioridad de los
servicios, y las pruebas en IDLE como en la cola, sobre las pruebas afectadas):

| Corrida | Código | Resultado | Tiempo |
|---|---|---|---|
| control | `main` sin el cambio | **falla** `test_obs_api` (p95 189 ms, p99 1 742 ms) | — |
| 1 | rama T116 | verde | — |
| 2 | rama T116 (dos tandas de carga a la vez) | verde | 425 s |
| 3 | rama T116 | verde | 147 s |

`test_obs_api` pasa a tardar ~58 s sin carga (3 rondas de 10 consultas), por debajo del minuto.

**Tres gates completos seguidos por la cola** (2026-11-02, servicios en marcha, rama T116):

| Gate | Resultado | Duración | Pausas |
|---|---|---|---|
| 1 | verde: 2 503 pasadas, 7 omitidas | 950 s | 0 |
| 2 | verde: 2 503 pasadas, 7 omitidas | 895 s | 0 |
| 3 | 1 fallo: `test_proc_access::test_the_stop_script_stops_watchdogs_first_and_only_what_was_asked` | 1 346 s | 2 (370 s) |

El fallo del 3.º no es de carga. La cola lo pausó dos veces («3 huecos nuevos en la captura»,
22:05 y 22:09 UTC) y lo dejó congelado 185 s cada vez. La prueba lanza un PowerShell con 120 s de
plazo, y el plazo caducó durante la pausa. Arreglo: `submit --retry-paused N` repite el trabajo que
falla después de una pausa, y el gate se lanza con `--retry-paused 1`.

Los huecos de esa hora fueron silencios de 3–8 s en todos los flujos de la captura a la vez, y
siguieron con el gate ya congelado (la captura tuvo su CPU de siempre, ~4 %). A las 22:07 UTC también
se cortó la conexión de liquidaciones de OKX: apunta a la red, no al gate.

## 2026-11-20 · ◆ del usuario · Ollama generando no es condición de verde

Queda decidido lo que el entregable 6 dejaba abierto: **el gate no tiene que salir verde con Ollama
generando**. Las corridas con Ollama se registran como medición aparte (aquí abajo), no como puerta.

Por qué: las 3 corridas del 2026-10-31 con `qwen3:4b` generando sin parar (324 generaciones de ~35 s
en paralelo) dieron 2, 1 y 10 fallos. Los 11 casos distintos **pasan aislados en 63 s con los
servicios en marcha**: son pruebas con plazo de reloj que se caen cuando el equipo va al límite, no
lógica rota. Un gate que exige además un equipo sin carga pesada ajena no lo cumple nadie y acaba
ignorándose, que es justo lo que esta tarea quería evitar.

Lo que sí se exige sigue igual y ya está cumplido en la mitad que toca: **verde con los servicios en
marcha**, que es la condición real de trabajo (6 corridas verdes: 3 con servicios + CPU a medias +
`EIM_*` hostiles y 3 con solo los servicios). Ningún umbral cambia y ninguna prueba se salta.

Queda, para el **2026-11-28**: tres corridas seguidas con el equipo descargado. No antes, porque
parar los servicios corta el bróker simulado donde viven T31 (cierra el 27-nov) y T143, reinicia el
servicio de líderes en mitad de la semana de medición de T178 y deja sin medir una hora a T187, T188
y T189. El 28-nov esas tres ya han cerrado y T194 y T182 se encienden solos a las 00:00 UTC sin
reiniciar nada.

Al pararlos hay que quitar antes la tarea del vigilante: relanza solo lo que lleve más de 10 min
parado (`docs/RUNBOOK.md` §parada; `scripts/detener_servicio.ps1 -Todo`).

## 2026-11-30 · `juanpablo-cpu` · tres gates seguidos con el equipo descargado: cierre

Con el permiso del usuario, los servicios estuvieron parados de **16:03 a 17:37 UTC**. La parada
empezó justo después de la decisión de 4 h de las 16:00 y acabó antes de la de las 20:00. Antes se
desactivó la tarea `EIM - vigilante del conjunto` (`Disable-ScheduledTask`) y se reactivó al
terminar, tal como estaba. `detener_servicio.ps1 -Todo` dejó dos servicios en pie, la interfaz
(Vite) y el servicio de video (`eim.video run`), que se pararon a mano: `PLAN/BACKLOG.md`
T116 (2026-11-30). Los gates fueron por la cola (IDLE, `--retry-paused 1`, `--min-ram-mb 1500`),
con el Python del venv y `--durations=10`. Esperaron detrás de tres trabajos de otras sesiones, que
también terminaron con los servicios parados.

| Gate | Trabajo | Commit | Resultado | Duración | Pausas | Pico RAM |
|---|---|---|---|---|---|---|
| 1 | `20261130-160408-gate-t116-descargado-1-b47c` | `beecfa0` → `53415f9`¹ | verde: 4 899 pasan, 13 omitidas | 1 451 s (24 min 11 s) | 0 | 560 MB |
| 2 | `20261130-160411-gate-t116-descargado-2-d92a` | `53415f9` | verde: 4 933 pasan, 13 omitidas | 1 376 s (22 min 56 s) | 0 | 628 MB |
| 3 | `20261130-160414-gate-t116-descargado-3-011d` | `53415f9` | verde: 4 933 pasan, 13 omitidas | 1 421 s (23 min 41 s) | 0 | 579 MB |

`ruff check eim tests`, limpio al empezar (`beecfa0`) y al acabar (`53415f9`). El equipo durante
los tres, con una muestra por minuto: CPU al 45 % de media (el propio gate), RAM libre entre 6,3 y
7,2 GB y ningún otro trabajo pesado, porque la cola corre uno a la vez.

¹ El icono de la bandeja trajo a `main` el #406 (T218) a las 16:49, cuando el gate 1 llevaba 23 min.
Sus pruebas ya estaban recogidas e importadas, así que corrió el código de `beecfa0` salvo lo que se
lanza en subprocesos. Para los gates 2 y 3 se paró el icono, que se relanza con los servicios, y
`main` no se movió: los dos son del mismo commit.

**Con y sin servicios, hoy** (misma cola, IDLE). Con los servicios en marcha, el gate tardó 1 631 s
(`gate-t230`, sin pausas), 2 001 s (`gate-t221`, sin pausas) y 2 036 s (`gate-t226-cierre`, una
pausa de 130 s), o sea 27–34 min. Con el equipo descargado, 23–24 min. En octubre eran 11 min con
los servicios, pero la suite ha pasado de 2 373 a 4 946 pruebas.

Las 10 más lentas, en los gates 1 · 2 · 3 («—»: fuera de las 10 de esa corrida; en la 2 entran dos
variantes más de `test_trail`, con 14,6 y 13,5 s):

| Prueba | 1 | 2 | 3 |
|---|---|---|---|
| `api/test_obs_api::test_queries_over_100k_events_stay_within_the_threshold` | 55,2 s | 46,8 s | 52,1 s |
| `backtest/test_backtest_e2e::test_full_pipeline_report_is_reproducible` | 45,1 s | 36,6 s | 42,4 s |
| `backtest/test_vrm::test_metrics_match_legacy` (preparación) | 44,7 s | 34,2 s | 39,2 s |
| `legacy/test_golden::test_matches_golden[frm_brm_irm]` | 36,6 s | 32,6 s | 36,2 s |
| `legacy/test_golden::test_frm_reproduces_csv_historical_columns` | 36,2 s | 32,2 s | 34,1 s |
| `analytics/test_t216_nulls::test_cada_medida_da_frente_a_su_nulidad_lo_que_declara[t221_pesos_regimen]` | 33,0 s | 24,5 s | 28,4 s |
| `bots/test_jesse_examples::test_no_lookahead_truncating_future_candles_keeps_the_stance` | 18,4 s | 16,3 s | 18,2 s |
| `agents/calendar/test_event_study::test_report_cli` | 14,1 s | — | 15,0 s |
| `operation/test_proc_access::test_the_stop_script_stops_watchdogs_first_and_only_what_was_asked` | 13,1 s | — | 13,3 s |
| `paper/exits/test_trail::test_on_a_random_walk_without_costs_the_expectancy_is_zero[M3-<lambda>-True]` | 12,2 s | 13,8 s | 12,3 s |

**Más de un minuto:** ninguna. La más lenta, la del observatorio (47–55 s), hace a propósito 3
rondas de ≥ 100 consultas (§2026-11-02).

**Entregable 6 cumplido y T116 ☑.** Las dos condiciones tienen sus tres verdes seguidas: con los
servicios en marcha, las del 2026-10-24 (más tres con carga añadida), que la ◆ del 2026-11-20 da por
buenas; con el equipo descargado, las de hoy. No se ha cambiado ningún umbral de `thresholds.py` ni
se ha borrado ni saltado ninguna prueba. En `juanpablo-cpu` los gates por la cola con los servicios
en marcha salen verdes a diario (`gate-t221`, `gate-t226-cierre` y `gate-t230`, 29 y 30-nov), aunque
son de ramas distintas. Ollama generando queda como medición aparte (◆ 2026-11-20).
