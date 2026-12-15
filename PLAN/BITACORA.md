# Bitácora de sesiones

Una entrada por sesión de trabajo, **añadida al final** (git une las entradas de varios equipos
sin conflicto: `merge=union` en `.gitattributes`). `python -m eim.continuity check` muestra la
más reciente por fecha y su siguiente paso. Formato:

```
## AAAA-MM-DD HH:MM UTC · <identidad del equipo> · <tarea>
- **Hecho:** …
- **Archivos:** …
- **Pruebas:** … → resultado
- **Abierto:** …
- **En curso:** …
- **Siguiente paso:** …
```

## 2026-10-30 04:00 UTC · laptop-i6pf9ovp-fce8d9 · T125 continuidad entre equipos
- **Hecho:** auditoría de dónde vive cada dato (`v2/docs/ALMACENAMIENTO.md`); copia completa nueva
  y verificada `eim_20261030-030349` (1 000 MB, 4 bases, 6,18 M filas) y la más antigua apartada en
  `v2/backups/archivo/`; parches de los worktrees con cambios ajenos + memoria de Claude guardados en
  `v2/backups/proteccion_T125_20261030-0310/`; `eim.continuity` (`check`, `publish`, `offsite`);
  arranque seguro de `eim.operation run`; tarea diaria de copia externa (scripts).
- **Archivos:** `v2/eim/continuity/*`, `v2/eim/operation/__main__.py`, `v2/eim/data/share_git.py`,
  `v2/scripts/{copia_externa,instalar_copia_externa,servicio_continuo}.ps1`, `v2/tests/continuity/*`,
  `v2/docs/{CONTINUIDAD,ALMACENAMIENTO}.md`, `PLAN/{ESTADO_PROYECTO,BITACORA,T125}.md`, `CLAUDE.md`.
- **Pruebas:** `tests/continuity` (28) + share + copias + operación → 127 verdes; `check` real contra
  la carpeta viva → CON AVISOS (copia externa aún no publicada, cambios sin confirmar de otras
  sesiones); ida y vuelta LOCAL de la copia real (1 000 MB → 326 MB en 2 partes en 64 s; descarga +
  verificación 37 s; `restore` en carpeta limpia) → filas idénticas en las 4 bases (6,18 M); clon
  limpio en otra carpeta: sin datos → NO SINCRONIZADO y `eim.operation run` sale con 3 sin crear
  bases; con los datos restaurados → CON AVISOS, sin bloqueos. Gate: ruff OK, 2 425 pruebas
  pasadas y 7 omitidas en 13 min (servicios en marcha).
- **Abierto:** la subida real a GitHub (copia externa + experiencia) la bloqueó el control de
  permisos de la sesión: la ejecuta el usuario; equipo de Juan Pablo sin verificar.
- **En curso:** T31, T45, T78, T104, T116, T117, T125.
- **Siguiente paso:** el usuario ejecuta `v2\scripts\copia_externa.ps1` en la portátil; fusionar el PR de T125, actualizar la carpeta principal e instalar la tarea diaria; en `juanpablo-cpu`, `docs/CONTINUIDAD.md` §2 y §3 A.

## 2026-10-30 14:05 UTC · laptop-i6pf9ovp-fce8d9 · T125 primera publicación real
- **Hecho:** `publish` contra la carpeta viva (con el modo de permisos con aprobación; el automático
  de Claude la bloqueaba): copia externa `eim_20261030-030349` en la versión `eim-copias` de
  `Santivego/eim-shared-data` (326 MB en 2 partes + extras) y experiencia `20261030T030349Z` en
  `machine/laptop-i6pf9ovp-fce8d9`, en 334 s. PR #171 fusionado. T125 → ☑.
- **Archivos:** `PLAN/{STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/status.js`.
- **Pruebas:** `offsite list` → completa, 6 183 230 filas; `offsite pull` en una carpeta vacía (36 s,
  partes + zip + copia verificados) + `backup restore` → filas por tabla idénticas a la copia
  original en las 4 bases; extras con los 3 parches, la memoria de Claude y `data/`; `check` en la
  carpeta viva → copia externa OK (CON AVISOS solo por cambios sin confirmar de otras sesiones).
- **Desplegado (14:50 UTC, con permiso):** `git merge --ff-only origin/main` en la carpeta
  principal (sin reiniciar servicios) e `instalar_copia_externa.ps1` → tarea «EIM - copia externa
  diaria» (20:30 hora local); probada con `Start-ScheduledTask` → salida 0 en 54 s (copia ya en
  GitHub, no la vuelve a subir). El registro salía con los acentos rotos (la consola oculta usa
  ibm850): `copia_externa.ps1` fija ahora la salida de la consola a UTF-8 (llega con el PR #172).
- **Abierto:** `juanpablo-cpu` sin verificar.
- **En curso:** T31, T45, T78, T104, T116, T117, T119.
- **Siguiente paso:** fusionar el PR #172 y `--ff-only` en la carpeta principal; en `juanpablo-cpu`,
  `docs/CONTINUIDAD.md` §2 y §3 A.

## 2026-10-30 23:40 UTC · juanpablo-cpu · T125/T117 llegada del equipo, simulacro e importación
- **Hecho:** diagnóstico de `DESKTOP-93R810K`. El clon está en `C:\Users\jo\Desktop\JP\TRADINGBOT`, con `main` 19 commits atrasado y nada sin subir: las ramas locales `t106`/`t107` ya están en `origin/main`, y solo quedan sin seguir `.claude/settings.local.json` y el informe propio `v2/reports/operation/semana_2026-W43.*`. Es el **caso A** (historial propio). El modo automático de T61 apuntaba al repo viejo `jupavego/eim-shared-data` (ramas `machine/juanpablo` y `machine/juanpablo-cpu`). No hay `D:/eim-bots`. Corrían el recolector de microestructura, la captura HFT y Vite; la API, la operación y los líderes estaban parados (último latido de la operación: 2026-10-29 16:31 UTC). La tarea «EIM - servicio continuo (broker simulado)» arrancaba al iniciar sesión.
  - Respaldo en `%USERPROFILE%\EIM_respaldos\20261030-175903`. `-SoloRespaldo` se paró en su verificación (la captura HFT escribe en `micro_hft`, BACKLOG T125 (1)); los mismos pasos, completados a mano, dan 346 archivos y 432 642 449 B idénticos sin `micro_hft`, y el bundle de ramas verificado. Copia del sistema: `eim_20261030-230202` **íntegra**.
  - `git pull --ff-only` (`ebf3900` → `f44cae5`). Locks sin cambios: el simulacro de pip no instala nada, `pip check` y `npm ls` salen bien y se reinstaló el paquete editable; `npm ci` no se ejecutó porque Vite estaba en marcha.
  - Con permiso del usuario: tarea de inicio **desactivada**, `data/share_repo` apartado a `share_repo.jupavego-20261030` (BACKLOG T125 (2)), `share setup --git-url https://github.com/Santivego/eim-shared-data.git --machine juanpablo-cpu`, `export` → rama `machine/juanpablo-cpu` en Santivego (`0105753`, `20261030T231112Z`, 29 s) y `import` en simulacro (100 s).
  - Con el visto bueno del usuario al simulacro: `import --apply --from laptop-i6pf9ovp-fce8d9` con los servicios parados, sobre la misma foto (`730dce4`), en 124 s. Salieron las mismas cifras. Copia previa en `backups/pre-import_20261030T232551Z-juanpablo-cpu`; veredictos recalculados (208 intentos).
- **Archivos:** `PLAN/{BITACORA,ESTADO_PROYECTO,BACKLOG}.md`.
- **Pruebas:**
  - `backup verify` → 4 bases, 561 909 filas (reports 116 631, paper 18 716, leaders 232 639, obs 193 923).
  - `eim.continuity check` → **CON AVISOS**: 2 archivos sin confirmar y sin copia externa propia; datos, copias, código (`main @ f44cae5`) y seguridad OK.
  - `git ls-remote` de Santivego antes del export: solo `machine/laptop-i6pf9ovp-fce8d9` (identidad libre). Después: más `machine/juanpablo-cpu`. La rama del repo viejo no cambió (`a54bc4f`).
  - Simulacro desde `laptop-i6pf9ovp-fce8d9` `20261030T030349Z` (nuevas / ya estaban / conflicto / incompat.): reports 12 517 / 589 / 1 242 / 0 · sim_trades 41 / 3 / 1 / 0 · paper_ctx 35 499 / 8 / 3 449 / 0 · val_versions 0 / 191 / 0 / 0 · val_windows 104 / 87 / 0 / 0 · leaders 15 / 0 / 0 / 0 · leader_fills 2 807 174 · leader_funding 35 772 · leader_leverage 4 · leader_positions 35 444 · leader_follow 2 129 264 · leader_recon 87 924 · leader_gaps 16 623 · copy_journal 33 992 (líderes: todo nuevas). **Total: 5 194 373 nuevas, 878 ya estaban, 4 692 en conflicto, 0 incompatibles.** Las bases y los WAL no cambiaron (mismos bytes y fechas).
  - Gate: ruff OK; 2 425 pruebas pasadas, 7 omitidas y 0 fallidas en 13,4 min, con el recolector y la captura HFT en marcha.
  - Tras aplicar, cada tabla importada creció exactamente en sus «nuevas»: líderes +5 146 212, paper_ctx +35 499, reports +12 517, val_windows +104, sim_trades +41. `share_conflicts` sumó +1 243 (reports) y +3 449 (paper). El recálculo añadió 104 `val_verdicts`, 486 filas de `paper_ledger` y 1 `paper_view_snapshot`. `backup verify` de `eim_20261030-232849` → **íntegra**, 10 955 952 filas (reports 142 992, paper 93 965, leaders 10 525 072, obs 193 923). `leaders.duckdb` pasó de 88 MB a 1,27 GB.
  - Arranque (con permiso, 23:35 UTC). Modo automático **apagado** antes, como en la portátil: `share_config.json` apartado, y `GET /v2/share/status` → `enabled: false`. `servicio_continuo.ps1 -ConWeb` lanzado por WMI. API sana en 8 s (`SIMULADO`, «operando», 19 agentes). El primer ciclo del bróker falló al leer una hora de microestructura que la operación compactaba en ese instante (`micro_compactada`, 23:37:43); el reintento se puso al día con ~31 h de velas en ~17 min, y el cierre de las 00:00 UTC se analizó solo (15m/1h/4h, sin error). Operación: 23 ciclos, 0 fallos. Líderes: 17/17 listos y tablero fresco. Arbitraje: escaneo cada ~11 s. Microestructura y HFT con latido (`dropped` 0). Proyección con 3 escenarios. Operaciones sugeridas: «sin validadas» (89 en observación, 15 rechazadas; puerta T49). La interfaz se dibuja «EN VIVO»; vista del bróker: 38 914 velas (1 105 en vivo) y 270 operaciones, 77 % ganadas. Tras abrir la interfaz se resolvieron los avisos «sin latido» de precio en vivo y difusor. Siguen degradados por datos, como antes del reinicio: liquidaciones (cobertura 54 %), microestructura (huecos de secuencia), VWAP mensual parcial y literatura. Hoja de ruta viva republicada (`build_roadmap.py`: 125 tareas, 79 hechas).
- **Abierto:** la importación manual no anota `data/share/state_*.json` (BACKLOG T125 (5)); con el modo automático apagado no hace falta. Revisar `share_conflicts` fila a fila (nota T117 §6.6). Este equipo no tiene copia externa ni Freqtrade.
- **En curso:** T31 (portátil; aquí corre una operación en papel propia), T45, T78, T104, T116, T117, T119.
- **Siguiente paso:** la portátil hace su simulacro sobre `machine/juanpablo-cpu`; decidir si `juanpablo-cpu` opera a diario (reactivar la tarea de inicio e instalar `instalar_copia_externa.ps1`, que también publica su experiencia).

## 2026-10-31 07:18 UTC · juanpablo-cpu · T31/T78/T116/T117/T119 tareas en curso desde este equipo
- **Hecho:** por decisión del usuario, las tareas que estaban en curso en la portátil siguen desde aquí.
  - **Operación diaria:** la tarea «EIM - servicio continuo (broker simulado)» está reactivada (al iniciar sesión) y se instaló «EIM - copia externa diaria» (20:30 hora local, ~01:30 UTC). La primera copia externa, a mano, es `eim_20261030-232849` (581 MB en 3 partes). La exportación de la experiencia falló con HTTP 408 al subir 243 MB, y el reintento dijo «PUBLICADO» sin subir nada (BACKLOG T125 (6)). Se subió a mano con `http.postBuffer` grande → `machine/juanpablo-cpu` = `87a7426`.
  - **T31:** corrida propia de este equipo desde el 2026-10-30 23:35 UTC hasta el 2026-11-27. La de la portátil sigue en paralelo.
  - **T117:** desde aquí se comprobó la idempotencia y se hizo el simulacro en sentido portátil. La unión es conmutativa.
  - **T119 ☑:** la API y la CLI dan la misma puntuación.
  - **Copias de `leaders.duckdb`:** las copias en caliente `eim_20261031-000042` y `-002221` salieron **sin `leaders.duckdb`**: la instantánea del servicio de líderes se quedó sin memoria con el tope de 1 GB y una base de 1,27 GB. Con permiso: `EIM_DUCKDB_MEMORY=2GB` (variable de usuario) y reinicio solo del servicio de líderes. La API, la operación, el bróker y los recolectores siguieron en marcha y `/v2/health` respondió `ok` todo el rato. Resultado: `eim_20261031-005644` completa (BACKLOG T125 (7)).
  - **T78:** contraste con la QC de la portátil (viaja en su copia externa `eim_20261030-030349`). Aquí rinde mejor; lo que le resta horas es la carga local. Ventana de 72 h: del 2026-10-31T08 al 2026-11-03T07 UTC (72 horas completas: de las 08:00 UTC del 31-oct a las 08:00 UTC del 3-nov), abierta tras los gates de T116 y la copia externa repetida.
  - **T116:** las 3 corridas «con Ollama real» que quedaban pendientes, con `qwen3:4b` generando sin parar y los servicios en marcha. **No salen verdes**, pero todos los fallos son de pruebas con plazo de tiempo o latidos.
  - **Copia diaria del 2026-10-31:** la tarea de las 01:36 UTC falló por la carga de T116: TLS con GitHub agotado, `git ls-remote` a 300 s y `git rev-parse` a 60 s (BACKLOG T125 (8)). La copia local de ese día quedó verificada. Repetida a mano a las 07:09 UTC (la misma copia diaria aprobada): `eim_20261031-005644` subida (589 MB en 3 partes, con líderes) y experiencia `20261031T005644Z` publicada, `machine/juanpablo-cpu` = `35cc71e` (comprobado con `git ls-remote`). Su *bundle* de ramas solo locales falló por una ruta relativa (BACKLOG T125 (9)).
  - **Suspensión:** a petición del usuario se comprobó que no detiene los procesos. Plan «Alto rendimiento»: suspender e hibernar «Nunca», con corriente y con batería; 0 suspensiones, reanudaciones o reinicios en las 24 h previas. Windows Update sin reinicio pendiente (horas activas 8–17 hora local). La app de Claude mantiene el equipo despierto mientras trabaja. No se cambió ningún ajuste del sistema.
- **Archivos:** `PLAN/{BITACORA,STATUS,ESTADO_PROYECTO,BACKLOG}.md` y la hoja de ruta regenerada.
- **Pruebas:**
  - T117, idempotencia: la misma foto sobre la copia posterior da 0 nuevas en las 14 tablas. Sentido portátil (copia `eim_20261030-030349` y exportación `20261030T232849Z`): 217 084 nuevas, 5 195 251 ya estaban (= lo aplicado aquí), los mismos 4 692 conflictos y 0 incompatibles.
  - T119: API viva (`GET /v2/bots/scorecard`, corte 00:00 UTC, `vigente`) frente a la CLI sobre la copia en caliente `eim_20261031-002221` (corte 00:15 UTC). Mismos 24 intentos de Holm (id, veredicto, n, p bruto, p Holm, retirado, control), mismos estados por bot y mismo resumen (11 informan, 0 votan).
  - Copia `eim_20261031-005644`: `backup verify` → **íntegra**, 1 565 MB, líderes 10 589 988 filas. La instantánea de líderes tardó 410 s con el equipo cargado.
  - T78: antes de la ventana, 19 de 32 horas completas (59 %). En las 11 horas en que capturaban los dos equipos (28-oct 23 UTC a 30-oct 01 UTC), la portátil completó 0 (24–122 silencios por hora) y este equipo 6 de las 9 que llevaba capturando. Las 2 horas que fallan en ambos (28-oct 23 y 29-oct 23 UTC, con desconexiones) son eventos de Binance.
  - T116: 3 corridas de 00:32 a 03:38 UTC con 324 generaciones de Ollama. `ruff` limpio en las 3. `pytest`: 2, 1 y 10 fallos, en 63,8, 36,2 y 85,8 min (las de la portátil, 11–20 min). Fallan `test_emit` (sobrecarga del ciclo, las 3; dos procesos), `test_obs_api` (100k eventos), `test_hft_risk` (p99), 3 de `test_service_heartbeats` y 3 de `test_paper_api`. Los 11 casos pasan aislados en 63 s con los servicios en marcha.
- **Abierto:** BACKLOG T125 (6)–(9). T116: decidir si el gate debe aguantar Ollama generando (margen de las pruebas con plazo). T117: revisar `share_conflicts` fila a fila. La copia externa diaria (~01:30 UTC) cae dentro de la ventana de T78. Conviene pausar Windows Update durante la ventana: lo hace el usuario.
- **En curso:** T31 (aquí y en la portátil), T45, T78 (ventana del 2026-10-31T08 al 2026-11-03T07 UTC (72 horas completas: de las 08:00 UTC del 31-oct a las 08:00 UTC del 3-nov), abierta tras los gates de T116 y la copia externa repetida), T104, T116, T117.
- **Siguiente paso:** al cerrar la ventana de T78, leer `data/micro_hft/qc/symbol=BTCUSDT/summary.json` y anotar la aceptación en `STATUS.md`. Después, T104 (corte de red provocado y línea base de 7 días) y T116 con el equipo descargado (◆ permiso para parar servicios).

## 2026-10-31 07:45 UTC · juanpablo-cpu · T62 motores locales (auditoría y banco)
- **Hecho:** T62 de ☐ a ◐, en la rama `claude/t62-motores-locales` (worktree aparte: en la carpeta principal trabajaba la sesión de T116).
  - Auditoría en 5 grupos paralelos, solo lectura (nada instalado ni ejecutado de terceros): captación+ASR, escenas/OCR/VLM, motores, LLM+embeddings y marcos. Licencia de código y de pesos por tamaño concreto, SHA/digest a fijar, red/telemetría, pickle/código remoto e instalación en Windows → `PLAN/notas/T62_auditoria.md`: 14 alertas, veredictos por eslabón, lista aprobada **propuesta** y detalle con evidencia enlazada.
  - Verificado aquí: el `qwen3:4b` instalado es la variante *Thinking* (su plantilla abre `<think>` siempre); `ollama serve` reescribió `~/.ollama/cache/model-recommendations.json` sin la app abierta, y en el código v0.40.11 `OLLAMA_NO_CLOUD` corta esa consulta.
  - Banco `v2/scripts/localai_bench.py` + `localai_bench_{sys,score,llm,engines,frames,vision,audio,report}.py`: LLM (velocidad, memoria, 10 transcripciones es/en con afirmaciones esperadas, dos con texto dirigido al modelo), Ollama frente a `llama-server` con el mismo GGUF (lanzado en 127.0.0.1 con `--offline --no-webui --api-key`), GPU (`num_gpu=0` frente a automático), Pydantic AI frente a la validación propia, escenas sobre un video con cortes conocidos, OCR y VLM sobre 36 fotogramas sintéticos con cifras conocidas (es/en, claro/oscuro, 480p JPEG), ASR (factor de tiempo real y WER contra referencia corregida, un proceso por modelo) y embeddings; presupuesto derivado que separa lo medido de lo supuesto. Sin red salvo 127.0.0.1; nunca descarga.
  - Postura ante YouTube propuesta (`v2/docs/SEGURIDAD.md`), reglas de seguridad de motores locales, instalación mínima (`v2/docs/OPERACION.md` §7 y variables en §2) y extras `[video]`/`[localai]` con versiones exactas (`v2/pyproject.toml`).
- **Medido** (`v2/reports/localai/bench_juanpablo-cpu.md`, servicios de EIM en marcha: API 1,8 GB, líderes 0,9 GB, recolectores 0,2 GB; 5,0 GB libres de 16): el filtro de escenas de ffmpeg halla el 20 % de los cortes con umbral 0,3 y el 43 % con 0,05, sin falsos positivos (0,3 s por minuto de video). **No se pudo medir nada con Ollama:** vive en `Z:` (`\DESKTOP-TVD562Q\USB`), que cayó hacia las 07:00 UTC; el servidor sigue respondiendo, pero una petición de 1 token quedó colgada 150 s sin runner.
- **Archivos:** `PLAN/notas/T62_auditoria.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `v2/scripts/localai_bench*.py`, `v2/scripts/localai_data/claims_cases.json`, `v2/tests/localai/`, `v2/reports/localai/bench_juanpablo-cpu.{json,md}`, `v2/docs/{SEGURIDAD,OPERACION}.md`, `v2/pyproject.toml`.
- **Pruebas:** `tests/localai/test_bench.py` (8: lectura de cifras es/en, WER, normalización, puntuación de afirmaciones con niveles inventados, datos válidos, presupuesto parcial y vacío, fotogramas deterministas, informe con secciones a medias). Gate: ruff OK; 2 433 pasadas, 7 omitidas, 0 fallidas en 12,1 min con los servicios en marcha.
- **Abierto:** ◆ el usuario decide la lista (motores, licencias de pesos) y la postura ante YouTube; permiso para instalar en disco local (`EIM_LOCALAI_DIR`; este equipo no tiene E:) y bajar pesos (≈ 9 GB en total con Ollama); muestras de audio es/en con 3 min corregidos a mano. Nada commiteado.
- **En curso:** T31 (portátil), T45, T62, T78, T104, T116, T117, T119.
- **Siguiente paso:** con el visto bueno, instalar según `OPERACION.md` §7 y correr las tres órdenes de verificación aquí y en la portátil (equipo de referencia); con eso, completar el presupuesto y cerrar T62.

## 2026-10-31 15:00 UTC · juanpablo-cpu · T62 instalación y banco completo
- **Hecho:** el usuario aprobó la lista y la instalación («Sí, instala»); T62 sigue ◐ (rama `claude/t62-motores-locales`).
  - Instalado en `C:\eim-localai` (12 GB; este equipo no tiene E:) según `v2/docs/OPERACION.md` §7: Ollama v0.40.11 (zip con SHA-256 `bda4a493…` = `sha256sum.txt`; firmado por Ollama Inc.), llama.cpp b12018 CPU (`205755a9…` = *digest* de la release; sin firma), Tesseract 5.5.3 extraído con 7-Zip sin ejecutar el instalador (`bee9e343…`) + `eng/spa/osd` de `tessdata_best@e12c65a9` (SHA de blob comprobado); modelos `qwen3:4b-instruct` `0edcdef34593`, `qwen3-vl:2b-instruct-q4_K_M` `afc393e3572c`, `qwen3-embedding:0.6b` `ac6da0dfba84` (= auditoría); faster-whisper small `536b0662…` y turbo `0a363e91…` por revisión; entorno aparte con `[video,localai,library]`, `pip check` y `pip-audit` limpios.
  - El Ollama nuevo corrió en 127.0.0.1:**11435** solo durante el banco (lanzado a mano, `OLLAMA_NO_CLOUD=1`: «Ollama cloud disabled: true»; parado al terminar); el de `Z:` sigue ocupando el 11434 y `EIM_OLLAMA_EXE` apunta a él (sin tocar: ◆).
  - Banco corregido al medir: el prompt tok/s de Ollama salía ×13 inflado (reusa el prompt de su caché y cuenta igual sus tokens) → prefijo único por repetición; el presupuesto tomaba el OCR más rápido y no el que lee → por recall; VLM con subconjunto, lado máximo y corte por RAM libre < 1,5 GB; una sección que falla queda anotada y no tumba la corrida; faster-whisper desde la carpeta con revisión fijada; `av==18.1.0` (PyAV 19 rompe faster-whisper 1.2.1, SYSTRAN/faster-whisper#1589); Pydantic AI 2.x usa `retries`.
- **Medido** (`v2/reports/localai/bench_juanpablo-cpu.md`, con API 1,7 GB, líderes 1,1 GB y recolectores en marcha): `qwen3:4b-instruct` JSON 100 %, precisión 79 %, recall 85 %, 0 niveles inventados, 13 s/caso, prompt ≈ 45 tok/s, generación ≈ 8 tok/s, pico 4,5 GB · Ollama ≈ llama.cpp (8,1 ↔ 7,4 tok/s; 3,4 ↔ 2,6 GB) · GPU ×0,93 · Pydantic AI = validación propia (no se adopta) · RapidOCR 99 % de cifras a 1,5 s (Tesseract 57 %) · escenas ffmpeg 20–43 %, PySceneDetect 20 % · VLM 2B: aciertos altos pero 66 s/fotograma y 8,8 GB (dejó el equipo sin memoria dos veces; se cortó a mano y después con el corte automático) · faster-whisper small ×0,15–0,18 del tiempo real, turbo ×0,52–0,60 (audio sintético con el TTS de Windows sobre los casos del banco: el WER de 19–23 % no vale como calidad) · embeddings 36 s/100 textos · presupuesto ≈ 95 videos de 20 min por noche sin VLM (39 con VLM).
- **Visto al instalar:** el runner que lanza Ollama es un `llama-server` en un puerto efímero de 127.0.0.1 sin clave y con CORS `*` (alerta 10 ampliada, `docs/SEGURIDAD.md`).
- **Archivos:** `PLAN/notas/T62_auditoria.md` (alertas 9, 10, 14 y 15 nueva; tabla de lo medido), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `v2/scripts/localai_bench{,_audio,_engines,_llm,_report,_score,_vision}.py`, `v2/tests/localai/test_bench.py`, `v2/reports/localai/bench_juanpablo-cpu.{json,md}`, `v2/docs/{OPERACION,SEGURIDAD}.md`, `v2/pyproject.toml`.
- **Pruebas:** `tests/localai/test_bench.py` 9 (nueva: sección rota anotada e informe que la muestra; presupuesto sin VLM). Gate: ruff OK (`eim tests scripts`); 2 434 pasadas, 7 omitidas, 0 fallidas en 12,9 min, con los servicios de EIM en marcha.
- **Abierto:** ◆ postura ante YouTube; banco en el equipo de referencia (7,9 GB); muestras de audio reales con 3 min corregidos a mano; ◆ pasar el Ollama del sistema a `C:\eim-localai` (parar el de `Z:`, variables de usuario, puerto 11434). Nada commiteado.
- **En curso:** T31 (portátil), T45, T62, T78, T104, T116, T117, T119.
- **Siguiente paso:** correr las órdenes de `OPERACION.md` §7 en la portátil; con eso y la postura ante YouTube, cerrar T62 y empezar T63.

## 2026-11-01 21:40 UTC · juanpablo-cpu · T126 director de recursos (fase 1)
- **Hecho:** a pedido del usuario, diagnóstico de por qué fallan las corridas de días en este equipo (i5-6400, 4 núcleos, 16 GB) y fase 1 del arreglo en la rama `claude/t126-director-fase1`, **sin desplegar** (los servicios en marcha no se tocaron).
  - **Diagnóstico** (detalle en `PLAN/T126.md`):
    - La ventana de 72 h de T78 se perdió el 31-oct a las 13–14 UTC, cuando el equipo se saturó con la prueba de un modelo de visión de T62.
    - A las 21:46 UTC hubo un apagado forzado: botón de encendido durante una suspensión, con el inicio rápido activo.
    - Después, ~23 h sin servicios: las tareas del EIM solo arrancan al iniciar sesión.
    - La tarea programada dejaba los 26 procesos del EIM en BELOW_NORMAL, captura incluida, por debajo de cualquier programa abierto.
    - 34 alertas falsas de latido al día.
    - Restos de pruebas de juegos (NVIDIA Overlay, FrameView SDK) a decisión del usuario.
  - **Prioridades por nivel** (`eim/operation/priority.py`): captura en vivo en ABOVE_NORMAL, API, líderes y vigilantes en BELOW_NORMAL, mantenimiento, gate, copias y Ollama en IDLE. Se activa solo con `EIM_PRIORITY=on` (lo fija `servicio_continuo.ps1`). Para trabajos a mano: `python -m eim.operation.priority run batch -- <orden>`.
  - **Cadencias reales en el catálogo:** almacén de velas 3600 s y bróker 300 s.
  - **Arranque al encender:** `instalar_inicio_automatico.ps1 -AlEncender` registra una tarea S4U, sin necesidad de iniciar sesión. El lanzador ya no duplica nada con dos arranques a la vez.
  - **T78 por racha:** `hft_ops --streak` y `t78_streak` en el resumen. La mejor racha real es de 9 h (31-oct 04–12 UTC).
- **Archivos:**
  - `v2/eim/operation/priority.py` y los 9 puntos de arranque (`api/main.py`, `collectors/{binance_ws,hft_ws,liq_ws,supervise,hft_supervise}.py`, `leaders/cli.py`, `operation/__main__.py`).
  - `v2/eim/data/collectors/hft_ops.py` y `v2/eim/observability/catalog/components_flow.py`.
  - `v2/scripts/{servicio_continuo,instalar_inicio_automatico}.ps1`.
  - `v2/tests/{operation/test_priority,data/test_hft_streak}.py` y `v2/tests/observability/test_obs_alerts.py`.
  - `v2/docs/OPERACION.md`, `CLAUDE.md`, `PLAN/{T126,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md` y la hoja de ruta.
- **Pruebas:** gate con la herramienta nueva (`priority run batch`, el intérprete real en IDLE, comprobado en vivo) y los servicios en marcha: ruff limpio; 2 436 pasadas, 7 omitidas y 0 fallidas en 12 min 39 s. Pruebas nuevas: niveles en subprocesos (la captura sube, el mantenimiento baja y se restaura, la API queda en BELOW_NORMAL, `run` deja a los hijos en IDLE), todo papel declarado con nivel, racha de T78 (5) y las dos alertas sin saltar a su ritmo normal. Los dos scripts se analizan sin errores, y la detección del vigilante de la API y de Vite encuentra los procesos reales. Racha calculada sobre los JSON de QC de la carpeta viva (solo lectura): 57 horas auditadas, la mejor de 9 h.
- **Abierto:** ◆ desplegar (reiniciar los servicios con el código nuevo) y registrar la tarea al encender desde una consola de administrador. Ajustes de Windows del usuario: inicio rápido, botón de encendido y, opcionalmente, exclusión de `v2\data` en Defender. Fases 2–3 en BACKLOG T126.
- **En curso:** T31, T45, T78 (sin ventana fija: por racha), T104, T116, T117, T126.
- **Siguiente paso:** con permiso del usuario, fusionar el PR, `git merge --ff-only origin/main` en la carpeta principal, reiniciar los servicios por la tarea y comprobar las clases de prioridad. Después, dejar correr la captura y leer `hft_ops --streak` hasta las 72 h.

## 2026-11-01 21:40 UTC · juanpablo-cpu · T126 despliegue de la fase 1
- **Hecho:** con permiso del usuario se desplegó la fase 1.
  - PR #175 fusionado (`efda32c`) y `git merge --ff-only origin/main` en la carpeta principal.
  - A las 21:34 UTC se detuvieron los 4 vigilantes y luego sus 5 servicios: 18 procesos con su lanzador, ninguno quedó vivo.
  - Se relanzó todo con `Start-ScheduledTask` de la tarea de inicio de sesión (resultado 0). Vite, la hoja de ruta, el icono y «equipo despierto» siguieron en marcha y el script no los duplicó.
- **Archivos:** `PLAN/{BITACORA,STATUS,ESTADO_PROYECTO,BACKLOG}.md`.
- **Pruebas:**
  - Prioridades medidas en los procesos reales: `binance_ws`, `hft_ws` y `liq_ws` en **AboveNormal**; la API, `leaders run`, los vigilantes y `eim.operation run` en **BelowNormal**. Antes estaban los 18 en BelowNormal.
  - La API respondió `ok` en SIMULADO, «operando», con 19 agentes, a los 12 s; 4 ciclos sin error y 0 reinicios.
  - A los 4 min: latidos de líderes 11 s y bróker 51 s, sin error. Captura HFT sincronizada, 0 mensajes perdidos, 0 silencios y 1/1 verificación del libro igual a Binance.
  - Un solo Vite, una sola hoja de ruta y un solo vigilante de la API.
  - Alertas al arrancar: «Precio en vivo» y «Difusor» sin latido, que salen en cada arranque hasta que se abre la interfaz, y «Protección en estado inconsistente: agresivo BTCUSDT», el diario de T110 que se repite en cada arranque desde el 31-oct. Ninguna la causa T126.
- **Abierto:** ◆ registrar `instalar_inicio_automatico.ps1 -AlEncender` desde una consola de administrador. Ajustes de Windows del usuario. Fases 2–3 en BACKLOG T126. La hora 21 UTC del 1-nov saldrá incompleta por el reinicio.
- **En curso:** T31, T45, T78 (por racha desde las 22 UTC del 1-nov), T104, T116, T117, T126.
- **Siguiente paso:** leer `python -m eim.data.collectors.hft_ops --root data --streak` a diario; T78 se cumple en cuanto la racha llegue a 72 h, como pronto el 2026-11-04 22 UTC.

## 2026-11-01 21:55 UTC · juanpablo-cpu · T126 tarea al encender
- **Hecho:** el usuario registró «EIM - servicio continuo al encender» desde una consola de administrador. Comprobado: estado `Ready`, S4U con el usuario `jo`, nivel limitado, disparo al arrancar con 2 min de retraso y la acción de `servicio_continuo.ps1 -ConWeb`. La tarea de inicio de sesión se conserva.
- **Pruebas:** `Start-ScheduledTask` con los servicios en marcha. Salió con código 0 en ~3 s: 23 procesos del EIM antes y 23 después, ninguno nuevo y ninguno parado. El registro operativo del Programador está desactivado (lo normal en Windows 10), así que no hay más rastro de la ejecución.
- **Abierto:** el arranque desde cero sin sesión iniciada solo se verá en el próximo reinicio real. Si Vite no levanta (PATH de `npm` en S4U), la interfaz llega al iniciar sesión. Los ajustes de Windows siguen pendientes del usuario.
- **Siguiente paso:** tras el próximo reinicio, comprobar que los servicios arrancaron antes de iniciar sesión (`proceso_lanzado` en `data/operation/logs/op-*.jsonl` unos 2 min después del arranque).

## 2026-11-01 22:00 UTC · juanpablo-cpu · T126 ajustes de Windows
- **Hecho:** el usuario hizo los ajustes de Windows (Claude no cambia ajustes del sistema; solo los comprobó). Desactivó el inicio rápido: `HiberbootEnabled` 0, leído del registro. Excluyó `C:\Users\jo\Desktop\JP\TRADINGBOT\v2\data` del análisis de Defender, comprobado en su captura de Seguridad de Windows. El botón de encendido sigue en «Apagar» (`PBUTTONACTION` 3), que sin inicio rápido es un apagado completo.
- **Causa del 31-oct confirmada:** con el botón en «Apagar» y el inicio rápido activo, pulsarlo inicia una hibernación del núcleo. Por eso el evento 41 marca `SleepInProgress=1`: esa transición se colgó y la segunda pulsación cortó la corriente.
- **Archivos:** `PLAN/{ESTADO_PROYECTO,T126,BITACORA}.md`.
- **Abierto:** ver el primer reinicio real (servicios ~2 min tras encender, sin iniciar sesión). Restos de juegos en NVIDIA App a decisión del usuario.
- **Siguiente paso:** seguir la racha de T78 con `hft_ops --streak`.

## 2026-11-01 22:15 UTC · juanpablo-cpu · T126 en la hoja de ruta
- **Hecho:** a pedido del usuario, el director de recursos entra en la hoja de ruta con su avance. Nueva fase 21 «Capacidad del equipo y procesos largos» con T126 (fase 1, ☑), T127 (fase 2: registro de consumo y cola de trabajos pesados con pausa, reanudación y puntos de control) y T128 (fase 3: un recolector por fuente, retención de líderes, ganchos fuera de la API, menos ruido; ◆ qué historial de líderes se conserva y qué restos se borran). Los ítems de la línea T126 del BACKLOG quedan repartidos entre las dos.
- **Archivos:** `PLAN/{T126,T127,T128,STATUS,00_MASTER,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`.
- **Pruebas:** `build_roadmap.py` sin tareas huérfanas (128 tareas, 81 hechas); hoja de ruta viva comprobada en el navegador.
- **Siguiente paso:** T127 y T128 están «Listas»; empezar por T127, antes comprobando el primer reinicio real.

## 2026-11-01 22:45 UTC · juanpablo-cpu · T126 prueba del reinicio y del arranque desde la sesión 0
- **Hecho:**
  - **Reinicio real a pedido del usuario** (arranque a las 22:08:34 UTC). Windows inició sesión solo a los 8 s (inicio de sesión automático tras un reinicio voluntario), así que actuó la tarea de inicio de sesión: vigilante a las 22:09:57 y API a las 22:10:46. La tarea al encender, a las 22:10:10, esperó el cerrojo y no lanzó nada (salida 0). Al arrancar se disparó también la copia externa diaria, que el 31-oct no llegó a correr: `eim_20261101-221145` publicada (622 MB, salida 0, 733 s).
  - **Arranque en frío desde la sesión 0**, simulado con permiso del usuario. Se detuvieron los 25 procesos (servicios, Vite y «equipo despierto») a las 22:25:03 UTC y se lanzó a mano la tarea al encender. En 19 s escuchaban la API y Vite (salida 0), y luego quedaron API `ok`, líderes, captura HFT sincronizada (1/1 verificación) e identidad `juanpablo-cpu`, sin errores en los registros. Todo en la sesión 0, con la prioridad base correcta: 3 procesos en AboveNormal (los recolectores) y 17 en BelowNormal.
  - **Hallazgo:** desde la sesión del usuario no se puede leer la línea de órdenes, la prioridad ni la hora de inicio de los procesos de la sesión 0 (sí la prioridad base por WMI, los puertos y los cerrojos). `servicio_continuo.ps1` detectaba los servicios por la línea de órdenes, así que al iniciar sesión después de un arranque en frío habría lanzado otro recolector de liquidaciones (sin cerrojo: dos escritores) y otro «equipo despierto». El resto lo frenaban sus cerrojos o los puertos, pero tocando sus registros abiertos.
  - **Arreglo:** cerrojo de instancia en `liq_ws` y en `eim.operation run`, cerrojo global en `mantener_despierto.ps1`, y `Ocupado` en el lanzador, que consulta el cerrojo de cada servicio (visible desde cualquier sesión) antes de lanzarlo. Si el cerrojo global del lanzador no se puede abrir, espera 30 s.
- **Archivos:** `v2/eim/data/collectors/liq_ws.py`, `v2/eim/operation/__main__.py`, `v2/scripts/{servicio_continuo,mantener_despierto}.ps1`, `v2/tests/operation/test_instance_locks.py`, `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`.
- **Pruebas:** la comprobación `Ocupado` contra los cerrojos reales de la sesión 0 da ocupados los 5 que existían y libre un archivo de prueba. 3 pruebas nuevas (vigilante duplicado, liquidaciones duplicadas, y `Ocupado` de PowerShell frente a `instance_lock` de Python) más las relacionadas: 31 pasadas. Los dos scripts se analizan sin errores. Gate en Idle con los servicios en marcha: ruff limpio; 2 439 pasadas, 7 omitidas y 0 fallidas en 14 min 12 s.
- **Abierto:** ◆ desplegar (reiniciar los servicios; hoy corren en la sesión 0 con el código anterior, sin el cerrojo de liquidaciones: no cerrar ni abrir sesión hasta desplegar). La racha de T78 cuenta desde las 23 UTC del 1-nov.
- **Siguiente paso:** fusionar, desplegar y comprobar que una ejecución de la tarea de inicio de sesión con todo en marcha no lanza nada.

## 2026-11-02 02:55 UTC · juanpablo-cpu · T126 despliegue de los cerrojos de instancia (PR #180)
- **Hecho:**
  - Fusionado el PR #180 (`d23d030`) con permiso del usuario, y main actualizada en la carpeta principal.
  - **Detener los servicios de la sesión 0:** desde la sesión del usuario, sin elevar, `Stop-Process` dio «Acceso denegado» en los 25 procesos y no se detuvo ninguno. El usuario ejecutó, en un PowerShell de administrador, un script de un solo uso: detiene los procesos del usuario en la sesión 0 (vigilantes antes que sus hijos), relanza con la tarea al encender y espera a la API.
  - **Relanzado** a las 02:48:07 UTC en la sesión 0: 25 procesos, 3 recolectores en AboveNormal y el resto en BelowNormal; los 5 cerrojos (vigilantes de la API, líderes, microestructura y HFT, y liquidaciones) tomados, y los de la API y las liquidaciones solo existen con el código nuevo. API `ok` (19 agentes, SIMULADO, operando), interfaz y hoja de ruta escuchando.
  - **Prueba sin duplicados:** la tarea de inicio de sesión, lanzada con todo en marcha, terminó en 8 s (salida 0) con los mismos 26 procesos y sin reabrir ningún registro. El lanzador, ejecutado a mano, da «ya corre: no se lanza otro» en cada servicio; el segundo «equipo despierto» sale por su cerrojo global.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`, `v2/docs/OPERACION.md`.
- **Pruebas:** las del PR #180 (gate verde: 2 439 pasadas, 7 omitidas) y las comprobaciones de arriba.
- **Abierto:**
  - **Parar los servicios de la sesión 0 sin elevar:** «Parar servicio» del icono no los alcanza (entregable 5 de T127).
  - Avisos tras el arranque, ninguno del despliegue: dos «sin latido» transitorios (precio en vivo y difusor de la API) y la alerta de protección inconsistente de BTCUSDT, que sale en cada arranque desde el 31-oct.
  - El lanzador avisa de que Ollama no está instalado (`Z:\Ollama`, la unidad Z: no existe): el agente de contexto queda «sin datos».
  - **Racha de T78:** iba en 3 h (23 a 01 UTC); el corte de ~1 min deja incompleta la hora de las 02, así que cuenta de nuevo desde las 03 UTC del 2-nov y se cumple como pronto el 5-nov a las 03 UTC.
- **Siguiente paso:** dejar correr la captura; revisar la racha con `hft_ops --streak`.

## 2026-11-02 03:25 UTC · juanpablo-cpu · T127 registro de consumo (entregable 1)
- **Hecho:**
  - `eim/operation/usage_win.py` lee con `ctypes`, en una llamada de ~4 ms, todos los procesos del equipo (`NtQuerySystemInformation`): padre, sesión, prioridad base, CPU acumulada y RAM privada, sin abrir ninguno. Así se miden también los servicios de la sesión 0. También lee la CPU del equipo, la memoria y los dueños de los puertos.
  - `eim/operation/usage.py` toma una muestra cada 30 s y la escribe en `data/usage/AAAA-MM-DD.jsonl` (~1,7 KB por muestra; los días cerrados se comprimen; 30 días). Cada parte del EIM sale con su papel por su archivo de observabilidad (`obs/spool/<papel>.<día>.<pid>.jsonl`, válido si es posterior al nacimiento del proceso) o por su puerto; los lanzadores del venv (< 4 MB confirmados) y los vigilantes salen por parentesco. Fuera de `data/operation`, porque la copia diaria copia esa carpeta entera mientras retiene el ciclo.
  - `eim/operation/usage_summary.py` resume cada día (CPU media/p95/máx., RAM libre mínima, horas saturadas, gasto por papel y por programa) y lo cruza con las horas incompletas de la captura HFT. Resultado: cuáles coincidieron con el equipo saturado y cuáles no tienen registro. Nueva sección «Consumo del equipo» en el informe semanal.
  - Lo lanza `servicio_continuo.ps1` (cerrojo `data/usage/usage.lock`, nivel `service`); componente `operation.usage` en el catálogo.
  - **Primera medida (03:10 UTC):** equipo al 22 %; el EIM, 14,4 %. De eso, el recolector viejo de microestructura (`collector`, T23) se lleva **11,4 %** del equipo, frente a 1,2 % de la captura HFT y 1,6 % de la API (dato para T128.1).
- **Archivos:** `v2/eim/operation/{usage,usage_win,usage_summary,priority,report,weekly,supervisor}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/scripts/servicio_continuo.ps1`, `v2/tests/operation/test_usage.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 9 nuevas: atribución sin línea de órdenes, PID reutilizado, CPU como parte del equipo, archivo diario, compresión y poda, resumen cruzado con QC, informe, cerrojo y lectura real de Windows. Además, bucle real de 9 s sobre una carpeta temporal (4 muestras, segunda instancia rechazada con salida 4, coste propio 0,1 % del equipo). Gate verde: 2 448 pasadas, 7 omitidas, 0 fallidas (14 min 41 s en Idle, de 03:18 a 03:33 UTC, con los servicios en marcha: su QC de la hora 03 dirá si estorbó a la captura).
- **Abierto:** desplegarlo no reinicia nada (es un proceso nuevo): basta con lanzar la tarea de inicio de sesión, que solo arranca lo que falta. La sección del informe semanal llega con el próximo reinicio de la API. Siguen pendientes los entregables 2–5 de T127.
- **Siguiente paso:** con permiso, desplegar el registro y, después, la cola de trabajos pesados (entregable 2).

## 2026-11-02 04:10 UTC · juanpablo-cpu · T127 cola de trabajos pesados (entregable 2) y despliegue del registro de consumo
- **Hecho:**
  - **Despliegue del registro de consumo** (PR #182, con permiso del usuario): fusionado y lanzado a las 03:38 UTC con la tarea de inicio de sesión. Esa tarea solo arrancó el muestreador (dos procesos, sesión 1, BelowNormal), sin tocar nada más. Escribe en `data/usage/` cada 30 s con los 11 papeles reconocidos; sus registros de errores están vacíos.
  - **El gate en Idle no estorba a la captura:** el del PR #182 (03:18–03:33 UTC) no dejó ni un hueco ni un descarte en la captura HFT; la cola llegó como mucho a 645 mensajes. El QC de la hora 03 lo confirma: completa, libro usable 100 %, sin huecos, 12/12 verificaciones, con el gate y el despliegue del registro dentro.
  - **Corrección:** la hora 02 UTC del 2-nov salió completa en el QC. El corte del despliegue del PR #180 duró menos de 36 s, dentro del 99 % de cobertura por hora (`qc.COVERAGE_MIN`). La entrada de las 02:55 decía que la rompía. La racha de T78 sigue desde las 23 UTC del 1-nov (5 h con la hora 03) y se cumple como pronto al cerrar la hora 22 UTC del 4-nov.
  - **Cola de trabajos pesados:** `python -m eim.operation.jobs submit --name N -- <orden>` (`eim/operation/jobs{,_store,_proc}.py`). Un ejecutor (cerrojo `data/jobs/runner.lock`) corre un trabajo a la vez: lo hace quien encola si no hay otro, y el siguiente que espera toma el relevo si aquel muere. Se admite con RAM libre ≥ 2 GB, CPU ≤ 80 % y la captura sin presión. Se pausa con todo su árbol (`NtSuspendProcess` sobre cada proceso de un objeto de Windows) si la cola de la captura pasa de 1 000, la escritura se atrasa más de 200, hay huecos o descartes nuevos, la captura se reinicia o la RAM libre baja de 1 GB. Se reanuda tras 90 s sin presión, o a los 15 min si la presión no viene de él. El objeto mata el trabajo si el ejecutor muere (`KILL_ON_JOB_CLOSE`), así que nada queda congelado ni huérfano. Arranca en IDLE, suspendido hasta entrar en el objeto. Registro en `data/jobs/log/`, salida en `data/jobs/out/`, 14 días.
- **Archivos:** `v2/eim/operation/{jobs,jobs_store,jobs_proc}.py`, `v2/tests/operation/test_jobs.py`, `v2/eim/continuity/inventory.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 8 nuevas, que pasaron tres veces seguidas. Cubren la presión según el latido, la pausa real de un trabajo con CPU (el contador se congela) y su reanudación sola, la espera sin margen con cancelación, cancelar uno en marcha, los restos de un ejecutor muerto, el código de salida, el relevo de un segundo `submit` y el árbol en IDLE. Gate **por la propia cola** contra los datos reales: admitido al instante, 2 458 pasadas, 7 omitidas, 0 fallidas, 850 s y 0 pausas (la captura no sufrió). Tras endurecer la lectura del estado (Windows niega leer o reemplazar el JSON mientras el otro lado lo usa: reintentos breves en `Store.save` y `Store.get`), un segundo gate por la cola dio lo mismo en 790 s.
- **Abierto:** entregables 3 (puntos de control de la copia externa), 4 (copia externa por la cola) y 5 (parar los servicios sin elevar).
- **Siguiente paso:** puntos de control de la copia externa.

## 2026-11-02 05:00 UTC · juanpablo-cpu · T127 copia externa reanudable y por la cola (entregables 3 y 4)
- **Hecho:**
  - **Puntos de control de la subida** (`eim/continuity/offsite.py`): antes, cada reintento volvía a comprimir y subía todas las partes de 256 MB, porque los extras cambian entre intentos. Ahora, con `work`, el empaquetado queda en `backups/.continuity/pack-<equipo>__<copia>/` con `pack.json` (partes, SHA-256 y cuáles subieron). El intento siguiente lo reutiliza, salta las partes ya subidas que siguen en GitHub con su tamaño y sube el resto y el `meta` al final; luego borra la carpeta. Los extras quedan los del primer intento. Cada parte se reintenta 3 veces (espera de 20 y 60 s), porque la pausa de la cola puede cortar una conexión. Se borran los empaquetados de copias anteriores del mismo equipo y los temporales de antes. Sin `work`, el comportamiento no cambia. `publish` anota «(retomada: N ya subidas)». Alcance: solo se retoma la misma copia; si la pasada siguiente llega tras la copia diaria de las 00:00 UTC, elige la nueva y la sube entera. El beneficio está en repetir el mismo día y en los reintentos por parte.
  - **Por la cola** (`scripts/copia_externa.ps1`): la lanza con `python -m eim.operation.jobs submit --name copia_externa -- … publish`, así que espera margen, corre en IDLE y se pausa si la captura sufre; `-SinCola` la lanza como antes. La tarea de Windows no cambia. Si la tarea la corta a las 3 h, Windows mata el trabajo con el ejecutor (objeto de la cola) y la pasada siguiente retoma.
  - No se probó lanzando el script real: con otra carpeta de datos, `publish` sigue usando `backups/` y subiría la copia de hoy a GitHub. Se comprobó en PowerShell la orden que compone y cómo la entiende la cola.
- **Archivos:** `v2/eim/continuity/{offsite,publish}.py`, `v2/scripts/copia_externa.ps1`, `v2/tests/continuity/test_offsite_resume.py`, `v2/docs/{CONTINUIDAD,OPERACION}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas, todas sin red:
  - un corte tras 2 partes retoma sin repetirlas;
  - una parte que falla una vez se reintenta en la misma pasada;
  - los extras del primer intento se conservan;
  - una parte perdida en remoto o un empaquetado dañado se suben de nuevo;
  - se limpian los restos de copias anteriores;
  - `publish` dice «retomada».
  La suite de continuidad pasa entera (34). Gate por la cola: 2 464 pasadas, 7 omitidas, 0 fallidas (850 s, 0 pausas).
- **Abierto:** entregable 5 (parar los servicios sin elevar: necesita que el usuario registre una tarea desde una consola de administrador). La próxima copia externa diaria (20:30 hora local) será la primera por la cola: revisar `data/operation/logs/copia_externa.log` y `python -m eim.operation.jobs list`.
- **Siguiente paso:** entregable 5.

## 2026-11-02 05:45 UTC · juanpablo-cpu · T127 parar los servicios sin elevar (entregable 5)
- **Hecho:**
  - **Causa confirmada:** desde la sesión del usuario, `OpenProcess` sobre un servicio de la sesión 0 da error 5 incluso solo para consultar (`PROCESS_QUERY_LIMITED_INFORMATION`) o leer sus permisos. Los procesos de la sesión del usuario tienen `D:(A;;0x1fffff;;;<usuario>)(…;BA)(…;SY)`. Los que lanza la tarea S4U nacen con una lista sin el usuario, aunque corren con su misma cuenta. Por eso ni el lanzador ve su línea de órdenes ni «Parar servicio» los para.
  - **Arreglo:** `eim/operation/proc_access.py`. Cada servicio Python, al arrancar con `EIM_PRIORITY=on` (`priority.apply_role`, que ya llaman todos), añade a su propia lista un permiso para su usuario: terminar, consultar, leer su memoria (para la línea de órdenes por WMI), pausar, esperar y leer sus permisos. No incluye escribir en su memoria ni crear hilos. Es lo que ya tiene cualquier programa de la sesión del usuario. Sustituye a la tarea S4U elevada que proponía T127.md, porque una tarea con privilegios que ejecuta un script editable por el usuario sería una puerta para saltarse el UAC.
  - `scripts/detener_servicio.ps1`: para primero los vigilantes y, 2 s después, los servicios, en cualquier sesión. Sin `-Todo` hace lo mismo que el icono (operación, líderes, interfaz, «equipo despierto»); con `-Todo`, también la captura, el registro de consumo y la hoja de ruta. Al final lista lo que en otra sesión no se deja ver. «Parar servicio» del icono lo usa en vez de su bucle sin orden.
- **Archivos:** `v2/eim/operation/{proc_access,priority}.py`, `v2/scripts/{detener_servicio,icono_bandeja}.ps1`, `v2/tests/operation/test_proc_access.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`.
- **Pruebas:** 3 nuevas, que pasaron 3 veces:
  - **Servicio de la sesión 0 emulado** (lista de permisos solo con SYSTEM):
    - antes es inaccesible y WMI devuelve su línea de órdenes vacía;
    - tras `apply_role` se puede consultar, pausar, leer y terminar, y WMI ve su línea de órdenes;
    - sigue sin poder escribirse ni crearle hilos.
  - Sin `EIM_PRIORITY` no cambia nada.
  - El script para primero el vigilante y luego la API; la captura sigue hasta `-Todo`. `-SoloCon` evita tocar los servicios reales. Gate por la cola: el primero falló solo en `test_emit::test_cycle_overhead_within_budget_even_if_disk_fails`, una prueba de tiempos (68 ms frente a 50 ms con el equipo al 40–75 %, según el registro de consumo). No toca este cambio: aislada pasa 5/5, con y sin él (BACKLOG T127 (1)). El segundo, verde: 2 465 pasadas, 7 omitidas, 0 fallidas (855 s, 0 pausas).
- **Abierto:** ◆ desplegar: hay que reiniciar los servicios, que hoy corren en la sesión 0 con el código anterior, y por tanto parar la captura. Se hará cuando se cumpla T78, como pronto al cerrar la hora 22 UTC del 4-nov; hasta entonces, para pararlos sigue haciendo falta un PowerShell de administrador. Queda la aceptación de T127: una semana del registro de consumo en el informe semanal.
- **Siguiente paso:** tras T78, reiniciar los servicios y comprobar que `detener_servicio.ps1` los para sin elevar.

## 2026-11-02 07:30 UTC · juanpablo-cpu · T128 un recolector por fuente (entregable 1)
- **Hecho:**
  - **Diagnóstico:** el recolector T23 (`binance_ws`) abría dos conexiones más a Binance para BTCUSDT. Llevaba su propio libro (la misma clase `LocalBook` que la captura HFT) y guardaba cada nivel de cada diff como una fila. El registro de consumo le mide ~11 % de la CPU del equipo, frente al ~1 % de la captura. El agente solo necesita los trades, una foto top-10 por segundo y los huecos.
  - **Feed** (`eim/data/collectors/micro_feed.py`): `HftCapture` llama a `on_book` tras cada diff aplicado y al completar una sincronía, como hacía T23 con el primer diff tras el snapshot. El feed guarda en memoria la foto top-10 de cada segundo, y `hft_ws` la vuelca a `data/micro/top` en un hilo desde su latido, así la cola de la captura nunca espera. También escribe `data/micro/heartbeat.json` para `/v2/micro/status`. Un fallo del feed solo cuenta `errores_feed`. **Un solo escritor:** el feed toma el cerrojo de T23 (`micro/collector.lock`). Si la captura se reiniciara con este código antes del despliegue coordinado, mientras T23 siga vivo el feed no escribe nada (dos libros distintos en `micro/top` estropearían el OFI) y lo reintenta en cada latido. Con el feed activo, T23 no puede arrancar.
  - **Lector** (`eim/data/micro.py`): trades de `micro_hft` (un trade repetido tras reconectar cuenta una vez) o de `micro` si no hay captura en la ventana. Huecos de ambas fuentes; de la captura, los tramos de `depth`/`trades` salvo silencios, que dejan incompletas todas las velas que tocan.
  - **Lanzador:** ya no arranca el recolector T23 para BTCUSDT. El módulo sigue para otros símbolos y para validar. Catálogo: `data.micro_collector` sale de la captura.
- **Archivos:** `v2/eim/data/collectors/{micro_feed,hft_capture,hft_ws}.py`, `v2/eim/data/micro.py`, `v2/scripts/servicio_continuo.ps1`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/tests/data/test_micro_feed.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - Los mismos mensajes de Binance (20 min, 1 diff y 1 trade por segundo, con y sin un diff perdido y su resincronía) por el recolector T23 y por la captura con el feed dan **las mismas velas**: OFI, desequilibrio, trades y velas completas. Volúmenes y delta coinciden salvo el último decimal (orden de suma de DuckDB), y el último libro es el mismo.
  - La vela del arranque queda incompleta: no hay libro hasta el primer snapshot.
  - Un trade repetido cuenta una vez.
  - Una desconexión larga deja incompletas todas sus velas, y un silencio ninguna.
  - Un fallo del feed no para la captura.
  - Mientras un T23 siga vivo, el feed no escribe nada; cuando T23 se detiene, toma el relevo.
  Pasan también las de recolector, captura y `hft_ws`. Gate por la cola: el primero falló solo en una prueba de tiempos de la API de observabilidad (p95 120 ms > 100 ms con el equipo cargado; aislada 3/3, BACKLOG T127 (1)). El segundo, verde: 2 470 pasadas, 7 omitidas, 0 fallidas. Con el cerrojo de un solo escritor (y su prueba), otro gate verde: 2 471 pasadas, 7 omitidas, 0 fallidas.
- **Abierto:** ◆ desplegar cuando se cumpla T78: reinicia la captura, y el corte cabe en el 99 % de cobertura por hora. Validar unas horas comparando con el recolector T23 lanzado a mano en otra carpeta. Faltan los entregables 2–5; el 2 y el 5 esperan la decisión de la puerta: qué historial de líderes se conserva y qué restos de `data/` se borran.
- **Siguiente paso:** entregable 3 (ganchos fuera del bucle de la API) o 4 (menos ruido), que no tocan la captura.

## 2026-11-02 16:27 UTC · juanpablo-cpu · T128 ganchos del bróker fuera de su ciclo (entregable 3)
- **Medido:**
  - En el observatorio, el bróker late cada ~62 s (mediana). Al cierre de cada vela de 4 h calla de 90 a 230 s, porque su ciclo esperaba a los ganchos.
  - Sobre una copia de las bases de la copia diaria (por la cola, en IDLE): la validación tarda 2,1 s, la puntuación de bots 2,3 s y los setups 0,3 s. Lo caro es la vista del bróker, que los ganchos rehacen cuando hay contextos nuevos: 37 s (29 s de CPU). La validación la pide cada 4 h, el libro fijo cada hora y los setups, en un hilo aparte, cada 15 min.
  - Un proceso aparte no sirve: DuckDB no deja abrir `paper.duckdb` ni `reports.duckdb` desde otro proceso mientras la API los tiene abiertos.
- **Hecho:**
  - `eim/paper/hooks.py` (`HookRunner`): el ciclo del bróker solo avisa (`kick`) y sigue. Los ganchos corren en orden en su propio hilo. Si llega un aviso durante una pasada, queda una más pendiente, nunca una cola. Un gancho que falla no tumba a los demás y avisa como `paper.hooks`, como mucho cada 15 min.
  - **Latido:** `paper.hooks` late tras cada pasada (muestreado a ~4 min) con lo que tardó cada gancho. La validación y la puntuación laten con su propio componente cuando recalculan (`maybe_run` devuelve True si lo hizo sin error). Estado en `/v2/paper` → `live.hooks`.
  - **Nivel batch dentro de la API:** `priority.lower_thread` baja el hilo de los ganchos y el que rehace la vista a THREAD_PRIORITY_LOWEST. En el proceso BELOW_NORMAL quedan a 4, a la par de los trabajos IDLE y por debajo del resto de la API. Solo con `EIM_PRIORITY` activo.
  - **Catálogo:** `paper.broker` vuelve a «cada 60 s» (cadencia 120 s, aviso a los 6 min). Nuevo `paper.hooks` (300 s). `validation.gate` pasa a cada cierre de 4 h.
- **Archivos:** `v2/eim/paper/{hooks,service,desk}.py`, `v2/eim/operation/priority.py`, `v2/eim/api/main.py`, `v2/eim/validation/service.py`, `v2/eim/bots/scorer.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/tests/paper/test_hooks.py`, `v2/tests/api/test_paper_api.py`, `v2/tests/observability/test_obs_alerts.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - Una pasada corre todos los ganchos en orden y uno que falla no para al resto.
  - Los avisos durante una pasada dejan una sola pasada más.
  - El bróker sigue su ciclo mientras un gancho lento corre.
  - Los ganchos corren a nivel batch y solo su hilo baja.
  - `lower_thread` necesita `EIM_PRIORITY`.
  - En la API, los cuatro ganchos se registran en orden y corren sin errores.
  Se ajusta la prueba de silencio del bróker (T126). Gate en el PR.
- **Abierto:** ◆ entra con el reinicio de la API tras T78 (no toca la captura). Después, comprobar en el observatorio que el bróker late cada minuto también al cierre de 4 h y cuánto tarda cada gancho. Faltan los entregables 2, 4 y 5.
- **Siguiente paso:** entregable 4 (menos ruido y menos gasto).

## 2026-11-02 17:09 UTC · juanpablo-cpu · T128 menos ruido y menos gasto (entregable 4)
- **Medido:**
  - **Ollama:** `EIM_OLLAMA_EXE` apunta a `Z:\Ollama\ollama.exe`, una unidad de red (`\\DESKTOP-TVD562Q\USB`) que la tarea al encender (sesión 0) no ve. El lanzador no arranca Ollama y Contexto queda «sin datos» sin aviso. Hay una copia local en `C:\eim-localai\ollama\ollama.exe` (T62); cambiar la variable es decisión del usuario, porque gasta RAM.
  - **Interfaz:** el registro de consumo da a Vite (`web`, sesión 0) 0,001 % de CPU de media (máx. 0,69 %) y ~170 MB de memoria reservada, casi toda fuera de la RAM. Servirla compilada ahorraría ~150 MB a cambio de recompilar con cada cambio: no se hace.
  - **Arbitraje:** el escáner toma una foto cada ~11 s, de 47 KB cada una (~400 MB de escritura al día), aunque aquí no hay ejecución.
  - **Vigilancia con cliente:** el canal en vivo del Hub solo nace cuando la interfaz se suscribe y ya no se cierra.
- **Hecho:**
  - `local_context.ollama_problem`: el motivo, con la comprobación de la ruta acotada a 2 s (una unidad de red caída tarda minutos). `obs_alerts.llm_conditions` lo convierte en el aviso «LLM local no disponible», que el supervisor añade a sus alertas, como mucho una comprobación cada 10 min. El registro pasa el motivo al agente Contexto (`unavailable`). El lanzador escribe un `Write-Warning`.
  - `obs_conditions(started_ms=…)`: `data.live_ticks` y `api.hub` (`CON_CLIENTE`) no se vigilan hasta su primer evento en este arranque.
  - `Settings`: escáner de arbitraje cada 60 s, o cada 10 s con `EIM_ARB_EXECUTION=testnet`. La alerta de oportunidad sigue pidiendo 60 s seguidos. El agente de arbitraje, que no vota, verá fotos de hasta un minuto con menos confianza. Catálogo ajustado.
- **Archivos:** `v2/eim/data/providers/local_context.py`, `v2/eim/agents/context/agent.py`, `v2/eim/agents/registry.py`, `v2/eim/observability/obs_alerts.py`, `v2/eim/operation/supervisor.py`, `v2/eim/api/config.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/scripts/servicio_continuo.ps1`, `v2/tests/operation/test_t128_ruido.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - El motivo solo sale si la variable está puesta y la ruta falta; una unidad que no contesta no cuelga la comprobación.
  - El aviso se enciende, se apaga y comprueba como mucho cada 10 min.
  - Contexto dice por qué no tiene LLM.
  - Precio en vivo y Difusor no avisan hasta que alguien se conecta, y sí después.
  - El escáner va cada minuto salvo con ejecución.
  Gate en el PR.
- **Decidido (el usuario lo delegó, opción recomendada):** se quitó la variable de usuario `EIM_OLLAMA_EXE` (era `Z:\Ollama\ollama.exe`). La copia local cargaría un modelo de ~3,5 GB con la RAM libre bajando a 2,5 GB durante T78, y Contexto no vota (sesgo 0). `E:\Ollama\ollama.exe`, la ruta por defecto, no existe: el lanzador no arranca Ollama y no hay aviso. Los servicios en marcha conservan la variable hasta su reinicio. Para activar Contexto con LLM tras T78: `EIM_OLLAMA_EXE=C:\eim-localai\ollama\ollama.exe`, midiendo la RAM.
- **Abierto:** ◆ entra con el reinicio de la API tras T78. Faltan los entregables 2 y 5: esperan la decisión de la puerta (qué historial de líderes se conserva y qué restos de `data/` se borran).
- **Siguiente paso:** la decisión de la puerta para los entregables 2 y 5.

## 2026-11-02 18:40 UTC · juanpablo-cpu · T128 base de líderes, primera parte (entregables 2 y 5)
- **Medido** (copias de la noche, sin tocar la base viva):
  - **Espacio:** `leaders.duckdb` pesa 2,1 GB con 1,34 GB en uso, y ~0,75 GB son bloques libres que DuckDB no devuelve al disco. De lo usado, ~450 MB son datos y ~890 MB índices de las claves primarias.
  - **Crecimiento real:** ~110 MB por día en marcha, no 300.
  - **Quién lo llena:** el 85 % de las ejecuciones (2,67 M de 3,13 M) es de un líder rechazado de alta frecuencia (~50 ejecuciones por operación cerrada). 16 de los 17 líderes capturados están rechazados: son el grupo de control de T41.
  - **Resincronías:** dos líderes rechazados ejecutan órdenes TWAP sin parar (278 y 597 porciones en una hora; API pública, 2026-11-02). `userFills` no las trae, así que su libro nunca cuadraba y se resincronizaba en cada reconciliación.
- **Decisión del usuario:** los rechazados conservan 7 días de detalle. Al leer la evaluación se vio que un resumen por día cambiaría los veredictos (Sharpe por operación, deflactado, caída) y que las fotos de posiciones dan los días observados. El usuario aprobó guardar en su lugar las operaciones cerradas y conservar las fotos (PR aparte).
- **Hecho (esta parte):**
  - `eim/data/duck_compact.py`: compacta una base que nadie tiene abierta si más del 30 % está libre, con la misma copia que la diaria. Comprueba las filas tabla a tabla y luego cambia un archivo por otro (`.old` si se corta). El vigilante de líderes la llama al arrancar, en lote, antes de lanzar `run`. Medido sobre una copia de 1,34 GB: 76 s.
  - **TWAP:** suscripción WS `userTwapSliceFills` junto a `userFills` (mismos usuarios, dentro del límite de 10 por IP). REST `userTwapSliceFillsByTime` paginado en cada relleno, arranque, sondeo y reconciliación (`parse.twap_fills`).
  - **Entregable 5:** con el visto bueno del usuario, a la Papelera (recuperable): la carpeta vacía `leaders.duckdb.tmp`, cerrojos, latido y registros de ETHUSDT (~450 KB) y `ollama.*.log`.
- **Archivos:** `v2/eim/data/duck_compact.py`, `v2/eim/leaders/{cli,parse}.py`, `v2/eim/data/leader_watch.py`, `v2/eim/data/providers/leaders.py`, `v2/tests/data/{test_duck_compact,test_leader_twap,test_leader_watch}.py`, `v2/tests/leaders/helpers.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 7 nuevas.
  - **Compactado:** conserva filas y claves, y después no hay nada que hacer; deja en paz las bases pequeñas; una copia que no cuadra deja el original; un cambio cortado se deshace.
  - **TWAP:** sus porciones por REST cuadran el libro sin resincronizar; las del WS se guardan como `ws`; el REST desenvuelve y pagina.
  Gate en el PR.
- **Abierto:** ◆ entra con el reinicio tras T78: el primer arranque compacta (2,1 → ~1,35 GB, ~1–2 min sin captura de líderes; al arrancar se rellena el último día). Falta la retención por operaciones cerradas.
- **Siguiente paso:** retención por operaciones cerradas, comprobando sobre una copia que los veredictos no cambian.

## 2026-11-02 20:45 UTC · juanpablo-cpu · T128 base de líderes, segunda parte: retención de los rechazados (entregable 2)
- **Hecho:**
  - **Archivo plegado** (`eim/copytrading/trip_archive.py`, puro): por moneda, el corte es el último instante ≤ ahora − 7 d tras el que la posición quedó plana y sin cotizaciones pendientes. Lo anterior se guarda como `SymbolBase`: los viajes con su seguidor (`TripFollow`), el histograma de latencias en vivo (milisegundos enteros: no pierde nada), las tomadoras y el número de ejecuciones. `LeaderFold.restore` arranca de ahí y `rebuild` vuelve a ese punto, no a cero.
  - **Tablas** `leader_archive` y `leader_archive_trips` (`eim/data/leader_archive.py`): columnas y JSON con versión, sin pickle. Los deslizamientos de cada viaje van en una lista de DOUBLE. No viajan en T61.
  - **Poda** (`eim/data/leader_prune.py`): solo líderes `rejected`. Por moneda y en lotes de 200 000 ejecuciones, archiva y borra (`leader_fills` y las cotizaciones de esas ejecuciones en `leader_follow`) en una sola transacción; al final de cada líder, una pasada borra su procedencia T61 huérfana en `share_origin` (lote a lote costaba 314 s en vez de 92). Funding, fotos de posiciones, reconciliaciones y huecos se conservan enteros. Corre en el servicio una vez al día (la primera, 30 min tras arrancar), en `supervise` antes del compactado y con `python -m eim.leaders prune [--days 7]` (servicio apagado; poda y compacta).
  - **Evaluación** (`leader_fold_io.py`): rehacer carga el archivo y lee solo lo posterior a cada corte; el control de ejecuciones suma lo archivado; cada poda cambia la `generation` y el líder se rehace. Una ejecución anterior al corte que reaparezca (unión T61) se ignora y la poda siguiente la borra.
  - **Otros lectores:** `copy-sim` (T42) de un rechazado empieza en la primera foto posterior a su último corte y lo avisa. `history`, `gather`, `fills_fast` documentan que solo ven lo no podado. `report`, la copia en vivo y el arranque del vigilante solo leen lo reciente.
- **Medido** (copias de `backups/eim_20261102-000037/leaders.duckdb`, nunca la base viva, por la cola; 17 líderes capturados, 16 rechazados):
  - **Mismas cifras:** con 7 días y con un corte artificial de 1 día, el tablero entero sale idéntico bit a bit antes de podar, después y tras compactar: veredictos, razones y cifras (`all`, `hist`, `fwd`, `copyability`) de los 17.
  - **7 días:** 7 líderes podados; 590 617 ejecuciones (571 649 del de alta frecuencia), 510 237 cotizaciones y 1,09 M claves de `share_origin` fuera; 15 936 viajes archivados (4 MB). Compactada, de 1 343 a 1 161 MB. Durante la poda el archivo crece a ~1,8 GB (bloques libres que el compactado devuelve). Poda 139 s (92 s sin limpiar `share_origin`; 314 s limpiándola lote a lote, descartado); compactado 65 s.
  - **1 día:** 10 líderes, 1,30 M ejecuciones, 27 800 viajes; 937 MB compactada.
  - **Dónde está el espacio:** ~450 MB son datos; el resto, índices de claves primarias. La tabla más grande es `share_origin` (5,16 M claves de texto de la unión T61, hoy apagada): por eso la poda borra también su procedencia huérfana.
  - **Lo que sigue creciendo:** todas las ejecuciones recientes son de rechazados (el líder en `watch` no opera). Sin poda quedan las fotos de posiciones (~0,7 KB por foto en disco, 1 000–8 000 fotos al día), reconciliaciones, huecos y la bitácora de la copia: unos pocos MB al día frente a ~110.
- **Archivos:** `v2/eim/copytrading/{trip_archive,trip_fold}.py`, `v2/eim/data/{leader_archive,leader_prune,leader_fold_io,leader_service,leader_store,leader_eval,leader_score_store,copy_replay,share_spec}.py`, `v2/eim/leaders/cli.py`, `v2/tests/copytrading/test_trip_archive.py`, `v2/tests/data/test_leader_prune.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 13 nuevas.
  - **Puras:** arrancar del archivo da lo mismo que `build_trips` + `copy_stats` sobre todo el historial, en cinco cortes; por lotes se llega al mismo archivo que de una vez; solo se corta con la posición plana y todo definitivo; las cuentas cuadran con el plegado.
  - **Con la base:** evaluación vuelta a vuelta con poda «diaria» igual a releer todo el historial (y el tablero entero); solo se podan rechazados; con lo podado se va su procedencia en `share_origin` y nada más; una ejecución podada que vuelve se ignora y se vuelve a podar; se archivan todos los campos de `Trip` y otros parámetros avisan; el servicio poda y deja la siguiente para mañana; `supervise` poda antes de compactar y un fallo no le impide arrancar; la CLI poda y compacta; `copy-sim` empieza tras el corte.
  Gate en el PR.
- **Abierto:** ◆ entra con el reinicio tras T78: el vigilante poda y compacta antes de lanzar `run`. Medir una semana que `leaders.duckdb` deja de crecer (aceptación de T128).
- **Siguiente paso:** desplegar los entregables 1–4 con el reinicio tras T78.

## 2026-11-02 21:20 UTC · juanpablo-cpu · T116 gate estable con la cola en IDLE
- **Problema:** desde T127 el gate corre en IDLE. Con el equipo cargado fallaba a veces en
  pruebas de tiempo de reloj que aisladas pasan (`test_emit`, `test_obs_api`; con Ollama además
  latidos, `test_paper_api` y dos procesos). Cada fallo costaba repetir 16 min de gate.
- **Hecho:**
  - **Prioridad:** las pruebas `perf` suben el proceso a NORMAL mientras corren (autouse en
    `tests/conftest.py`, `tests/perf.py::normal_priority`), por debajo de la captura (ABOVE_NORMAL).
  - **Medición:** `measure` entrega la ronda de p95 mediano de 3.
  - **Esperas:** las pruebas con plazos fijos cortos (latidos 0,15–1,4 s, vista del bróker, backtest
    30 s, dos procesos 60 s) esperan hasta que se cumple, con tope amplio.
  - Mismos umbrales (`thresholds.py` intacto), ninguna prueba saltada ni borrada.
- **Medido:** con 3 procesos ocupando CPU en BELOW_NORMAL y las pruebas en IDLE, `main` falla
  `test_obs_api` (p95 189 ms, p99 1 742 ms) y la rama pasa 3 de 3 (147–425 s). La captura (ABOVE_NORMAL)
  no se ve afectada por esa carga.
- **Archivos:** `v2/tests/{perf,conftest}.py`, `v2/tests/observability/{test_emit,test_service_heartbeats}.py`,
  `v2/tests/api/test_paper_api.py`, `v2/tests/hft/test_hft_risk.py`, `v2/docs/RETOMAR_COLABORADOR.md`,
  `PLAN/notas/T116_gate.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Abierto:** gates completos seguidos por la cola (en el PR). Las 3 corridas con el equipo
  descargado necesitan parar los servicios: tras T78.
- **Siguiente paso:** con el PR fusionado, los gates por la cola dejan de fallar por la carga.
- **Tres gates por la cola:** 1.º y 2.º verdes (2 503 pasadas, 950 y 895 s). El 3.º falló en
  `test_proc_access` porque la cola lo pausó dos veces (185 s congelado cada una, por silencios
  de red en la captura) y el plazo de 120 s de un PowerShell caducó durante la pausa. Arreglo:
  `jobs submit --retry-paused N` repite el trabajo que falla tras una pausa; el gate va con 1
  (`CLAUDE.md`, `docs/OPERACION.md`). Prueba nueva en `tests/operation/test_jobs.py`.

## 2026-11-02 23:20 UTC · juanpablo-cpu · Despliegue de #185–#191 y racha de T78 rota
- **Racha de T78:** llegó a 23 h (2026-11-01T23 → 02T21) y se rompió en la hora 02T22. Entre
  22:04 y 22:10 UTC hubo 19 silencios de 3–8 s en todos los flujos a la vez y una desconexión:
  libro útil 98,2 % y precio de marca 98,5 %, por debajo del 99 %.
  - Apunta a la red: la captura tuvo su CPU de siempre (~4 %), varios silencios ocurrieron con el
    gate ya congelado por la cola, y la conexión de liquidaciones de OKX también cayó a las 22:07.
  - La hora 21, con carga sintética de T116 en BELOW_NORMAL, quedó completa (libro útil 100 %).
- **Despliegue:** con la racha en cero, el usuario aprobó desplegar ya en vez de esperar tres
  días. Lo hizo con un PowerShell de administrador (`desplegar_t128.ps1`, fuera del repo): los
  servicios de la sesión 0 se pararon a las 23:12:50 y se relanzaron con la tarea al encender.
  Comprobado:
  - **API:** responde, con 19 agentes y la operación en marcha.
  - **Captura HFT:** volvió a las 23:13:39 (49 s de corte, así que la hora 23 queda incompleta).
    La microestructura sale de ella (`micro/heartbeat.json` con `source: hft_ws`, 87 fotos en el
    primer minuto) y el recolector T23 ya no se lanza (#186).
  - **Bróker:** los ganchos corren en su hilo y laten como `paper.hooks`; primera pasada de 38 s,
    34 de ellos la validación (#187).
  - **Arbitraje:** el escáner toma una foto cada 61 s (#188).
  - **Líderes:** el vigilante podó 7 rechazados y compactó `leaders.duckdb` de 2 151 a 1 267 MB
    en 77 s; el servicio volvió a latir a las 23:17:46 (#189, #190).
  - **Permisos:** desde la sesión del usuario, sin elevar, ya hay permiso de consulta y de
    detención sobre los procesos del EIM (#185); se comprobó el permiso sin parar ninguno.
  - **Prioridades:** captura y liquidaciones en ABOVE_NORMAL; API y vigilantes en BELOW_NORMAL.
- **Aviso que ya existía:** «Protección en estado inconsistente: agresivo BTCUSDT» (la operación
  del 31-oct de `agente_levels`; el recálculo la cerraría antes del estado guardado). Sale en cada
  arranque de la API desde el 2026-11-01; no viene de este despliegue. Resolverlo es decisión del
  usuario.
- **Abierto:**
  - T78 se cumple como pronto al cerrar la hora 23 UTC del 2026-11-05.
  - Validar unas horas la microestructura con el recolector viejo en otra carpeta.
  - Medir una semana el tamaño de `leaders.duckdb`.
  - T116: tres corridas con el equipo descargado.

## 2026-11-03 06:30 UTC · juanpablo-cpu · Operación inconsistente resuelta y T129 (stop dinámico, solo lectura)
- **Comprobación al volver:** continuidad CON AVISOS (sin bloqueo), servicios latiendo, copias del 2026-11-03 locales y externas. La racha de T78 iba en 5 h (desde 2026-11-03T00). Hay que usar el python del `.venv`: el del sistema no tiene pydantic.
- **Aviso «Protección en estado inconsistente: agresivo BTCUSDT»:** era un corto de `agente_levels@1h` del 31-oct. Se fijó el escalón 2 (SL 77 164,5) a las 03:45 con la regla de 15 m sin velas de 1 m completas; con ellas, el recálculo lo cerraba a las 03:41. Las velas de 1 m y los trades HFT confirman el toque del SL a las 03:40:03 UTC. Con permiso del usuario se reconcilió con `recalculo` (nota en el diario): SLD a 77 164,5 y +0,11 R. El Agresivo deja de tener esa posición fantasma.
- **T129 (encargo del usuario, sin cambios de código):** informe `PLAN/notas/T129_sl_dinamico.md`.
  - **Libro:** 307 cierres, acierto 75,6 %, +0,108 R por ganadora frente a −0,964 R por perdedora (PF 0,35).
  - **Causa:** el stop del escalón queda a menos de un incremento del extremo (27–61 USD de BTC, frente a 29 USD de rango mediano en 1 min).
  - **Además:** costos de 0,12 R/op y entradas sin ventaja antes de costos.
  - **Resto del informe:** hallazgos H1–H10, investigación con fuentes y repositorios verificados (`gh api`), arquitectura propuesta y plan T130–T136 (fase 22) con criterios pre-registrados.
- **Archivos:** `PLAN/notas/T129_sl_dinamico.md`, `PLAN/T129.md`–`PLAN/T136.md`, `PLAN/{STATUS,00_MASTER,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/roadmap.html`. Scripts de lectura fuera del repo (scratchpad de la sesión).
- **Pruebas:** no aplica (solo documentos); ruff y las pruebas que leen `PLAN/`.
- **Abierto:** las ◆ de §6 del informe (reabrir la decisión de T111, cierres parciales, geometría del SL inicial, papel de los agentes, dependencias). La historia desde 2023 no está en este equipo: T131 la reconstruye en una copia.
- **Siguiente paso:** decidir las ◆ y empezar T130.
- **◆ de T129 resueltas (2026-11-03, el usuario pidió «hacer todo lo recomendado»):** la escalera queda como referencia provisional hasta T134, sin cambiar la salida en vivo, y el A/B en vivo sale de la sombra. Cierres parciales y SL con piso solo en el banco; agentes como selectores discretos validados; sin dependencias nuevas salvo statsmodels si T133 lo exige. Modelos añadidos (§7 del informe): stop por tiempo, salida por reversión del marco mayor, SL por cuantil del MAE, estimadores OHLC de volatilidad, cociente de varianzas, vida media de OU y momento de serie temporal.

## 2026-11-03 07:40 UTC · juanpablo-cpu · T130 medición honesta de las salidas
- **Hecho:**
  - MFE/MAE desde el llenado (`eim/paper/excursion.py`), con una sola definición en `engine.simulate` y en `simulate_ladder`.
  - Falso positivo de T110 arreglado (`ladder_floor.early`, `floor_superseded`).
  - Calidad de la salida y A/B en vivo frente a la sombra (`eim/paper/exit_quality.py`, `GET /v2/paper/exits`, `python -m eim.paper salidas`).
  - BE+ inerte documentado (`docs/PPP.md` §2.3 y §14).
- **Vista previa con el libro real (JSON del 2026-11-03):**
  - Agresivo: acierto 76,9 % frente a un 90,3 % de equilibrio; los costos se llevan el 80 % de lo ganado en bruto.
  - Frente a la sombra, la escalera pierde en el Agresivo (Δ −0,10 R, 46 pares) y gana en el Moderado (+0,31, 17 pares) y en el control (+0,18, 14 pares). El periodo es lateral y las muestras pequeñas y dependientes.
- **Archivos:** `v2/eim/paper/{excursion,exit_quality,exit_cli,engine,ladder,ladder_floor,__main__}.py`, `v2/eim/api/paper.py`, `v2/docs/PPP.md`, `v2/tests/paper/test_{t130_measurement,exit_quality}.py`, `v2/tests/api/test_paper_api.py`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** ruff limpio; `tests/paper` (331), API del bróker y seguridad verdes; gate completo por la cola (ver PR).
- **Abierto:** panel y despliegue (BACKLOG T130). La API viva sigue con el código anterior hasta fusionar y reiniciar solo la API (con permiso; no toca la captura HFT).
- **Siguiente paso:** T131, banco emparejado con la historia desde 2023 reconstruida en una copia.
## 2026-11-03 16:15 UTC · juanpablo-cpu · Despliegue de T129 y T130 (#194, #197)
- **Antes de desplegar:**
  - Windows se reinició a las 15:56 UTC (no fue el despliegue). La tarea de inicio de sesión relanzó todo a las 15:57, en la sesión 1.
  - La racha de T78 volvió a 0 (iba en 5 h a las 05 UTC).
  - La carpeta principal estaba en la rama de otra sesión, `claude/doc-biblioteca-operacion` (PR #195, subida y sin cambios rastreados). Se devolvió a `main` y se avisó a esa sesión.
- **Despliegue (con permiso del usuario):**
  - #194 y #197 fusionados (`695b2cb`); `git merge --ff-only` en la carpeta principal.
  - Se paró solo el Python real de la API (pid 4656) a las 16:07:53. El vigilante `eim.operation run` (13112) la relanzó en 43 s (pid 3380, BelowNormal); `servicio_iniciado` a las 16:08:31.
  - La captura HFT no se tocó: siguió latiendo.
- **Comprobado:**
  - `GET /v2/paper/exits` responde en modo SIMULADO.
  - `python -m eim.paper salidas` funciona.
  - Diario de protección: 81 cerradas, 0 inconsistentes.
- **A/B en vivo emparejado** (vista 5c4b4251a135, todas las ideas): la escalera **supera** a la salida A de la sombra en los cuatro perfiles en este periodo:

  | Perfil | Pares | Δ | Escalera | Sombra (A) |
  |---|--:|--:|--:|--:|
  | Moderado | 106 | +0,46 R | −0,17 | −0,62 |
  | Agresivo | 147 | +0,15 R | −0,12 | −0,27 |
  | `ppp_btcusdt` | 39 | +0,24 R | — | — |
  | Conservador | 11 | +0,13 R | — | — |

  - Las dos salidas pierden.
  - Cuando A llega al TP, la escalera cobra +0,07…+0,24 R frente a +1,3…+1,4 R. Cuando A pierde por SL, la escalera pierde −0,29…−0,45 R frente a −1,1 R.
  - Coincide con T111 (la escalera gana en lateral y pierde en tendencia): estos 17 días fueron mayormente laterales. Por eso T133 es la pieza clave.
  - La vista previa de antes, con solo 1 000 decisiones, daba Δ −0,10 en el Agresivo: muestra parcial.
- **Abierto:**
  - En `.claude/worktrees/t129-proteccion-falso-positivo` (bloqueado, de otra sesión) hay una «T129» sin confirmar (fase 18) sobre el mismo falso positivo: choca con el número de la T129 de la fase 22 y su arreglo ya está en `main` (T130). Decisión del usuario: descartarla o renombrarla como anexo de T130.
  - Panel de `/v2/paper/exits` (BACKLOG T130 (1)).
- **Siguiente paso:** T131.
## 2026-11-03 16:30 UTC · juanpablo-cpu · Traspaso a otra cuenta de Claude
- El usuario sigue con otra cuenta de Claude en este PC. Traspaso en `PLAN/ESTADO_PROYECTO.md` §0: primeros pasos, estado de git y worktrees a medias, y siguiente tarea (T131, tras integrar `claude/fase22-mejoras-estudio`).
- La «T129» duplicada (fase 18) del worktree `t129-proteccion-falso-positivo` queda superada por T130; su diagnóstico se conservó como `PLAN/notas/T130_anexo_falso_inconsistente.md`, con la causa de raíz (sincronización del 1 m solo en el tick del bróker). Esa carrera queda en BACKLOG T130 (4).
- Se pidió a la sesión «Biblioteca del proyecto» que confirme y suba su trabajo en `claude/fase22-mejoras-estudio` sin fusionar: lo hizo, en el **PR #199** (fusionado en `382d423`). Se quitaron los worktrees fusionados y limpios `wt-t128f` y `wt-t62`.
## 2026-11-03 16:20 UTC · juanpablo-cpu · Fase 22 enriquecida con el estudio de la bibliografía
- **Hecho:** se cruzaron las tareas pendientes de la fase 22 (T131–T136) con tres obras leídas completas en esta sesión: Kelly y Xiu, *Financial Machine Learning*; Sutton y Barto, *Reinforcement Learning*; y Kakushadze, *101 Formulaic Alphas*. Los apuntes con páginas están en `v2/data/library/estudio/`, fuera de git. El informe de T129 ya tenía los métodos; se añadieron 12 mejoras de método (E1–E12) en `PLAN/notas/T129_sl_dinamico.md` §8:
  - purga y embargo entre ajuste y prueba;
  - objetivo de selección pre-registrado;
  - Romano-Wolf además de Holm;
  - estrés de costos ×1,5 y ×2, y calibración del deslizamiento con la captura HFT;
  - MAE de las ganadoras sin fuga ni circularidad (M8, M5);
  - cota del oráculo antes de T133;
  - pruebas múltiples en el régimen;
  - valor económico por encima de la AUC;
  - prueba en papel con potencia calculada;
  - Kelly sobre el límite inferior de E[R];
  - una sola σ para stop y tamaño;
  - freno de drawdown y CVaR dentro de la rejilla, con comprobación del ES.
- **Criterios de §5.4 cambiados antes del pre-registro de T131:**
  - el 1 usa Romano-Wolf (Holm como referencia);
  - el 7 deja «el mismo signo» (una salida sin efecto lo cumple el 50 % de las veces) y pasa a potencia calculada + IC que contiene la estimación de T134;
  - nuevo 8: seguir aprobando con el deslizamiento de los stops ×1,5.
- **Archivos:** `PLAN/notas/T129_sl_dinamico.md` (§5.3, §5.4, §8, fuentes), `PLAN/T131.md`–`PLAN/T136.md`, `PLAN/ESTADO_PROYECTO.md`. Sin cambios de código.
- **Pruebas:** no hay código; solo se regeneró la hoja de ruta.
- **Abierto:** nada nuevo. Sigue descartado el aprendizaje por refuerzo para la salida; el estudio lo confirma (solo se justifica cuando las propias órdenes mueven el precio).
- **Siguiente paso:** T131, ahora con E1–E4 y E12 en su pre-registro.
## 2026-11-03 18:20 UTC · juanpablo-cpu · T131 banco de salidas, pre-registro y historia desde 2023
- **Hecho:**
  - **Banco** `v2/eim/paper/exits/`: interfaz pura `ExitPolicy` + M0 (escalera) y M1 (TP/BE+/tiempo), banco emparejado con tamaño fijo y sin la memoria de los perfiles, métricas de §5.3, pliegues de 12 + 3 meses con purga y embargo (E1), Romano-Wolf con Holm de referencia (E3), PBO por CSCV, objetivo de selección pre-registrado (E2) y estrés de costos ×1,5 y ×2 (E4a).
  - **Pre-registro inmutable** con huella fijada en el código y 107 intentos; confirmado en un commit **anterior** a cualquier resultado. `prereg_t131_v2` corrige la meseta para medirla sobre **la mejora** frente a la base (§5.3 dice «≥ 70 % de la mejora»): con el nivel absoluto no elegía nada, porque todas las variantes pierden. `v1` queda publicada e intacta, como manda el proyecto.
  - **Datos:** historia desde 2023 reconstruida en una COPIA (`v2/backups/t131_banco/`, por la cola de T127, 34 min): 4 h, 1 h, 15 m y 1 m (2 019 972 velas) y 4 209 tasas de funding, **cobertura 100 % y 0 huecos**. Hallazgo que ahorró la parte cara: los **contextos de 1 h ya cubrían 2023-01-11 → hoy** (33 399, llegados con la mezcla de T117), así que no hubo que regenerar ~33 000 contextos (≈ 10 h de CPU).
  - **Regresión con T111:** M0 y M1 **delegan** en `simulate_ladder` y `engine.simulate`, las dos funciones que llamó T111, así que reproducen sus cifras por construcción. Comprobado campo a campo con fixtures (los dos lados, mercado y límite, con y sin costos) y con 500 ideas reales de la copia: 0 diferencias, también con las velas de 1 min cargadas.
- **Primera corrida** (60 720 ideas, 45 814 emparejadas, 29 828 fuera de muestra por variante, 10 pliegues, 18 min; `v2/reports/t131_banco.md`):
  - La escalera queda **confirmada en 3,5 años y fuera de muestra**: acierto 76,1 %, ganadora media +0,127 R, perdedora media −1,048 R, cociente 0,12, PF 0,39. Son las mismas cifras que los 307 cierres del libro real de T129 (75,6 %, +0,108, −0,964, 0,11): no era un artefacto de 17 días laterales.
  - **Las once variantes pierden** (E[R] −0,138 a −0,175 R, costo 0,146 a 0,186 R). El problema está en la entrada, no en la salida (T27/T49/T111).
  - **Nada bate a la salida vigente** tras corregir: la mejor candidata frente a `M0 0.1` es `M0 0.075` con p bruto 0,013 → Romano-Wolf 0,057 y Holm 0,126. Frente a `M1 be=1/0.1`, `M1 be=1.5/0` **pasa Romano-Wolf (0,034) y no Holm (0,064)**: único caso en que discrepan, y E3 obliga a informarlo.
  - **PBO 0,46** frente al 0,2 que pide el pre-registro, con solo las once variantes de M0 y M1; Sharpe deflactado 0,000 en todas. Aviso para T134: el riesgo de adoptar ruido es alto.
  - **Purga y embargo:** 0 fugas en los 10 pliegues. En el primero, de 11 130 operaciones del ajuste se conservan 10 857 (8 purgadas por cerrarse dentro de la prueba, 265 en el embargo de 200 h).
  - **El control aleatorio FALLA** en `M0` con `first_r` 0,075 y 0,1: bruto +0,025 R con IC [+0,004, +0,047] en 2 820 operaciones. Se informa como fallo, sin reinterpretar el criterio. Diagnóstico 2 × 2 (con/sin costos × con/sin velas de 1 min): dos efectos aditivos de ≈ +0,010 R — (a) el motor solo baja al 1 min en las velas **ambiguas** y, con un stop de trinquete, la regla gruesa solo puede sub-proteger, así que la información entra asimétricamente (es el `fine_bias` de T111; el número con 1 min es el correcto); (b) el stop se coloca sobre el **neto** estimado con una reserva conservadora de costos, que infla el bruto pero no el neto. **No hay anticipación:** sobre paseos aleatorios independientes y sin costos, M0 y M1 dan E[R] ≈ 0. Lo que el 1 min aporta sobre datos reales es dependencia serial del BTC, que un paseo aleatorio no tiene. Consecuencia: el nulo del control está mal especificado para salidas dependientes del camino medidas sobre la serie real; hay que cambiarlo a un nulo con la dependencia serial destruida (bloques o fases) **antes** de juzgar las candidatas de T132 → BACKLOG T131 (8).
  - **Estrés de costos:** las once empeoran de forma monótona con ×1,5 y ×2 y ninguna cruza a positivo. El criterio 8 de §5.4 no llega a aplicarse porque ninguna pasa el criterio 1.
- **Archivos:** `v2/eim/paper/exits/{__init__,policy,bench,metrics,stats,walkforward,select,costs,prereg,run,report}.py`, `v2/eim/paper/exits/versions/prereg_t131_v{1,2}.json`, `v2/scripts/{t131_history,t131_bench,t131_t111_diff}.py`, `v2/tests/paper/exits/` (11 archivos), `v2/reports/t131_banco.{json,md}`, `v2/docs/ARQUITECTURA.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/notas/T131_banco_salidas.md`.
- **Pruebas:** 110 nuevas en `tests/paper/exits/`, sin red, con la que exige la aceptación (ninguna operación del ajuste se cierra dentro de su prueba ni de su embargo) y el control aleatorio sobre paseos independientes. Dos defectos los encontraron las propias pruebas: la regla de meseta elegía la **peor** variante de la rejilla (faltaba exigir que la candidata sea competitiva) y una varianza degenerada daba una t absurda en Romano-Wolf (ahora se informa como saltada). **Gate verde** por la cola: `ruff` limpio y `pytest -q` con ~2 641 pruebas y 0 fallos (33 min, de los que 16 pausado en 2 tramos por RAM libre < 1 GB, reanudando solo).
- **Nada tocado en vivo:** ni `data/`, ni la salida del bróker, ni los servicios. La copia del banco vive en `v2/backups/t131_banco/` (no versionada, reconstruible).
- **Efecto real sobre la captura HFT de T78, hora a hora (UTC del 2026-11-03):** 16 (banco sin velas finas) **completa**, libro 1,0000; 17 (descarga del 1 m, 1 347 peticiones y 2 M velas, **más** el banco con las velas finas) **completa**, libro 1,0000; **18 (el gate) INCOMPLETA**, libro 0,9164 y cobertura de `depth` 0,9172; 19–21 completas, 1,0000. Es decir: **las descargas y el banco no le hicieron daño; el gate sí**, y rompió la racha, que volvió a arrancar en la hora 19 (3 h a las 21 UTC). El gate se pausó **dos veces** (16:15 y 18:31, por RAM libre 978 y 1 016 MB) y se reanudó solo, pero la regla de pausa salta con RAM libre < 1 GB y a esa altura el equipo ya estaba al límite: **la pausa llegó tarde para salvar esa hora**. Corrige lo que se anotó al cerrar la sesión («la racha siguió subiendo»), que era cierto con las horas 16 y 17 pero no con la 18. Ajuste pendiente en BACKLOG T127 (3).
- **Abierto:** el nulo del control (BACKLOG T131 (8)) y los puntos (1)–(7) de esa misma entrada. La reproducción del informe de T111 sobre la copia (`scripts/t131_t111_diff.py`, con pruebas) está lista pero no se corrió: su tramo «dentro» no es comparable porque el almacén ganó contextos desde entonces (37 928 → 39 252).
- **Siguiente paso:** T132 y T133, que ya pueden ir en paralelo. En T133 conviene empezar por la cota del oráculo (E6), que puede descartar M4 sin más trabajo.
## 2026-11-03 23:10 UTC · juanpablo-cpu · T133 régimen ex ante: M4 descartada por la cota del oráculo
- **Veredicto: M4 SE DESCARTA.** La tarea se cierra en su **entregable 0**, la cota del oráculo (E6), como manda su ficha: «si incluso así M4 no cumpliría los criterios 1–3 de §5.4 frente a M0 y M1, se descarta sin seguir». Nota `PLAN/notas/T133_regimen_ex_ante.md`, informe `v2/reports/t133_oracle.md`.
- **Hecho:** `eim/paper/exits/oracle.py` (oráculo por día con mapa declarado, envolvente por operación, criterios 1–3 y veredicto) y `oracle_report.py`, más `scripts/t133_oracle.py` (~70 s sobre la copia de T131). Puro, sin red y sin disco; 16 pruebas.
- **Cómo se midió:** con el banco de T131 sobre la copia reconstruida (2 019 972 velas de 1 min desde 2023) y **solo los tramos de prueba** de sus 10 pliegues, con purga y embargo de 200 h: 60 720 ideas, 45 822 emparejadas, **29 828 operaciones fuera de muestra** por serie.
- **Las cifras:**
  - M0 escalera: E[R] −0,154, acierto 76,1 %, cociente 0,12, PF 0,386, DD 4 591 R, CVaR −1,350.
  - M1 TP/BE+/tiempo: E[R] −0,152, acierto 49,2 %, cociente 0,76, PF 0,731, DD 4 560 R, CVaR −1,394.
  - **Oráculo por día** (etiqueta ex post de `ab_conditions`: M0 en lateral, M1 en tendencia, «intermedio» a la escalera): E[R] **−0,093**, acierto 67,8 %, cociente 0,35, PF 0,737, DD 2 812 R, CVaR −1,373. Δ +0,061 frente a M0 (IC [+0,045, +0,076]) y +0,059 frente a M1 (IC [+0,046, +0,073]).
  - Envolvente por operación: E[R] +0,210, PF 1,85, DD **45 R**.
- **Por qué falla, con nombre y apellido:** frente a M0, criterio 2 (cociente 0,35 < 0,50 exigido) y criterio 3 (CVaR −1,373 peor que −1,350); frente a M1, criterio 2 (PF 0,737 < 1,15 × 0,731 = 0,841). Y sobre todo **sigue perdiendo**: conocer el régimen del día decide *cuál* de las dos salidas usar, no cambia la forma de las operaciones (las perdedoras siguen costando ~1,1 R).
- **La envolvente no salva nada, y es importante no leerla mal:** sí cumple los tres criterios, pero su drawdown cae de 4 591 R a **45 R**, que es el termómetro de cuánta información futura usa. Eligió M0 en 28 794 entradas y M1 en 17 028: acierta **operación a operación**, no día a día, y el régimen es una propiedad del día. Mide que estas entradas serían rentables si se supiera de antemano el resultado de cada una, no que haya techo para un selector de régimen. Mi primera versión de `verdict()` juzgaba por la envolvente —la pregunta equivocada— y lo corregí; una prueba lo fija (`test_the_verdict_judges_the_day_oracle_and_not_the_envelope`).
- **Pruebas estadísticas sobre rasgos: 0.** No se construyó ninguno (ni Efficiency Ratio, ni ADX, ni cociente de varianzas, ni OU, ni BOCPD), así que no hubo cribado de Benjamini-Hochberg ni confirmación por Holm o Romano-Wolf. El recuento de intentos de la fase y el Sharpe deflactado quedan limpios (E7). Sin dependencias nuevas: la ◆5 de T129 (statsmodels tras T04) **no se abre**. El agente `regime` no se tocó (fuera de alcance).
- **Consecuencia para la fase 22:** T134 ya no mide M4. **T132 no queda afectada**: M2, M3, M5, M6, M7, M8 y S1 cambian la *geometría* del stop (distancia, unidad de volatilidad, ancla de estructura, fases), no eligen entre las dos salidas de hoy. El pre-registro `prereg_t131_v2` **no se edita**: la rejilla declarada se conserva y M4 queda marcada como descartada aquí y en `STATUS.md`; si T134 quiere recontar intentos (105 en vez de 107), lo hará con una versión nueva.
- **Tercera señal apuntando al mismo sitio:** con el PBO de 0,46 de T131, todas las variantes en E[R] negativo y ahora un oráculo de régimen que tampoco cruza a positivo, la evidencia insiste en que **el problema está en la entrada** (T27, T49, T111). La fase 22 puede mejorar la salida; no va a hacer rentable un conjunto de entradas sin ventaja.
- **Pruebas:** 16 nuevas en `tests/paper/exits/test_oracle.py`. `ruff` limpio y 173 pruebas verdes en los paquetes afectados (`tests/paper/exits`, `test_ladder`, `test_t130_measurement`). **Gate completo pendiente a propósito:** la racha de T78 estaba en 3 h y hoy se midió que el `pytest` entero la rompe (BACKLOG T127 (3)); todo lo añadido es aditivo (dos módulos y un script nuevos, ningún archivo de código existente modificado).
- **Abierto:** nada de T133 a medias. Si en el futuro cambian las **entradas** (T27/T49) y vuelven a tener ventaja, esta cota hay que recalcularla antes de reabrir M4: es específica de este conjunto de entradas y de estas dos salidas. El cribado por FDR de E7 sigue sin implementar en el proyecto (hoy solo Holm y Romano-Wolf, en `eim/paper/exits/stats.py`).
- **Siguiente paso:** T132 (implementar M2, M3, M5, S1 y M6–M8 como `ExitPolicy`), teniendo presente antes de juzgar candidatas el nulo del control de BACKLOG T131 (8).
## 2026-11-04 00:30 UTC · juanpablo-cpu · T132 salidas candidatas implementadas
- **Hecho:** todas las candidatas de §3 y §7 de `PLAN/notas/T129_sl_dinamico.md` como `ExitPolicy` **puras**, sin conectarlas a los perfiles y sin tocar el libro (una prueba lo comprueba en los imports de los nueve módulos):
  - **M2** Chandelier (`extremo − k·σ`, activo desde un avance de `a` R), **M3** estructura (swing confirmado por fractal ± colchón de `b·σ`), **M5** híbrida por fases con **una** política por fase y nunca «el mejor de varios» (H5), **M6** barrera de tiempo, **M7** reversión del marco mayor, **S1** SL inicial con piso de `d_min·σ` y **M8** SL inicial por cuantil del MAE de las ganadoras.
  - **σ:** `sigma.py` con ATR de Wilder, cierre a cierre, Parkinson, Garman–Klass, Rogers–Satchell y Yang–Zhang; `harrv.py` con HAR-RV sobre las velas de 1 min, ajustado **solo con días anteriores**. Todos causales, en σ relativo por vela, y `nan` donde falta ventana: nunca 0 (un σ de 0 pondría el stop encima del precio).
  - **`ExitFeatures` v1** (`features.py`): σ, swings confirmados, dirección del marco mayor y rango mediano, cada campo con su **procedencia y su cobertura real**.
  - **`trail.py`:** el bucle de velas que comparten las candidatas, con la misma mecánica conservadora que `ladder.py` (entrada idéntica reutilizando `_entry`, trinquete, piso de ruido, redondeo al tick en contra, huecos a la apertura, velas ambiguas resueltas con 1 min).
  - **E5 sin fuga ni circularidad** (`winners_mae.py`): cuantil por pliegue calculado solo con ganadoras del tramo de **ajuste**, «ganadora» definida por una salida de **referencia fija** (nunca la que se evalúa, que es el defecto H1) y muestra mínima por estrategia@marco; sin muestra, no se aprieta.
- **Dos defectos que encontraron las pruebas, no yo:**
  1. El motor calculaba el candidato de stop con el extremo de la vela **anterior**, así que el arrastre iba un paso por detrás de `ladder.py`. Ahora la regla recibe el extremo **prospectivo**, igual que `ladder._Run.peek`. Se vio en el caso de 3 velas: el stop salía 99,2 cuando debía ser 109.
  2. Mi `htf_dir` usaba EMAs del **propio camino de 15 m**, no del marco mayor, que es lo que mide `ExecParams.htf` en todo el proyecto. Con el 1 h real, las salidas de M7 bajan de 1 825 a 970 y su E[R] descriptivo de +0,206 a +0,156. Si se hubiera quedado el sustituto, T134 habría medido otra cosa; ahora `source` declara cuándo es el marco mayor y cuándo el sustituto.
- **Un tercer hallazgo, de método:** la propiedad «paseo aleatorio sin costos ⇒ E[R] ≈ 0» fallaba con −0,11 R, y **no era el motor**: `walk_path` pega mechas sorteadas aparte del recorrido, así que el máximo de la vela no corresponde a ningún camino y un arrastre que ancla en el extremo mueve el stop a un nivel que el precio nunca visitó en ese orden. Con un camino **coherente** (15 m agregado de velas de 1 min reales) sale 0,00 con k = 1, 2,5 y 6, con y sin velas finas. Queda `coherent_path` en los helpers para cualquier medición futura de esperanza.
- **Comprobado sobre la copia real** (`v2/reports/t132_smoke.md`, 4 000 ideas de 2023, descriptivo y **sin** criterios de §5.4): las seis corren y cierran sin incidencias. Cobertura de rasgos en 3,5 años: σ 99,9 % (HAR-RV 94,8 %, le faltan los 60 días de ajuste), swings 100 %, marco mayor 100 %. S1 se mide **compuesta con M2**, que es como la usaría T134: sola solo puede perder (sin nada que la cierre en positivo, su E[R] condicionado a cerrar es −1 R por construcción), y así aparece etiquetada.
- **Archivos:** `v2/eim/paper/exits/{sigma,harrv,features,trail,rules,candidates,winners_mae}.py`, `v2/scripts/t132_smoke.py`, `v2/tests/paper/exits/test_{sigma,features,trail,candidates,winners_mae}.py`, `v2/reports/t132_smoke.{json,md}`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 212 en `tests/paper/exits/` (sin red), con las de §5.2 a cientos de semillas y la que exige la aceptación: el cuantil de M8 de un pliegue no cambia aunque se reescriba por completo su tramo de prueba. Archivos ≤ 300 líneas. `ruff` limpio.
- **Gate completo pendiente**, junto con el de T133: rompería la racha de T78 (§3 de `ESTADO_PROYECTO.md`, BACKLOG T127 (3)). Todo lo de T132 es aditivo: siete módulos y un script nuevos, sin modificar ningún archivo de código existente.
- **Abierto:** elegir parámetros o ganadora es T134, y necesita una **versión nueva del pre-registro** (`prereg_t131_v3`): poner M2–M8 y S1 como implementadas, quitar M4 (descartada en T133) y arreglar el nulo del control (BACKLOG T131 (8)) antes de juzgar nada. `prereg_t131_v2` no se edita.
- **Siguiente paso:** T134, con esas tres cosas resueltas en su propia versión del pre-registro.
## 2026-11-04 05:45 UTC · juanpablo-cpu · T134 experimento de salidas: 87 de 87 rechazadas
- **Veredicto: no se adopta ninguna salida.** 89 variantes de la rejilla pre-registrada sobre 60 720 ideas, ventana 2023-01-11 → 2026-07-11, 10 pliegues, embargo 200 h, ≈ 29 830 operaciones fuera de muestra por variante, 53 min. Nota `PLAN/notas/T134_experimento_salidas.md`, informe `v2/reports/exits_ab.{md,json,csv}`, reproducible con una orden: `python scripts/t134_exits_ab.py --data backups/t131_banco`.
- **Pre-registro v3** (v1 y v2 quedan publicadas e intactas): políticas de T132 como implementadas; M4 descartada por T133 **sin descontar sus intentos** (declararlas ya fue un grado de libertad gastado: siguen los 107, que es la cuenta conservadora); y el **criterio 6 redefinido**. Además se cerraron dos huecos de la propia v3 **antes de calcular nada con ella** (el historial lo muestra): la salida de referencia de E5 (`M1 be=1/0.1`, que no había nombrado) y el acompañante de S1 y M8 (`initial_stop.companion` = M0, porque las dos solo cambian el SL inicial y con qué se acompañan era un grado de libertad sin declarar).
- **El nulo del control, arreglado y validado.** El de la v1 y la v2 pedía que el R bruto de unas entradas al azar contuviera el 0, y eso solo vale si la serie es una martingala; el BTC no lo es y un arrastre es justo una apuesta a esa dependencia. El nuevo baraja los log-retornos reales de 1 min, rehace el camino de 15 m agregando desde ellos y compara contra esa distribución. Resultado: **todas las variantes pasan** con p = 0,62 y 0,67 (bruto observado +0,026 frente a un nulo de media +0,045, p95 +0,098). El «fallo» que T131 veía era la mala especificación, no un defecto del banco. Cierra BACKLOG T131 (8).
- **Lo que el experimento sí encontró: el SL inicial, no el arrastre.** Las dos únicas variantes que pasan el criterio 1 son de M8 (cuantil del MAE de las ganadoras) y la segunda mejor de todo el banco es de S1 (piso de σ). M8 es monótona: q=0,8 → −0,1404, q=0,9 → −0,1194, q=0,95 → −0,1045. `M8 q=0.95` da ΔE[R] **+0,0493** frente a M0 (IC [+0,0435, …], Romano-Wolf 0,0002), baja el drawdown de 4 591 a 3 121 R y el CVaR de −1,350 a −1,241, y **aguanta el estrés de costos** (×1,5: Δ +0,0595, p 0,0002). Coherente con Lo y Remorov: al alejar el stop, la misma pérdida en R cuesta menos en costos.
- **Por qué ni esa se adopta:** falla el criterio 2 (cociente 0,11 frente a 0,50 exigido y PF 0,475 frente a 0,841), el 4 (10/10 pliegues con Δ > 0 pero **2023 negativo**) y el 5 (no forma meseta), y **sigue perdiendo** −0,1045 R. Apartar el stop mejora la media y la cola pero no cambia la forma de las operaciones: las ganadoras siguen diminutas.
- **PBO 0,129**, por debajo del 0,20 pre-registrado. El 0,46 de T131 salía de medir once variantes casi idénticas; con 89 el CSCV tiene de dónde elegir.
- **Cuatro defectos encontrados por medir antes de lanzar y por desconfiar de los resultados.** Los cuatro habrían falseado el informe:
  1. **El piso de ruido lo decidía el redondeo al tick.** Se medía sobre el candidato ya redondeado, y como el redondeo va en contra del operador, una variante con `k` igual al piso quedaba siempre por dentro y el stop **no se movía nunca**: 15 variantes de M2 inertes, 0 movimientos, 55 221 velas recorridas en balde por idea, 28 de 60 operaciones sin cerrar y 276 s por variante. Ahora el piso se mide sin redondear.
  2. **`min_r = 0` nunca disparaba la barrera de tiempo** («avance < 0» es imposible porque el avance está acotado en 0): 3 variantes de M6 midiendo «no cerrar nunca». Ahora 0 significa sin excepción.
  3. **Las tres variantes de M8 eran la misma política:** salían idénticas hasta el cuarto decimal porque `grid` pasaba la misma función de cuantil a las tres y nunca usaba `q`, que es el parámetro que M8 varía. Entraban además en la corrección como tres copias correlacionadas y su meseta pasaba trivialmente. Ahora `grid.expand` recibe una fábrica de cuantiles.
  4. **El criterio 4 se medía sobre el E[R] absoluto por año en vez del Δ.** El informe decía a la vez «10/10 pliegues con Δ > 0» y «fallan los cuatro años»; esa incoherencia era la pista. §5.4 pide que la MEJORA aguante año a año, como el criterio 1; exigir rentabilidad absoluta cada año es criterio de la entrada (T27).
  El experimento pasó de ~200 h de cómputo a 53 min.
- **Y un fallo de método que atrapó una prueba:** el conjunto emparejado de `bench.run` es la intersección de **todas** las políticas de la corrida, así que al correr por lotes las cifras de una variante dependían de con quién le tocaba lote (la base daba n=112 con el lote completo y n=121 en lotes de uno). Habría invalidado el experimento entero. Ahora cada variante se mide sobre las ideas que ELLA cerró y cada comparación contra una base sobre las que cerraron las dos, con su n a la vista; una prueba compara lotes contra corrida completa y exige que no cambie ni una cifra.
- **Potencia para T135 (E9):** σ de las diferencias emparejadas de `M8 q=0.95` frente a M0 = **0,352 R** → **≈ 315 operaciones emparejadas** para detectar +0,0493 R con α 0,05 a una cola y potencia 0,80. El banco cierra 230 por semana pero con tamaño fijo y sin cupos: el ritmo real por perfil hay que tomarlo del libro en vivo, y esa traducción es de T135.
- **Lo que T134 no podía hacer, y se dice:** no aprobar nada (el criterio 7 es prospectivo y su dato nace en T135, así que el estado máximo era «candidata a T135» y ninguna llegó); el libro completo solo es calculable para M0 y M1, porque las demás exigen conectarlas a los perfiles (T135); S2 y S3 no se corrieron (permiso del usuario y T136) y cuentan como intentos.
- **Archivos:** `v2/eim/paper/exits/{surrogate,grid,verdict,experiment,exits_report}.py`, `v2/eim/paper/exits/versions/prereg_t131_v3.json`, `v2/eim/paper/exits/{prereg,trail}.py`, `v2/scripts/t134_exits_ab.py`, `v2/tests/paper/exits/test_{surrogate,grid,verdict,experiment}.py`, `v2/reports/exits_ab.{json,md,csv}`, `PLAN/{STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/notas/T134_experimento_salidas.md`.
- **Pruebas:** 255 en `tests/paper/exits/`, sin red. `ruff` limpio. **Gate completo pendiente** junto con los de T132 y T133, para no romper la racha de T78 (§3 de `ESTADO_PROYECTO.md`).
- **Nada tocado en vivo:** ni `data/`, ni la salida del bróker, ni los servicios. Nada habilita dinero real.
- **Abierto:** la pregunta ◆ de T134 al usuario (qué salida y qué tamaño adoptan los perfiles). La respuesta que sostiene la evidencia es **ninguna**, y lo del SL inicial es indicación para T136 y T49, no una salida que adoptar.
- **Lectura de conjunto de la fase 22:** cuatro mediciones independientes apuntan a la entrada y no a la salida — el PBO de T131, el oráculo de régimen de T133, las 87 variantes de aquí, y que la única mejora real sea geométrica (apartar el stop) y no de la regla de salida. La fase ha hecho su trabajo: ha descartado con pruebas que el problema esté en cómo se sale.
- **Siguiente paso:** la decisión ◆ del usuario. Según lo que decida, T136 (riesgo por operación con costos, donde encaja lo del SL inicial) o volver a la entrada (T27/T49). T135 solo tiene sentido si se adopta algo, y hoy no hay nada que adoptar.

## 2026-11-04 17:40 UTC · juanpablo-cpu · gate completo de la fase 22, verde
- **Hecho:** el `pytest` entero que T132, T133 y T134 habían dejado pendiente a propósito. Desde `main` @ `2dba569` y **por la cola de T127** (`jobs submit --name gate-fase22 --retry-paused 1 -- python -m pytest -q`, prioridad `batch`): **2 778 pruebas pasadas, 8 omitidas, 0 fallos** en 945 s (17:13–17:28 UTC), **sin ninguna pausa de la cola**. `ruff check eim tests` limpio antes de lanzarlo. Con esto la fase 22 no deja ningún gate pendiente: las 255 pruebas nuevas de `tests/paper/exits/` pasan dentro de la suite completa y no solo en su paquete.
- **Por qué ahora y no al cumplirse T78:** la condición que dejó escrita §3 era «en cuanto T78 cumpla sus 72 h **o si la racha se rompe por otra causa**». La racha estaba en **1 hora** (`hft_ops --streak`: actual 1 h desde 2026-11-04T16, mejor 23 h del 1–2 nov), así que romperla costaba una hora, no 71.
- **Lo que no se sabe todavía, y se dice:** el gate cayó entero dentro de la **hora 17 UTC**, que a esta hora aún no es auditable (el QC audita horas cerradas con margen). Si la 17 sale incompleta, la racha vuelve a 0 y se confirma por segunda vez lo medido el 2026-11-03; si sale completa, es la primera corrida del gate que la captura aguanta, y entonces lo que cambió fue la cola (prioridad `batch`). **Hay que mirarlo en la próxima sesión** con `python -m eim.data.collectors.hft_ops --root data --streak --symbol BTCUSDT`. La regla de §3 sigue en pie mientras no se ajuste el umbral (BACKLOG T127 (3)): no correr el gate completo con una racha ya avanzada.
- **Dato para T116:** es la primera corrida completa **verde** en `juanpablo-cpu` con los servicios en marcha. Las tres no verdes de T116 tenían Ollama generando sin parar; aquí Ollama estaba parado y el gate fue en `batch`. No cierra T116 (le faltan sus 3 corridas con el equipo descargado), pero descarta que el equipo por sí solo haga fallar las pruebas con plazo.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`. Sin cambios de código.
- **Corregido de paso en `ESTADO_PROYECTO.md`:** la cabecera estaba en T131 (ahora dice fase 22 cerrada) y la fila de T131 de §2 seguía citando el **PBO 0,46** como si fuera el número bueno; T134 lo deja en **0,129** y así queda anotado donde se lee primero.
- **Abierto:** la pregunta ◆ de T134, que sigue siendo lo único que la fase 22 espera del usuario (qué salida y qué tamaño adoptan los perfiles; la respuesta que sostiene la evidencia es **ninguna**), y la auditoría de la hora 17 UTC de la captura.
- **Siguiente paso:** la decisión ◆. Según lo que decida, T136 o volver a la entrada (T27/T49).

## 2026-11-05 22:25 UTC · juanpablo-cpu · T136 cierre: riesgo por operación con costos y freno gradual
- **Hecho:** cierre de T136, que venía de otra cuenta con la nota `PLAN/notas/T136_TRASPASO.md`. Rellenados los dos marcadores con el deslizamiento medido contra el libro, tras comprobar cada cifra en `v2/reports/t136_deslizamiento.json`: 114 stops medidos de 129 con cobertura, real mediana 2,08 pb frente a 5,70 del modelo, corto en el 28 %, veredicto «el modelo aguanta»; en la cola, 77,4 pb reales frente a 17,1. **No se cambia el modelo de costos.** Todo el código de T136 sale apagado y ningún perfil cambia.
- **Corregido del traspaso:** (1) el commit `16061ba` había metido `.claude/settings.local.json`, que al fusionar habría chocado con el archivo sin seguimiento del checkout principal: fuera de la rama, aunque sigue en su historia (es la lista de permisos locales, sin claves). (2) La nota estaba en `v2/PLAN/notas/` y todas las referencias apuntan a `PLAN/notas/`: movida. (3) Las filas de `ESTADO_PROYECTO.md` que daban T136 como siguiente tarea y T78 con fecha de cumplimiento ya no valían: actualizadas.
- **Hora 18 UTC del 2026-11-04, auditada: se perdió.** Incompleta, libro útil 98,39 %, 18 silencios, 0 huecos sin detectar; coincide con la primera versión de `t136_deslizamiento.py` (10,2 GB). Ninguno de los 114 stops medidos cae en ella, así que no afecta al resultado.
- **Hora 17 del gate de la fase 22: salió completa**, lo que la bitácora anterior dejaba abierto. El traspaso concluía de ahí que el gate por la cola ya no rompe la racha; **no se da por sentado**, porque el gate de T131 también iba por la cola y rompió su hora. Hay una sola medición a favor, y la regla de §3 se mantiene.
- **Encontrado de paso:** (1) las horas 10–21 UTC de hoy salen incompletas solo por la cobertura de `mark`, con los 3 600 mensajes presentes y el libro útil ≥ 0,99, desde el reinicio de Windows de las 08:11 UTC; parece un artefacto de medición y tiene la racha de T78 en 0 (BACKLOG T78, hipótesis sin demostrar). (2) La publicación externa de las 01:30 UTC terminó incompleta y `continuity check` no lo avisa (BACKLOG T125).
- **Archivos:** código y pruebas de T136 (`v2/eim/paper/{risk_budget,kelly,caps,slip_check,policy,book,params,vetoes}.py`, `v2/eim/paper/exits/{es_check,risk_study,risk_report,stats}.py`, `v2/scripts/t136_{riesgo,deslizamiento}.py`, `v2/tests/paper/`), informes `v2/reports/t136_*`, `PLAN/notas/T136_{riesgo,TRASPASO}.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. La nota de traspaso se conserva como registro; su apartado «sin commitear» ya no describe el estado.
- **Pruebas:** `ruff check eim tests` limpio. `pytest -q` entero por la cola (`gate-t136`, 21:57–22:21 UTC, desde el worktree, con `--data-dir` de los servicios para vigilar la captura real): **rc 0, 2 856 pasadas, 8 omitidas, 0 fallos** en 1 451 s, con una pausa de 115 s por RAM libre de 1 023 MB. El recuento sale del progreso del registro, porque `addopts` ya trae `-q` y con el segundo pytest no imprime la línea de resumen.
- **Abierto:** las tres ◆ de T136 (`risk_includes_costs`, tope de costo a 0,08 R, freno gradual). Auditar la hora 22 UTC de hoy, la del gate, cuando cierre: da una segunda medición de si el gate daña la captura; mirar `book_usable` y `depth`, porque `complete` está falseado por `mark`. El PR de T136 falta por fusionar.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios en esta sesión.
- **Siguiente paso:** fusionar el PR de T136 y responder sus tres ◆. Después, el frente de la entrada: T27 (puerta de edge) y T49 (versiones de estrategia).

## 2026-11-05 22:40 UTC · juanpablo-cpu · T136 fusionada, sus tres ◆ resueltas y T137 abierta
- **Hecho:** PR #208 fusionado (`fe33c1c`) y `main` traído a la carpeta principal **sin reiniciar servicios**: cargarán T136 en su próximo reinicio. El usuario resolvió la ◆1: `risk_includes_costs` se enciende **al cerrar T31** (→ 2026-11-27) y no antes. Queda como sección «Al cerrar» de `PLAN/T31.md`, que es lo que leerá quien cierre esa tarea, con dos trampas anotadas: la prueba que fija el valor apagado y la corrida de la portátil, a la que el cambio le llegaría al traer `main`. El parámetro sigue en `False`. Resuelta también la ◆2: el tope de costo **no se aprieta en los perfiles** y se evalúa junto con el SL inicial más amplio, como versión de estrategia puntuada por la puerta de T49. Y la ◆3: el freno gradual sustituye al de hoy **al cerrar T31**, decidiendo antes con qué regla reanuda, porque con tramo 0 no vuelve a operar. Los dos encendidos están en la misma sección de `PLAN/T31.md`.
- **Corregido:** el «siguiente frente: T27/T49» que venía del traspaso y de esta misma sesión no se sostiene tal cual: las dos están ☑ con veredicto negativo y la ficha de T49 excluye cambiar estrategias. A petición del usuario queda como **T137**, en una fase 23 nueva de la hoja de ruta (`PLAN/T137.md`), pendiente de empezar.
- **Archivos:** `PLAN/T31.md`, `PLAN/T137.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`, `PLAN/notas/T136_riesgo.md`. Sin cambios de código.
- **Pruebas:** sin código nuevo, así que no se repitió el gate; el último es el de T136. `build_roadmap.py` sin errores.
- **Abierto:** la regla de reanudación del freno gradual, antes de encenderlo al cerrar T31. La auditoría de la hora 22 UTC de hoy pasó a la sesión aparte sobre la cobertura de `mark`.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí; la cobertura de `mark` (T78) va en su propia sesión.
- **Siguiente paso:** empezar T137: versiones con SL inicial más amplio y tope de costo, puntuadas por la puerta de T49.

## 2026-11-05 23:20 UTC · juanpablo-cpu · T138: la racha de T78 está en 0 por una forma de contar y por el reloj
- **Hecho:** demostrada la hipótesis de la cobertura de `mark` con crudos: de las horas 09–21 UTC de hoy no falta ningún evento (46 800 de 46 800, intervalo entre eventos ≤ 1,018 s), pero contadas por segundo de llegada dan 5 308 segundos vacíos y 5 308 dobles. El modelo `1 − p(1 − p)` reproduce la cobertura con un error medio de 0,010. Causa de fondo: el reloj del equipo va ~835 ms adelantado desde el arranque de las 08:11 UTC (NTP y, sin NTP, cota por snapshots REST de al menos 624–652 ms). Windows Time sincroniza a diario, pero solo da el salto con más de 1 s de desfase: −1,607 s el 29-oct, menos de 1 ms estos días. Hora 22 auditada: el gate de T136 no dañó la captura (libro útil 1,0).
- **Preparado, sin aplicar:** medida `qc.cadence_coverage` (`QC_VERSION` 2) y `hft_ops --requalify DESDE [--apply]`, que lee solo `mark` y conserva el veredicto original. En una réplica en seco sobre las 150 horas auditadas solo cambian las 13 falsas, todas de no a sí. Ningún JSON escrito, ningún servicio reiniciado, el reloj sin tocar.
- **Archivos:** `v2/eim/data/collectors/{qc,hft_ops}.py`, `v2/tests/data/{hft_helpers,test_hft_qc_cadence}.py`, `PLAN/T138.md`, `PLAN/notas/T138_cobertura_mark.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA,00_MASTER}.md`, `PLAN/roadmap.html`, `PLAN/status.js`.
- **Pruebas:** `ruff check eim tests` limpio. Por la prioridad `batch`, en verde: `test_hft_qc`, `test_hft_qc_cadence`, `test_hft_ops`, `test_hft_capture`, `test_hft_events`, `test_usage`, `test_build_roadmap`, `test_tasks_inventory` y `test_catalog`. **Gate completo pendiente a propósito:** con la medida nueva la racha real lleva 14 h, y uno de cada tres gates la ha roto; no se arriesga antes de que el usuario decida si esas horas cuentan. Se corre al cerrar T138.
- **Corregido de paso:** esta tarea iba a ser T137, pero el PR #209 ya la usa para la entrada. `git merge` a mano porque `sync_with_base_branch` falló con «Committer identity unknown»; ojo también con `build_roadmap.py`: publica si la rama tiene las mismas tareas que el tablero vivo, aunque sean otras.
- **Abierto:** ◆ de T138: ¿se adopta la medida y se recalculan las horas pasadas? ◆ del reloj, con permiso. Sin explicar: por qué el arranque del 2026-11-03 casi no movió el reloj.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T137, sin cambios aquí.
- **Siguiente paso:** la decisión del usuario. Si adopta: fusionar, traer `main` a la carpeta principal sin reiniciar, `hft_ops --requalify 2026-11-05T09 --apply`, `--streak`, y el gate completo por la cola.

## 2026-11-06 00:20 UTC · juanpablo-cpu · T138 cerrada: medida adoptada y horas recalificadas
- **Hecho:** el usuario resolvió la ◆ («Sí, y recalcula»). Gate completo por la cola (`gate-t138`, 23:20:47–23:42:58 UTC, sin pausas). Después, `hft_ops --requalify 2026-11-05T09 --apply`: en seco y aplicado dieron lo mismo, 13 horas de no a sí, y dentro de cada JSON solo cambiaron `version`, `complete`, `coverage_cadence` y `requalified`. Con la hora 23, recalificada igual, la racha de T78 va en **15 h** (faltan 57); se cumple como pronto al cerrar la hora 2026-11-08T08 UTC. Ningún servicio reiniciado.
- **Comprobado de punta a punta:** el vigilante, aún con el código viejo, escribió la hora 23 en versión 1 y `--streak` dijo 0 h. Tras `--requalify`, 15 h. **Hasta reiniciarlo hay que recalificar antes de leer la racha**; `t78_streak` de `summary.json` tiene el mismo retraso.
- **Medición:** el gate de T138 no rompió la hora 23, pero se nota (libro útil 0,9989, 2 silencios, p99 de `bbo` 4 874 ms, con casi el triple de `bbo` que la hora 22). Van 3 gates que no rompen la hora, de 4; la regla no se levanta.
- **Archivos:** `PLAN/{T138,STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/T138_cobertura_mark.md`, `PLAN/status.js`. En el almacén: los JSON de QC de las horas 09–23 del 2026-11-05.
- **Pruebas:** `ruff check eim tests` limpio; `pytest -q` entero: 2 875 pasadas, 8 omitidas, 0 fallos en 1 331 s.
- **Abierto:** ◆ el reloj sigue ~835 ms adelantado (BACKLOG T138 (3)). Sin explicar: por qué el arranque del 2026-11-03 casi no lo movió.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T137, sin cambios aquí.
- **Siguiente paso:** dejar correr la captura hasta 2026-11-08T08 UTC sin gates completos, y recalificar antes de cada lectura de la racha.

## 2026-11-06 00:40 UTC · juanpablo-cpu · T137: versiones de entrada por la puerta de T49, ninguna validada
- **Hecho:** T137 entera, con el pre-registro `prereg_t137_v1` en `213247f`, anterior a todo cálculo. 520 versiones (las 104 estrategia@marco × `m8`, `s1`, `tope`, `m8_tope`, `s1_tope`), cada una con su propia sombra, puntuadas con `validation_v1` sin cambios. **Veredicto oficial: 0 VALIDADA, 484 EN OBSERVACIÓN, 36 RECHAZADA**, y ninguna cumple la regla de lectura pre-registrada para proponer seguimiento.
- **Lo que queda:** apartar el stop no crea ventaja, abarata el costo en R. En el banco el bruto sigue en cero en todas (padre −0,000 R, `m8_tope` −0,005 R); el neto mejora de −0,152 a −0,060 R y el costo baja de 0,152 a 0,054 R. La mejora de T134 y T136 era real, pero es costo diluido.
- **Decisión de diseño, fijada antes de calcular:** `M8 q=0.95`, `S1` y el tope se eligieron mirando T134 y T136, así que esa ventana es ajuste según la definición de T49, y además se heredan las automáticas del padre (hasta 2026-10-22T22:36Z). La lectura oficial queda en ≈ 11 días y 0 de 520 llegan a V1; la reserva tampoco. El banco es solo descriptivo, una cota optimista: llegan 102 de 365 y ninguna pasa V3 con Holm.
- **Cierra:** BACKLOG T134 (1), el control ahora mueve el SL en el 92 % de las ideas al azar con M8 y nada destaca sobre las sustitutas; y BACKLOG T136 (1), 15 m medido, costo ex ante de la idea media 0,490 R y el tope deja fuera el 100 %.
- **Encontrado:** (1) las unidades de M8 no coinciden desde T134 (cuantil en σ de Parkinson aplicado sobre σ ATR14, mediana 1,377); se conservó porque es la geometría con señal, y va a BACKLOG. (2) Un intento registrado podía ser padre de una versión viva y pasarle sus ventanas; lo atrapó una prueba y `ensure` ya no los ve. (3) La primera corrida mezclaba el control en los agregados: se vio porque el padre no daba la cifra de T134.
- **Archivos:** `v2/eim/validation/{entry_prereg,entry_versions,entry_run,entry_control,entry_report,attempts,service,gate,__main__}.py`, `v2/eim/validation/prereg/prereg_t137_v1.json`, `v2/eim/validation/attempts_t137.json`, `v2/eim/data/validation_store.py`, `v2/eim/api/{config,main}.py`, `v2/scripts/t137_entrada.py`, `v2/reports/t137_entrada.{md,json,csv}`, `v2/docs/OPERACION.md`, `v2/tests/validation/test_entry_{prereg,versions,control,registry}.py`, `test_service.py`, `PLAN/notas/T137_entrada.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`. `eim/paper` y el catálogo no se tocaron.
- **Pruebas:** cinco regresiones exactas contra T134 y T136 sobre datos reales. `pytest -q` entero por la cola (`gate-t137`, 00:10–00:30 UTC, desde el worktree @ `f569129`, con el `--data-dir` de los servicios): **rc 0, 2 908 pasadas, 8 omitidas, 0 fallos**, sin pausas. Tras traer `main` (T138) solo se repitieron `tests/validation` y las pruebas de `qc` de T138, porque no comparten código. La hora 00 UTC del gate no se auditó en la captura HFT.
- **Abierto:** la ◆ de T137: ¿se cierra la línea de apartar el stop? Los 520 intentos entran en el registro vivo al próximo reinicio de la API; hasta entonces el registro es `attempts_t137.json`. No se reinició nada.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** responder la ◆. Si se cierra, buscar entradas con bruto positivo, que es una tarea nueva.

## 2026-11-06 00:45 UTC · juanpablo-cpu · T137: el usuario cierra la línea de apartar el stop
- **Hecho:** el usuario resolvió la ◆ de T137: la línea se cierra. No se adopta ninguna versión, los perfiles no cambian y la corrida no se repite al cerrar T31. Los 520 intentos siguen contando en Holm.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/T137_entrada.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** sin código nuevo, así que no se repitió el gate; el último es `gate-t137`. `build_roadmap.py` sin errores.
- **Abierto:** fusionar el PR #211. Los intentos entran en el registro vivo al siguiente reinicio de la API.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** buscar entradas con bruto positivo, que es una tarea nueva todavía sin ficha.

## 2026-11-06 01:05 UTC · juanpablo-cpu · T139: ficha de la búsqueda de entradas con R bruto positivo
- **Hecho:** ficha `PLAN/T139.md`, con fila en `STATUS.md`, fase 23 en la hoja de ruta y en `00_MASTER.md` (no estaba) y una línea en `BACKLOG.md`. **Sin calcular nada sobre datos de mercado ni implementar estrategias:** las cifras nuevas son aritmética sobre lo publicado (`v2/reports/t137_entrada.csv`, costos de T137, criterios de `validation_v1`).
- **Lo que fija:** cinco hipótesis (H1 funding, H2 y H3 flujo agresor, H4 cascada forzada, H5 momento en 1 d) con la salida de `control_aleatorio`. 9 claves, familia de 841, z ≈ 3,85. 2023 → hoy solo descarta; se puntúa antes de 2023, de un solo uso, y en vivo desde el pre-registro. Regla de lectura de cinco condiciones y parada P0–P3 con fecha límite de 6 meses.
- **Hallazgos al calcular los mínimos:** V3 mide el bruto y V2 el neto, así que el costo manda sobre Holm desde n ≈ 160 en 1 h y n ≈ 560 en 4 h, y reducir la familia apenas ayudaría. 15 m no puede pasar V6 sea cual sea la entrada. La evidencia de 4 h son solo 114 días de contextos. V3 no controla la deriva. Que `taker_buy_v` esté en el banco de T131 y la historia anterior a 2023 **no se ha comprobado**: es el paso 4 de la ficha.
- **Archivos:** `PLAN/{T139,STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,00_MASTER}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** sin código nuevo. `ruff check eim tests` limpio y `test_build_roadmap` + `test_tasks_inventory` en verde (10 pruebas); **gate completo sin correr a propósito**, para no arriesgar la racha de T78 (como pronto hasta 2026-11-08T08 UTC) por un cambio solo de documentos. `continuity check` da CON AVISOS desde la carpeta principal; desde este worktree da NO SINCRONIZADO solo porque el worktree no tiene `v2/data`.
- **Abierto:** las cuatro ◆ de la ficha: abrir o parar ya, lista de hipótesis, parada vinculante, Holm completo.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** responder las ◆. Si se abre, el primer commit es `prereg_t139_v1.json`, antes de descargar nada.

## 2026-11-06 05:40 UTC · juanpablo-cpu · T139: la lectura limpia da P1
- **Hecho:** el usuario respondió «lo recomendado» a las cuatro ◆. Pre-registro `3d396f7` antes de descargar; reglas y pruebas `8a599e7`; revisión de código `b56993e`; descarga de 2019-09-08 → hoy a `backups/t139_banco` por la cola; cobertura, regresión y banco con los intentos confirmados en `0d04ab3`; lectura limpia una vez, 770 s.
- **Resultado:** P1, ninguna clave sigue, y las 9 salen RECHAZADA. `flujo_sigue@4h` es la única cerca (+0,182 R netos, IC [+0,0002, +0,366], n = 152) y solo falla V3 con Holm (p 0,0016). Con una familia de 9 sí seguiría: consta en la nota, §2. No se reabre: se decidió antes de calcular. Se debilita en el banco (+0,018 R) y no podría validarse antes de la fecha límite.
- **Corregido:** la primera ficha leía el p95 de +0,096 R del control de T137 como si fuera con n ≈ 1 800; son 300 ideas por serie. Corregido antes del pre-registro.
- **Archivos:** `v2/eim/validation/hypotheses/`, `v2/eim/validation/{attempts.py,attempts_t139.json,__main__.py}`, `v2/eim/validation/prereg/prereg_t139_v1.json`, `v2/eim/api/main.py`, `v2/eim/data/timeframes.py` (1 d solo de almacén), `v2/scripts/t139_entradas.py`, `v2/tests/validation/{t139_market,test_t139_*}.py`, `v2/reports/t139_*`, `PLAN/notas/T139_entradas.md` y el plan.
- **Pruebas:** `ruff check eim tests` limpio y `tests/validation` en verde, a prioridad `batch`. **Gate completo sin correr** para no arriesgar la racha de T78. Las horas 03 y 04 UTC, con mis trabajos, salieron completas; la 05 sin auditar al escribir esto. Otra sesión corrió `gate-t135` a las 05:00 UTC, no es de aquí.
- **Sin desplegar:** la API sigue con el código anterior. Los 9 intentos entran en el registro al reiniciarla.
- **Abierto:** ◆ ¿se cierra la búsqueda con P1? Gate completo. Etapa en vivo sin implementar, porque ninguna clave sigue.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T139.
- **Siguiente paso:** la respuesta del usuario; después, el gate cuando no haya racha en juego, y T139 a ☑.

## 2026-11-06 05:30 UTC · juanpablo-cpu · T135 motor de la posición, construido y apagado
- **Hecho:** el usuario pidió empezar T135 «mientras no interrumpa lo que se está llevando a cabo». Su condición era que T134 aprobara una salida, y no aprobó ninguna; T137 además cerró la línea de apartar el stop. Se construyó lo que no depende de elegir: `exit_mode="adaptativo"` con M2, M3, M5, M6 y M7, por la autoridad de T114, con el suelo del diario T110, fase, motivo, fuente y versión, panel en «Perfiles» y cálculo de potencia (E9). **Ningún perfil lo usa y el A/B no empezó:** no hay salida que comparar. Todo en un worktree propio, sin reiniciar nada ni tocar la base.
- **Comprobado que no cambia nada de lo vigente:** contra `main`, con `PYTHONHASHSEED=0`, las huellas de los 4 perfiles, sus volcados y las 111 versiones de T49 son idénticos. La solución obvia lo habría roto: un `"adaptive": null` en el volcado cambia la versión de los cuatro perfiles.
- **Revisión de código (nivel alto, la que pide la ficha):** 10 hallazgos, 5 corregidos con prueba (`check_profiles`, `sigma` sin validar, tope de peso, plan de potencia editado a mano, fuente de `htf_dir` en el panel). Los otros 5 quedan en BACKLOG T135 y en la nota.
- **Encontrado de paso:** (1) **la API no abre el puerto 8000 desde las 01:41 UTC**, cuando el vigilante la reinició por «latido detenido 932 s»; el proceso vive y los latidos siguen, pero la interfaz no carga datos. No lo causó esta sesión y no se reinició. Hay alertas críticas a las 01:50 UTC («el recálculo bajaría el stop guardado»). (2) `params_fingerprint` cambia entre procesos, desde antes de T135 (BACKLOG T135 (2)).
- **Archivos:** `v2/eim/paper/{adaptive,adaptive_params,params,policy,book,summary,desk,service,ladder_book,protection_sync,versioning,ab_gate}.py`, `v2/eim/paper/exits/{trail,trail_limits,candidates,power}.py`, `v2/eim/{core,risk}/authority.py`, `v2/eim/web/src/paper_{adaptive,chart,fmt,profiles,protect,tables,types}.ts`, `v2/scripts/t135_potencia.py`, pruebas en `v2/tests/paper` y `v2/tests/architecture`, `PLAN/notas/T135_motor.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `ruff check eim tests` limpio; `tsc --noEmit` limpio; `pytest -q` entero por la cola (`gate-t135`, desde el worktree, vigilando la captura real): **rc 0, 3 006 pasadas, 8 omitidas, 0 fallos** en 945 s, sin pausas. El panel se comprobó en el navegador con datos de prueba, porque ningún perfil genera datos reales. **No probado:** la unión del libro y el diario con datos reales.
- **Abierto:** auditar la hora 05 UTC de hoy, la del gate, cuando cierre: es otra medición de si el gate daña la captura. Diagnosticar la API. El roadmap vivo no recoge el ◐ de T135 hasta fusionar, porque la rama de T139 ya publicó más tareas.
- **En curso:** T135 (◐), T139 en su propia sesión y sus trabajos en la cola; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** T135 queda parada hasta que haya una salida aprobada por §5.4; hoy el frente es la entrada (T139). Lo urgente es la API.

## 2026-11-06 13:55 UTC · juanpablo-cpu · Diagnóstico y reinicio de la API sin puerto; abiertas T140, T141 y T142
- **Hecho:** T135 fusionada en #213, con el motor apagado y sin traer `main` a la carpeta principal. El usuario pidió decidir y se diagnosticó la API solo leyendo. **Después, con su permiso y ya terminado el gate de T139, se reinició solo la API a las 13:51:18 UTC:** relanzada a las 13:51:31 y escuchando a las 13:51:54, con el mismo código (`d1921eb`). Los otros 14 procesos de servicio siguieron vivos y la captura siguió escribiendo. Interfaz comprobada en el navegador: EN VIVO y precio en movimiento. Las 5 alertas críticas volvieron a salir a las 13:52:37, como se esperaba hasta cerrar T142.
- **Causa:** `asyncio` cierra el socket de escucha cuando falla un `accept` (`WinError 64`; `proactor_events.py:864-871`) y el vigilante solo mira el latido, que sigue al día. Pasó en las dos instancias que recoge el registro. Debajo hay otro problema: el equipo saturado por `python.exe` ajenos sin identificar deja parada a la API y causó 3 reinicios en 46 h. Las alertas «el recálculo bajaría el stop guardado» son 5 operaciones congeladas desde el 2026-11-04, siguen abiertas en los libros de T31 y repiten el patrón del falso positivo del 31-oct. Evidencia en `PLAN/notas/T140_api_sin_puerto.md`.
- **Correcciones a lo escrito antes:** la API sí arrancó tras las 01:41 y perdió el socket hacia las 02:00. Ese reinicio no fue durante la copia, que empezó a las 01:48. Y fusionar T135 no bastaba para ver su ◐ en el roadmap vivo: hacía falta que la rama de T139, con más tareas, trajera `main`.
- **Captura T78:** el gate de T135 (05:10–05:26 UTC) no la dañó, la hora 05 salió completa. Las horas 06 y 07 salieron incompletas por silencios y desconexiones con el equipo libre y la cola vacía, lo que apunta a la red, sin poder asegurarlo. La hora 13, la del reinicio, salió completa. Racha de 6 h desde las 08 UTC; como pronto llega a 72 h el 2026-11-09 hacia las 08:00 UTC.
- **Archivos:** `PLAN/notas/T140_api_sin_puerto.md`, `PLAN/T140.md`, `PLAN/T141.md`, `PLAN/T142.md`, `PLAN/{00_MASTER,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** no aplica, son documentos. Lo leído: registros de operación y del vigilante, `data/usage`, velas de 1 m y la copia `backups/eim_20261106-000006`, abierta en solo lectura.
- **Abierto:** reconciliar las 5 operaciones (◆ de T142). Qué procesos saturan el equipo (T141). Reproducir el `WinError 64`, porque su relación con el bloqueo es una hipótesis (T140). **El fallo puede repetirse hasta cerrar T140:** el remedio está en `ESTADO_PROYECTO.md` §3.
- **En curso:** T135 (◐), T139 en su propia sesión; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** T140, que evita que vuelva a pasar en silencio, y T142, que importa para T31 porque esas posiciones siguen en sus libros.

## 2026-11-06 15:25 UTC · juanpablo-cpu · T140: la API no vuelve a quedarse sin puerto en silencio
- **Hecho:** T140 entera en la rama `claude/t140-puerto`, apilada sobre las fichas de `claude/t140-api-sorda` (PR #214). **Reproducido el fallo:** con el bucle bloqueado y un cliente que corta con RST, Proactor cierra el socket; Selector lo conserva, y se adopta. **El vigilante reinicia** tras 2 min sin escuchar (20 min si no llegó a abrirse), mirando la tabla de puertos y sin conectarse. **Registros** con hora y `vigilante.*` conservados entre arranques. **`continuity check` y el icono** distinguen «sin puerto» de «parada». `RUNBOOK.md` §16.
- **Se aparta de la ficha:** tabla de puertos en vez de conexión TCP, porque una sonda que cortara con RST podría provocar el fallo. La reproducción es `python -m eim.operation.accept_check`, dentro del paquete para que las pruebas la usen, y no un script suelto.
- **Revisión de código:** 10 hallazgos: 4 corregidos (falso «sin puerto» durante 15 min tras una parada, en el check y en el icono; documentación equivocada; prueba que no cubría `anyio`), 5 sin aplicar, la mayoría en BACKLOG T140, y 1 que no pedía cambios. Mirarlos destapó algo más: `Watchdog` también vigila la captura y los líderes, así que pasar stdout por tubería habría atado la captura de T78 al vigilante; ahora solo lo hace la API.
- **Archivos:** `v2/eim/operation/{port_watch,event_loop,accept_check,watchdog,__main__}.py`, `v2/eim/continuity/check.py`, `v2/scripts/{servicio_continuo,icono_bandeja}.ps1`, `v2/docs/{RUNBOOK,OPERACION}.md`, `v2/tests/operation/test_{port_watch,event_loop,service_logs}.py`, `v2/tests/continuity/test_check.py`, `PLAN/notas/T140_api_sin_puerto.md` §1 y §6, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `pytest -q` entero por la cola (`gate-t140`, desde el worktree, 14:59–15:18 UTC): **rc 0, 3 042 pasadas, 8 omitidas, 0 fallos**, una pausa de 125 s; `ruff` limpio. Ensayo con la API real en el puerto 18140 sobre datos vacíos: rutas, WebSocket, un ciclo de análisis, 60 RST sin perder el puerto y parada con `detener_servicio.ps1 -SoloCon`. **No probado:** el relanzamiento con `servicio_continuo.ps1` ni horas seguidas con Selector.
- **Medido:** la falta de puerto no alteró T31 (665 ciclos, reconciliación bien en los 665, capital igual). Otra sesión lo midió y reprodujo el fallo por su cuenta; ciclos, decisiones y capital se recontaron aquí.
- **Captura T78, con posible responsabilidad de esta sesión:** la hora 14 salió incompleta y la racha de 6 h volvió a 0. Hay un silencio a las 14:34 ajeno a la carga, pero la tanda de las 14:39–14:40 empieza 4 s después de mi `git worktree add`, y mi ensayo coincide con otro hueco a las 14:57. No se puede aislar la causa (nota §6). La cola pausó el gate a las 15:14 por 2 huecos más.
- **Abierto:** fusionar #214 y este trabajo. **Desplegar:** reiniciar vigilante y API (◆ permiso), porque hasta entonces el fallo puede repetirse. Leer el QC de la hora 15.
- **En curso:** T135 (◐), T139 en su PR #212; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** el despliegue de T140 y después T142, que es lo que sí toca a los libros de T31.
## 2026-11-06 14:15 UTC · juanpablo-cpu · T139 cerrada: la búsqueda de entradas se para
- **Hecho:** el usuario delegó la ◆ de cierre («toma tu la mejor decision») y Claude decidió cerrar con P1, aplicando la regla de parada que el usuario hizo vinculante antes de calcular. Seguir `flujo_sigue@4h` habría sido una excepción justo ante un resultado cercano. T139 a ☑. Se trajo `origin/main` (T135) a mano, porque `sync_with_base_branch` falló con «Committer identity unknown»; conflictos solo en `BACKLOG`, `ESTADO_PROYECTO` y `status.js`.
- **Archivos:** `PLAN/{T139,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T139_entradas.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** `ruff` limpio y gate completo por la cola sobre el código fusionado: `gate-t139`, rc 0, **3 054 pasadas, 8 omitidas, 0 fallos**, 1 105 s, sin pausas. Contadas en el registro de puntos, porque `addopts = "-q"` más `-q` oculta el resumen (BACKLOG T139 (10)).
- **Gate y racha de T78:** se corrió a sabiendas con la racha en 5 h, porque era lo más barato que iba a estar. **La hora 13 salió completa,** con libro 1,0 y sin huecos. La hora 05, la que dejó abierta la sesión de T135, también. Con estas van cuatro horas de gate sanas y una rota; el registro está en `ESTADO_PROYECTO` §3.
- **T78:** con `mark` recalificado, la racha llegó a 21 h (2026-11-05T09 → 2026-11-06T05) y se rompió en las horas T06 y T07, sin ningún trabajo en la cola; causa sin investigar (BACKLOG). La actual va en 6 h desde T08 y T78 se cumple como pronto al cerrar la hora 2026-11-09T07 UTC. No se aplicó `--requalify --apply`.
- **Abierto:** PR #212 sin fusionar. ◆ del usuario, posterior a esta: para qué sirve entonces el sistema. La API escucha desde las 13:51 UTC y `/v2/health` da 200 (comprobado a las 14:48 UTC); el diagnóstico y las fichas están en el PR #214 y el fallo puede repetirse hasta desplegar T140. **Corrección:** una versión anterior de esta línea decía que seguía caída a las 14:09 UTC, por una prueba mía contra `/api/health`, ruta que no existe y da 404. Los 9 intentos entran en el registro al primer reinicio de la API después de fusionar este PR: el de las 13:51 fue sin ellos.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135.
- **Siguiente paso:** fusionar con permiso del usuario, y traer `main` a la carpeta principal, hoy en `b935cde`, sin reiniciar nada que no se decida aparte.
## 2026-11-06 20:00 UTC · juanpablo-cpu · T141: quién ahoga a la API, y opciones para decidir
- **Hecho:** el registro de consumo identifica a los programas ajenos que pasan de un umbral, por árbol para que un conjunto de trabajadores cuente como uno, con su orden recortada y sin secretos y su carpeta (`usage_foreign.py`). También guarda los fallos de página y la edad del latido. `usage incidents` cruza cada ciclo lento, reinicio y arranque lento con el consumo. `usage_alert.py` avisa con umbrales medidos. Informe con opciones en `PLAN/notas/T141_carga_ajena.md`.
- **Hallazgos:** (1) 4 de los 5 bloqueos coinciden con scripts de `OPERACION/PROTOTIPO` con 4–7 procesos, por hora y número de procesos (`--procesos 7` lanzado en el mismo segundo que el último latido de las 01:25:47); el quinto fue memoria acumulada. La cola no estuvo en ninguno. Es indicio fuerte, sacado de los registros de las sesiones, no lectura directa. (2) **Todo el EIM, captura incluida, corre con prioridad de memoria 2 y E/S baja;** los programas del usuario, con 5 y normal. (3) La CPU llena no dañó a la captura y la presión de memoria sí, con 3 horas incompletas: correlación con pocas horas. (4) El arranque de 7 min hace el mismo trabajo a menos del 9 % de un núcleo.
- **Aviso, repasado sobre 4,6 días con el código real:** los 3 reinicios, con 644, 2 705 y 967 s de margen; 8 de 10 ciclos de más de 120 s; 2,4 avisos al día. La condición de latido no se pudo repasar. La revisión de código encontró que un silencio de 30 min entre avisos dejaba sin notificar el tramo previo al reinicio de las 04:14: se quitó.
- **Archivos:** `v2/eim/operation/{usage,usage_win,usage_roles,usage_foreign,usage_alert,usage_incidents}.py`, `v2/tests/operation/test_usage_{foreign,alert,incidents}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** `ruff` limpio y gate completo por la cola: `gate-t141`, rc 0, **3 102 pasadas, 8 omitidas, 0 fallos**, 965 s, sin pausas. Revisión de código a nivel medio: 10 hallazgos, corregidos. Una muestra real con `usage run --once`, sin escribir nada. Sin notificación real ni prueba desde la sesión 0. Cambios de prioridad probados solo en un proceso hijo propio.
- **Abierto:** T141 sigue ◐. Falta fusionar, reiniciar el registro de consumo (pide permiso; no toca la captura) y medir 3 días, hasta el 2026-11-10 si es hoy. Opciones ◆A–◆E del usuario. **Ninguna prioridad cambió y no se reinició nada.** No editados, por ser de T140: `watchdog`, `__main__`, `continuity/check`, los scripts y `RUNBOOK`.
- **En curso:** T140 en su sesión; T31, T45, T62, T78, T104, T116, T117, T127, T128, T135.
- **Siguiente paso:** con el registro ya reiniciado, `python -m eim.operation.usage incidents --days 7`. El usuario decidió ◆A y ◆B justo después: entrada siguiente.
## 2026-11-06 19:55 UTC · juanpablo-cpu · T142: las 5 comprobadas, efecto medido y causa arreglada
- **Hecho:** las 5 operaciones comprobadas una por una con velas de 1 min y trades de la captura: son falsos positivos y el recálculo las cierra con +22,22 USDT, que **ya están en el libro fijo**, porque `_record_ledger` corre antes que la pasada que las congela. Medida la distorsión reconstruyendo los libros con y sin ellas, hasta 2026-11-06 00:00 UTC: **16 entradas no tomadas y −167,10 USDT** (Moderado +17,30, Agresivo −171,26, PPP −13,14). La congelación favoreció a estos libros, y eso es suerte de la muestra. Arreglada la causa: el diario espera a tener las 15 velas de 1 min antes de guardar lo que dependa de esa vela de 15 m. El efecto va en los informes de T31 de este equipo.
- **Archivos:** `v2/eim/paper/{protection_settle,protection_ops}.py` (nuevos), `v2/eim/paper/{protection_sync,protection_desk,desk,ladder_floor}.py`, `v2/eim/operation/distortions.py` (nuevo), `v2/eim/operation/{report,weekly,supervisor}.py`, `v2/tests/paper/{test_protection_settle,test_t142_real_cases}.py`, `v2/tests/operation/test_distortions.py`, `v2/tests/fixtures/paper/t142_cases.json`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{T31,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `ruff` limpio y gate por la cola: `gate-t142`, rc 0, **3 093 pasadas, 8 omitidas, 0 fallos**, 1 075 s, sin pausas. Tras el gate solo cambió una cifra en un texto de `distortions.py` y se repitió su prueba. Casos reales del 31-oct y de los dos grupos del 4-nov, con velas de 1 min incompletas y completas: sin congelar y sin stop bajado; sin la espera reproducen el mismo escalón, stop y hora que el diario real. Huellas idénticas a `main` con `PYTHONHASHSEED=0`: 4 perfiles, volcados, mecánica y 104 versiones de T49. Libros A y B idénticos entre `main` y la rama. `code-review` (high): 9 hallazgos, 6 corregidos y 3 anotados.
- **Sin escribir en `data/paper.duckdb`:** todo sobre copias de `backups/eim_20261106-000006` en el directorio temporal de la sesión.
- **Abierto:** **las 5 siguen congeladas.** Falta, con permiso del usuario: fusionar, reiniciar la API y reconciliar (◆). Al hacerlo, poner `t1` en `distortions.py` y repetir la medida. Lo dejado fuera está en BACKLOG T142, sobre todo que el libro fijo no pasa por la espera (no observado: 91 de 91 filas coinciden).
- **En curso:** T142 (◐), T140 y T141 en sus sesiones; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** decisión del usuario sobre el PR de T142, y coordinar el reinicio con T140 y T141 para reiniciar la API una sola vez.

## 2026-11-06 19:20 UTC · juanpablo-cpu · T140: trae main y queda lista para el PR
- **Hecho:** se fusionaron #212 (T139) y #214 (las fichas), así que la rama trajo `main`. Solo chocaban `PLAN/{BACKLOG,STATUS,ESTADO_PROYECTO}.md` y `PLAN/status.js`: se conservó lo de ambos lados. Ningún archivo de código se solapa con T139.
- **Captura T78:** la hora 15, la del gate de T140, salió completa (libro útil 99,5 %) pese a sus 2 huecos, y la 16 también (1,0). La racha cuenta desde la 15, iba en 3 h a las 19:11 UTC y T78 se cumple como pronto al cerrar 2026-11-09T14 UTC.
- **Pruebas:** tras traer `main` se repitieron `ruff` y las pruebas de T140 y de continuidad, porque el resto no comparte código; la de los usos de `asyncio` que Selector no admite ya recorre también el código de T139. El gate completo es el de antes de traer `main` (`gate-t140`).
- **Abierto:** fusionar este PR. **Desplegar:** reiniciar vigilante y API (◆ permiso); la API sigue con el proceso de las 13:51 UTC y el fallo aún puede repetirse.
- **En curso:** T135 (◐); T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** el despliegue de T140 y después T142.
## 2026-11-06 20:15 UTC · juanpablo-cpu · T141: el usuario decide ◆A y ◆B, y se aplican
- **Hecho:** ◆A, regla en `~/.claude/CLAUDE.md`, fuera del repositorio: lo pesado que se lance desde sesiones de Claude va por la cola y con 2 procesos como máximo; la orden se probó desde otra carpeta. ◆B, memoria y E/S de `hft_collector` y `liq_collector` de 2 y baja a **5 y normal**, a las 20:01:48 UTC, en marcha y sin reiniciar, comprobado hilo a hilo. `priority.apply_role` lo repite al arrancar. Herramienta nueva: `python -m eim.operation.priority_memory show|apply`. Se trajo `origin/main` (T140) a mano: `sync_with_base_branch` falló con el mismo «Committer identity unknown»; conflictos solo en `ESTADO_PROYECTO`, `STATUS` y `status.js`.
- **Sin tocar:** la API y los demás servicios siguen en memoria 2 y E/S baja, a propósito; hay pruebas que fallan si suben. No se reinició nada.
- **Corrección:** el informe decía que T78 podía cumplirse hacia el 2026-11-09 08:00 UTC. La racha se rompió en la hora T14 del 6-nov, también con el criterio recalificado, y va desde T15: como pronto al cerrar la hora 2026-11-09T14 UTC.
- **Archivos:** `v2/eim/operation/{priority,priority_memory}.py`, `v2/tests/operation/{test_priority,test_priority_memory}.py`, `v2/docs/OPERACION.md`, `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`; fuera del repositorio, `~/.claude/CLAUDE.md`.
- **Pruebas:** `ruff` limpio y gate completo por la cola antes de traer T142: `gate-t141-b`, rc 0, **3 154 pasadas, 8 omitidas, 0 fallos**, 1 471 s, con 1 pausa de 95 s (1 hueco nuevo en la captura; la hora 20 salió completa). Auditoría de la captura antes y después en el informe.
- **Abierto:** T141 sigue ◐. Falta fusionar el PR #216 y reiniciar el registro de consumo (pide permiso) y medir 3 días. **La mejora de ◆B no está demostrada:** hace falta un episodio en el que la API caiga y la captura no. Si la captura se reinicia antes de desplegar, vuelve a memoria 2. Las sesiones ya abiertas no leen la regla de ◆A.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141.
- **Siguiente paso:** fusionar con permiso del usuario, y después `python -m eim.operation.usage incidents --days 7`.
## 2026-11-06 20:25 UTC · juanpablo-cpu · T142: desplegada y las 5 reconciliadas, con una sexta congelada
- **Hecho, con permiso del usuario («Sí, los tres»):** PR #217 fusionado (`b1a0a11`), carpeta principal al día, reinicio de la API (solo la hija de `uvicorn`, a las 20:04:33 UTC) y las 5 reconciliadas a las 20:07 UTC con `--decision recalculo`. Cerradas en el diario al precio previsto.
- **Efecto real en el capital realizado:** Moderado +17,79, Agresivo −147,51, PPP −13,14 USDT. 18 entradas nuevas en el libro fijo, marcadas `retro`. Antes de reconciliar, las 390 operaciones eran iguales con el código viejo y el nuevo.
- **No previsto:** al bajar el capital de Agresivo, su única operación abierta (`15m:1793981700000:agente_technical`) quedó con otra cantidad (0,125 frente a 0,122) y se congeló a las 20:08 UTC. La nota no lo había previsto. El permiso cubría las 5, así que no se ha tocado.
- **Coordinación:** la sesión de T140 esperó a la reconciliación para reiniciar vigilante y API; se le avisó de que al arrancar debe salir 1 alerta, no 5.
- **Archivos:** `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** comparación de libros antes y después por la API. Gate por la cola sobre T140 + T142 juntas: `gate-t142-cierre`, rc 0, 3 129 pasadas, 8 omitidas, 0 fallos, 1 100 s, sin pausas.
- **Abierto:** permiso para reconciliar la sexta (◆); hasta entonces T142 queda ◐. Comprobar «sin alertas al arrancar» cuando no quede ninguna congelada.
- **En curso:** T142 (◐), T141 en su PR #216; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** decisión del usuario sobre la sexta.
## 2026-11-07 02:40 UTC · juanpablo-cpu · T142: la sexta reconciliada, 0 congeladas
- **Hecho:** con permiso del usuario, reconciliada `agresivo|BTCUSDT|BTCUSDT:15m:1793981700000:agente_technical` a las 02:33 UTC. **0 congeladas y 0 alertas de protección activas.** Cerró en su stop, 76 159,55, con −93,75 USDT (−1,17 R). La foto de antes y la de después solo difieren en esta operación: sin más cascadas.
- **Mientras esperaba:** el precio tocó su stop el 2026-11-06 a las 22:02 UTC y siguió abierta. El permiso llegó antes, pero la sesión se cortó y el usuario pidió repetirlo; se comprobó el estado y solo entonces se reconcilió.
- **Archivos:** `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{T31,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** tras el gate combinado solo cambiaron un texto y `t1` de `distortions.py` y documentos: `ruff` limpio y `tests/operation/test_distortions.py`.
- **«Sin alertas al arrancar», comprobado:** la sesión de T140 reinició el vigilante y la API a las 02:35:48 UTC, para desplegarla. A las 02:37:08 `/v2/paper` respondía con 0 congeladas, sin recuperaciones, 0 alertas desde el arranque y ninguna activa, y con el mismo capital en los 4 perfiles. T142 ☑.
- **Abierto:** PR #218, a la espera de permiso para fusionar: solo lleva la distorsión cerrada y documentos.
- **En curso:** T141 en su PR #216, que ahora tiene conflictos; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** fusionar #218 con permiso del usuario y traerlo a la carpeta principal; no hace falta reiniciar para esto hasta el próximo arranque, porque el texto del informe se carga al arrancar.

## 2026-11-07 02:45 UTC · juanpablo-cpu · T140 desplegada
- **Hecho:** vigilante y API reiniciados con permiso del usuario, a las 02:35–02:36 UTC, tras esperar a que T142 acabara de reconciliar y a un gate de T141. El puerto volvió a escuchar a los 42 s, con `--loop eim.operation.event_loop:selector_loop`. Detalle en `PLAN/notas/T140_api_sin_puerto.md` §7.
- **Comprobado:** 2 ciclos correctos con el mismo capital, WebSocket con ticks, 0 alertas de protección al arrancar, los otros 15 procesos con los mismos PID y `continuity check` dice que la API escucha. Registros anteriores conservados y los nuevos con hora.
- **Tropiezos:** la comprobación previa del despliegue traía `main` aunque no parara nada, y así entró T142 en la carpeta antes de saberlo; T142 reinició la API por su cuenta y con permiso a las 20:04 UTC, justo entonces. Después, mi sesión se cortó esperando un gate y el reinicio se retrasó 6 h. En ese tiempo la API siguió sin protección, sin que pasara nada.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `PLAN/notas/T140_api_sin_puerto.md` §7, `v2/docs/RUNBOOK.md`. Sin código, así que no se repitió el gate.
- **Abierto:** leer la hora 02 de la captura, la del reinicio. Vigilar la API con Selector unos días.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** los PR #218 (T142) y #216 (T141) siguen abiertos en sus sesiones.
## 2026-11-07 02:55 UTC · juanpablo-cpu · T141: auditoría de ◆B y rama al día
- **Hecho:** auditoría de la captura hasta las 02:44 UTC: racha de 11 h (T15 a T01), horas T20 a T01 completas, cola máxima 100 y sin descartes. ◆B sigue aplicada (mismo arranque de la captura, todos los hilos en 5 y normal) y la API, ya con T140 y otro PID, sigue en 2 y baja. Ningún bloqueo desde el cambio. **◆A ya se usó:** `24_facetas_radio.py --procesos 2` fue por la cola y esta lo pausó dos veces por RAM. La rama trae `main` con T140 y T142, a mano y con conflictos solo en `ESTADO_PROYECTO`, `STATUS` y `status.js`.
- **Sin hacer:** el registro de consumo sigue con el código viejo, sin órdenes ni aviso, hasta fusionar y reiniciarlo. La sesión anterior se cortó con el gate ya terminado y la auditoría sin rellenar; los dos procesos en segundo plano no dejaron nada a medias.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** tras traer T142, `ruff` y `tests/operation` por la cola: rc 0, 179 pasadas, 0 omitidas, 0 fallos, 135 s, sin pausas. **No se repitió el gate completo**, para no cargar el equipo con la racha de T78 en marcha: `gate-t142-cierre` y `gate-t141-b` salieron verdes por separado y esta fusión no toca código en conflicto.
- **Abierto:** fusionar el PR #216 y reiniciar el registro de consumo, con permiso del usuario. ◆C, ◆D y ◆E sin decidir.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141, T142.
- **Siguiente paso:** con el registro reiniciado, `python -m eim.operation.usage incidents --days 7` hasta el 2026-11-10.
## 2026-11-07 03:10 UTC · juanpablo-cpu · T141 desplegada: el registro ya nombra a los procesos
- **Hecho, con permiso del usuario:** PR #216 fusionado a las 03:00:21 UTC y carpeta principal en `85f02f5`. Se detuvo solo el registro de consumo (PID 7368) a las 03:00:45 y se volvió a lanzar la tarea programada, que solo completa lo que falta: nació a las 03:00:50 (PID 30816), en la sesión 1, con prioridad 6, memoria 2 y E/S baja como antes. La captura, la API y los demás servicios conservaron sus PID.
- **Comprobado en el servicio real:** un proceso de prueba de 350 MB salió en `data/usage` con su orden (`python.exe -I prueba_t141.py --procesos 1 --token ***`) y su carpeta; la clave falsa no quedó ni allí ni en el registro de operación. Las muestras traen `api_beat_age_s` y `faults`, cada 30 s, sin errores en `consumo.err.log`. Captura en el arranque de siempre, cola 0 y sin descartes; recolectores aún en memoria 5 y E/S normal.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`. Sin cambios de código.
- **Pruebas:** no aplica, son documentos; lo probado es el servicio desplegado (arriba). Sin notificación real ni prueba desde la sesión 0.
- **Abierto:** medir hasta el 2026-11-10 03:00 UTC y cerrar T141. La mejora de ◆B sigue sin demostrarse. ◆C, ◆D y ◆E sin decidir.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141.
- **Siguiente paso:** a partir del 2026-11-10 03:00 UTC, `python -m eim.operation.usage incidents --days 7` y completar el informe, nombrando los procesos de cada bloqueo o diciendo que no los hubo.

## 2026-11-07 03:45 UTC · juanpablo-cpu · T135 reabierta: A/B de M8 congelado, empieza el 2026-11-08
- **Hecho:** el usuario pidió reabrir T135 midiendo M8. Se congeló un A/B prospectivo emparejado: tabla de 42 estrategia@marco, inicio 2026-11-08 00:00 UTC y mínimos de 4 semanas, 315 operaciones y 21 días. Sin adoptar nada.
- **Cambio de diseño:** se había hablado de un perfil aparte, y se descartó al leer §5.4: el criterio 7 compara con T134, que midió otra población. Un perfil tampoco era necesario y tocaba T31. El A/B corre sobre una copia, sin reiniciar nada.
- **Comprobado:** reproduce T134 hasta el último decimal (E[R] −0,10448885991888382, n 29 841). La potencia por día da 21 días y un efecto detectable de 0,042 R con 28. La cadena corrió con datos reales en un ensayo que **no cuenta** como resultado.
- **Revisión de código:** 10 hallazgos, 8 corregidos, entre ellos el veredicto, que se podía cambiar con solo seguir corriendo, y la mecánica sin fijar. Los otros 2, en BACKLOG T135. Por eso se congeló de nuevo: el primer archivo nunca se confirmó ni contó ninguna idea.
- **Captura T78:** la hora 02 de hoy, la del reinicio de T140, salió completa (libro útil 1,0).
- **Archivos:** `v2/eim/paper/exits/ab_live.py`, `v2/eim/paper/exits/versions/t135_ab_m8_v1.json`, `v2/scripts/t135_ab_m8.py`, `v2/scripts/t135_ab_semanal.ps1`, `v2/reports/t135_regress.json`, `v2/tests/paper/exits/test_ab_live.py`, `v2/tests/operation/test_service_logs.py`, `PLAN/notas/{T135_ab_m8,T135_motor}.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `pytest -q` entero por la cola (`gate-t135-m8`, 03:36–03:54 UTC, desde el worktree): **rc 0, 3 215 pasadas, 8 omitidas, 0 fallos**, sin pausas; `ruff` limpio. La hora 03 de la captura, la del gate, aún no tenía QC.
- **Abierto:** ◆ la tarea semanal de los lunes, que pide permiso. Sin ella, la pasada se lanza a mano.
- **En curso:** T135 (◐); T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** primera pasada a partir del 2026-11-09 y veredicto como pronto el 2026-12-06.

## 2026-11-07 04:05 UTC · juanpablo-cpu · T135: tarea semanal del A/B instalada
- **Hecho:** PR #221 fusionado y carpeta principal al día; solo entraron archivos nuevos que nada del vivo importa, así que no hizo falta reiniciar. Con permiso del usuario, tarea «EIM - informe semanal A-B M8 (T135)»: lunes 02:30 UTC, primera el 2026-11-09. Corre con la sesión del usuario iniciada y se pone al día si se perdió la hora.
- **Comprobado:** pasada completa con `v2\scripts\t135_ab_semanal.ps1`: copia actualizada, cobertura 100 %, informe EN CURSO con 0 ideas y su línea en el registro. Ese informe es anterior al inicio y no cuenta. La tarea programada en sí aún no se ha disparado.
- **Captura T78:** la hora 03, la de `gate-t135-m8`, aún no tenía QC. La racha iba en 12 h, con la hora 02 como última auditada.
- **Archivos:** `PLAN/{ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T135_ab_m8.md`. Sin código.
- **Abierto:** mirar el primer informe el 2026-11-09 y su línea en el registro. Veredicto como pronto el 2026-12-06.
- **En curso:** T135 (◐); T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** nada en T135 hasta el veredicto. Las cifras semanales son provisionales.

## 2026-11-07 15:00 UTC · juanpablo-cpu · Decisiones delegadas: T62 y T117 cerradas, ◆ de T128 resuelta, T45 aparcada
- **Pedido:** el usuario delegó en Claude las cuatro tareas que la página «Vigía de tareas EIM» marcaba en rojo por esperar su decisión: T45, T62, T117 y el permiso de T128.
- **Hecho:**
  - **T62 ☑:** postura frente a YouTube = cumplir sus Términos (`v2/docs/SEGURIDAD.md`); equipo de referencia `juanpablo-cpu`.
  - **T117 ☑:** 4 692 conflictos revisados en la copia `eim_20261107-000047` (nota §8); se conserva lo local. T61 sin ◆.
  - **T128:** validación sin el recolector viejo. 38 de 39 velas de 1 h y 239 de 242 de 15 min idénticas, y donde difieren tiene más la captura (`PLAN/notas/T128_validacion_fuente.md`).
  - **T45:** aparcada hasta que haya claves de testnet.
  - Página del móvil: reglas actualizadas en `C:\Users\jo\.claude\eim-vigia\estado_tareas.py`, fuera del repo.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/{T117_primera_mezcla,T62_auditoria,T128_validacion_fuente}.md`, `v2/docs/SEGURIDAD.md`, `v2/scripts/t128_validar_fuente.py`.
- **Pruebas:** gate por la cola (resultado en el PR). Las lecturas fueron de solo lectura, en prioridad `batch` y sobre copias o Parquet ya cerrados. Nada del vivo se tocó.
- **Abierto:** en T128, la semana de `leaders.duckdb` (→ 2026-11-09 23:13 UTC; hoy pesa 2 676 MB frente a 1 267 MB) y la alerta «sin latido» de liquidaciones con el proceso vivo.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo documentos y un script, sin reinicio).

## 2026-11-07 15:25 UTC · juanpablo-cpu · Hoja de ruta con capítulos desplegables
- **Pedido del usuario:** que cada capítulo (fase) de `PLAN/roadmap.html` se pueda desplegar y que las tareas no se vean salvo al desplegarlo.
- **Hecho:**
  - Cada fase arranca plegada. Su cabecera es un botón (`aria-expanded`) con número, nombre, hechas/total y una flecha; debajo quedan la barra de avance y un resumen («Completo», «N en curso», «N listas», «N en espera»).
  - «Desplegar todos» y «Plegar todos» sobre la cuadrícula.
  - Lo desplegado se recuerda en el navegador (`localStorage`, `eim-phases-open`) y sobrevive al refresco de cada 4 s.
  - `PHASES` no cambia, así que `orphans()` de `build_roadmap.py` sigue igual.
- **Comprobado:** en http://127.0.0.1:8765/roadmap.html (publicado desde la rama). Al cargar: 24 fases y 0 tareas visibles. Al pulsar una se ven sus tareas, y sigue abierta tras `render()`. «Desplegar todos» muestra las 142 tareas y «Plegar todos», ninguna. Sin errores de consola.
- **Archivos:** `PLAN/roadmap.html`, `PLAN/BITACORA.md`.
- **Pruebas:** `tests/plan` y `tests/continuity` en verde. No hay código de `eim/`.
- **Siguiente paso:** fusionar el PR.

## 2026-11-07 15:45 UTC · juanpablo-cpu · Hoja de ruta: capítulos completos arriba
- **Pedido del usuario:** poner los capítulos ya completos arriba, bajo el avance general, para leer mejor los que tienen tareas en curso o en espera al desplegarlos.
- **Hecho (`PLAN/roadmap.html`):**
  - Sección «Capítulos completos · N» entre las tarjetas de arriba y los hitos, con tarjetas compactas que se pueden desplegar.
  - Debajo, «Capítulos por terminar · N» con su resumen. «Desplegar todos» y «Plegar todos» actúan solo sobre esta sección.
  - Un capítulo pasa solo de una sección a otra en cuanto se completa: `full` = todas sus tareas hechas.
- **Comprobado:** en el 8765, publicado desde la rama. Quedan 16 completos arriba y 8 por terminar abajo, todos con algo en curso, listo o en espera. Sin errores de consola.
- **Archivos:** `PLAN/roadmap.html`, `PLAN/BITACORA.md`.
- **Pruebas:** `tests/plan` y `tests/continuity` en verde.
- **Ajuste pedido a mitad de tarea:** se quita la tarjeta «Listas para empezar». Arriba queda solo «Avance general», a todo el ancho, y bajo él los capítulos completos. Comprobado en el 8765: una sola tarjeta arriba y ningún error de consola.
- **Segundo ajuste:** la línea de tiempo de hitos sube encima de «Capítulos completos». Orden final: avance general, hitos, capítulos completos, capítulos por terminar. Comprobado en el 8765, sin errores de consola.

## 2026-11-07 15:50 UTC · juanpablo-cpu · Bróker simulado: «Capital por perfil» legible y a lo ancho
- **Pedido del usuario:** el gráfico «Capital por perfil» no se leía (los nombres de los perfiles tapaban las curvas). Pasarlo a horizontal y ponerlo encima de «Velas · operaciones del perfil».
- **Hecho (`v2/eim/web/src/`):**
  - `paper_template.ts` y `paper.css`: el gráfico sale de la columna lateral y pasa a un panel propio a todo el ancho, entre las tarjetas de perfil y las velas. Las curvas van a la izquierda (270 px de alto) y la leyenda en columna a la derecha. Por debajo de 900 px se apila y la leyenda queda en 2 columnas. «Cuenta» se queda junto a las velas.
  - `paper_chart.ts` (`EquityChart`): las curvas ya no llevan el nombre del perfil; el eje muestra solo el último valor. La leyenda dice nombre, capital y % frente al capital inicial, con una línea punteada en el capital inicial. Al pasar el cursor por un perfil se resalta su curva y se atenúan las demás. Con un clic se oculta o se muestra, y el eje se reescala (siempre queda una curva visible).
  - Correcciones de paso:
    - El cursor sobre el gráfico daba a cada curva su valor actual cuando no tenía un punto en ese instante. Ahora da el último valor conocido hasta esa hora.
    - Al cambiar el tamaño de la ventana, el tramo se quedaba arrinconado hasta el siguiente refresco (`lockVisibleTimeRangeOnResize`).
    - Si cambia el conjunto de perfiles, se quitan las curvas que sobran.
- **Comprobado:** con un Vite temporal del worktree (5174) contra la API en marcha. Las cifras coinciden con la cuenta (Conservador 9.839,97 · −1,60 %). En 2026-10-28 15:00 COT los cuatro valores de la leyenda coinciden con la curva cruda de `/v2/paper`. Ocultar Agresivo separa las otras tres curvas. Se revisó a 1440 px y a 375 px, sin desbordes horizontales. Se corrigió un error de consola de la primera versión: la leyenda se pintaba antes de que llegaran los datos.
- **Archivos:** `v2/eim/web/src/{paper_template.ts,paper.css,paper_chart.ts}`, `PLAN/BITACORA.md`.
- **Pruebas:** `tsc --noEmit` y `ruff` en verde. El gate de pytest se corrió por la cola; su resultado va en el PR. No hay código Python.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal. El Vite del usuario (5173) recarga solo.

## 2026-11-07 16:15 UTC · juanpablo-cpu · T121: documentación, variables y tablero al día
- **Pedido del usuario:** «Ejecuta PLAN/T121.md».
- **Hecho:**
  - **Variables:** `v2/docs/OPERACION.md` §2 nombra ahora cada variable `EIM_*` del código con su defecto y su uso. Faltaban 18, no 10. Eran 8 de las 10 del diagnóstico (`EIM_CONTEXT_LLM` y `EIM_LOCAL_LLM_HOST` ya estaban) y además `EIM_REPORTS_DB`, `EIM_PRIORITY`, `EIM_NOTIFY`, `EIM_COPY_SIM`, `EIM_TESTNET_WS_API_URL`, `EIM_BOT_FREQTRADE_ENGINE`, las dos de Passivbot y las dos opcionales de `tests/opt_in.py`. Otras 9 solo estaban abreviadas (`/ _SECRET / _URL`, `EIM_SHARE_*`) y ahora llevan su nombre completo. Corregido el defecto de `EIM_OLLAMA_EXE`: el código no tiene ninguno; `E:\Ollama\ollama.exe` solo lo prueba `servicio_continuo.ps1`. `v2/tests/docs/test_env_vars.py` falla si el código (`eim/`, `scripts/`, `tests/opt_in.py`) nombra una variable sin fila, o si la tabla lista una que ya nadie lee.
  - **Tablero:** `PLAN/build_roadmap.py` saca las fases del plan. Cada tarea va a la fase de la cabecera de su `Txx.md`, en el orden de `STATUS.md`, y el nombre sale de la tabla «Fases y orden» de `00_MASTER.md`. Se le añadieron las filas 13 y 20 y se metieron en ella las 21–23, que habían quedado fuera. Las fases viajan en `status.js` (`phases`), y `roadmap.html` ya no tiene `var PHASES`. Si una tarea no declara fase, el script termina con código 1 sin tocar `status.js`. Una fase sin nombre se dibuja como «Fase N» con aviso. La red de huérfanas se conserva: avisa también si `roadmap.html` vuelve a traer una lista a mano. Las 142 tareas declaraban ya su fase y el orden de `STATUS.md` reproduce el tablero anterior.
  - **Árbol:** `v2/tests/repo/test_hygiene.py` mira lo que subiría un `git add -A` y falla si hay una base `.duckdb` (también una suelta fuera de `v2/data/` aunque esté ignorada), un `.env` o `env_EIM*`, un volcado `"EIM_X": "…"` o una clave `EIM_*KEY|SECRET|TOKEN` en claro. Otra prueba planta esos archivos en un repo temporal. En su primera corrida se cazó a sí misma: la clave de ejemplo iba literal. Hoy pasa en el worktree y en la carpeta principal (`v2/EIM_migracion/` está ignorada).
  - **Dependencias y guías:** `ONBOARDING.md` §3 dice ahora que `scipy` es obligatoria, explica el lock fijado a propósito (el re-fijado del 21-oct bajó `fastapi`, `numpy`, `pandas` y `pillow`) y cuáles son los extras opcionales. `RETOMAR_COLABORADOR.md` corrige el paso 5, que no coincidía con el script (lock + `-e . --no-deps`), y pide activar el entorno. También dice que no se arranque la API a mano si el equipo usa el servicio continuo (chocan en el 8000) y explica qué hacer si fallan las pruebas nuevas. Las tres guías (instalar, cambiar de equipo, volver) se enlazan desde `CLAUDE.md` y entre sí.
- **Comprobado:** tablero vivo en http://127.0.0.1:8765/roadmap.html (publicado desde la rama tras traer #224): 24 fases, las 142 tareas, «95 de 142» y sin aviso. Los capítulos plegables de #224 funcionan con las fases nuevas, y T121 sale «en curso» en la 20.
- **Archivos:** `CLAUDE.md`, `ONBOARDING.md`, `PLAN/{00_MASTER.md,build_roadmap.py,roadmap.html,status.js,STATUS.md,BACKLOG.md,BITACORA.md,ESTADO_PROYECTO.md}`, `v2/docs/{OPERACION,RETOMAR_COLABORADOR,MIGRACION_EQUIPO}.md`, `v2/tests/docs/test_env_vars.py`, `v2/tests/repo/test_hygiene.py`, `v2/tests/plan/test_build_roadmap.py`.
- **Pruebas:** gate completo por la cola (`gate-t121`, IDLE, 1 471 s, sin pausas): **3 225 pasadas, 8 omitidas, 0 fallos**; ruff limpio. Nuevas: `tests/docs/test_env_vars.py` (3), `tests/repo/test_hygiene.py` (2) y 5 en `tests/plan/test_build_roadmap.py`.
- **Abierto:** BACKLOG T121 (1)–(4): la columna «Tareas» de `00_MASTER.md` sigue a mano, `python-binance` falta en el lock, `ONBOARDING` §6.3 llama generado a `roadmap.html`, y hay líneas largas viejas en `build_roadmap.py`. No se pudo seguir `RETOMAR_COLABORADOR.md` de punta a punta: pararía los servicios de T31 y T78. Se revisó paso a paso contra `actualizar_colaborador.ps1` y `servicio_continuo.ps1`, y la interfaz con precio en vivo que da como resultado es la que ya sirve este equipo.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (documentos, pruebas y el script del tablero; sin reinicio de servicios).

## 2026-11-07 20:45 UTC · juanpablo-cpu · Bróker simulado: métricas de perfil en la leyenda de «Capital por perfil»
- **Pedido del usuario:** llevar las métricas de cada tarjeta de perfil (ops, acierto, PF, DD máx., abiertas, órdenes, riesgo, apalancamiento) a los perfiles de la leyenda de «Capital por perfil», en forma compacta. Elegido por el usuario: quitar las tarjetas y que la leyenda sea el selector de perfil.
- **Hecho (`v2/eim/web/src/`):**
  - `paper_eqleg.ts` (nuevo): cada perfil de la leyenda tiene dos botones. El grande lo elige (velas, cuenta y pestañas lo siguen, como hacían las tarjetas) y muestra nombre (con «agotada» si aplica), capital, % frente al capital inicial y las métricas en dos líneas. La línea de color oculta o muestra su curva. Cada dato va en un bloque que no se parte al saltar de línea.
  - `paper_chart.ts` (`EquityChart`): `set(perfiles, elegido)` rellena las métricas y marca el elegido (`select`, también al instante del clic). El clic solo oculta la curva si es sobre la línea de color.
  - `paper_template.ts`, `paper_view.ts`, `paper_head.ts`: fuera las tarjetas (`cardsHtml`) y su franja. El texto de ayuda del panel explica los dos clics.
  - `paper.css`: fuera las reglas `.pp-card*`. La leyenda pasa a 300 px. El elegido lleva contorno de su color, el resaltado un fondo tenue y el oculto va atenuado y tachado. La curva toma el alto de la leyenda (`contain: size`, mínimo 270 px) y por debajo de 900 px sigue apilada con la leyenda en 2 columnas.
- **Comprobado:** con un Vite temporal del worktree (5174) contra la API en marcha. Las cifras de la leyenda son las de las tarjetas (Moderado 9.308,38 · −6,92 % · 158 ops · acierto 80 % · PF 0,32 · DD máx. 8 %). Clic en Agresivo → «Cuenta · Agresivo» y su contorno verde. La línea de Conservador oculta su curva y lo atenúa. A 1024 px cada perfil ocupa 83 px y la curva crece a 372 px. A 375 px no hay desborde horizontal. Ningún error de consola. `tsc` y `vite build` limpios.
- **Pruebas:** gate completo por la cola (`gate-capital-leyenda`, IDLE, 1 306 s, sin pausas): **3 225 pasadas, 8 omitidas, 0 fallos**; ruff limpio. No hay pruebas de la web (solo `tsc`).
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo web; sin reinicio de servicios).

## 2026-11-07 21:30 UTC · juanpablo-cpu · T123: colas acotadas, ninguna etapa arrastra al resto
- **Pedido del usuario:** «Ejecuta PLAN/T123.md».
- **Inventario primero** (`PLAN/notas/T123_colas.md` §1): 15 fronteras de la tubería, con la cola que las separa, su tamaño real y qué pasa al llenarse. Cuatro fallos reales: (1) el escritor de la captura HFT tenía una cola **sin tope** (con el disco lento la memoria crecía sin límite); (2) el ejecutor de agentes esperaba el plazo **agente por agente** (k colgados = k × 30 s, contra su propio docstring) y dejaba **un hilo nuevo por vela** por cada agente colgado, hilos que además impedían cerrar el proceso; (3) el **pronóstico no tenía plazo** ni en la API ni en el ciclo: uno colgado paraba decisiones, reconciliación y kill-switch; (4) el difusor de la API **esperaba al análisis** de cada cierre, y durante ese rato la pantalla no veía el precio. Además, descartes que no se contaban (pantallas lentas, filas de un volcado fallido).
- **Hecho:** registro de fronteras con tope, política escrita y contadores por proceso (`v2/eim/observability/queues.py`), emitidos al observatorio como pieza nueva `observability.queues` y servidos en `GET /v2/obs/queues` (`v2/eim/api/obs_queues.py`); escritor HFT con freno a 200 000 filas sin escribir; ejecutor de agentes con plazo común desde el envío, hilos daemon y uno colgado como mucho por (agente, versión, símbolo, marco); `call_with_deadline` para el pronóstico (60 s) en la API y el ciclo; difusor con buzón de 1 por canal (gana la vela más reciente; la vela se guarda igual); `max_queue` declarado en todas las conexiones WebSocket; la interfaz muestra «Colas entre etapas» en el «Mapa del sistema» y en el detalle de cada pieza, con fuente y cobertura.
- **Medido en este equipo** (§4 de la nota): con un productor 10×, la recepción sin tope pasaba de 263 a 718 MB en 10 s y con tope se queda plana en 225 MB, con 4,3 M descartes contados; con el disco parado, el escritor crecía 3,5 MB/s sin fin y ahora se queda plano en 259 MB. En la prueba de la suite los descartes cuadran exactos en tres sitios (cola, marcas `overflow` y registro).
- **Comprobado en el navegador** con una API temporal del worktree (8011, datos vacíos) y un Vite temporal (5174): los contadores de la API llegaron al observatorio y se ven en la lista y en el detalle de «Difusor de la API»; las fronteras de la captura salen «sin datos» con su motivo. Servidores temporales parados y entradas de `launch.json` quitadas.
- **Archivos:** `PLAN/notas/T123_colas.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,CONTRATOS}.md`, `v2/docs/{ARQUITECTURA,OPERACION}.md`, `v2/eim/observability/{queues,emit}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/api/{live,sources,obs,obs_queues}.py`, `v2/eim/agents/runner.py`, `v2/eim/operation/cycle.py`, `v2/eim/data/collectors/{hft_ws,hft_writer,writer,binance_ws,liq_ws}.py`, `v2/eim/web/src/{obs_queues,obs_types,obs_detail,obs_view}.ts`, `obs.css`, `v2/scripts/t123_carga.py` y las pruebas nuevas.
- **Pruebas:** gate completo por la cola (`gate-t123`, IDLE, 1 085 s, sin pausas): **3 253 pasadas, 8 omitidas, 0 fallos**; ruff limpio; `tsc --noEmit` limpio. Nuevas: `tests/observability/test_queues_bounded.py` (16), `tests/observability/test_queues.py` (3), `tests/data/test_backpressure_load.py` (3), `tests/api/test_hub_backpressure.py` (2), `tests/operation/test_cycle_forecast_deadline.py` (1) y 3 en `tests/agents/test_runner.py`; ninguna con `skip`.
- **Abierto:** BACKLOG T123 (1)–(6).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal, **sin reiniciar servicios**. Desplegar (reiniciar captura HFT, API y ciclo) es ◆ del usuario y conviene hacerlo después de la hora 2026-11-09T14 UTC, cuando la racha de T78 puede haberse cumplido; entonces medir en vivo con `/v2/obs/queues` y anotarlo en §5 de la nota.

## 2026-11-09 04:10 UTC · juanpablo-cpu · T124: instantáneas de datos versionadas; todo backtest se puede repetir
- **Pedido del usuario:** «PLAN/T124 execution».
- **Hecho:**
  - **Instantánea** (`v2/eim/data/snapshots.py`, `snapshot_view.py`): tabla `data_snapshots` en `data/snapshots/snapshots.duckdb` con id derivado del contenido. Es inmutable: con otros datos sale otra. **Congelada** = copia Parquet en `frozen/<id>/`, comprobada contra su hash al leerla. **Ligera** = solo identidad. `SnapshotView` imita `Store` y corta en su fecha: una vela posterior lanza `LookaheadError` (entregable 5).
  - **Revisiones** (`revisions.py`, llamado desde `Store._upsert` y `add_history`): una fila ya guardada que cambia queda en `data/snapshots/revisions/AAAAMMDD.<pid>.jsonl`, con antes, después, momento y fuente. Rellenar un hueco o reescribir lo mismo no cuenta. `affected` dice qué instantáneas toca: las de su rango creadas antes de la revisión.
  - **Resultados** (`results.py`): `data_results` y `repro_checks`. Registran resultados la puerta de edge (cada ventana; `result_id` en el JSON), `backtest.cli` y `calibration.cli` (los tres calculan desde la instantánea) y la puntuación de bots (`bots/score_inputs.py`: lee lo de siempre y fija exactamente lo leído en instantáneas ligeras). Sello común `reproducibility` (`repro/stamp.py`). Sin él, el informe y la interfaz dicen **«No reproducible (T124)»**: escuadrón, «Backtest / VRM» (a la carta, siempre no) e informe semanal (T27).
  - **`python -m eim.repro`** (`repro/{cli,replay,kinds,text,code,adopt}.py`): `instantanea`, `instantaneas`, `revisiones`, `resultados`, `repetir` y `adoptar-t27`. `repetir` toma como base los datos de la instantánea, los parámetros grabados y el código de hoy, y cambia un factor cada vez para separar **código**, **datos** (copia alterada, o almacén distinto que cambia la cifra) y **parámetros** (los vigentes cambian la cifra). Las velas distintas se cuentan como anotadas o sin anotar.
  - **Documentado** en `v2/docs/OPERACION.md` §4, «Instantáneas de datos y `repetir`», incluido **por qué no ArcticDB** (BSL 1.1, uso gratuito solo no comercial), y en `ALMACENAMIENTO.md`, `PLAN/CONTRATOS.md` (fase 20) y §6 de `v2/reports/edge_gate.md`.
- **Aceptación, con datos reales** (por la cola, IDLE): las 7 ventanas de BTCUSDT de T27, adoptadas desde `backups/t131_banco` (4 880 velas sin huecos cada una), **se repiten exactas, 8 de 8 cifras**. Detecta además que el modelo de costos ganó `slip_entry_base_bps` y `slip_entry_vol_k` y que con ellos la cifra no cambia. En una copia del almacén, la vela 2023-03-04 16:00 UTC alterada a mano da «NO SE REPITE · causas: DATOS» (1 vela sin anotar; cambia el Sharpe de comprar y mantener). El almacén vivo de este equipo solo tiene BTC 1h desde agosto y nada de ETH desde 2023: ETH no se adoptó.
- **Comprobado en el navegador** (Vite temporal 5174 contra la API viva, que aún corre el código viejo): el escuadrón muestra «No reproducible (T124): sin instantánea de datos.». Con la respuesta nueva simulada en el navegador muestra «Reproducible (T124): datos fijados en 2 instantáneas · repetir con …». «Backtest / VRM» muestra «No reproducible (T124): cálculo a la carta…»; las cifras de esa captura son de prueba, inyectadas en el navegador. Vite parado, `launch.json` restaurado y enlace a `node_modules` quitado.
- **Archivos:** `v2/eim/data/{snapshots,snapshot_view,revisions,results,store}.py`, `v2/eim/repro/*`, `v2/eim/bots/{score_inputs,scorer,scorecard_report}.py`, `v2/eim/calibration/{gate_cli,cli,report}.py`, `v2/eim/backtest/{cli,report}.py`, `v2/eim/api/more.py`, `v2/eim/operation/weekly.py`, `v2/eim/web/src/{squad_ui,squad_types,more_market}.ts`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `v2/reports/edge_gate.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,CONTRATOS}.md`.
- **Pruebas:** gate completo por la cola (`gate-t124`, IDLE, 1 300 s, sin pausas): **3 282 pasadas, 8 omitidas, 0 fallos**; ruff limpio; `tsc --noEmit` limpio. Nuevas: `tests/data/test_snapshots.py` (8, con la del lookahead), `tests/data/test_revisions.py` (5), `tests/repro/test_repetir.py` (11: cada causa sola, las tres juntas, copia alterada, ligera, solo datos, recálculo que falla), `tests/repro/test_producers.py` (3: puerta de edge y `backtest.cli` reales) y 2 en `tests/bots/test_scorer.py`.
- **Carga del equipo:** la cola pausó la demostración 95 s a las 03:28 UTC por «2 huecos nuevos en la captura». En ese momento corrían, fuera de la cola y en IDLE, pruebas sueltas de bots y de los productores. No se pudo atribuir: el consumo del día no marca horas saturadas. Desde entonces todo fue por la cola, de uno en uno.
- **Abierto:** BACKLOG T124 (1)–(6): `data/snapshots/` fuera de las copias (T115), sin recálculo de calibración ni de bots, las ligeras no reconstruyen, revisiones solo por consola, ETH de T27 sin adoptar y el sincronizador no vuelve a pedir velas guardadas.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal **sin reiniciar servicios**. La instantánea de la puntuación de bots, la anotación de revisiones y la marca de «Backtest / VRM» entran al reiniciar la API y el ciclo: es ◆ del usuario y va junto con el despliegue de T123, después de la hora 2026-11-09T14 UTC. Las 7 ventanas adoptadas ya están en `data/snapshots/` de este equipo: `python -m eim.repro resultados`.

## 2026-11-09 05:10 UTC · juanpablo-cpu · Diagnóstico de rentabilidad y apertura de la fase 24 (T143–T146)
- **Pedido del usuario:** «con base en todo lo aprendido por el sistema y sus algoritmos podríamos hacer un análisis senior de qué está pasando con nuestro proyecto para que aún no sea rentable, teniendo en cuenta que ya la cantidad de operaciones ganadas superan las operaciones perdidas», y después «sí, nota y tareas».
- **Hecho (solo lectura y documentos; ni una línea de código de operación):**
  - **Lectura del libro vivo** por `GET /v2/paper/ledger.csv` (la API tiene `data/paper.duckdb` abierta en exclusiva, así que no se puede leer en paralelo): 3 449 cierres, 411 con peso y 3 038 en sombra; de los de peso, 214 vividos y 197 `retro`. Corregido un error de clasificación que habría invalidado el análisis: `pnl_usdt` vale 0 en las operaciones sin peso, así que todo se clasifica por **`r > 0`** y se separa con peso / sombra / `retro`.
  - **La paradoja, resuelta:** acierto **66,4 %** (142 ganadas, 72 perdidas), ganador medio **+0,349 R**, perdedor medio **−1,071 R**, cociente **0,33** → punto de equilibrio en **75,4 %**. Esperanza **−0,129 R** (−6,72 USDT por operación). El patrón se repite en los cuatro perfiles, así que no es configuración de uno.
  - **El mecanismo:** la escalera cierra el **58,4 %** de las operaciones en +0,108 R (aporte total +0,063 R, menos de lo que cuestan en comisiones) y el lado perdedor se va al stop completo, −1,144 R. TP solo el 9,3 %, a +1,790 R. Truncamos los ganadores y dejamos correr los perdedores, por código.
  - **La fricción (1 630,1 USDT) es mayor que la pérdida neta (−1 438,5):** 14,1 pb del nocional con el SL a 1,21 % = **0,125 R por operación**; 15 m 0,157 · 1 h 0,123 · 4 h 0,091. 256 de 411 entradas son `market`.
  - **Debajo no hay nada que recuperar:** bruto del libro **−0,004 R**; T137 −0,128 R; T139 como mucho +0,060 R contra un mínimo necesario de 0,19–0,50 R; T27 con la entrada al azar mejor que la estrategia (−0,43 frente a −0,49 R) y comprar y mantener en +188 %; calibración de W45 con 46,5 % de acierto direccional. Razón mecánica en T44: 6 de 14 agentes al 100 % `no_data` y los que votan correlacionados 0,44–0,68.
  - **Dos contaminaciones de la medición:** el informe semanal de T31 ve 1, 0 y 1 operación con resultado en W43–W45 mientras el libro cierra 43, 30, 118 y 23 con peso (solo 45 de 411 llevan `floor_trade`); y las 197 `retro` de T142 siguen dentro del libro.
- **Abierta la fase 24** en `PLAN/00_MASTER.md`: **T143** (fricción: maker medido antes de adoptarse, `risk_includes_costs` y retirada de 15 m) ‖ **T144** (una sola contabilidad) → **T145 ◆** (qué clase de ventaja se persigue: microestructura propia, arbitraje/funding, market making pasivo o solo análisis; se elige una) → **T146** (la síntesis deja de sumar cinco veces el mismo voto, solo si queda línea direccional). No reabre T139 (P1 es vinculante) ni adopta salidas (T134 rechazó 87 de 87).
- **Archivos:** `PLAN/notas/diagnostico_rentabilidad_2026-11-09.md` (nuevo), `PLAN/{T143,T144,T145,T146}.md` (nuevos), `PLAN/{00_MASTER,STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/status.js`.
- **Pruebas:** ninguna. No se tocó código, así que no se corrió el gate; `python PLAN/build_roadmap.py` sí (146 tareas, 98 hechas, 25 fases, publicado en `v2/data/roadmap_live`).
- **Abierto:** T143, T144, T145 y T146, ninguna empezada. La ◆ de T145 es la que `ESTADO_PROYECTO.md` §0 tenía anotada como pendiente desde T139.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal. **Sin despliegue ni reinicio de servicios:** esta sesión no cambió código. T143 no se puede desplegar mientras T31 cuente semanas sin ◆ del usuario.

## 2026-11-10 02:30 UTC · juanpablo-cpu · T143: entregables 3, 4 y 5 y revisión
- **Pedido del usuario:** «atácalos», sobre lo que faltaba de T143 y T145.
- **Hecho:** retomado el entregable 3, que una sesión anterior dejó escrito sin commit: la puerta de marcos por costo (`tf_gate.py`), con comprobación al arrancar. Entregable 4: el costo vivido sale del libro fijo con el método del diagnóstico y se ve en el panel (bajo el balance, junto a la puerta de marcos) y en el informe semanal de T31 (sección «Costo medido»). Entregable 5: contrafactual sobre las 224 operaciones vividas.
- **Resultado del 5:** el costo baja de 0,123 a 0,083 R (−33 %, no los ~0,06 estimados) y la esperanza neta **no mejora** (−0,150 → −0,153 R). En lo vivido, 15 m era el mejor marco (−0,048 ± 0,140, n = 64), pero la sombra, con 1 378 operaciones, lo pone como el peor (−0,344 ± 0,039): lo vivido es ruido y su salida se sostiene.
- **Revisión de código (high):** 9 hallazgos. Corregidos 4 (la puerta avisa si cierra todos los marcos; el costo vivido se cachea por filas del libro; el filtro `retro` acepta el texto del CSV; el registro de arranque aclara que usa la línea base). Quedan para la ◆ los tres que cambian T31 al desplegar: el riesgo con costo encendido en los PROFILES por defecto, la puerta y maker sin versión de perfil, y SimBroker de 4 a 5 pb. También queda sin tocar que el riesgo con costo usa `est_cost_frac` fijo.
- **Archivos:** `v2/eim/paper/{tf_gate,cost_ledger,cost_whatif,desk,summary,params,catalog,ideas,maker_ab,versioning}.py`, `v2/eim/operation/{report,report_costs,weekly,supervisor}.py`, `v2/eim/web/src/{paper_cost,paper_balance,paper_types}.ts`, `paper.css`, pruebas en `v2/tests/paper/`, `v2/scripts/t143_antes_despues.py` y `v2/reports/t143_antes_despues.{md,json}`.
- **Pruebas:** ruff limpio, `tsc --noEmit` limpio, pruebas de paper y operation verdes. Gate completo por la cola: ver STATUS.
- **Abierto:** la ◆ de despliegue (¿se fusiona ahora, cambiando T31, o en una corrida aparte o al cerrar T31?).
- **Siguiente paso:** decisión del usuario sobre T143 y T145.
## 2026-11-09 09:50 UTC · juanpablo-cpu · T147 abierta: por qué la puerta de T78 no se cierra
- **Pedido del usuario:** ponerse al día del proyecto tras avanzar en otras cuentas y, al ver que T78 seguía corriendo cuando se había proyectado terminar «a más tardar el 7», averiguar si había una inconsistencia que estuviera deteniendo el avance de otras tareas. Luego: «Sí, escribe T147».
- **Auditoría (solo lectura) de las 232 horas de QC en disco** (`data/micro_hft/qc/symbol=BTCUSDT`, 2026-10-28T23 → 2026-11-09T08). Hay inconsistencia, y es de medición, no de captura:
  - **El código es más estricto que el criterio escrito.** §Aceptación de `PLAN/T78.md` pide cobertura, 0 huecos sin detectar y ≥ 99 % de top-10; `qc.py::_complete` exige además `bbo` ≥ 99 % y cadencia de `mark` ≥ 99 % por hora. Con el criterio escrito la racha es de **51 h**; con el del código, de **31 h**. Tres horas cortaron su racha cumpliendo el criterio escrito: 2026-11-08T01 (libro 99,86 %, top-10 100 %, 0 huecos sin detectar, rechazada por `bbo` 98,31 %), 2026-11-06T14 y 2026-11-06T00 (libro y `bbo` al 100 %, rechazada solo por `mark`).
  - **Contradice el diseño de T78**, cuyo §3 dice que los tramos con hueco «se marcan, no se arreglan», y la puerta rechaza la hora por tener un tramo marcado.
  - **La recalificación de T138 nunca se aplicó:** 15 de 232 horas en `QC_VERSION = 2`; 217 siguen con la regla vieja de `mark`.
  - **La puerta es inalcanzable:** 18,1 % de horas incompletas (9,9 % en los últimos 7 días; 4,2 % en el mejor día observado) → espera media de 756 días para 72 seguidas, 20 incluso al mejor ritmo visto. 22 rachas en once días, mediana 6 h, máxima 31 h. **15 de los 21 cortes fueron roces y 6 caídas reales.** Por eso falló la proyección al 7 de noviembre: suponía cero cortes.
  - **Castiga arreglar el sistema:** desplegar exige reiniciar, reiniciar rompe la racha y la racha bloquea el despliegue de T123 y T124, hechas desde el 7 y el 9.
  - **Lo que está impecable y no se toca:** 0 huecos sin detectar y 100 % de coincidencia top-10 en las 232 horas, sin una excepción; libro útil agregado de 99,954 % en las últimas 57 h. 13 días contiguos en disco, 916 MB/día, retención de 45 días, 468 GB libres.
  - **Costo del bloqueo:** T79 y T80 declaran `T78` como prerrequisito, así que la cadena T79→T86 entera (8 tareas) está detrás, más el despliegue de T123/T124 y las corridas limpias de T116.
- **Escrita `PLAN/T147.md`** (fase 21, depende de T78 T126 T138): alinear `_complete` con el documento (`bbo` y `mark` informan, no vetan), aceptación por ventana (≥ 72 h con ≥ 99 % de horas completas) en vez de racha frágil, atribución de cada hora incompleta a causa nuestra o del exchange, ventana de mantenimiento declarada para poder desplegar sin perder la corrida, recalificación de las 232 horas con veredicto honesto y documentación en `T78.md`, `RUNBOOK.md` y `OPERACION.md`. El veredicto es **◆ del usuario**: si sale que T78 ya está cumplida, abrir T79–T86 lo decide él.
- **Archivos:** `PLAN/T147.md` (nuevo), `PLAN/{STATUS,00_MASTER,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** `ruff` limpio; gate completo por la cola (`gate-t143`). Nada que probar todavía: la tarea está escrita, no implementada. `python PLAN/build_roadmap.py` → 143 tareas, 98 hechas, 24 fases, roadmap vivo publicado.
- **Abierto:** el informe semanal del A/B de M8 (T135) falló el lunes a las 02:31 UTC con `rc=1` por un `UnicodeEncodeError` al imprimir la `Δ` en cp1252 (`v2/scripts/t135_ab_m8.py:258`); el informe sí quedó escrito en `reports/t135_ab/semana_2026-11-09.md`. Arreglo de una línea, sin tarea propia: va a BACKLOG T135.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo documentos; sin reinicio de servicios). Luego, decisión del usuario: ejecutar T147 (y con ella la recalificación pendiente de T138), o desplegar antes T123 y T124 aceptando que la racha actual se pierde.

## 2026-11-09 11:20 UTC · juanpablo-cpu · T147 ejecutada: el criterio de T78 vuelve a ser el de su §Aceptación
- **Pedido del usuario:** «Sí, ejecuta T147», tras aprobar la tarea escrita esta misma mañana.
- **Hecho (entregables 1–6 de `PLAN/T147.md`):**
  - **E1, la regla de hora completa** (`qc.py::_complete`, `QC_VERSION = 3`): libro útil ≥ 99 %, 0 huecos sin detectar y **coincidencia top-10 ≥ 99 %**, que el documento pedía y el código no miraba por hora. `bbo` y la cadencia de `mark` se siguen midiendo y publicando, pero **ya no vetan**: miden presencia de mensajes por segundo (actividad del mercado y silencios del exchange), no si nuestra captura funcionó.
  - **E2, aceptación por ventana** (`eim/data/collectors/hft_window.py`, nuevo): el tramo contiguo más largo con ≥ 99 % de horas completas, 0 huecos sin detectar y ≥ 99 % de top-10. No vuelve a cero con un tropiezo, que es lo que hacía la racha. Sale en `--window`, en `t78_window` del resumen y en el informe semanal; la racha de T126 queda como lectura informativa (`t78_streak`, `--streak`).
  - **E3, atribución:** cada hora incompleta queda en «nuestra» (reinicio, cola llena, salto de reloj, proceso caído), «ajena» (silencio o desconexión del exchange), «mantenimiento» o «sin causa», con lo que ya se guardaba en el JSON.
  - **E4, mantenimiento declarado:** `--maintenance DESDE HASTA --nota "…"` (`maintenance.json`, idempotente por tramo, exige nota). Esas horas no cuentan ni cortan la ventana: desplegar deja de costar la corrida, que era el bucle que tenía presas a T123 y T124.
  - **E5, recalificación y veredicto:** 233 horas recalificadas a la versión 3 en 9 s (la de T138 llevaba pendiente desde el 5-nov; 217 horas seguían en versión 1). **Tres cambian de veredicto**, las tres con libro y top-10 intactos: 2026-11-06T00 (libro 100 %, `bbo` 100 %), 2026-11-06T14 y 2026-11-08T01 (libro 99,86 %, rechazada por `bbo` 98,31 %). Ninguna hora caída se salva.
  - **E6, documentación:** §Aceptación de `PLAN/T78.md` con el criterio corregido y por qué cambió, `v2/docs/RUNBOOK.md` §17 (leer el veredicto, declarar mantenimiento, recalificar) y tres sitios de `v2/docs/OPERACION.md`.
- **Veredicto, sin maquillar: T78 TODAVÍA NO SE CUMPLE.** Mejor ventana **52 h** (2026-11-07T06 → 2026-11-09T09): 52 de 52 horas completas, top-10 100 %, 0 huecos sin detectar, libro útil agregado 99,973 %, peor hora 99,36 %. **Faltan 20 h** → como pronto al cerrar la hora **2026-11-10T06 UTC**. Con la regla vieja la lectura de hoy era de 31 h. La racha y la ventana coinciden ahora porque el tramo vivo no tiene ninguna hora incompleta; en cuanto haya una, la racha vuelve a cero y la ventana sigue.
- **De quién son las horas perdidas:** de las 233 auditadas, 53 nuestras, 27 ajenas y 1 sin causa; pero las nuestras están casi todas antes del 2-nov (apagado forzado, horas sin servicios, saturación). **Desde el 6-nov no hay ninguna hora perdida por causa nuestra**: lo que queda son silencios y desconexiones de Binance. La tasa de horas incompletas baja sola: 16,7 % en todo, 8,1 % desde el 2-nov, 3,7 % desde el 6 y 1,7 % desde el 7.
- **Archivos:** `v2/eim/data/collectors/{hft_window.py (nuevo),qc.py,hft_ops.py}`, `v2/eim/operation/report.py`, `v2/tests/data/{test_hft_window.py (nuevo),test_hft_qc_cadence.py}`, `PLAN/{T78.md,T147.md,STATUS.md,BACKLOG.md,ESTADO_PROYECTO.md,BITACORA.md,status.js}`, `PLAN/notas/T147_criterio_t78.md`, `v2/docs/{RUNBOOK,OPERACION}.md`.
- **Pruebas:** gate completo por la cola (`gate-t143-final`, 1 195 s, 0 pausas): **3 292 pasadas, 8 omitidas, 0 fallos**; `ruff` limpio. Nuevas: `tests/data/test_hft_window.py` (10: 72 h al 98,6 % que no cumple y 125 h al 99,2 % que sí, hueco sin detectar que corta, top-10 por debajo del 99, mantenimiento que une dos tramos de 40 h, atribución, ventana viva, sin horas, resumen y CLI). Cuatro pruebas de T138 cambian de intención, no de cobertura: un hueco real de `mark` ya no rompe la hora pero se sigue viendo, y la recalificación funciona sin crudos.
- **Lo que este cambio deja expuesto** (§5 de la nota, BACKLOG T147 (1)): una pérdida prolongada de `bbo` o de `mark`, ella sola, ya no hace incompleta la hora. Hoy la exposición real es de 1,7 puntos (peor caso 98,31 % y 98,63 % entre las horas completas). Poner un suelo del orden del 95 % es una línea; no se hizo porque no es lo que T147 aprobó. Tampoco se adoptó la lectura por cobertura agregada (99,973 %), con la que T78 ya estaría cumplida: cambiar el criterio para que dé el resultado que uno quiere es lo que prohíbe el F0.
- **Choque de numeración, resuelto:** otra cuenta abrió a la vez **T143–T146** (fase 24, «Diagnóstico de rentabilidad», PR #232, rama `claude/t143-diagnostico-rentabilidad`) y hay una tercera rama local `claude/t143-maker`. Mi commit era 6 min anterior y mi PR es la #231, pero renumerar esta tarea costaba un archivo y renumerar las suyas, cuatro tareas, una fase y una nota. **Decisión del usuario: esta tarea pasa a T147** (fase 21); T143–T146 y la fase 24 quedan para la otra cuenta. La rama y los trabajos de la cola conservan el nombre `t143` porque ya existían. Al fusionar las dos ramas no hay conflicto de números, solo de líneas en `STATUS.md`, `00_MASTER.md` y `ESTADO_PROYECTO.md`.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` **sin reiniciar servicios**. Antes de desplegar T123 y T124, declarar sus horas con `--maintenance`. T78 se vuelve a leer con `--window` a partir de la hora 2026-11-10T06 UTC.

## 2026-11-09 16:40 UTC · juanpablo-cpu · T147 renumerada y fusionada; T123 y T124 desplegadas sin perder la ventana de T78
- **Pedido del usuario:** «Renumerar a T147» (el choque con la otra cuenta) y, después, «haslo» sobre el orden que quedó escrito: fusionar el PR, traer `main`, declarar las horas del despliegue y reiniciar.
- **Renumeración:** la tarea pasa de T143 a T147 (fase 21) porque otra cuenta abrió a la vez T143–T146 y la fase 24 («Diagnóstico de rentabilidad», PR #232); renumerar esta costaba un archivo y renumerar las suyas, cuatro tareas, una fase y una nota. `git mv` de `PLAN/T143.md` y de la nota, y las referencias en documentos, código y pruebas (el resumen ya dice `"rule": "ventana (T147)"`). **La rama `claude/t143-criterio-t78` y los trabajos `gate-t143*` conservan el nombre** para no romper la trazabilidad con `data/jobs/out/`.
- **Fusionado:** PR #231 → `main` (merge `21f120c`, 2026-11-09 16:24 UTC) y `main` traído a la carpeta principal con `pull --ff-only`.
- **Desplegado (16:31 UTC), con el mantenimiento declarado por primera vez de verdad:** ventana de T78 antes del corte, **58 h** (2026-11-07T06 → 2026-11-09T15, 58 de 58 completas, top-10 100 %, libro útil agregado 99,968 %, faltan 14 h) → `--maintenance 2026-11-09T16 2026-11-09T16 --nota "…"` → `detener_servicio.ps1 -Todo` + `servicio_continuo.ps1 -ConWeb`. **La ventana no se cortó**, que es lo que T147 venía a arreglar: hasta hoy este reinicio costaba la corrida entera y por eso T123 y T124 llevaban dos días hechas y sin desplegar.
- **Comprobado tras el reinicio:** captura sincronizada en ≈ 30 s (`snap_synced` 1, 3 conexiones, 0 descartes, 0 errores de escritura) y el latido ya publica `queue_max: 499`, que es T123 en vivo; API escuchando en 127.0.0.1:8000; `continuity check` con los cinco latidos al día (operación, líderes, bróker simulado, captura HFT, microestructura) y sin aviso nuevo. El vigilante ya corre con el código de T147, así que **deja de hacer falta recalificar antes de leer**.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código (el renumerado y el código fueron en el #231).
- **Pruebas:** gate completo por la cola sobre el árbol renumerado (`gate-t147`, 1 380 s, 1 pausa provocada por el propio reinicio: T127 funcionando): **3 292 pasadas, 8 omitidas, 0 fallos**; antes de fusionar, `ruff` limpio y verdes las pruebas que miran esas cadenas (`test_hft_window.py`, `test_hft_qc_cadence.py`, `tests/operation`). El gate del código, idéntico, ya había salido verde: 3 292 pasadas, 8 omitidas, 0 fallos.
- **Abierto:** la hoja de ruta viva **no se publica** porque la carpeta viva tiene las 146 tareas de la rama de la otra cuenta y esta tiene 143; se arregla cuando se fusione el PR #232. Queda por ver, al cerrar la hora 2026-11-09T16, que el QC la marque incompleta y la ventana la cuente como `maintenance_h` sin cortarse (es lo que prueba `test_el_mantenimiento_declarado_no_cuenta_ni_corta`, pero en vivo todavía no ha pasado).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** leer la ventana a partir de la hora 2026-11-10T07 UTC (`--window`): si aguanta, T78 se cumple ahí. T141 se cierra con `usage incidents --days 7` a partir del 2026-11-10 03:00 UTC.

## 2026-11-09 17:15 UTC · juanpablo-cpu · T147: la hora declarada, comprobada en vivo
- **Hecho:** al cerrar la hora 2026-11-09T16 (la declarada como mantenimiento para desplegar T123 y T124) se leyó su control de calidad y la ventana de T78. **El vigilante reiniciado escribe en versión 3**, así que el código de T147 está en vivo y deja de hacer falta recalificar antes de leer. La hora salió **completa a pesar del reinicio**: libro útil 99,08 %, 0 huecos sin detectar, top-10 12/12, 1 reinicio y 2 tramos; la única marca es el `sin_libro` del arranque. **La ventana no se cortó** y sigue en 58 h (2026-11-07T06 → 2026-11-09T15), faltan 14 h.
- **Lo que NO quedó comprobado en vivo:** la otra mitad del mecanismo, una hora declarada que además salga incompleta. No hubo ninguna porque el reinicio no dañó la hora; sigue cubierta solo por `test_el_mantenimiento_declarado_no_cuenta_ni_corta`.
- **◆ nueva, en BACKLOG T147 (5):** `_spans` salta toda hora declarada, también si sale completa, así que declarar la hora 16 costó una de las 72 que no hacía falta pagar. Contarla cuando cumple la regla por su cuenta, y saltarla solo si sale incompleta, es una condición y no afloja nada. Cambia la regla de aceptación de T78, así que es decisión del usuario.
- **Archivos:** `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura de datos reales (`--window` y el JSON de la hora).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135, T141 y T144 (abierta en otra sesión).
- **Siguiente paso:** leer `--window` a partir de la hora 2026-11-10T07 UTC: si el tramo aguanta, T78 se cumple ahí.

## 2026-11-09 18:20 UTC · juanpablo-cpu · T144: una sola contabilidad, declarada, para la puerta de T31
- **Hecho:** cerrada **T144** (fase 24). El informe semanal de T31 veía **1, 0 y 1** operación con resultado en W43–W45 mientras el libro de perfiles cerraba **43, 30, 118 y 23**, y en ningún sitio se decía cuál manda. Ahora manda una sola función declarada.
- **◆ del usuario (las dos de la ficha):** (1) el universo oficial de T31 es **el libro de los cuatro perfiles excluyendo las `retro`**, con la corrida de operación como vista dentro de él; (2) **sí se reexpresan** W43–W46, añadiendo la lectura corregida junto a la original, sin borrar nada.
- **Código:** `v2/eim/paper/universe.py` (la ÚNICA función que responde «¿cuenta como resultado?», con la regla escrita dimensión a dimensión, los códigos de exclusión y el recuento declarado; los perfiles salen de `paper.params`, no de una lista a mano) y `v2/eim/paper/accounting.py` (las cifras, calculadas solo sobre lo que cuenta, con las `retro` aparte y el dinero que NO suman, el drawdown con su base declarada y `counted_digest`, la huella de qué operaciones entraron; `cuadre()` compara dos lados por `ledger_id`). Pasan por ahí el informe semanal (`official` + `operation_view`), el panel (`desk._payload`), `/v2/paper/ledger(.csv)` con veredicto por fila, la nueva `GET /v2/paper/accounting` y el escuadrón, que declara que puntúa en SOMBRA. `fee_rate` y `hft_qc` se movieron de `supervisor.py` a `report.py` (límite de 300 líneas).
- **Medido en el libro vivo:** 421 filas de perfil, **197 `retro`**. No son solo las 19 de T142: 178 las trajo el estreno y la puesta al día del libro (21–30 de octubre), con retardo mediano de 34 h y máximo de 275 h. La regla publicada dice exactamente eso en vez de «son de T142».
- **Publicado:** W43–W46 reexpresadas en `v2/reports/operation/` (`python -m eim.operation.restate`, bloque delimitado al final de cada informe + `semana_*_t144.json`; W46 aún no tiene informe, así que va en `semana_2026-W46_t144.md`): **43 de 161** (PnL +511,67), **30 de 87** (−1 310,21), **118 de 140** (−642,56) y **33 de 33** (−272,94). Los informes originales quedan intactos encima.
- **Revisión de código (medio), tres arreglos:** la línea de desviación comparaba un agregado de varios símbolos contra la línea base del primero (ahora declara qué símbolos incluye y solo compara con uno); una fila que no declaraba `retro` contaba como vivida por omisión (ahora `sin_declarar`); y el recuento de entradas de suelo reimplementaba la lectura del booleano.
- **Archivos:** `v2/eim/paper/{universe,accounting,ledger,desk}.py`, `v2/eim/operation/{weekly,report,supervisor,restate}.py`, `v2/eim/api/{paper,main}.py`, `v2/eim/bots/scorecard.py`, `v2/eim/web/src/paper_{universe,types,view}.ts`, `v2/tests/paper/{test_universe,test_universe_single,test_cuadre_w43_w46}.py`, `v2/tests/operation/test_restate.py`, `v2/tests/api/test_paper_api.py`, `v2/tests/fixtures/paper/ledger_w43_w46.csv`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/notas/T144_contabilidad.md`.
- **Pruebas:** 31 nuevas. La regla caso a caso; una **guardia** que falla si alguien publica una cifra sin pasar por la función o lee la columna `retro` por su cuenta (AST sobre todo `eim/`); y el **cuadre con las 421 filas reales de W43–W46**, que nombra la operación cuando falta o sobra. Gate completo por la cola (`gate-t144b`, 1 481 s, 1 pausa): **3 323 pasadas, 8 omitidas, 0 fallos**. `ruff` limpio, `tsc --noEmit` limpio y panel verificado en el navegador con las 421 filas reales (API temporal en 8011 + Vite en 5174, sin tocar los servicios vivos).
- **Abierto:** el panel sigue mostrando capital, equity y drawdown de la vista recalculada, que incluye las `retro`; T144 pone la cifra oficial al lado y declara la diferencia, pero no cambia la mecánica del motor (sería reabrir T142). Eso y tres cosas más, en BACKLOG T144 (1)–(4).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR de T144 y traer `main`. El informe semanal de W46 (lunes 2026-11-16) ya saldrá con su universo declarado sin tocar nada. Sigue pendiente T143 (otra sesión) y, tras ella, las ◆ de T145.

## 2026-11-09 23:40 UTC · juanpablo-cpu · Apagón del conjunto de 5 h 26 min; T144 fusionada y T148 abierta
- **Pedido del usuario:** fusionar el PR de T144 y, al ver el diagnóstico del apagón, «Sí, ábrela» sobre la tarea del vigilante del conjunto.
- **T144 fusionada** (PR #235, merge `80244af`) y **desplegada** en el arranque de los servicios de las 23:21 UTC; ☑ comprobada en el `main` del remoto, hoja de ruta viva con 147 tareas y 100 hechas. Antes de fusionar se verificó su cierre contra el remoto, no solo su informe.
- **Apagón, encontrado al leer la ventana de T78:** los cinco servicios (captura HFT, API, bróker simulado, líderes y registro de consumo) parados a la vez de **17:55:42 a 23:21 UTC**, **5 h 26 min**. Windows no se reinició, no hubo evento de apagado y el último ciclo del bróker salió `ok`. **Sin causa atribuible:** el registro de bloques de script de PowerShell no está activado. Descartados midiendo: el reinicio de las 16:31 (se paró su shell a propósito y los servicios siguieron en pie), el `Stop-Process` filtrado de la sesión de T144 (dejó el 8000 en 200 y fue antes de las 17:38:27) y los trabajos ajenos `recuapp-build-prod` (encolados a las 17:58:24 y 18:08:07, **después** de la muerte). Única coincidencia en el segundo exacto: Chrome pasó de 15 a 22 procesos y de 382 MB a 1 202 MB, con 3 073 MB libres — coincidencia, no causa.
- **Recuperado y verificado:** `servicio_continuo.ps1 -ConWeb` a las 23:21; captura sincronizada en ≈ 30 s (3 conexiones, `snap_synced` 1), API 200, interfaz 200, hoja de ruta 200, ciclo del bróker girando, `continuity check` con latidos.
- **T148 abierta** (fase 21) con los tres agujeros que lo hicieron caro: nada levanta el conjunto, el registro de consumo muere con los demás (`usage incidents` da cero incidentes tras las 17:00) y la atribución de T147 devuelve «ajena» para la hora 17, truncada porque nuestro proceso murió. Evidencia completa en `PLAN/notas/T148_apagon_2026-11-09.md`.
- **Lo que costó:** la ventana de T78 murió con 58 h hechas y 14 por delante; horas 18–22 sin ningún dato, la 17 al 92,28 %; hueco de 5 h 26 min en `data/usage/`, justo en los datos con los que T141 iba a cerrar el 2026-11-10 a las 03:00 UTC.
- **Corrección de lo dicho esa tarde:** «desde el 6 de noviembre no hay ninguna hora perdida por causa nuestra» ya no es cierto, y la métrica lo escondería porque la hora 17 sale «ajena».
- **Archivos:** `PLAN/T148.md` (nuevo), `PLAN/notas/T148_apagon_2026-11-09.md` (nuevo), `PLAN/{STATUS,00_MASTER,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura de registros, del QC real y de los eventos de Windows. Las horas del apagón **no se declararon** como mantenimiento, a propósito.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** ejecutar T148 (empieza por el entregable 1, el vigilante del conjunto) y cerrar T141 diciendo que su medición tiene el hueco del apagón.

## 2026-11-09 23:45 UTC · juanpablo-cpu · Parche provisional del vigilante del conjunto
- **Pedido del usuario:** «Sí, instálalo», sobre el parche de diez minutos para no pasar la noche con el agujero de T148 abierto.
- **Hecho:** tarea programada `EIM - vigilante del conjunto (T148)`, cada **10 min**, que corre `v2\scripts\servicio_continuo.ps1` **sin `-ConWeb`** (solo los servicios de datos, como recomienda la ◆2 de la ficha). Ajustes copiados de `instalar_inicio_automatico.ps1` (arranca con batería, `StartWhenAvailable`), más `MultipleInstances IgnoreNew` y un tope de ejecución de 10 min para que una pasada colgada no tape la siguiente. Repetición de 3 650 días.
- **Probado, no supuesto.** (1) Con los 18 procesos en pie, la tarea no duplicó nada: 18 antes y 18 después. (2) Se mató el servidor de la hoja de ruta del 8765 (comprobado caído) y la tarea lo volvió a levantar: **200**, `LastTaskResult` 0, siguiente pasada a las 23:47:47 UTC. Se eligió ese servicio a propósito: es el único cuya muerte no cuesta ningún dato.
- **Lo que el parche NO hace**, y sí hará el entregable 1 de T148: no avisa a nadie, no deja constancia de cuánto estuvo caído cada servicio, no tiene tope de intentos ni espera creciente si el arranque falla, y **no está en `instalar_inicio_automatico.ps1`**, así que un equipo nuevo no la tendría. Tampoco cubre la sesión de Windows cerrada: para eso sigue estando `EIM - servicio continuo al encender`.
- **Archivos:** `v2/docs/RUNBOOK.md` (§18 nueva), `PLAN/{STATUS,BITACORA}.md`. Sin cambios de código: la tarea vive en el programador de Windows, no en el repo, y por eso queda documentada.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** ejecutar T148, que sustituye este parche por el vigilante de verdad.

## 2026-11-10 01:00 UTC · juanpablo-cpu · T148 hecha: vigilante del conjunto, silencio del registro y atribución
- **Pedido del usuario:** retomar T148 donde la dejó la sesión anterior, cortada por falta de créditos con los entregables 1, 2, 3 y 5 escritos y sin commit (◆ ya resueltas: cada 5 min, levantar tras 10 min sin latido, solo los cinco servicios de datos).
- **Hecho:** revisado lo escrito y corregidos dos fallos: el vigilante contaba el tiempo caído desde que lo veía (en la primera pasada habría dicho «0 min») y el instalador programaba la primera pasada para la medianoche siguiente. Entregable 4 sobre los datos reales (88 horas incompletas: 59/28/1 → 67/21/0) y entregable 6 (RUNBOOK §18 reescrita).
- **Segundo apagón en vivo**, a las 00:33:49 UTC, con la misma firma (bróker `ok`, API 200 y luego los cinco callados; 8765 y Vite vivos; nada en el registro de Windows). El parche provisional lo levantó a las 00:37:37 y a las 00:39 estaban los cinco en pie. Dejó en el registro de consumo un hueco de 284 s que el umbral de 300 s no veía: `GAP_S` queda en 240 s, medido sobre todo el registro. Nota §7–8.
- **Archivos:** `v2/eim/operation/{fleet_watch,fleet_alert,usage_gaps}.py` (nuevos), `v2/eim/data/collectors/hft_attrib.py` (nuevo), `v2/eim/data/collectors/{hft_window,hft_ops}.py`, `v2/eim/operation/{usage_incidents,usage_summary,report}.py`, `v2/scripts/vigilante_conjunto.ps1` (nuevo), `v2/scripts/instalar_inicio_automatico.ps1` (`-Vigilante`), pruebas `v2/tests/operation/{test_fleet_watch,test_usage_gaps}.py`, `v2/tests/data/test_hft_attrib.py` y ajustes en `test_usage_incidents.py`; `v2/docs/RUNBOOK.md`, `PLAN/notas/T148_apagon_2026-11-09.md`, `PLAN/{STATUS,BITACORA,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** gate completo por la cola (ver STATUS); servicios caídos simulados levantados y registrados, arranque fallando sin bucle (4 intentos y pausa de 6 h), calibración del umbral con los casos reales de 284 s y 182 s.
- **Abierto:** fusionar e instalar con `v2\scripts\instalar_inicio_automatico.ps1 -Vigilante` desde la carpeta principal (retira el parche provisional); reiniciar el vigilante de la captura para que `summary.json` publique la atribución nueva. ◆ en `BACKLOG.md`: activar algún rastro (registro de bloques de script o auditoría de terminación) para que un tercer apagón sí deje causa.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** instalar el vigilante tras la fusión y cerrar T141 diciendo que su medición tiene los dos huecos.
## 2026-11-10 00:45 UTC · juanpablo-cpu · Cierre de T127
- **Pedido del usuario:** el vigía marcaba T127 al 100 %; «Sí, revisa y cierra» tras proponer revisar las horas de la captura que coincidían con trabajos de la cola.
- **Hecho:** revisada la aceptación contra los datos reales de la ventana (2026-11-02 03:38 → 2026-11-09 03:38 UTC). El informe W45 trae los siete días del registro de consumo. Con el QC actual (ya recalificado por T147) hay 14 horas incompletas; 11 sin ningún trabajo de la cola en marcha. Las otras tres, muestra a muestra: **2-nov 22** fue la red (silencios en todos los flujos que siguieron con el gate congelado y corte del WebSocket de OKX a la vez); **3-nov 18**, un salto de la API de 784 a 1 369 MB en 90 s sobre un equipo con ~5 GB de programas ajenos, con el gate en 366 MB y congelado por la cola 2 s después de empezar el silencio de 299 s; **7-nov 05**, carga ajena (`node`, `claude`, `chrome`, 457 MB libres) 10 min después del último trabajo. **T127 ☑.**
- **Corrección:** la bitácora del 2026-11-03 y BACKLOG T127 (3) culpaban al gate de la hora 18 y decían que llega a «varios GB»; el registro de consumo no lo sostiene. Corregido en BACKLOG y matizado en `ESTADO_PROYECTO.md`, sin quitar la regla prudente de no correr el gate con una racha de T78 en juego.
- **Avisos:** el informe W45 lista como incompletas tres horas que la recalificación de T147 dejó completas (6-nov 00 y 14, 8-nov 01). La reanudación de la copia externa solo está probada con pruebas sin red: ninguna subida real se cortó en la semana.
- **Archivos:** `PLAN/notas/T127_cierre.md` (nuevo), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura del QC, de la cola y del registro de consumo. Gate no relanzado (sin código); el último completo por la cola fue el de T144 (3 323 pasadas, 0 fallos).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** T148 (vigilante del conjunto) y cerrar T141 tras su medición del 2026-11-10 03:00 UTC.

## 2026-11-10 04:00 UTC · juanpablo-cpu · T143: corrida aparte desde ya y automejora acotada
- **Pedido del usuario:** «hagamos lo más recomendado» (T31 intacta) y «que todo vaya quedando ajustado desde ya», con adaptaciones según lo que midan la automejora y los orquestadores. ◆ por pregunta: **corrida aparte ya** y **automejora solo de costo y riesgo**.
- **Hecho:** los valores por defecto vuelven a ser los de T31: `ExecParams` sin entrada maker y con la puerta de marcos apagada (`None`), `PROFILES` sin riesgo con costo y `SimBroker` a 4 pb (`fees.T31_TAKER`). T143 pasa a `eim/paper/t143_config.py` (`EXEC_T143`, `PROFILES_T143`, `AUTO_ADAPT`). Nueva mesa variante `eim/paper/variant.py`: reutiliza los contextos de la principal (no corre agentes), escribe en `data/paper_t143.duckdb` (que entra en la copia) y no registra intentos de validación, no emite al Observatorio ni a `op_alerts` y no late como `paper.broker`. Rutas de solo lectura `eim/api/paper_variant.py` y variable `EIM_PAPER_VARIANTS` (vacía por defecto).
- **Gate anterior:** 7 fallos, todos por los dos motivos que esto corrige: el costo semanal no usaba la regla única de `retro` de T144, y la entrada maker se aplicaba a todo el catálogo, incluido T139. Las pruebas que daban por encendido el riesgo con costo volvieron a su versión de `main`, y su aceptación ahora recorre `PROFILES_T143`.
- **Archivos:** `v2/eim/paper/{t143_config,variant,cost_ledger,cost_whatif,tf_gate,params}.py`, `v2/eim/api/{paper_variant,main,config}.py`, `v2/eim/execution/sim_broker.py`, `v2/eim/core/fees.py`, `v2/eim/web/src/{paper_cost,paper_types}.ts`, `v2/tests/paper/test_variant.py` y otras, `v2/docs/OPERACION.md`, `PLAN/{T143,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 349 pasadas en las suites tocadas (paper, execution, api, validation T139), ruff y tsc limpios. Gate completo por la cola: ver STATUS.
- **Abierto:** desplegar (encender `EIM_PAPER_VARIANTS=t143` y reiniciar la API, con permiso y midiendo la RAM) y, al cerrar T31, comparar las dos corridas.
- **Siguiente paso:** gate completo, PR y despliegue.
## 2026-11-10 01:45 UTC · juanpablo-cpu · T128: la base de líderes seguía creciendo; poda por fecha y compactado en marcha
- **Pedido del usuario:** «Sí, revisa T128» al terminar su semana de medición, y «Sí, arréglala» sobre la retención de líderes.
- **Revisión:** la base NO quedó acotada. Copias de cada noche: datos de 1 172 a 1 781 MB del 3 al 10-nov (≈ 87 MB/día, todo de los 22 rechazados), archivo vivo en 2 764 MB. La poda solo cortaba con la posición plana: un líder que nunca la cierra no se podaba. Fuente nueva de microestructura y alertas «sin latido» (ninguna el 8-nov) cumplen; la CPU en reposo no tiene vara común con T126.
- **Hecho (rama `claude/t128-retencion`):** corte por fecha con el viaje abierto archivado ya plegado (`SymbolBase.open`, fila `seq = -1` sin cambiar el esquema; la marca por grupo no copia los deslizamientos para no volverse cuadrática); compactado con el servicio en marcha (tras la poda, con > 30 % libre, sale con el código 75 y el vigilante compacta y relanza sin tratarlo como caída ni avisar). `leader_recon` (6 MB) no necesita retención; `leader_positions` se deja entera porque la leen la evaluación y la copia simulada (BACKLOG T128 (1)).
- **Medido sobre una copia de la base del 10-nov** (por la cola, 8 min): ejecuciones 4 540 936 → 2 399 373, 81 viajes abiertos archivados, detalle de los rechazados desde el 2-nov, **tablero idéntico** y base compactada 1 781 → 1 205 MB. Nota `PLAN/notas/T128_retencion.md`.
- **Archivos:** `v2/eim/copytrading/{trip_archive,trip_fold}.py`, `v2/eim/data/{leader_archive,leader_prune,leader_service}.py`, `v2/eim/leaders/cli.py`, `v2/eim/operation/watchdog.py`, `v2/tests/copytrading/test_trip_archive.py`, `v2/tests/data/test_leader_prune.py`, `v2/tests/leaders/test_cli.py`, `v2/tests/operation/test_units.py`, `PLAN/notas/T128_retencion.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** 5 nuevas o reescritas (líder que nunca queda plano: pura y en la base, con tablero igual; corte con posición abierta solo con todo definitivo; salida para compactar solo cuando compensa; reinicio planificado del vigilante sin aviso y con fallo del mantenimiento). `ruff` limpio y **gate completo por la cola** (`gate-t128-retencion`, 1 380 s, sin pausas): **3 328 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** ◆ desplegar (reiniciar el servicio de líderes, ~5 min sin capturar líderes; no toca la captura HFT) y medir otra semana; definir la vara de la CPU en reposo (BACKLOG T128 (2)).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** fusionar, desplegar y abrir la nueva semana de medición de T128.
## 2026-11-10 02:00 UTC · juanpablo-cpu · T145: informe de clase de ventaja (◆ pendiente)
- **Pedido del usuario:** «atácalos», sobre lo que faltaba de T143 y T145.
- **Hecho:** regla de lectura versionada antes de la tabla (`613cd99`). Luego la tabla de las cuatro clases con sus seis puntos, todo desde informes ya versionados (`hft_cost_bound`, `hft_latency`, `arbitrage_edge`, `edge_gate`, `t139_entradas`). Resultado: no entra ninguna de A, B ni C. B es el único neto positivo medido, pero no llega a un veredicto en vivo en 6 meses. C es imposible en VIP 0: maker paga 2 pb y el diferencial es de 1 tick, lo que corrige el enunciado de T145. Recomendación: **D, solo análisis**.
- **Archivos:** `v2/reports/t145_clase_de_ventaja.md`, `PLAN/notas/T145_clase_de_ventaja.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código.
- **Pruebas:** ninguna; solo lectura. El gate no aplica: no hay código.
- **Abierto:** la ◆ del usuario (A, B, C o D; T31; publicar el diagnóstico en la interfaz). Al resolverla, T145 pasa a ☑, ESTADO §0 deja de listar la ◆ de T139 y T146 sale de la fase.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135, T141, T143 y T145.
- **Siguiente paso:** decisión del usuario sobre T145; revisión y PR de T143.

## 2026-11-10 03:00 UTC · juanpablo-cpu · T145 cerrada: D, solo análisis
- **Pedido del usuario:** «D, solo análisis», como respuesta a la ◆ de T145.
- **Hecho:** T145 ☑. La decisión queda escrita en ESTADO §0, que da por resuelta la ◆ que T139 dejó abierta. T146 pierde su condición y pasa al BACKLOG. En BACKLOG T145 quedan el disparador de B, la revisión de A en 2027-10 y publicar el diagnóstico en «Operaciones sugeridas».
- **Archivos:** `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T145_clase_de_ventaja.md`, `v2/reports/t145_clase_de_ventaja.md`. Sin cambios de código.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135, T141 y T143 (falta la ◆ de despliegue).
- **Siguiente paso:** la ◆ de despliegue de T143 y el gate completo de su rama.

## 2026-11-10 02:35 UTC · juanpablo-cpu · T128 desplegada (poda por fecha y compactado en marcha)
- **Pedido del usuario:** «Sí, fusiona y despliega» sobre el PR #241.
- **Hecho:** PR #241 fusionado (`9bd7a6f`) y `main` traído a la carpeta principal. Parados solo los procesos de líderes (`detener_servicio.ps1 -SoloCon eim.leaders`, 02:20:42 UTC) y relanzados con `servicio_continuo.ps1`. La tarea `EIM - vigilante del conjunto` no los levantó en el primer intento (sin rastro en `lideres.*.log`); el lanzador directo sí.
- **Medido al arrancar:** la poda en frío borró 2 172 148 ejecuciones (1,82 M de un solo líder de alta frecuencia) y 1,67 M cotizaciones; el compactado dejó la base en 1 206 MB desde 2 507 (33 s). Archivo vivo: 2 764 → 1 206 MB. La captura de líderes volvió a las 02:29 UTC (~8 min parada) y late; arrancando sin errores.
- **Archivos:** `PLAN/{STATUS,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Abierto:** nueva semana de medición de `leaders.duckdb` hasta el 2026-11-17 02:29 UTC; comprobar que la primera poda en marcha (a los 30 min) y, cuando toque, la salida para compactar funcionan solas. Por qué la tarea del vigilante del conjunto no levantó los líderes queda para T148.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** T148 y, el 2026-11-17, cerrar T128 con la medición.

## 2026-11-10 04:25 UTC · juanpablo-cpu · T143 desplegada como corrida aparte
- **Pedido del usuario:** «Sí, despliégala».
- **Hecho:** PR #243 fusionado (`0d84326`) y `main` traído a la carpeta principal. `EIM_PAPER_VARIANTS=t143` fijada como variable de usuario (`servicio_continuo.ps1` copia las `EIM_*`). `detener_servicio.ps1` sin `-Todo` (04:17:26 UTC: vigilante, API, líderes e interfaz; la captura siguió, así que no se declaró mantenimiento) y `servicio_continuo.ps1 -ConWeb`. Las dos vistas respondieron 200 a las 04:19:47.
- **Comprobado:** T31 sin cambios: la puerta está apagada y opera en los tres marcos. En `t143`, la sombra mide 15 m a 0,387 R y 1 h a 0,159 R (los dos fuera) y 4 h a 0,083 R (opera). La API pasó de 1 933 a 2 433 MB, con 3,9 GB libres. `data/paper_t143.duckdb` creada y latido `heartbeat_t143.json` al día.
- **Visto:** 1 h sale por el costo de toda la sombra (0,159 R), aunque en el libro vivido de perfiles costaba 0,127 R. Anotado en BACKLOG T143 (4) para decidirlo con el usuario.
- **En curso:** T31 (hasta el 2026-11-27), T143 en su corrida aparte, T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** al cerrar T31, comparar las dos corridas con la contabilidad de T144.

## 2026-11-10 04:45 UTC · juanpablo-cpu · T141 cerrada: la carga ajena ya no tumba la API
- **Pedido del usuario:** «Sí, ciérrala», al preguntar si T141 estaba lista para cerrar.
- **Hecho:** medida la ventana del 7-nov 03:00 al 10-nov 03:00 UTC con `usage incidents --days 7` y `usage summary --days 4`, cruzada con `data/jobs/log` y las muestras crudas del 9-nov.
  - **0 reinicios por latido, 0 arranques lentos y 0 salidas de la API** (antes, 3, 2 y 3).
  - **◆B demostrada:** en 3 episodios la API bajó a 40–125 MB y la captura conservó 135–190 MB, sin perder ninguna hora.
  - **12 ciclos lentos, todos con culpable:** 7, el `ng serve` de `RECUAPP`; 5, `t143-maker`, que la cola pausó 32 veces por RAM baja mientras él mismo retenía 6–8 GB. Así estuvo 5 h 39 min; relanzado con el equipo libre, tardó 350 s. `usage incidents` lo nombró como el `submit` que hacía de ejecutor.
  - ◆C, ◆D y ◆E no se aplican. Se abre **T149** (☐) para el bucle de pausas y la atribución.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md` (§8 y resumen arriba), `PLAN/T149.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código.
- **Pruebas:** ninguna; solo lectura de registros. El gate no aplica: no hay código.
- **Abierto:** punto ciego de los apagones del 9-nov (5 h 26 min) y del 10-nov (5 min), sin muestras; lo cubre T148 al desplegarse. Siguen en BACKLOG T141 los puntos (1) a (6).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** desplegar T148; T149 cuando el usuario la priorice.

## 2026-11-10 05:00 UTC · juanpablo-cpu · T143: la puerta mide lo tomable, y 15 m vuelve
- **Pedido del usuario:** «Sí, ajústala», sobre medir la puerta de marcos solo con lo que los perfiles pueden tomar.
- **Hecho:** `tf_gate.takeable` filtra la sombra con el mismo costo estimado del veto `max_cost_r` de cada perfil; prueba nueva. Gate completo por la cola verde (`20261110-042504-t143-puerta-gate-0394`, rc 0, una pausa). PR #246 fusionado y la operación en papel reiniciada a las 04:53:42 UTC (sin `-Todo`, la captura siguió).
- **Resultado en vivo:** en `t143` operan los tres marcos (15 m 0,127 R con n = 189; 1 h 0,108 R; 4 h 0,082 R). Sobre lo tomable, 15 m ya no cruza 0,15 R. T31 sin cambios (puerta apagada). La API quedó en 2,7 GB, con 3,8 GB libres.
- **Abierto:** 15 m sigue siendo el peor marco en neto de sombra (−0,344 R), pero eso es ventaja, no costo, y la regla de automejora del usuario no deja que la puerta lo juzgue. Si se quiere sacar por resultado, tiene que pasar por un pre-registro.
- **Siguiente paso:** al cerrar T31 (≥ 2026-11-27), comparar las dos corridas con la contabilidad de T144.

## 2026-11-10 05:55 UTC · juanpablo-cpu · T149: la cola ya no retiene la memoria que la pausa
- **Pedido del usuario:** «Ejecuta PLAN/T149.md». ◆ del entregable 1: **cancelar y reencolar** (frente a tope de memoria al lanzar o recortar el conjunto de trabajo al pausar).
- **Hecho:** la cola mide la RAM privada del árbol del trabajo. Con RAM libre < 1 GB, si él retiene ≥ 512 MB y sin él quedaría ≥ 1 GB, se mata y vuelve al final de la cola pidiendo pico × 1,25 + 1 GB (espera como mucho 2 h); reencola mientras aprende y falla con la cifra a pedir si deja de crecer o no cabe. Nunca más de 2 pausas por memoria seguidas. Registro: memoria en cada pausa, `pico_ram_mb`, `reencolado_por_memoria`, `cancelado_por_memoria` y `pidio_menos_ram`. `usage incidents` y el aviso temprano nombran el trabajo de la cola (nombre e id de `data/jobs/log`), no el `submit` ejecutor: sobre el 9-nov, los 5 ciclos lentos de 11 a 16 h salen como `t143-maker`.
- **Archivos:** `v2/eim/operation/{jobs,jobs_memory,jobs_monitor,jobs_proc,usage_jobs,usage_incidents,usage_alert}.py`, `v2/tests/operation/{test_jobs_memory,test_usage_jobs}.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T141_carga_ajena.md` §9.
- **Pruebas:** reproducción del 9-nov con monitor falso (0 pausas, reencolado, sale del bucle) y presión ajena (2 pausas como mucho). `code-review` alto: 6 hallazgos arreglados (suelo de 1 GB en lo pedido, tope que aprende, espera acotada, duración total, muestreo cada 30 s, aviso temprano). Gate por la cola verde: `20261110-053021-gate-t149-30f4`, 3 437 pruebas, 0 fallos, 0 pausas, pico 917 MB.
- **Abierto:** BACKLOG T149 (1)–(4).
- **En curso:** sin cambios respecto a la entrada anterior.
- **Siguiente paso:** fusionar; entra en vigor con cada `submit` desde código que lo lleve, sin reiniciar servicios.
## 2026-11-10 06:45 UTC · juanpablo-cpu · T120 hecha: ninguna esfera dice «sin datos» sin motivo (cierra T104)
- **Pedido:** ejecutar `PLAN/T120.md` (sesión lanzada desde otra). Comprobado antes que nadie la había empezado (☐ en STATUS, sin rama en el remoto).
- **Hecho:** estado único del recolector (`health.LABELS`/`collector_state`: unidad ausente · apagado · sin datos recientes · disco bajo · capturando) usado por vigilante, `/v2/micro/status`, esfera y RUNBOOK §19; pausa del vigilante si falta la unidad (`Watchdog(hold=…)`) y `JsonLog` que guarda las líneas sin unidad; `checkout` y `proc_started_at` en cada latido (`eim/operation/origin.py`), `components` en `/v2/health` y `python -m eim.operation.components`, que `servicio_continuo.ps1` corre al final; contexto con motivos `sin motor de contexto` / `… calculando` / `… caído` y «sin catalizadores» explicado; etiquetas legibles para todas las esferas (sin etiqueta: primera frase del motivo); OI, long/short y basis de 4 h muestreados de 1 h; `python -m eim.analytics.why_no_data` como paso 0 de la skill `eim-diagnose-agent`.
- **Pruebas:** `tests/operation/test_t120_esferas.py` (14); prueba real con `subst X:` y Binance real (tabla en la nota); web del worktree verificada en un Vite temporal 5174 contra la API viva (captura «después»); gate completo por la cola verde (`20261110-061033-gate-t120-278c`, rc 0, 1 616 s, 2 pausas por RAM). Dos retoques posteriores (poda sin unidad, `disk=false`) con sus tests de zona y ruff.
- **Archivos:** `v2/eim/data/collectors/{health,supervise}.py`, `v2/eim/operation/{watchdog,notify,origin,components}.py`, `v2/eim/api/{main,micro}.py`, `v2/eim/data/{snapshot,leader_service}.py`, `v2/eim/data/providers/{local_context,claude_context}.py`, `v2/eim/agents/context/agent.py`, `v2/eim/analytics/why_no_data.py`, `v2/eim/web/src/{no_data_label,api,main,river}.ts`, `v2/scripts/servicio_continuo.ps1`, `v2/docs/RUNBOOK.md` §19, `.claude/skills/eim-diagnose-agent/SKILL.md`, `PLAN/notas/T120_esferas.md` (+2 capturas).
- **Abierto:** BACKLOG T120 (1)–(6): línea base marginal de 7 días, huecos de microestructura (38 %/69 % de velas), Contexto sin motor en este equipo, 15 m sin OI.
- **En curso:** T31, T45 (aparcada), T78, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** ◆ desplegar T120 (relanzar API y vigilantes desde la carpeta principal, declarando la hora para T78), con permiso del usuario.
## 2026-11-10 06:20 UTC · juanpablo-cpu · T148 desplegada
- **Pedido:** desplegar T148 (sesión lanzada desde otra). El usuario autorizó en el chat reiniciar la captura HFT declarando la hora 06 como mantenimiento.
- **Hecho:** comprobado en el remoto que el PR #239 ya está en `main` y en la carpeta principal. La tarea `EIM - vigilante del conjunto` ya estaba registrada desde la carpeta principal desde las 01:23 UTC, con el parche `(T148)` retirado: 58 pasadas «ok» hasta las 06:00. Hora `2026-11-10T06` declarada con `hft_ops --maintenance`. A las 06:00:23 UTC se mataron `hft_supervise` y `hft_ws`, y `servicio_continuo.ps1` (sin `-ConWeb`) relanzó solo la captura; los demás servicios no se tocaron.
- **Comprobado:** captura sincronizada a las 06:02 (top-10 1/1, 0 descartes). La pasada de mantenimiento de las 06:02:54 ya escribe `summary.json` con la atribución nueva (68 nuestra / 22 ajena). `continuity check`: los cinco latidos al día y la API en 8000 (los avisos son cambios sin confirmar de otras ramas). `usage summary --days 2`: cobertura 0,773 el 9-nov (hueco de 17:55:45 a 23:22:14) y 0,985 el 10-nov (hueco de 284 s a las 00:33:49). La mejor ventana sigue en 58 h.
- **Visto:** la ventana viva (desde 2026-11-10T01) se rompió en la hora **05**, antes del despliegue: de 05:14:41 a ~05:20 UTC no se podía ni abrir el handshake con Binance. Hubo 24 desconexiones con 1 corrida y 0 reinicios, el libro útil quedó en 91 % y la hora se atribuyó a «ajena». A la vez hubo un `ciclo_lento` (CPU al 66 %, Chrome arriba) y ningún trabajo de la cola. La ventana cuenta desde la hora 07, así que T78 se cumple como pronto al cerrar la hora 2026-11-13T06 UTC.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** ver en la próxima intervención real del vigilante que levanta el conjunto y lo avisa; T149 cuando el usuario la priorice.

## 2026-11-10 07:00 UTC · juanpablo-cpu · T120 desplegada
- **Pedido del usuario:** «Sí, despliégala» y, tras bloquearse la fusión automática, «Fusiónalo tú».
- **Hecho:** PR #249 fusionado (`36c3acc`) y traído a la carpeta principal. Hora 2026-11-10T06 declarada como mantenimiento para T78 (`hft_ops --maintenance … --nota "despliegue de T120"`). `detener_servicio.ps1 -Todo` a las 06:49:13 UTC y `servicio_continuo.ps1 -ConWeb`; servicios arriba a las 06:49:35.
- **Comprobado:** `/v2/health` trae `checkout` y `components`; API, líderes y captura HFT declaran `C:\Users\jo\Desktop\JP\TRADINGBOT\v2` y arranque 06:49 UTC. `components` sale con código 0 (nada ajeno). `/v2/micro/status?disk=false` dice `capturando` con `label` y `age_s`. Web (5173) y hoja de ruta (8765) responden; Ollama no existe en este equipo (BACKLOG T120 (3)).
- **Visto:** `components` mostraba el bróker simulado y el registro de consumo como «código anterior a T120», cuando el bróker corre dentro de la API y el registro no tiene archivo de latido. Corregido en la rama `claude/t120-componentes` (pruebas de zona: 126 pasadas, ruff limpio); el CLI ya lo dice bien y `/v2/health` lo dirá al siguiente reinicio de la API.
- **Siguiente paso:** comprobar al cerrar la vela de las 07:00 UTC que Contexto dice «sin motor de contexto».

## 2026-11-10 08:00 UTC · juanpablo-cpu · T128: vara común para la CPU en reposo
- **Pedido:** retomar T128 (sesión lanzada desde otra). Ramas `t128-despliegue`, `t128-lideres-b` y `t128-retencion` ya fusionadas en `main`; nada sin fusionar.
- **Hecho:** BACKLOG T128 (2). `eim_cpu_median` en `usage_summary.day_summary` (mediana diaria de la CPU del EIM; la cola y los programas ajenos no tienen papel y no cuentan, la mediana deja fuera los picos periódicos) y en el informe semanal («X % en reposo»). Nota `PLAN/notas/T128_cpu_reposo.md`.
- **Medido** con el registro de consumo: antes del despliegue del 2-nov, 21,2 % (el recolector viejo solo, 12,3 %); del 3 al 9-nov, 7,5 / 10,6 / 11,3 / 10,2 / 9,4 / 9,7 / 14,0 %. Criterio de CPU cumplido; el ~10 % de T126 era una foto de 60 s.
- **Archivos:** `v2/eim/operation/{usage_summary,report}.py`, `v2/tests/operation/{test_usage,test_usage_foreign}.py`, `PLAN/notas/T128_cpu_reposo.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** gate completo por la cola (19 min, sin pausas): todo verde salvo `test_usage_foreign.py::test_windows_reads_the_command_line_and_folder_of_another_process` (T141), que fallaba 2 de cada 3 veces también aislada: leía la carpeta del hijo justo al nacer, sin esperar. Arreglada la prueba (espera a las dos lecturas): 5/5. Ruff limpio.
- **Abierto:** semana de medición de `leaders.duckdb` hasta el 2026-11-17 02:29 UTC (única aceptación pendiente; T128 sigue ◐). BACKLOG T128 (1), retención de `leader_positions`, fuera de alcance. Sin despliegue: el cambio solo afecta a informes y entra con el próximo reinicio o al generar el informe semanal.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** el 2026-11-17, medir la base con las copias de cada noche y cerrar T128.

## 2026-11-10 · juanpablo-cpu · T146 cerrada sin hacer
- **Pedido:** «Ejecuta PLAN/T146.md».
- **Hecho:** paso 1 del plan de T146: confirmar con T145 si queda línea direccional. T145 se resolvió con **D, solo análisis** (◆ del usuario, 2026-11-10), y T146 dice que con B, C o D «no tiene objeto y se cierra sin hacerla». Marcada ☑ como cerrada sin hacer. Ningún entregable construido.
- **Queda:** la mejora del análisis (sin datos no se vota, cobertura publicada, penalización por correlación y votos efectivos) sigue en BACKLOG T145 (1); antes de medir votos, revisar BACKLOG T120 (2), los huecos de `microstructure`.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js` (roadmap regenerado). Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Después, decisión delegada por el usuario («toma la mejor decisión tú»):** abierta **T150** (fase 24) desde BACKLOG T145 (1). Con D, el panel es el producto y publicar más confianza de la que hay es un defecto por sí mismo. Mismos entregables que T146 para el análisis, pero medidos por la calibración (Brier y fiabilidad) en lugar de la esperanza en R; prerrequisito BACKLOG T120 (2). Archivos: `PLAN/T150.md`, `PLAN/{STATUS,00_MASTER,BACKLOG}.md`.
- **Siguiente paso:** T150, empezando por los falsos huecos de `microstructure`.

## 2026-11-10 15:40 UTC · juanpablo-cpu · T150: la síntesis del panel dice cuánto sabe
- **Pedido:** «Ejecuta PLAN/T150.md». Worktree propio `.claude/worktrees/t150`, rama `claude/t150-sintesis-calibrada`.
- **Hecho:** (1) BACKLOG T120 (2): el falso hueco de `microstructure` eran las reconexiones del recolector de liquidaciones apuntadas en `micro/gaps` (`liq:*`); la lectura las ignora (1 h: 38,9 % → 25,2 % de velas incompletas; 4 h: 67,4 % → 48,3 %). (2) Síntesis v2 para el panel: sin datos en 48 velas no vota, cobertura por agente con fuente y ventana, penalización por correlación medida en 200 velas, votos efectivos en la API y en la interfaz. La v1 sigue intacta para el bróker simulado, el plan y T49. (3) Calibración en `v2/reports/t150_calibracion.md`: desfavorable para las dos (acierto direccional 46,1 % a 24 h, confianza sin información), v2 adoptada igual. (4) ◆ del usuario, «lo recomendado»: `seasonality` y `liquidations` informativos, `smart_money` retirado del voto del panel. `code-review` alto: 10 hallazgos, 5 arreglados y 5 al BACKLOG T150.
- **Archivos:** `v2/eim/synthesis/{evidence,synth,params}.py`, `v2/eim/core/forecast.py`, `v2/eim/api/{synthesis_live,reports_db,live,main,trades}.py`, `v2/eim/data/micro.py`, `v2/eim/web/src/{types,river,river_tips}.ts`, `style.css`, `v2/scripts/t150_calibracion.py`, `v2/reports/t150_calibracion.{md,json,csv}`, `v2/tests/synthesis/test_t150_evidence.py`, `v2/tests/{api/test_api,data/test_collector}.py`, `PLAN/notas/T150_*`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** gate completo por la cola: 3 457 pasadas, 8 omitidas, 0 fallos (24 min, sin pausas); `tsc --noEmit` limpio. Las pruebas de los entregables 1 y 3 fallan con v1 (comprobado). Interfaz verificada con capturas (API temporal 8011 sobre copias, Vite 5174).
- **Abierto:** despliegue (◆): el arreglo de huecos también cambia lo que lee el bróker simulado vía `microstructure`. BACKLOG T150 (1)–(5).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** fusionar y decidir el despliegue de T150; BACKLOG T145 (2), decir en el panel por qué no hay operaciones validadas.
## 2026-11-10 · juanpablo-cpu · T63 capa de motores locales (◐)
- **Pedido:** «Ejecuta PLAN/T63.md».
- **Hecho:** paquete `v2/eim/localai/`: interfaces (`engines.py`), resultados con procedencia (`results.py`), lista aprobada de T62 con pesos fijados y RAM por etapa (`catalog.py`), configuración solo por `EIM_LOCALAI_*` (`config.py`, todo apagado por defecto, hosts solo en 127.0.0.1), guardas (`guards.py`: contenido externo en `<untrusted_data>`, JSON validado y 1 reparación), gestor de recursos (`resources.py`: un modelo a la vez, aplazar si falta RAM, tope por llamada, cola con prioridad, presupuesto de cómputo), registro `localai_calls` con resumen de salud (`health.py`), fachada `LocalAI` (`facade.py`), backends Ollama, llama.cpp, faster-whisper, RapidOCR y Claude API (`backends/`), motor simulado (`fake.py`) y CLI `python -m eim.localai check|summary|smoke` (con `--set`, porque la cola no hereda el entorno). El componente `localai.engines` pasa a «construido» en el catálogo del observatorio. `servicio_continuo.ps1` lanza Ollama con `OLLAMA_NO_CLOUD=1` y `OLLAMA_HOST=127.0.0.1:11434` (BACKLOG T62 (1)).
- **Archivos:** `v2/eim/localai/**`, `v2/tests/localai/{test_layer,test_backends}.py`, `v2/eim/observability/catalog/{components_flow,components_planned}.py`, `v2/tests/observability/test_catalog.py`, `v2/scripts/servicio_continuo.ps1`, `v2/docs/{ARQUITECTURA,SEGURIDAD,OPERACION}.md`, `v2/reports/localai/smoke_juanpablo-cpu.json`, `PLAN/{CONTRATOS,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 34 en `tests/localai/` (selección de backend, SHA en la salida y en el registro, aplazamiento por RAM y por presupuesto, reintento acotado, reparación única, esquema inválido ⇒ `degraded`, transcrito malicioso como dato, motor caído o colgado sin tumbar al llamador, cola con prioridad). Gate completo por la cola: el primero falló en 2 pruebas de documentación y catálogo (variables `_MODEL` sin fila, `localai` aún «planeado»), arregladas; la repetición, en este registro tras su resultado. Prueba real del OCR por la cola: válida con SHA y 164 MB de pico.
- **Abierto:** la prueba manual completa con motores reales (ASR, LLM y embeddings) necesita ≥ 5,5 GB libres y Ollama en marcha; hoy el equipo tenía 2,2–3,3 GB libres. Fuera de alcance en BACKLOG T63 (1)–(6) (migrar el agente `context` es T71).
- **En curso:** T31, T45 (aparcada), T63, T78, T104, T116, T128, T135 y T143.
- **Siguiente paso:** con memoria libre y Ollama arrancado (`OPERACION.md` §7), `python -m eim.localai smoke` por la cola con `--set` para los cuatro motores; si todo sale `ok` bajo los topes de T62, ☑ T63 y sigue T65/T66.

## 2026-11-10 · juanpablo-cpu · T64: catálogo y cola de video
- **Pedido:** «Ejecuta PLAN/T64.md».
- **Hecho:** lista de vigilancia versionada (`v2/eim/video/{watchlist,models,relevance}.py`, `versions/watchlist_v1.json`), descubrimiento por la Data API v3 con presupuesto de cuota, catálogo point-in-time `data/video.duckdb`, puntuación con desglose y tope diario, respaldo histórico, CLI y servicio opcional `EIM_VIDEO=1` con latido (`v2/eim/data/video/{discover,parse,catalog,pipeline,service}.py`). La postura de T62 manda: nada se descarga, el RSS queda apagado (404) y solo entran a la cola los canales con permiso de transcripción.
- **Archivos:** lo anterior + `v2/tests/video/` (36 pruebas), `v2/tests/fixtures/video/`, `v2/tests/test_param_versions.py` (hash de la lista), `v2/eim/operation/priority.py` (papel `video` en batch), `v2/scripts/servicio_continuo.ps1`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** `tests/video` 36/36; gate completo por la cola (20 min, sin pausas): todo verde salvo `tests/observability/test_catalog.py::test_built_vs_planned_matches_status_md`, porque `video.watcher` seguía «planeado". Pasa a construido en `components_planned.py` y las zonas afectadas (observatorio, video, versiones, prioridad) dan 172/172. Ruff limpio. CLI real sin clave: cada canal sale con «sin fuente», el latido dice `sin_fuente` y nada se cae.
- **Abierto:** aceptación con canales reales (falta `EIM_YOUTUBE_API_KEY`), lista definitiva y permisos (BACKLOG T64). T64 queda ◐.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** con la clave del usuario, `python -m eim.video discover` y `backfill` sobre la lista y declarar la cobertura; después T65 solo sobre material con permiso.

## 2026-11-10 15:40 UTC · juanpablo-cpu · T64: aceptación con canales reales y cierre
- **Pedido:** abrir el PR (#254) y luego, con la clave nueva del usuario en `TRADINGBOT\EIM_YOUTUBE_API_KEY.txt`, terminar la aceptación.
- **Hecho:** el archivo de la clave estaba en la carpeta del repo y git no lo ignoraba: añadido `EIM_YOUTUBE_API_KEY*` a `.git/info/exclude` (local, no se sube). La clave se cargó solo en el entorno de cada orden, sin mostrarla. Dos `discover` sobre `v2/data/video.duckdb`: 4/4 canales ok, 200 videos, 0 duplicados. `backfill --since 2026-10-01`: 2127 videos; cobertura declarada en STATUS. Cuota usada: 116 de 2000.
- **Visto:** la cola oficial no admite nada porque ningún canal tiene permiso de transcripción (postura T62). El tope diario se comprobó con los videos reales en una copia simulada con permiso: 30 admitidos, 3,997 de 4 h. El usuario había pegado la primera clave en una captura; la regeneró a petición.
- **Archivos:** `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** fusionar #254; decidir la lista definitiva y los permisos (`watchlist_v2`) y cómo lee la clave el servicio (BACKLOG T64 (2), (7)).

## 2026-11-10 15:50 UTC · juanpablo-cpu · T64: clave fuera del repo y lista v2
- **Pedido:** «toma tu la mejor decision» sobre lo que quedó abierto (lista definitiva y cómo lee la clave el servicio).
- **Decidido y hecho:** (1) la clave se movió de `TRADINGBOT\EIM_YOUTUBE_API_KEY.txt` a `~/.eim/youtube_api_key.txt`, sin leerla; `eim/data/video/discover.load_key` usa `EIM_YOUTUBE_API_KEY` y, si falta, ese archivo (o `EIM_YOUTUBE_API_KEY_FILE`). Fuera del repo no puede acabar en git ni en la copia entre equipos, y el servicio no depende de una variable de usuario. (2) `watchlist_v2` (vigente): mismos 4 canales, ids comprobados, ninguno con permiso (la elección de canales solo afecta al catálogo de metadatos mientras rija T62) y respaldo de 40 páginas. No se añadieron canales nuevos sin comprobarlos.
- **Comprobado:** `discover` y `backfill --since 2026-10-01` sin la variable, leyendo el archivo: 4/4 ok, 3173 videos, un título editado de Bloomberg guardado como fila nueva, 274 unidades en el día.
- **Archivos:** `v2/eim/data/video/{discover,service}.py`, `v2/eim/video/{watchlist.py,versions/watchlist_v2.json}`, `v2/tests/video/*`, `v2/tests/test_param_versions.py`, `v2/docs/{OPERACION,SEGURIDAD}.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** zonas de video, versiones, observatorio y prioridad en verde; ruff limpio.
- **Siguiente paso:** fusionar #254 (lo aprueba el usuario); activar `EIM_VIDEO=1` solo después de fusionar.
- **Después (decisión delegada, «toma tú la mejor decisión»):** PR #256. El arreglo de huecos queda detrás de `EIM_MICRO_IGNORE_LIQ_GAPS=1` (apagado, documentado en `docs/OPERACION.md` §2) para no cambiar T31 antes de su cierre; se enciende entonces (BACKLOG T150 (6)). La v2 del panel no toca el bróker y entra en el próximo reinicio de la API.

## 2026-11-10 16:00 UTC · juanpablo-cpu · T64 fusionada y servicio de video activado
- **Pedido:** «Sí, fusiónalo» y luego «Sí, actívalo».
- **Hecho:** PR #254 fusionado (`3c90768`) y traído a la carpeta principal; hoja de ruta regenerada; worktree y rama de T64 borrados. `EIM_VIDEO=1` fijada como variable de usuario. Servicio lanzado a mano igual que lo hace `servicio_continuo.ps1` (oculto, `EIM_PRIORITY=on`), sin reiniciar los demás servicios.
- **Comprobado:** primera pasada `ok`, 4/4 canales, un borrado detectado, cuota del día 306 de 2000; el proceso real corre en prioridad Idle con ≈ 127 MB. La clave sale de `~/.eim/youtube_api_key.txt`.
- **Abierto:** que la tarea al encender (sesión 0, S4U) vea `EIM_VIDEO` y el archivo de la clave se comprobará en el próximo reinicio; si no, el latido dirá `sin_fuente` o no habrá latido. Resto en BACKLOG T64 (1), (3)–(6).
- **Siguiente paso:** tras el próximo reinicio, mirar `data/video/heartbeat.json`.

## 2026-11-10 · juanpablo-cpu · T63 cerrada (decisión delegada)
- **Pedido:** «esta tarea ya está cerrada, ¿falta algo?»; tras explicar que faltaba la prueba manual completa, «hazlo tú».
- **Hecho:** T63 ◐→☑. La prueba manual con ASR, LLM y embeddings no cabe en `juanpablo-cpu` sin parar servicios (2,5 GB libres al comprobarlo; Ollama apagado) y la regla del equipo protege la captura, así que pasa a BACKLOG T63 (7) con la orden lista. Mismo criterio que el cierre de T62.
- **Archivos:** `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, hoja de ruta regenerada. Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143.
- **Siguiente paso:** T65/T66 (dependen de T63 y T64, ya hechas); antes de transcribir de verdad, BACKLOG T63 (7).

## 2026-11-11 03:05 UTC · juanpablo-cpu · T151–T158: biblioteca digital (fase 11)
- **Pedido:** ampliar «Biblioteca de trading» con ~100 fuentes consultables en línea y ocho tareas nuevas (catálogo digital, investigación, contraste, diagnóstico, aprendizaje, perfiles, consenso y panel), sin romper T52–T55.
- **Hecho:** 115 obras verificadas contra OpenAlex, arXiv o su sitio oficial (`v2/eim/library/digital/`), fichas de lo leído (15 completas, 72 resumen, 28 metadatos; 81/115 posturas comprobadas), motores puros de consenso, contraste, diagnóstico, lentes por perfil y aprendizaje, API `/v2/library/digital/*`, CLI `python -m eim.library.digital` y panel bajo la biblioteca local. Investigación con texto completo y gate por la cola.
- **Visto:** 7 DOI de la lista inicial estaban mal (corregidos por título); la API de OpenAlex pide a los agentes registrar el correo del usuario: no se hizo. Al leer textos completos se corrigieron 3 afirmaciones curadas. Con el libro real (250 operaciones), las respaldadas por la literatura rinden −0,110 R (IC −0,236…+0,016) con 74 % de acierto y ninguna sale contradicha: el respaldo no aporta ventaja medible. Dos fallos de diseño corregidos antes de cerrar: juzgar por acierto y que cada ficha local votara aparte.
- **Archivos:** `v2/eim/library/digital/*`, `v2/eim/data/library_{digital,research}.py`, `v2/eim/api/{library_digital,main}.py`, `v2/eim/web/src/library_{digital_ui,digital_api,ui}.ts`, `library_digital.css`, `v2/tests/library/digital/*`, `v2/docs/OPERACION.md`, `PLAN/T151–T158.md`, `PLAN/notas/T151_biblioteca_digital.md`, `PLAN/{STATUS,00_MASTER,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/library/digital` (17) y `tests/api/test_security.py` en verde; gate completo por la cola; panel verificado en el navegador con API y Vite temporales del worktree.
- **Abierto:** BACKLOG T151 (1)–(6); la API viva sirve las rutas nuevas tras fusionar y reiniciarla.
- **Siguiente paso:** fusionar el PR y reiniciar la API (junto con lo pendiente de T150); ◆ al cerrar T31, si el bróker anota el diagnóstico en cada idea.

## 2026-11-11 04:00 UTC · juanpablo-cpu · T159: auditoría periódica (fase 25)
- **Pedido:** fase de revisión, auditoría y calibración con todo lo hecho, como skill para repetirla sin gastar tantos tokens y encontrar oportunidades que aumenten la rentabilidad.
- **Hecho:** `v2/eim/analytics/audit/` (`python -m eim.analytics.audit`, solo lectura por la API) y skill `.claude/skills/eim-auditoria/SKILL.md` con las decisiones vigentes, línea base, hitos y procedimiento de 5 pasos. Primera auditoría = línea base en `v2/reports/audit/audit_2026-11-11.{md,json}`.
- **Visto:** reproduce el diagnóstico de la fase 24 (E[R] −0,131 R, bruto −0,009, costo 0,123 R). Límite −0,050 R frente a mercado −0,174. 15 m, el marco más caro, es el menos malo y la puerta de costo lo retiraría. Calibración BTC 1 h sin skill y «bull» sobrestimado 12 pp. Funding de BTC 3,54 %, cerca del disparador de 4 %.
- **Archivos:** `v2/eim/analytics/audit/*`, `v2/tests/analytics/test_audit.py`, `.claude/skills/eim-auditoria/SKILL.md`, `PLAN/{T159,T160,STATUS,00_MASTER,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`, hoja de ruta.
- **Pruebas:** 10 nuevas en verde; ruff limpio; gate completo por la cola.
- **Abierto:** T160 ◆ y BACKLOG T159 (1)–(4).
- **Siguiente paso:** fusionar el PR; ◆ programar la auditoría semanal.

## 2026-11-11 · juanpablo-cpu · T159: auditoría programada y ◆ de T160 resuelta
- **Pedido:** «Sí, prográmala» y luego, sobre T160, «tomemos la más acertada».
- **Hecho:** tarea de Claude `eim-auditoria-semanal` (domingo 22:00 local = lunes 03:00 UTC, modo Auto; solo abre PR si hay algo nuevo y no lo fusiona). ◆ de T160 resuelta: se abre, familia de Holm propia de calibración con 2 intentos pre-registrados, adopción no antes del cierre de T31.
- **Archivos:** `PLAN/{T160,STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `.claude/skills/eim-auditoria/SKILL.md`, hoja de ruta.
- **Siguiente paso:** fusionar #260; T160 empieza por su pre-registro.

## 2026-11-11 04:50 UTC · juanpablo-cpu · T160: recalibración de escenarios (cerrada, ninguna pasa)
- **Pedido:** «Sí, empieza T160».
- **Hecho:** pre-registro (`PLAN/notas/T160_preregistro.md`, commit `92f6e12`) antes del código (`eim/forecast/recal.py`, `recal_eval.py`, `scripts/t160_recalibracion.py`) y del resultado. Medición por la cola: 135 s, sin pausas.
- **Visto:** M1 +0,0029 (p 0,24) y M2 +0,0058 (p 0,096) en el banco, ninguno pasa Holm; en vivo empeoran (−0,012 y −0,003). El motor ya está casi calibrado en 3,8 años (ECE 0,024); el «bull» de más en vivo es del régimen bajista.
- **Archivos:** `v2/eim/forecast/{recal,recal_eval}.py`, `v2/scripts/t160_recalibracion.py`, `v2/tests/forecast/test_recal.py`, `v2/reports/t160_recalibracion.{md,json}`, `v2/eim/analytics/audit/levers.py`, skill `eim-auditoria`, `PLAN/{T160,STATUS,ESTADO_PROYECTO,BITACORA}.md`, hoja de ruta.
- **Pruebas:** 6 nuevas; gate por la cola.
- **Siguiente paso:** fusionar #260 y el PR de T160.

## 2026-11-11 · juanpablo-cpu · Fase 27 abierta: la cantera de perfiles por agente (T167–T172)
- **Pedido:** un «criadero, guardería o casa de talentos» donde cada uno de los 19 agentes desarrolle sus propios perfiles de inversión desde sus datos y su teoría (no un algoritmo genérico), que operen en un campo de entrenamiento para ver cuáles podrían tener éxito, conjugado con lo aprendido y con la bibliografía.
- **Visto:** hoy los agentes solo entran al bróker con la regla genérica `agente_{id}` (8 de 19, `paper/strategies_ind.py`) y el contexto solo guarda sesgo, confianza y estado: las variables propias (p. ej. las 44 FRM de `ema`) no llegan a ninguna estrategia.
- **Hecho:** diseño en `PLAN/notas/T167_cantera.md` (reglas de la casa, escalafón guardería → cantera → promesa → primer equipo o baja, boceto de los 19 agentes con sus obras del catálogo T151, retroalimentación) y fichas T167–T172; fila de la fase 27 en `00_MASTER.md` y filas en `STATUS.md`. Sin código; el gate no aplica.
- **Decisiones de diseño:** solo hacia adelante (la historia no asciende: la lectura limpia se gastó en T139), ≤ 4 prospectos por agente con hermano simple obligatorio («a empate asciende el simple»), parámetros canónicos sin optimizar, familia propia pre-registrada (precedente T160), miradas mensuales secuenciales, libro aparte sin tocar T31 y nada opera con D (T145).
- **Abierto:** T160 y T161 (de las que dependen T169/T170) siguen en ramas sin fusionar; la fila de la fase 27 chocará con las de las fases 25 y 26 al fusionar.
- **Siguiente paso:** T167 (expedientes) y su ◆: la lista de prospectos y el techo de la familia.
- **Aclaración del usuario (misma sesión):** los perfiles operan de forma simulada e interna sobre el mercado real en vivo y se miden por la **rentabilidad** que dejan. Ajustado: cada prospecto tiene su propia cuenta simulada (mismo capital, 1 % de riesgo, costos reales) y la medida principal es su rentabilidad neta acumulada, comparada siempre con el perfil al azar y con comprar y mantener; el R queda como vara estadística interna (nota §3, T168, T170, T171, T172).
## 2026-11-10 · Investigación de herramientas no exploradas → fase 26 (T161–T166)
- **Hecho:** investigación en cinco líneas (datos alternativos, validación, modelos, estrategias, repos), cada una contrastada con `v2/eim` y `PLAN/` en el commit 61cbcd3. Conclusión: a EIM le faltan piezas de rigor y de volatilidad, no señales; casi nada crea ventaja. Se abren T161 (MinTRL + SPA), T162 (HAR-RV + ACI en el cono), T163 ◆ (TSMOM en cartera), T164 ◆ (carry y momentum transversales, tras T93), T165 (DVOL de Deribit) y T166 (régimen por saltos). Numeración comprobada en el remoto (T159 y T160 ya existían en ramas).
- **Archivos:** `PLAN/T161–T166.md`, `PLAN/notas/T161_investigacion_herramientas.md` (informe completo con fuentes), `PLAN/{STATUS,00_MASTER,BACKLOG}.md`, `PLAN/status.js`.
- **Pruebas:** no aplica (solo plan); hoja de ruta regenerada.
- **Abierto:** BACKLOG T161 (1)–(3): licencia de data.binance.vision para T27, extra `hft` ausente en pyproject, pendientes menores. La fila de la fase 25 llega con la rama de T159/T160.
- **Siguiente paso:** T161 primero (las demás usan su MinTRL y su SPA); T162 puede ir en paralelo pero no se adopta antes del cierre de T31 (2026-11-27).

## 2026-11-11 · T161 hecha: potencia a priori y SPA
- **Hecho:** MinTRL, n a priori, SPA y MCS (`arch`), bloque de Politis-White y Benjamini-Hochberg. Se rehízo la simulación de las 9 claves de T139 (idéntica a lo publicado) y se aplicó el SPA: **ninguna supera a no operar** (p 0,459 oficial, 0,886 banco; ni el bruto: 0,212/0,649) y «no operar» queda en el MCS. `flujo_sigue@4h` parecía significativa sola (MinTRL 110 < n 152) y deja de serlo al corregir la selección. Detectar +0,10 R exige ≈ 800 operaciones: 4–46 años al ritmo de las claves y ≈ 14 semanas al de T31.
- **Archivos:** `v2/eim/validation/{power,spa}.py`, `v2/eim/backtest/edge.py`, `v2/tests/validation/test_power_spa.py`, `v2/scripts/t161_potencia_spa.py`, `v2/reports/t161_potencia_spa.{md,json}`, `v2/pyproject.toml` (extra `stats`), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/validation/test_power_spa.py` (11) y `tests/backtest/test_edge.py` en verde; gate completo por la cola.
- **Abierto:** BACKLOG T161 (1)–(4); `arch` instalada en el venv de `juanpablo-cpu`, falta en el otro equipo.
- **Siguiente paso:** T162 (cono de volatilidad), que ya puede usar el MCS; T163/T164 solo si su MinTRL cabe en 6 meses.

## 2026-11-11 · juanpablo-cpu · T167: expedientes de la cantera + automejora (◐, ◆ pendiente)
- **Pedido:** T167 ampliada con «principios de automejora y retroalimentación con parte de lo que ya hemos hecho».
- **Hecho:** 19 expedientes en `v2/eim/nursery/dossiers/` con variables y fuente, historia comprobada, cadencia, obras T151 con su consenso T157 y prospectos (12 agentes, 31 prospectos, 12 base, 9 con su teoría opuesta). Sección §4 de la nota reescrita con la tabla final y §9 nueva («Automejora y retroalimentación»: solo `AUTO_ADAPT` dentro de las cuentas e igual para todas, con evento en el libro; baja → diagnóstico T154/T155 → versión nueva = prospecto nuevo con ◆ y plaza de reserva; variantes aparte con `EIM_PAPER_VARIANTS` sin sumar intentos; qué vuelve a biblioteca, agentes, síntesis y auditoría, y qué nunca cambia solo). T168, T170 y T172 lo recogen.
- **Visto al verificar:** `seasonality` calcula meses (no horas) y da `no_data` en 1 h; `smart_money` `no_data` el 100 % (sin líderes aprobados); `microstructure` degradado el 95 %; `regime` y `calendar`, sesgo siempre 0; `literature`, degradada en 1 h. La historia larga está en el banco T131 (2023-01 → 2026-11) y no en `data/`; OI desde 2026-10-01, liquidaciones propias desde 2026-10-21 y señales de bots desde 2026-04-19.
- **Archivos:** `v2/eim/nursery/dossiers/*.json` (19), `v2/tests/nursery/test_dossiers.py`, `PLAN/notas/T167_cantera.md`, `PLAN/{T167,T168,T170,T172,STATUS,BACKLOG,BITACORA}.md`, hoja de ruta.
- **Pruebas:** 15 nuevas (forma, presupuesto, citas en el catálogo y sin rendimiento); gate por la cola.
- **Abierto:** ◆ de T167, que el usuario apruebe la lista y el techo de 36. BACKLOG T167 (1)–(5).
- **Siguiente paso:** con la ◆, marcar T167 ☑ y empezar T168.
- **Ampliación (misma sesión):** el usuario pidió «ampliemos a 40 a 50». Se añadieron 9 prospectos desde variables que el agente ya expone: `tec_compresion_bb`, `vwap_anclado`, `niveles_canal_extremos`, `niveles_canal_tendencia`, `estructura_retroceso`, `pa_bos_patron`, `lit_nison_giro`, `lit_murphy_rsi` y `deriv_largos_cortos`. Quedan 40 prospectos y un techo de 50 (10 de reserva); 33 se examinan en el banco, 2 sobre las señales de los bots y 5 solo hacia adelante. Los excluidos siguen fuera. Falta la aprobación final.
- **◆ aprobada (misma sesión):** «Apruebo». T167 ☑ con 40 prospectos y techo de 50; T170 congela esta lista. **Siguiente paso:** T168 (motor de la cantera).
- **Investigación profunda (misma sesión):** cómo incuban y gradúan los profesionales (fábricas de alphas, pods, Quantopian/Numerai, prop firms, estadística secuencial). Informe en `PLAN/notas/T167_investigacion_incubacion.md` con 24 recomendaciones para T168–T172 (pendientes de que el usuario decida aplicarlas). Notas crudas en `research_notes/` (sin versionar).
- **Recomendaciones aplicadas (misma sesión, «Sí, aplícalas»):** nota §3 (controles con gemelos aleatorios pareados, e-BH mensual para Promesa, StepM final, baja por futilidad frente a +0,10 R, consistencia, contribución marginal, drawdown calibrado, persistencia del orden en vez del PBO, el ◆ solo confirma o veta) y §10 nueva con las 24 recomendaciones; T168 (gemelos, maker conservador, funding real), T169 (≥ 5 operaciones/mes, «sin opción a primer equipo»), T170 (pre-registro con todo lo anterior, hipótesis por tema, promesas falsas esperadas, prueba del control con ≥ 1 000 semillas), T171 (R encogido, MinTRL corregido) y T172 (tres veredictos en la biblioteca, ventaja recortada al presentar un graduado). Solo plan; sin código.
- **Horizontes (misma sesión):** el usuario pidió perfiles de scalping, intradía, tres días y semanal. Bandas en la nota §3 con su unidad (operación o día) y su cadencia mínima; campo `horizon` en los expedientes: 3 scalping (`vwap_reversion`, `liq_agotamiento` y `liq_cascada` pasan de 1 h a 15 m, con `max_bars`), 18 intradía, 11 de tres días y 8 semanales. T168, T169 (umbrales por banda y tenencia medida), T170 (bandas y puerta de costo de la cantera propuesta en 0,3 R) y T171 (filtro por banda) actualizadas; prueba nueva que exige las cuatro bandas.
- **Más scalping (misma sesión, «Añadir 2–3 más»):** `micro_ofi` y `micro_absorcion` (vuelve `microstructure`, solo con la captura completa) y `liq_cascada_multibolsa`, todos en 15 m y solo hacia adelante. Quedan 43 prospectos en 13 agentes (6 scalping, 18 intradía, 11 de tres días y 8 semanales) y 7 plazas de reserva del techo de 50.

## 2026-11-11 · T162 hecha: volatilidad del cono (HAR, GARCH estimado, ACI)
- **Hecho:** pre-registro en un commit anterior a los resultados (`ebaae60`). Cuatro pronósticos de la varianza del día siguiente sobre 2 135 días de BTCUSDT (2021–2026): **M1 Log-HAR-RV pasa la regla** (QLIKE −9,6 % frente al GARCH fijo del cono, Holm 0,004, único en el MCS, cobertura con ACI 80,1 %/80,3 %); GJR-GARCH diario y la combinación fallan. Matiz: en la distribución del retorno M0 y M1 empatan (mismo CRPS): la ventaja es de nivel, M1 es insesgado y M0 se queda corto un 21 %.
- **Archivos:** `v2/eim/forecast/{vol_models,vol_eval}.py`, `v2/eim/validation/spa.py`, `v2/tests/forecast/test_vol_models.py`, `v2/scripts/t162_volatilidad.py`, `v2/reports/t162_cono_volatilidad.{md,json}`, `PLAN/notas/T162_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/forecast/test_vol_models.py` (6, incluidas las de sin fuga) en verde; gate completo por la cola.
- **Abierto:** BACKLOG T162 (1)–(5); la adopción espera al cierre de T31.
- **Siguiente paso:** T165 (DVOL) puede usar este banco: ¿mejora el QLIKE de M1?; o T166 (régimen por saltos).


## 2026-11-11 · T165 hecha: DVOL de Deribit y prima de varianza
- **Hecho:** pre-registro en un commit anterior a los resultados (`5f8ba0f`), con M1 (Log-HAR-RV de T162) como referencia a batir. Sobre 1 770 días de BTCUSDT (2022-01-01 → 2026-11-05) y el DVOL de Deribit al 100 % desde 2021-03-24: **A2, el HAR-IV con la pendiente de 5 días del DVOL, pasa las tres condiciones** (QLIKE −6,7 %, IC −0,032…−0,010, Holm 0,0006, único en el MCS con M1 fuera, cobertura con ACI 80,2 %/80,3 %) y su mejora supera la mínima detectable declarada de antemano (0,021 frente a 0,014). **El nivel del DVOL por sí solo no gana:** A1 —que es, en logaritmos, el modelo de la prima de varianza— mejora un 1,0 % y no se distingue de M1 (p 0,33). La prima es positiva y persistente (76,2 % de días, AR(1) 0,41), pero no aporta al pronóstico. Un control añadido **después** del resultado avisa de que con el DVOL de ayer el modelo es **peor que el HAR sin DVOL**: toda la ventaja está en la lectura de las 00:00.
- **Archivos:** `v2/eim/data/dvol.py`, `v2/eim/data/providers/deribit.py`, `v2/eim/forecast/vol_models.py` (`log_har_x`, `daily_implied_var`, `log_slope`, `har_row`), `v2/scripts/t165_dvol.py`, `v2/tests/data/test_dvol.py`, `v2/tests/forecast/test_vol_models.py`, `v2/tests/fixtures/dvol/`, `v2/reports/t165_dvol.{md,json}`, `PLAN/notas/T165_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/data/test_dvol.py` (9, con recorte grabado de la API y sin red) y `tests/forecast/test_vol_models.py` (12) en verde; **gate completo verde por la cola** (`gate-t165`, 3 613 pruebas, 0 fallos, 8 omitidas, rc 0).
- **Después, a pedido del usuario:** PR #268 (el informe de T162 nunca se había añadido al repo: `reports/` está en `.git/info/exclude`), fusión de #268 y #267, y **el colector del DVOL quedó programado**: `v2/scripts/dvol_colector.ps1 -Instalar` registra una tarea horaria de Windows que corre `python -m eim.data.dvol` en prioridad de lote y anota cada pasada en `data/operation/logs/dvol.log`; documentado en `docs/OPERACION.md` y `docs/ALMACENAMIENTO.md`.
- **Abierto:** BACKLOG T165 (1)–(6). El DVOL no se muestra en la interfaz y `data/dvol/` no entra en la copia diaria. La adopción de A2 espera al cierre de T31 y va junto con la de M1 + ACI de T162.
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.


## 2026-11-11 · T168 hecha: motor de la cantera, con una cuenta simulada por prospecto
- **Hecho:** rescate y cierre de una tarea que otra sesión empezó a las 02:12 y dejó sin confirmar (unas 1 765 líneas). El paquete `v2/eim/nursery/` da a los 43 prospectos de T167 un contrato con **huella** (agente@versión + el código normalizado de la regla + parámetros + variables + marco + plantilla + tope de velas: cambiar cualquiera es otro prospecto, con cuenta nueva desde cero y sin heredar operaciones), **13 módulos de reglas nativas puras** que solo ven las variables que su prospecto declaró y nunca la vela siguiente, el contexto del bróker con esas variables (`nat`, solo con `EIM_NURSERY=1`), y un **libro aparte** en `data/paper_cantera.duckdb`: una cuenta de 10 000 USDT por prospecto y por control, 1 % de riesgo, costos de T48b/T143, **gemelos aleatorios pareados** (K = 200, semilla fija, resueltos con dos simulaciones en vez de 200 porque solo hay dos lados), comprar y mantener, el `agente_{id}` genérico, simulación **maker conservadora** (la límite solo llena si el precio atraviesa), *markout*, funding a la frecuencia real del símbolo y la **puerta de costo de `AUTO_ADAPT` con sus eventos**. Lectura en `GET /v2/nursery`, sin POST. **Lo que dejó la sesión caída tenía tres fallos**, los tres arreglados: (1) `compute(now=0)` tomaba la hora del reloj y el libro salía **vacío**; (2) la puerta de costo heredaba los **0,15 R de T143**, que cierra 15 m en el primer ciclo (el punto de partida de T136 es 0,157 R) y **mataba la banda de scalping antes de medirla** → **0,3 R, el límite V6 de T49**, como propone la nota §3, y T170 congela el valor; (3) el tope `max_bars` del scalping no se aplicaba con `atr_ladder` ni con `rule_flip`.
- **Archivos:** `v2/eim/nursery/` (`prospect.py`, `params.py`, `native.py`, `sim.py`, `book.py`, `signals.py`, `summary.py`, `desk.py`, `store.py`, `rules/` con 13 módulos + `base.py`), `v2/eim/api/nursery.py`, `v2/eim/api/{config,main,paper_variant}.py`, `v2/eim/paper/{context,generate}.py`, `v2/eim/nursery/dossiers/{elliott,levels}.json` (variables que las reglas necesitaban y el agente ya publicaba; sin parámetros nuevos), `v2/tests/nursery/{helpers,test_sim,test_book,test_native_desk}.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/notas/T168_motor_cantera.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 45 de la cantera en verde (incluidas las 10 que pide la ficha: sin futuro, huella, libros de T31 intactos, variable no expuesta, controles, saldo cuadrado, puerta por marco, sin peso aprendido ni freno, gemelos reproducibles, límite que solo toca no llena) y **gate completo verde por la cola, dos veces** (`gate-t168`, rc 0, 1 481 s, 3 641 pruebas; y tras la segunda fusión de `main`, `gate-t168-2`, rc 0, 1 411 s, 3 645 pruebas, 3 637 pasadas, 8 omitidas, 0 fallos).
- **Aceptación:** con datos reales en una copia, los contextos con `nat` menos `nat` son idénticos a los de siempre, el **libro de T31 sale con el mismo digest** con y sin cantera, y la cantera no escribe en `paper.duckdb`. El costo en disco de las variables nativas, medido sobre reportes reales: **+2,0 a +2,6 KB por contexto, ≈ 262 KiB al día** (el contexto se duplica, de ~2,1 a ~4,4 KB). La corrida de la **semana entera** sigue por la cola y costó tres intentos, los dos primeros informativos para T169: (1) leer una parte parquet de `micro/top` de la hora en curso mientras el colector la compacta revienta (`IOException`) → ventana cortada un día atrás; (2) con 2 procesos el pico fue de 1 807 MB y, al bajar la RAM libre a 844 MB, **la cola lo mató** tras reencolarlo pidiendo 3 328 MB que nunca hubo → un solo proceso, reanudable y con la ventana congelada en un archivo.
- **Abierto:** BACKLOG T168 (1)–(5). La cantera **no se enciende aquí**: `EIM_NURSERY=0` hasta el pre-registro de T170. Nada de examen físico (T169), ascensos (T170), panel (T171) ni informe (T172). Solo BTCUSDT.
- **En curso:** la corrida de aceptación de la semana entera, por la cola.
- **Siguiente paso:** T169, el examen físico de los 43 prospectos en el banco de T131 (por la cola, 2 procesos como máximo, y con reintentos al leer el tramo vivo del almacén).
## 2026-11-11 · T165: el DVOL entra en la copia diaria y el alcance se fija en BTC
- **Hecho:** a pedido del usuario. (1) `data/dvol/` viaja en **toda** copia de seguridad, no solo con `--with-market`: va en su propia carpeta `dvol/` del `eim_*` y `restore` la devuelve a `data/dvol/`. Es redescargable, pero son ~0,9 MB frente a los ~90 MB de las velas y congelarla es lo que hace repetible la medición de T165 si Deribit recorta su historia. (2) **El alcance es BTC**: el colector pasa a `-Monedas "BTC"` por defecto (nació con `"BTC,ETH"`), ETHUSDT sale del siguiente paso de T165 y las 49 402 velas de ETH ya bajadas **se borraron** a pedido del usuario y la tarea horaria se volvió a registrar con `-Monedas BTC` (comprobado: la pasada siguiente solo trae BTC y no recrea ETH).
- **Archivos:** `v2/eim/data/backup.py`, `v2/eim/data/backup_restore.py`, `v2/tests/data/test_backup.py`, `v2/scripts/dvol_colector.ps1`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BACKLOG,status.js}.md`.
- **Pruebas:** dos nuevas en `test_backup.py` (el DVOL viaja sin `--with-market`; `restore` lo devuelve) y la lista de `test_restore` ampliada con `dvol/`; 38 en verde entre copia y DVOL. Gate completo por la cola.
- **Abierto:** BACKLOG T165 (5) el panel, (7) la prueba que analice los `.ps1`; comprobar en la próxima subida que el DVOL viaja también en la copia externa.
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.

## 2026-11-11 · T166: régimen por saltos frente a HMM y BOCPD — sin potencia, la hipótesis no se abre
- **Hecho:** pre-registro en dos commits anteriores a cualquier cifra del banco (v1 `d5ae85e`; v2 `9c6cce2`, que corrige con el procedimiento del pre-registro v3 de T134 dos defectos que destapó un ensayo con series sintéticas, los dos del lado del candidato: la regla de asignación en línea declarada no saltaba nunca con penalización moderada, y la rejilla λ ∈ {1, 10, 100} dejaba **un solo estado** en dos de los tres intentos, es decir dos candidatos idénticos al suelo sin régimen por construcción). **Veredicto: SIN POTENCIA y no se construye ningún modelo de régimen.** Con 1 037 días de evaluación del banco de T133 (BTCUSDT, 1 381 días usables de 2023-01-22 a 2026-11-02, cobertura 100 %, cero huecos), la mejora de QLIKE mínima detectable es **0,146**, siete veces la puerta pre-registrada de 0,020 y el 35 % del nivel de la referencia; para 0,020 harían falta ≈ 55 065 días (151 años). El motivo es de forma: la σ de las diferencias emparejadas de QLIKE es **1,89**, contra ≈ 0,43 deducida del IC de T162 entre dos modelos continuos y parecidos. Prueba de que el orden observado es ruido: en evaluación los cuatro candidatos parecen mejores que el BOCPD y **en el tramo de potencia el orden se invierte por completo**. No se calculó el MCS ni ninguna p, que es lo que manda el pre-registro y BACKLOG T161 (3). **Lo que sí se contesta:** (a) **persistencia** — el modelo de saltos aplasta al HMM gaussiano con los mismos rasgos y el mismo K (permanencia 51,9 días y 19 cambios frente a **2,6 días y 393 cambios**, entropía 0,132 frente a 0,933, que el propio agente marcaría como «esquema inestable»), así que si se retoma el régimen el candidato es el de saltos y no el HMM de T77; el BOCPD de hoy segmenta pero pasa el 92 % del tiempo en una sola etiqueta; (b) **R del banco** — sobre las 29 828 operaciones fuera de muestra de T133 (las mismas, R medio −0,1538) el estado del día anterior separa el banco con ΔR de 0,035 a 0,063 e IC que excluyen 0, y **todas las mitades pierden** (la mejor, −0,1043 R), igual que el oráculo perfecto de T133 (−0,093 R): no reabre M4 ni ninguna salida. Ningún etiquetador se acerca al Log-HAR-RV de T162 (QLIKE 0,2713 frente a 0,35–0,42): la vía medible para una etiqueta es **como regresor del HAR**, no como pronóstico propio.
- **Archivos:** `v2/eim/agents/regime/{jump,hmm,daily}.py`, `v2/eim/validation/spa.py` (`mcs_with_aliases`), `v2/scripts/{t166_regimen,t166_r_por_estado}.py`, `v2/tests/agents/regime/{test_jump_hmm,test_daily}.py`, `v2/tests/validation/test_power_spa.py`, `v2/reports/t166_regimen.md`, `v2/reports/t166_{regimen,r_por_estado}.json`, `PLAN/notas/T166_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** 27 nuevas en `tests/agents/regime` y 2 en `tests/validation/test_power_spa.py`; cada pieza se prueba recortando la serie y exigiendo que lo ya calculado no cambie, porque una fuga del futuro es lo único que podría invalidar la comparación sin que se note. El DP se contrasta contra fuerza bruta. **Gate completo verde por la cola sobre el árbol exacto que se empujó** (`gate-t166-final`: **3 635 pruebas pasadas, 8 omitidas, 0 fallos**, 1 847 s, rc 0, una pausa de la cola) y `ruff check eim tests` limpio. Un primer `gate-t166` ya había dado 3 633/8/0 y rc 0 sobre el árbol anterior a fusionar `main`; las 2 pruebas que faltaban ahí son las de `tests/test_scripts_ps1.py`, que llegó con el PR #273.
- **Nada en vivo:** no se tocó el agente `regime` ni su voto, ni el riesgo, ni la ejecución, ni la corrida de papel T31. `jumpmodels` (Apache 2.0 por clasificador OSI y README; `info.license` vacío en PyPI) **no se instaló**: exige `scikit-learn`, que no está en el venv, así que el modelo va en NumPy siguiendo el algoritmo publicado, sin copiar código.
- **Abierto:** BACKLOG T166 (1)–(11). Lo más importante: la comparación por QLIKE diaria no se vuelve a intentar así, y el estado como regresor del HAR es otro intento con su propio pre-registro.
- **En curso:** nada.
- **Siguiente paso:** fase 26 queda con T163 y T164, las dos ◆ (gastan intento de Holm); el frente real sigue siendo T27/T49, la entrada.
## 2026-11-11 · T165: los .ps1 del proyecto pasan por el gate
- **Hecho:** `v2/tests/test_scripts_ps1.py` pide al propio PowerShell que **analice** (no ejecute) los 16 scripts de `v2/scripts/` con `[Parser]::ParseFile`; 1,3 s y se omite donde no haya PowerShell. Cierra el agujero que dejó ver `dvol_colector.ps1`, que se fusionó con un error de sintaxis (`"$py:"`, que PowerShell lee como variable con unidad) y pasó el gate en verde porque solo mira Python. Una segunda prueba reproduce ese error exacto en un script de ejemplo, así que el análisis no puede quedarse vacío sin que falle. Comprobado además rompiendo a propósito el script real: la prueba lo caza nombrando archivo y línea.
- **Archivos:** `v2/tests/test_scripts_ps1.py`, `PLAN/BACKLOG.md`.
- **Pruebas:** 2 nuevas en verde; gate completo por la cola.
- **Abierto:** el gate analiza los scripts pero no juzga **lo que hacen**: eso solo lo ve ejecutarlos (BACKLOG T165 (7)).
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.

## 2026-11-11 · T173 abierta: el vigilante de T148 gastó sus cuatro intentos en una red caída
- **Hecho:** al repetir la reatribución de T148 sobre los datos de hoy (279 horas: 61/34 → **74 nuestra / 23 ajena**, 13 horas cambian de veredicto, todas hacia nuestra) salieron tres horas nuevas del 2026-11-10 y, al mirar qué había hecho el vigilante esa noche, apareció un agujero que no estaba anotado. **El 2026-11-10 de 20:07:55 a 23:46:33 UTC este equipo se quedó sin resolución de nombres** (164 `datos_fallidos` con `getaddrinfo failed`, alerta crítica «Sin datos de BTCUSDT» a las 20:12:03, resuelta a las 23:46:33). El bróker simulado dejó de latir a las ~20:05 porque su ciclo se quedó agotando reintentos **dentro de la API**. El vigilante del conjunto lo detectó bien (20:19:22, 851 s sin latido) y se portó como se diseñó —4 intentos con espera 0/5/15/30 min, rendirse a las 21:19 y alerta crítica—, pero **ninguno de los cuatro podía servir**: `servicio_continuo.ps1` devolvió `rc=0` sin tocar nada (la API escuchaba en el 8000 y el bróker vive dentro de ella) y, aun reiniciándola, el problema era la red. Recuperado a las 23:54:17 tras 3 h 49 min. Tres distinciones que faltan: muerto frente a **bloqueado**, **lanzado** frente a arreglado (`rc=0` no prueba nada; lo prueba el latido de la pasada siguiente) y **nuestra red** frente a la del exchange (576 tramos `desconexion` en las horas 20–23 que fueron nuestro DNS; la regla de T148 solo salva las horas 21 y 22, y de rebote). De paso: la captura siguió latiendo cada ~28 s con `runs: 0` y `book_usable 0.0`, así que un latido fresco tampoco prueba que haya datos.
- **Archivos:** `PLAN/T173.md` (nueva), `PLAN/STATUS.md`, `PLAN/00_MASTER.md` (fase 21: + T149 y T173), `PLAN/BACKLOG.md`, `PLAN/roadmap.html` y `PLAN/status.js`.
- **Pruebas:** ninguna (tarea abierta, sin código). Nada ejecutado sobre los servicios: todo salió de leer `data/operation/logs/` y el QC de la captura. Los cinco latidos están al día y el estado del vigilante está limpio.
- **Abierto:** T173 con sus dos ◆ (si el vigilante se queda quieto mientras dura el corte; si un corte de red local cuenta como hora nuestra para T78). Por qué cayó el DNS queda en `PLAN/BACKLOG.md`: el EIM solo ve el síntoma.
- **En curso:** nada.
- **Siguiente paso:** decidir las dos ◆ de T173 y ejecutarla, o seguir con T166 según prefiera el usuario.

## 2026-11-11 · T163: la cartera TSMOM con volatilidad objetivo no se puede probar con la historia que existe
- **Hecho:** ◆ abierta por el usuario («la más recomendada» de las dos pendientes) **con la condición de calcular el MinTRL antes del pre-registro** (BACKLOG T161 (3)). Puerta declarada en `PLAN/notas/T163_potencia.md`, commit `483915b`, **anterior a cualquier cifra**: una sola especificación (cartera continua de BTCUSDT perpetuo, señal = promedio de los signos a 20/60/120 días, σ objetivo 30 % anual con tope 3×, rebalanceo los lunes a las 00:00 UTC manteniendo la cantidad entre lunes, costos de T25 con taker 5 pb, `perp.slippage_frac` sobre la vela de 1 h de ejecución y funding cada 8 h del banco), métrica = Sharpe neto anualizado, tramos (potencia 2020, evaluación 2021 → final, subtramo 2024–2026 aparte) y **ventaja mínima a detectar `S_min` = 0,70**, que es la mitad del único Sharpe fuera de muestra publicado (1,41 en *majors*, con sesgo de supervivencia admitido por sus autores y sin superar un umbral de pruebas múltiples; y las cifras publicadas son de carteras multiactivo, mientras esta es una sola pata). **Veredicto: SIN POTENCIA.** Detectar 0,70 con α = 0,05 y potencia 0,80 exige **4 605 días (12,62 años)** y hay **2 135 (5,85)** en el tramo de evaluación, **2 494 (6,83)** si se usa toda la vida del instrumento: falla por un factor 2,2 y el veredicto no depende del tramo. El subtramo 2024–2026 (1 040 días) tiene un mínimo detectable de **1,473**, así que **no detectaría ni el 1,41 publicado**. La potencia real para 0,70 es **51,9 %** (32,2 % en el subtramo): el MinTRL de significación sí cabe (1 711 días; un Sharpe observado > 0,680 sería significativo), pero una prueba que acierta la mitad de las veces es una moneda al aire, que es lo que T161 prohibió y T166 acató esta misma jornada. **κ no es la causa**: el factor de Newey-West sin suelo es 0,8397 (autocorrelación de retardo 1 −0,149, los días se compensan) y aun con él harían falta 3 867 días. Así que **no se escribió el pre-registro, no se calculó ningún Sharpe del tramo de evaluación y no se gastó el intento de la familia de Holm: sigue en 841.** **Matiz para T136**, que la tarea pedía decir: allí la σ objetivo salió peor en esperanza, dispersión y cola porque los stops de las ideas no estaban en unidades de σ; aquí no hay stops y la σ objetivo **sí** controla la dispersión (32,94 % realizada frente al 30 % pedido, con σ̂ rezagada 60 días y tope 3×), pero la cola no desaparece, se concentra: asimetría +4,6 y curtosis 54 en 2020, con el desplome del 12 de marzo dentro, que es la fragilidad que señala el preprint en contra («el bruto depende de un único dato atípico») y la razón estadística de que haga falta más historia.
- **Archivos:** `v2/eim/backtest/tsmom.py` (nuevo, 171 líneas: señal, σ, pesos, benchmarks y cartera continua con costos de T25), `v2/tests/backtest/test_tsmom.py` (nuevo), `v2/scripts/t163_tsmom.py` (nuevo), `v2/reports/t163_tsmom.{md,json}`, `PLAN/notas/T163_potencia.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`, `PLAN/roadmap.html` y `PLAN/status.js`.
- **Pruebas:** 10 nuevas en `tests/backtest/test_tsmom.py`: el día de la semana cuadra con el calendario, la señal es causal y acotada, la σ es la desviación anualizada, los pesos se recortan, el precio plano sin costos no mueve el capital, el peso se cumple al rebalancear, los costos solo pueden restar y solo se opera los lunes, el funding se cobra con el signo del motor (el corto cobra), **no hay look-ahead en el capital** (cambiar el futuro no cambia el pasado) y la ruina para la simulación. `ruff check eim tests` limpio y gate completo verde por la cola.
- **Nada en vivo:** modo solo análisis. No se tocó riesgo, ejecución, los perfiles del bróker simulado ni la corrida de papel T31; solo BTC, sin ampliar a ETH. El script lee **solo la copia estática** del banco `backups/t139_banco` (nada del almacén vivo, que el colector HFT compacta) y corrió en prioridad IDLE, un proceso, 4 s.
- **Abierto:** BACKLOG T163 (1)–(4). Lo importante: ninguna hipótesis de Sharpe sobre **un solo activo** cripto es comprobable con la historia que existe —(2,4865/S)² años, 12,6 para S = 0,70 y 24,7 para 0,50— y la única vía que la haría comprobable es **multiactivo** (universo de T93–T96), porque N patas suben el Sharpe sin pedir más calendario. La medición queda sin hacer, con el motor continuo escrito y probado.
- **En curso:** nada.
- **Siguiente paso:** fase 26 queda con T164, bloqueada por T93; el frente real sigue siendo T27/T49, la entrada.
## 2026-11-11 · T168: la corrida de aceptación de una semana real, y tres decisiones de plan de la fase 27
- **Hecho:** cerrado lo que la entrada anterior dejaba en curso. (1) **La semana entera salió a la tercera**, con datos reales del almacén vivo y todo lo escrito en una copia temporal: **882 contextos** (560 de 15 m, 168 de 1 h, 42 de 4 h, hasta el 2026-11-10T12:15Z), 5 187 s con **un solo proceso**. Las tres comprobaciones de la aceptación en verde: los contextos con `nat` menos `nat` son idénticos campo a campo a los de siempre, el **libro de T31 sale con el mismo digest** (`efc21670…`, 1 318 filas, 1 413 ideas, 1 087 cerradas) y la cantera no escribe en `paper.duckdb`. **Operan 32 de los 43 prospectos** (scalping 5/6 con 56 operaciones, intradía 16/18 con 144, tres días 6/11 con 26, semanal 5/8 con 13; 494 operaciones con los controles, 475 cerradas); los 11 que callaron quedan nombrados en la nota para T169. (2) **El hallazgo: la puerta de costo se cerró sola.** Los tres marcos abrieron con el punto de partida de T136 (0,157 / 0,123 / 0,091 R) y al tercer día, con sus **50 operaciones de sombra** medidas, 15 m dio **0,342 R** y el marco quedó cerrado para sus nueve cuentas. Con la puerta en los 0,15 R de T143 el scalping no habría llegado a medirse; con la de 0,3 R se midió y no pasó, que es lo que la nota de T167 §3 quería. Son 50 operaciones de una semana y no deciden nada: es dato para T169 y aviso de que el scalping es la banda en riesgo real de baja por costo. (3) **El costo en disco, corregido con la medida real:** la base pasó de 4,99 a 9,71 MB (**+94,5 %**, 674 KB al día) para 272 KB de JSON al día, así que DuckDB añade 2,5 veces la carga útil a esta escala; un año de cantera encendida añade **entre ~0,1 y ~0,25 GB**, y la proporción sobre la base viva no se ha medido. La nota decía antes que el JSON era el techo: era falso y está corregido. (4) **Tres decisiones del usuario de hoy, escritas en el plan** y llegadas por otra sesión: los **veredictos de la fase 27 han de ser muy sensibles** (`T167_cantera.md` §3 y `PLAN/T170.md`: dos capas, sensibilidad por menos varianza y más n, ninguna puerta de potencia estilo T163, falsas promesas declaradas) y la **contabilidad de la cantera es aparte** de los cuatro perfiles, con la panorámica por agente como vista de entrada (`PLAN/T171.md`).
- **Archivos:** `PLAN/notas/T168_motor_cantera.md` (§3 y §4 rehechos), `PLAN/notas/T167_cantera.md` (§3, apartado nuevo), `PLAN/T170.md`, `PLAN/T171.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`, `PLAN/{status.js,roadmap.html}`. Sin tocar código: los tres arreglos del motor ya estaban en la entrada anterior.
- **Pruebas:** **tercer gate completo verde por la cola, sobre el árbol exacto que va en el PR** (`gate-t168-3`: rc 0, 1 416 s, **3 671 pruebas, 3 663 pasadas, 8 omitidas, 0 fallos**) y `ruff check eim tests` limpio. Hizo falta porque `main` avanzó con los PR #275 y #276 (T166 y los archivos de T173) y el gate anterior ya no correspondía a este árbol. La fusión de `main` chocó **solo en plan**, nada de código.
- **Abierto:** BACKLOG T168 (1)–(5), y el crecimiento en disco como punto a mirar al encender (T170). La cantera sigue **apagada** (`EIM_NURSERY=0`).
- **En curso:** nada. PR #274 abierto y sin fusionar: lo decide el usuario.
- **Siguiente paso:** T169, el examen físico de los 43 prospectos en el banco de T131. Dos lecciones de esta corrida para esa tarea: **un solo proceso y trabajo reanudable** (la cola mató el segundo intento con un pico de 1 807 MB), y **cortar la ventana un día atrás** para no leer las partes parquet que la captura HFT está compactando.

## 2026-11-11 · UI: la mesa sin gráfico de velas ni simulador, y el bróker simulado bajo el mapa del sistema
- **Hecho:** a pedido del usuario se quitaron de la mesa principal el **simulador de operación** (`#simbar`) y el **gráfico de velas** de debajo (`.chart-wrap`: capas, tarjeta de evento, marcas de operaciones, línea de fuente y deslizador de reproducción). La pestaña/botón **«Bróker simulado»** deja de ser una vista de pantalla completa: su contenido completo (cabecera con «Modo: Simulado», capital por perfil, velas por perfil, cuenta y pestañas) vive ahora en la mesa, **debajo del mapa del sistema**, siempre visible. Efectos ligados al gráfico: Escenarios pierde «Ver escenario como velas» y «Contexto Fib/Elliott» (las tarjetas siguen); Operaciones sugeridas pierde «Cargar en el simulador» y «Ver la validación en Bróker simulado» ahora baja hasta la sección; la traza del mapa pierde «Abrir en la mesa en ese instante» (dependía del deslizador). El aviso de conexión pasa a franja bajo la barra superior.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/{main,obs_trace_view,paper_view,scenarios_ui,setups_cards,setups_ui}.ts`, `v2/eim/web/src/style.css`. Quedan sin importar (no se borraron, por si se quiere volver): `sim_ui.ts`, `sim.css`, `layers_ui.ts`.
- **Pruebas:** `tsc --noEmit` limpio. Sin cambios de Python. Pendiente: `npm run build` y ver la mesa con screenshot en el equipo.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: fuera de la mesa principal «Operaciones sugeridas intradía»
- **Hecho:** a pedido del usuario se quitó de la interfaz principal el panel **«Operaciones sugeridas intradía»** (`#setups`, `SetupsPanel`). La API `GET /v2/setups`, el ranking y la pestaña inferior **«Historial»** de sugerencias (T51) siguen igual.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/main.ts`. `setups_ui.ts` queda sin importar (no se borró, por si se quiere volver); `setups.css` se conserva porque lo usa el historial.
- **Pruebas:** `tsc --noEmit` sin errores en `main.ts` (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: vista «Isométrico» del mapa del sistema (salas por etapa)
- **Hecho:** a pedido del usuario el «Mapa del sistema» (T75) suma una vista **Isométrico**, que abre por defecto (el botón **Tarjetas** vuelve a la vista de siempre; la elección se recuerda). Las 7 etapas de `graph.stages` son salas sobre **un solo piso**, cada una con personalidad según su actividad (Centro de recolección, Sala de analistas, Sala de escenarios, Sala de estrategia, Control de riesgo, Mesa de operaciones, Laboratorio de aprendizaje) y cada pieza del catálogo es un puesto cuyo mueble depende de su `kind`. Estados de `stateOf` dichos en tres colores: verde al día; rojo error, dato viejo y, si la casilla está marcada, ▲ incompleto; gris sin datos o en pausa; lo planeado, translúcido. Las líneas son pistas sobre el piso, agregadas de `graph.edges` entre etapas, con flechas y chevrons en el sentido del flujo; el tono es el de la pieza que entrega (gris + vista hace < 3 h en `observed` = verde). Cierre del ciclo Validación → Datos dibujado aparte: el catálogo no declara esa conexión y toma el estado de Validación. En esta vista el mapa ocupa todo el ancho y «Cómo leer este mapa» y el detalle flotan en la esquina superior derecha; solo se redibuja si cambió algo visible (las animaciones no saltan cada 10 s).
- **Archivos:** nuevos `v2/eim/web/src/{obs_iso,obs_iso_geo,obs_iso_props}.ts` y `obs_iso.css`; cambia `obs_view.ts` (alternador de vista, lista de piezas de la sala elegida).
- **Pruebas:** `tsc` estricto sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota); render verificado con screenshot con los 83 componentes reales del observatorio y, dentro de la app en Vite, con datos de prueba (clics, alternador, casilla). Sin cambios de Python. Pendiente: `npm run typecheck` completo y verlo con datos en vivo (el navegador integrado de Claude bloquea la llamada de la web a la API).
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: fuera el botón «Más análisis»; sus análisis pasan a las pestañas inferiores
- **Hecho:** a pedido del usuario se quitó de la barra superior el botón **«Más análisis»** y su vista de pantalla completa (`#more`). Sus seis análisis (T11) son ahora pestañas de la barra inferior de la mesa, a continuación de Escenarios, Calibración, Plan, Operación, Arbitraje…: **Backtest / VRM, VWAP por periodos, Multi-activo, Liquidaciones, Estacionalidad y Bitácora de trading**. Solo se pinta la pestaña activa (al salir se vacía y se liberan sus gráficos) y siguen el símbolo/marco elegidos arriba. La API `/v2/more/*` no cambia.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/{main,more,more_market,more_other}.ts`, `v2/eim/web/src/{style,cyber}.css`, `legacy/README.md` (referencia).
- **Pruebas:** `tsc --noEmit` sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.
## 2026-11-11 · Diagnóstico del mapa del sistema y T174: sin falsos «sin datos»
- **Hecho:** diagnóstico con la API viva del equipo (`/v2/obs/components`, `/v2/obs/graph`): 83 piezas, 40 al día, 34 «sin datos», 9 planeadas. **Causa raíz aparte del código: la API del puerto 8000 corre código anterior al 1-nov** (`/v2/obs/queues` → 404; catálogo sin `paper.hooks`, `operation.usage`, `observability.queues`; `data.store` aún con cadencia 60 s → la alerta «sin latido» del almacén es falsa). El vigilante (`operation.watchdog`) lleva 153 reinicios y su último evento (hace ≈22 h) es «el proceso terminó (código 1)»: encaja con una API vieja que retiene el 8000 y el guardia de `servicio_continuo.ps1` («Ya hay un servicio en el puerto 8000», ver T173) que salta el arranque. **T174** resuelve el resto: interruptores de configuración (`switches.py`) → «Pausado» con motivo, estado «En espera» para lo de uso a demanda, emisores nuevos o renombrados, calendario sin falso degradado y síntesis con sus informantes declarados.
- **Archivos:** `v2/eim/observability/{switches,hooks}.py`, `v2/eim/observability/catalog/{model,components_flow,components_agents,components_planned}.py`, `v2/eim/api/{obs,main,setups,arbitrage}.py`, `v2/eim/bots/service.py`, `v2/eim/data/copy_live.py`, `v2/eim/web/src/obs_{types,graph,iso,legend,detail}.ts`, `obs.css`, `v2/tests/observability/test_t174_map.py`, `v2/tests/api/test_obs_api.py`, `PLAN/{T174,STATUS,BACKLOG}.md`.
- **Pruebas:** en la sesión remota (sin duckdb, fastapi, websockets ni ruff instalables): `tests/observability tests/bots tests/suggestions tests/arbitrage tests/copytrading` → 351 pasadas frente a 344 antes, **los mismos 8 fallos y 26 errores de colección, todos por módulos ausentes**; las 7 nuevas pasan. TS: sintaxis comprobada con `node --experimental-strip-types --check` (sin `tsc`). **Falta el gate completo, `ruff` y `npm run build` en el equipo.**
- **Abierto:** BACKLOG T174 (1)–(3). Quedan fuera, por decisión o dependencia: encender testnet/arbitraje (exige la puerta de edge), claves (LLM, YouTube, testnet) que solo pone el usuario, y lo planeado (T46, T65–T70).
- **En curso:** nada.
- **Siguiente paso:** en el equipo: gate → `npm run build` → detener la API vieja del 8000 y relanzar los servicios desde la carpeta principal con `main` al día → `python -m eim.continuity check` → mirar el mapa.

## 2026-11-11 · UI: el Mapa del sistema como tablero en vivo que termina en el bróker simulado
- **Hecho:** a pedido del usuario el encabezado del «Mapa del sistema» pierde el distintivo de modo (lo sigue diciendo la barra superior y el bróker simulado, justo debajo), el texto «indexador al día hace N s», los botones **Trazas y calidad**, **Tarjetas**, **▶ Ver la última vela** y **?** (recorrido guiado). Queda solo el mapa isométrico. Más en vivo: sondeo cada **5 s** (antes 10 s; = cadencia del indexador) y «Último evento hace N s» avanza cada segundo y se pone en rojo si pasan 3 min sin eventos. El detalle de una pieza ya no enlaza a la traza.
- **Flujo:** el panel «Operaciones sugeridas intradía» ya no existe, y el catálogo lo refleja: `paper.broker` declara ahora lo que de verdad usa en cada vela (`paper/generate.py`): opinión conjunta (`synthesis.thesis`), plan (`agent.plan`) y escenarios (`forecast.engine`), además de velas y propuestas. En el mapa aparecen las conexiones Análisis/Proyección/Plan → Ejecución (bróker simulado). `validation.setups_publisher` pasa a «Registro de oportunidades» y `setups_followup` a «Seguimiento de oportunidades» (solo constancia e historial; la API `/v2/setups` y la pestaña Historial no cambian).
- **Archivos:** `v2/eim/web/src/{obs_view,obs_detail}.ts`, `v2/eim/web/src/obs.css`, `v2/eim/observability/catalog/components_flow.py`.
- **Pruebas:** `tests/observability/test_catalog.py` verde salvo dos pruebas que ya fallaban en la sesión remota por falta de `duckdb`; `tsc` sin errores en los archivos tocados (sin dependencias instaladas). Pendiente: gate completo y verlo con datos en vivo en el equipo.
- **Abierto:** las nuevas aristas hacia `paper.broker` saldrán como «declarada y nunca vista» en Desvíos hasta que el bróker emita eventos con esos padres. **En curso:** nada.
- **Siguiente paso:** reiniciar la API (toma el catálogo nuevo) y recompilar la web (`cd v2/eim/web && npm run build`).
## 2026-11-11 · UI: río de decisión sin haces hacia la esfera ni pestañas de filtro
- **Hecho:** a pedido del usuario, en el **Río de decisión** de la mesa principal se quitaron los canales dinámicos (haces con pulsos de luz) que unían cada agente con la esfera central, y de la cabecera las pestañas de filtro por tipo (Todos/Dirección/Riesgo/Derivados/Carril propio/Contexto) y los contadores (compra/neutral/venta/«se contradicen»). Los nodos, su sesgo, confianza y etiquetas, la esfera, los % de subida/bajada y el satélite de arbitraje siguen igual; el río muestra siempre todos los agentes.
- **Archivos:** `v2/eim/web/src/river.ts`. `filterBar`/`loadFilter`/`saveFilter` de `agent_roles.ts` quedan sin uso en el río (no se borraron).
- **Pruebas:** `tsc --noEmit` sin errores nuevos (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.
## 2026-11-11 · UI: el Mapa del sistema se pliega y despliega
- **Hecho:** a pedido del usuario, el título «▾ Mapa del sistema» es un botón: al pulsarlo el mapa se pliega (queda solo el encabezado con «Último evento hace N s» y un resumen por estado en pastillas, p. ej. «✓ 40 · … 34») y al pulsarlo otra vez se despliega. La elección se recuerda entre visitas (`localStorage` `eim.obs.folded`). Plegado no se dibuja el diagrama isométrico; el sondeo sigue para que el resumen esté en vivo. Accesible con teclado (`aria-expanded`).
- **Archivos:** `v2/eim/web/src/obs_view.ts`, `v2/eim/web/src/obs.css`.
- **Pruebas:** `tsc --noEmit` sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · Operación: el icono del escritorio se mantiene al día con main
- **Hecho:** a pedido del usuario, el acceso «EIM» del escritorio y el icono de la bandeja traen solos lo que se fusiona en `main` (p. ej. los PR de Claude). Nuevo `sincronizar_main.ps1`: solo fast-forward; no toca nada con cambios sin confirmar ni ramas con trabajo sin fusionar (pasa a `main` si la rama ya está fusionada); tras avanzar reinicia solo la API si cambió Python de `v2/eim/` (la relanza el vigilante), corre `npm install` si cambió `package-lock.json` y avisa si cambiaron dependencias de Python. `abrir_interfaz.ps1` lo corre antes de abrir (`-SinActualizar` lo salta); `icono_bandeja.ps1` cada 5 min (`-SyncMin`), con opción «Actualizar desde GitHub (main)» y aviso al actualizar o al no poder.
- **Archivos:** nuevo `v2/scripts/sincronizar_main.ps1`; `v2/scripts/{abrir_interfaz,icono_bandeja}.ps1`; `v2/docs/OPERACION.md`.
- **Pruebas:** sin PowerShell en la sesión remota: revisado a mano, sin ejecutar. Sin cambios de Python.
- **Abierto:** probarlo en el equipo (primera vez: `git pull` a mano y reiniciar el icono de la bandeja).
- **Siguiente paso:** ver el globo «EIM actualizado desde GitHub» tras el próximo PR fusionado.

## 2026-11-12 · T174: arreglo del gate (gancho «setups»)
- **Hecho:** el gate completo en el equipo (3 700 pruebas) dio **un solo fallo**, de T174: `tests/api/test_paper_api.py::test_hooks_are_registered_in_order_and_run_outside_the_cycle` fija que el gancho «setups» no tiene componente y que no figura en `ran` en cada pasada. Se vuelve a ese contrato: el gancho se registra sin componente y `tick()` late por su cuenta como `validation.setups_followup` (muestreado a 60 s).
- **Archivos:** `v2/eim/api/{setups,main}.py`.
- **Pruebas:** gate del equipo con salida guardada en `_gate_t174.txt` (fuera del repo): 1 fallo, el de arriba; resto verde. Falta repetirlo tras fusionar (lo hace `actualizar_t174.cmd`).
- **Siguiente paso:** fusionar y correr `actualizar_t174.cmd` (gate → build → reinicio).

## 2026-11-12 · Río de decisión: agentes como sistema solar, sin plataforma
- **Hecho:** a pedido del usuario se quita la plataforma de anillos bajo la esfera y los agentes dejan las columnas: ahora son planetas de un sistema solar alrededor de la esfera central: 5 órbitas a distinta distancia (205–470), cada una con su inclinación y desplazamiento vertical y con su trayectoria tenue dibujada; las cercanas giran más rápido (vuelta de 2,5 a 5,5 min) y cada planeta tiene su tamaño. Los de opinión más decidida (|sesgo| × confianza) van en las órbitas cercanas y los sin datos en las lejanas. En la mitad delantera pasan por delante de la esfera (SVG `rfront` sobre el canvas) y en la trasera por detrás. Fuera del agente solo queda su icono; nombre, sesgo, confianza y demás están dentro, en el detalle que abre al tocarlo. Con el puntero encima o con un detalle abierto la órbita se detiene (fácil de tocar); la fase persiste entre re-renderizados y respeta «reducir movimiento». El nombre aparece al pasar el puntero. El satélite de arbitraje queda fijo abajo a la izquierda con su texto también al pasar el puntero.
- **Archivos:** nuevo `v2/eim/web/src/river_orbit.ts`; `river.ts`, `river_holo.ts` (sin `platform`), `river_arb.ts`, `style.css`; `PLAN/UI_SPEC.md`.
- **Pruebas:** sin `node_modules` en la sesión remota: `tsc` de la cadena del río sin errores propios; verificado con capturas en Chrome sin interfaz (órbitas en movimiento, paso por delante/detrás de la esfera, pausa al pasar el puntero y con detalle abierto, detalle del agente, arbitraje).
- **Abierto:** `npm run build` en el equipo.
- **Siguiente paso:** ver el río en vivo y ajustar órbitas, velocidades o tamaños (`ORBITS` y `SIZES` en `river_orbit.ts`) si hace falta.
## 2026-11-12 · T174 desplegada; latido del vigilante
- **Hecho:** gate completo verde en el equipo (tras #290) y servicios reiniciados con `main @ f675298` (`reiniciar_t174.cmd`: build OK, puerto 8000 libre, `/v2/obs/queues` → 200). Mapa vivo: **86 piezas** → 52 al día, 14 en espera, 8 pausadas por configuración, 7 planeadas, 1 degradada (literature: reglas sin velas suficientes), 2 con «sin datos» de su propio agente (plan: sin plan por R:R; microstructure: sin datos de recolección en las velas recientes), 1 con error (alertas: «protección en estado inconsistente» de dos ideas de 15 m del bróker simulado) y **1 sin datos: el vigilante**, que solo emitía al reiniciar. Arreglo: `Watchdog._watch` late como `operation.watchdog` (muestreado a 60 s).
- **Archivos:** `v2/eim/operation/{watchdog,supervisor}.py`. La central de alertas (`operation.alerts`) tenía el mismo defecto (solo emitía al haber avisos): ahora late con el latido del supervisor (degradado si hay condiciones activas). Verificado en pantalla (Chrome del equipo): la vista Isométrico dibuja «◌ en espera» y «❚❚ pausa» por sala y la leyenda los explica.
- **Abierto:** BACKLOG — revisar la alerta de protección inconsistente del bróker simulado y por qué `agent.microstructure` no ve recolección reciente aunque `data.micro_collector` late.
- **Siguiente paso:** fusionar; el vigilante toma el cambio en el próximo reinicio del servicio.

## 2026-11-12 · Mapa del sistema (Isométrico): piso común, área común y avatares
- **Hecho:** a pedido del usuario, la vista Isométrico pasa a ser una planta de oficinas: todas las salas sobre un mismo piso gris claro (sin suelos de color por sala), con el nombre de cada área pintado en negro en su franja del frente («1. DATOS», «2. ANÁLISIS»…); puestos, muebles, plantas y tableros tomados de 5 ilustraciones SVG que aportó el usuario (`obs_iso_art.ts`, generado con `v2/scripts/iso_art/`); un criterio por sala (paredes pintadas, ventanales); el centro es un área común (salita, descanso, café, rincón verde) colocada solo en huecos que no pisan salas, pistas ni etiquetas; y dos avatares a los costados, SV y JP, cuya cabeza es la esfera «red de nodos» de la interfaz en azul y quieta. Análisis se corre a la izquierda para que se vea su pista hacia Proyección. Colores de estado algo más oscuros para leerse sobre el piso.
- **Archivos:** `v2/eim/web/src/obs_iso{,_props}.ts`, `obs_iso.css`; nuevos `obs_iso_art.ts`, `obs_iso_lounge.ts`, `obs_iso_avatar.ts`; `v2/scripts/iso_art/`.
- **Pruebas:** sin `node_modules` en la sesión remota: `tsc` de los archivos del mapa sin errores propios; verificado con capturas en Chrome sin interfaz con el catálogo real (86 piezas, estados de prueba). Sin cambios de Python.
- **Abierto:** `npm run build` en el equipo y ver el mapa en vivo.
- **Siguiente paso:** ajustar posiciones (`RING` en `obs_iso.ts`) o espacios del área común (`KINDS` en `obs_iso_lounge.ts`) si hace falta.

## 2026-11-16 · T174: el recolector de liquidaciones late en calma
- **Hecho:** en el mapa vivo `data.liq_collector` salía «sin datos» (último latido hace 18 h) mientras seguía guardando en `data/micro/liqs/` (carpeta de la hora en curso escrita al minuto). Causa: solo latía al conectar cada bolsa, y con las tres conexiones estables no volvía a latir; el mismo defecto que el vigilante (#292). Arreglo: `LiqCollector.alive` (la marca de vida de cada 30 s) late también, como mucho una vez por minuto y solo con alguna bolsa conectada; el catálogo pasa su cadencia de 3600 s a 60 s, así una caída se ve en 3 min y no en 3 h.
- **Archivos:** `v2/eim/data/collectors/liq_ws.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/tests/agents/liquidations/test_flow.py`.
- **Pruebas:** `test_marca_de_vida_late_en_el_mapa_sin_reconectar` (late con bolsas conectadas, no late sin ninguna); gate completo por la cola.
- **Abierto:** en `juanpablo-cpu` el supervisor (`eim.operation run`) y los recolectores corren desde el 10-nov 13:09, con código anterior a T174 (la API sí se reinició el 14-nov): el vigilante y este recolector siguen «sin datos» hasta «Parar» + «Arrancar servicio». Con la cadencia nueva, si solo se reinicia la API (p. ej. `sincronizar_main.ps1`) el recolector viejo seguirá «sin datos» igual que hoy.
- **Siguiente paso:** fusionar y reiniciar el servicio cuando convenga a la captura.

## 2026-11-16 · T78 cerrada: la captura HFT cumplió su ventana de 72 h
- **Hecho:** revisión de las tareas que esperaban tiempo de observación. T78 cumple §Aceptación desde el cierre de la hora 2026-11-14T07 UTC (72 h seguidas completas desde la 2026-11-11T08) y lo sostiene: `python -m eim.data.collectors.hft_ops --root data --window` da una ventana de 127 h (2026-11-11T00 → 2026-11-16T06), 126 completas (99,2 %), top-10 100 %, 0 huecos sin detectar, libro útil 99,921 %, `passed: true`; la única hora incompleta (2026-11-11T07) es del exchange. Últimas 72 h: 72/72, 863/863 verificaciones REST, 0 descartes, reinicios ni saltos de reloj. Disco: 1 099 MB/día ⇒ 33,0 GB a 30 d y 49,4 GB a 45 d (426 GB libres). Marcada ☑.
- **Cola:** el trabajo `20261116-013003-copia_externa-3478` llevaba desde las 02:53 UTC esperando 3,8 GB libres (reencolado por T149 mientras exportaba la experiencia, con la copia externa ya publicada) y no dejaba correr nada detrás. Cancelado con permiso del usuario; la experiencia de hoy se exporta en la copia de esta noche. Hallazgo: tras reencolarlo, su plazo de 2 h (`REQUEUE_WAIT_S`) no se cumplió (el ejecutor que lo reencoló murió con la tarea programada y el plazo vivía en su memoria) → BACKLOG T149 (5).
- **Archivos:** `PLAN/STATUS.md`, `PLAN/ESTADO_PROYECTO.md`, `PLAN/BACKLOG.md`, `PLAN/BITACORA.md`.
- **Pruebas:** gate por la cola verde (`20261116-074427-gate-t78-cierre-478c`, rc=0): `ruff` limpio, 3 686 pruebas pasadas y 8 omitidas; 9 pausas por RAM (la API llegó a 8,4 GB comprometidos desde las 07:41 UTC) y una repetición por `--retry-paused`.
- **Abierto:** T128 — la base de líderes sigue creciendo ~53 MB/día en las copias de cada noche (1 264 → 1 528 MB del 11 al 16-nov); su semana termina el 2026-11-17 02:29 UTC. Quedaban para después de T78: ◆ reiniciar los servicios con el código de parada sin elevar, ◆ el reloj adelantado ~835 ms (BACKLOG T138 (3)) y las 3 corridas de T116 con el equipo descargado.
- **Siguiente paso:** cerrar la semana de T128 y diagnosticar qué sigue creciendo; T31 cierra el 2026-11-27.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T176: lectura que sobrevive a la compactación
- **Hecho:** diagnosticado en vivo el atasco del bróker simulado (26 min sin ciclo, 07:44 → 08:10 UTC, API lenta con 0,5–2 GB libres) y el ciclo caído a las 08:04:40 por leer una parte de `micro_hft/trades` que la compactación acababa de sustituir; `read_micro` reintenta con la lista nueva solo en ese caso. Se recuperó solo, sin reiniciar nada.
- **Archivos:** `v2/eim/data/micro.py`, `v2/tests/data/test_micro_feed.py`, `PLAN/T176.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md`.
- **Pruebas:** 16 de microestructura y recolector en verde; gate completo por la cola.
- **Abierto:** BACKLOG T176 (1) la cola no mira al bróker; (2) avisar al usuario de la memoria de `NVIDIA Overlay`.
- **Siguiente paso:** fusionar; entra en el bróker con el próximo reinicio de la API.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T175: auditoría semanal y su herramienta corregida
- **Hecho:** auditoría del 2026-11-16 (n = 410, E[R] −0,110 R, IC −0,179…−0,042; bruto +0,016; costo 0,126 R; Δ desde el 11-nov: +160 operaciones, E[R] +0,021, PnL −878 USDT). Revisada con criterio de experto, la herramienta daba tres lecturas falsas y T175 las corrige: la variante t143 se comparaba sin emparejar (−0,032 → **+0,011 R/op** emparejada, 115 comunes); 4 estrategias iban a ◆ por perder en neto cuando ninguna de las 13 legibles se distingue del azar en bruto (Holm 1,00); y la palanca «15 m caro: vía auto» no comprobaba que la variante lo cerrara (no lo cierra: 0,157 R vividos frente a 0,129 en la sombra tomable).
- **Archivos:** `v2/eim/analytics/audit/{build,kpis,levers}.py`, `v2/tests/analytics/test_audit.py`, `.claude/skills/eim-auditoria/SKILL.md`, `v2/reports/audit/audit_2026-11-16.{md,json}`, `PLAN/T175.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md`.
- **Pruebas:** 14 de la auditoría en verde; gate completo por la cola.
- **◆ abiertas:** puerta de costo por perfil y marco en la variante (T175). Sin disparadores: funding de BTC 3,51 % frente al 4 %.
- **Siguiente paso:** fusionar; la próxima auditoría semanal ya usa la herramienta nueva.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T173 rescatada y cerrada
- **Hecho:** T173 estaba a medias desde el 2026-11-11 en `.claude/worktrees/t148-vigilante-conjunto-cb8831` (10 archivos sin confirmar, sin pruebas y con `attribute()` sin el parámetro que la ventana le pasaba). Se confirmó tal cual, se puso al día con `main` y se terminó: sin red no se relanza, lo que vive dentro de la API no se intenta levantar, un intento se juzga por su efecto, la captura que late sin datos avisa y el corte de red local cuenta como hora nuestra (`red_local`).
- **Medido con datos reales:** reparto de T78 74/23 → 76/21 en 393 horas; 2026-11-06T07, que constaba «sin causa confirmada», fue un corte de DNS de este equipo (07:55:03–07:58:23 UTC).
- **Visto en vivo esta madrugada (no es de T173, va a su tarea):** el bróker simulado estuvo 26 min sin latir dentro de la API (07:44 → 08:10 UTC) con la API viva pero lenta por falta de RAM, y un ciclo falló con `IOException` al abrir una parte de `micro_hft/trades` que la compactación acababa de borrar. El vigilante gastó el intento 1 de 4 sin efecto (`rc=0`), que es exactamente lo que T173 corrige.
- **Archivos:** `v2/eim/operation/fleet_{watch,cause,state,cli,alert}.py`, `v2/eim/data/collectors/hft_{attrib,ops,window}.py`, `v2/tests/operation/test_fleet_{cause,watch}.py`, `v2/docs/RUNBOOK.md` §18.1, `PLAN/T173.md`, `PLAN/STATUS.md`.
- **Pruebas:** 77 de los módulos tocados en verde; gate completo por la cola.
- **Siguiente paso:** fusionar (se despliega sola: la tarea del vigilante corre el código de la carpeta principal cada 5 min).

## 2026-11-16 · T169 cerrada: examen físico de la cantera (sin rendimiento)
- **Hecho:**
  - El plan de muestreo y costo quedó declarado en `PLAN/T169.md` antes de correr: 4 h en toda la historia, 1 h en 16 bloques de 28 días y 15 m en 14 días de esos bloques, con las seis celdas de régimen representadas.
  - La generación de `nat` se hizo sobre una copia del banco (`v2/backups/t169_examen/banco`), por la cola, con un proceso y de forma reanudable: 40 132 contextos en 3,5 h de cálculo, 4 pausas por RAM, sin reencolar y con un pico de 135 MB.
  - Resultado: de 32 prospectos con historia, **16 descartados** por razones mecánicas y **16 siguen**, 4 de ellos sin opción a primer equipo. 19 cambian de banda por su tenencia.
  - Hallazgos para T170, detallados en `PLAN/notas/T169_examen_fisico.md`:
    - 4 reglas no pueden cumplirse por cómo emite su agente: las dos de Elliott (etiqueta posicional), `estructura_ruptura` (convicción 47–50 frente a un mínimo de 60) y `tec_acuerdo_marcos` (no existe un marco de 1 d a 1 h).
    - `regimen_tramo_estable` es gemelo de `regimen_tramo`.
    - 5 descartes dependen de la reasignación de banda: `atr_ladder` en 1 h da scalping y `rule_flip` en 4 h no da semanal.
- **Archivos:**
  - `v2/eim/nursery/exam/{plan,gen,physical,verdict,checks,report}.py` y `v2/scripts/t169_examen.py`.
  - `v2/tests/nursery/test_exam_*.py`.
  - `v2/reports/t169_examen_fisico.{md,json}`.
  - `PLAN/T169.md`, `PLAN/notas/T169_examen_fisico.md`, `PLAN/STATUS.md`, `PLAN/BACKLOG.md`, `PLAN/ESTADO_PROYECTO.md`.
- **Pruebas:**
  - Comprobaciones: identidad del subconjunto de agentes 9/9 y no anticipación 0 diferencias en 18 cortes (162 contextos).
  - Una prueba falla si el informe muestra R neto, acierto o PF, y otra si el código del examen lee resultados del motor.
  - Gate por la cola (`20261116-192326-gate-t169-dbee`, rc=0, 1 236 s, sin pausas): `ruff` limpio, 3 765 pruebas pasadas y 8 omitidas, tras fusionar `origin/main`.
- **Abierto:** BACKLOG T169 (1)–(5): rediseñar o retirar las 4 reglas imposibles y el gemelo, decidir las bandas, acelerar la generación si se amplía la muestra, y darle historia a `deriv_funding_contrario` con un modo que funcione solo con funding.
- **Siguiente paso:** ◆ T170, pre-registro `cantera_v1`, con las decisiones de la nota de T169.

## 2026-11-16 · T170: pre-registro `cantera_v1` aprobado y escalafón de la cantera
- **Hecho:**
  - ◆ del usuario, en una sola pregunta:
    - se rediseñan `estructura_ruptura` (sin filtro de convicción) y `tec_acuerdo_marcos` (1 h y 4 h);
    - las dos de Elliott, de baja;
    - los gemelos de `regime` cuentan como dos;
    - manda la banda medida;
    - familia propia con m = los que entran + 7.
  - Re-examen de las dos rediseñadas con la ficha de T169 y los contextos guardados (10 s por la cola): las dos siguen (`v2/reports/t170_reexamen.md`).
  - Calibración por la cola (3,8 min, `v2/reports/t170_calibracion.json`):
    - topes de drawdown de 13–21 %;
    - 0,011 promesas falsas esperadas bajo la nula global, P(≥ 1) = 1,0 %;
    - potencia con +0,25 R: 60 % a 250 operaciones y 90 % a 400.
  - Pre-registro completo aprobado por el usuario y confirmado en el commit `a9cefd6`, antes de cualquier operación: entran 29, caen 14, m = 36 y techo 50.
- **Archivos:**
  - `v2/eim/validation/prereg/prereg_cantera_v1.json` (huella en `v2/eim/nursery/prereg.py`).
  - `v2/eim/nursery/{ladder,ladder_rules,ladder_stats,ladder_final,ladder_io,evalue,themes,calibrate}.py`.
  - La cantera solo corre los 29 con su huella (`desk.py`, `api/paper_variant.py`), y el alta queda en `nursery_prereg` (`store.py`).
  - Reglas y expedientes de `structure` y `technical`.
  - `v2/scripts/t170_{prereg,prereg_text,reexamen}.py`.
  - `PLAN/notas/T170_cantera_v1.md`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md` y `PLAN/BACKLOG.md`.
- **Pruebas:**
  - `v2/tests/nursery/test_{ladder,ladder_final,ladder_desk,prereg_cantera}.py`.
  - Control al azar en 1 000 semillas: llega a promesa el 2,8 %, por debajo del α = 0,10.
  - Consistencia, ventaja grande, hermano simple, una baja que sigue contando, no anticipación, inactividad sin los días de puerta cerrada, drawdown, StepM e inmutabilidad.
  - Gate completo por la cola.
- **Abierto:** BACKLOG T170 (1)–(5): Elliott 2.0, la huella que no firma los ayudantes de una regla, congelar en el panel las cuentas dadas de baja, el anexo de reentradas y el estado de los descartados en los expedientes.
- **En pausa:** la sesión de T169 avisó de que el usuario quiere que prospectos nuevos (T177) reemplacen a los descartados y entren en v1. PR #301 pasa a borrador, no se fusiona ni se enciende, y la familia queda como parámetro del constructor. Quedan 14 descartados, porque las dos rediseñadas entran. Hay que decidir si son 14 o 16 reemplazos.
- **Siguiente paso:** con la lista de T177, rehacer la calibración por la cola, volver a fijar la huella, pasar el gate, pedir la aprobación de la lista final y luego fusionar, encender `EIM_NURSERY=1` y anotar el alta.
## 2026-11-17 · T177 cerrada: 50 obras nuevas y 16 reemplazos de los descartados de T169
- **Hecho:**
  - Protocolo fijado antes de buscar (`PLAN/T177.md`).
  - 50 obras nuevas en la biblioteca digital, sin repetir las 115 de T151. Las 165 pasan `verify` y se leyó el resumen de cada una. 21 de las 50 objetan o condicionan su idea.
  - 16 reemplazos formulados con lo aprendido en T169: la banda medida, que la regla pueda cumplirse, que el filtro filtre, el costo en 15 m, parámetros de canon, el hermano simple y variables que el agente ya calcula.
  - `regime` excluido: la sonda por la cola dio 1,1, 4,6 y 5,3 pasos a tendencia al mes en 4 h, 1 h y 15 m.
    - Plaza base → `elliott`, el agente con más respaldo bibliográfico entre los que tienen hueco.
    - Segunda plaza → `bots_contrario` (◆ del usuario).
  - Duplicados con T170 (`estructura_ruptura` y `tec_acuerdo_marcos`): el usuario eligió las versiones de T177, y T170 revirtió las suyas.
  - Examen físico con el código y los umbrales de T169, por la cola, sobre la copia del banco: 14 de 15 siguen.
    - `elliott_tendencia_dow` cae con 4,7 al mes y su plaza va a la reserva.
    - Comprobaciones limpias: no anticipación 0/108, identidad 6/6, sin gemelos.
- **Archivos:**
  - `v2/eim/library/digital/{seed,catalog,cards}.json`.
  - `v2/eim/nursery/rules/*.py` (reglas nuevas, sin tocar las de los supervivientes) y `v2/eim/nursery/dossiers/*.json` (los descartados en `discarded` con su huella).
  - `v2/scripts/t177_examen.py` y `t169_examen.py` (`--task`, `--notes` y salto de los marcos sin agentes).
  - `v2/reports/t177_examen_fisico.{md,json}`.
  - `PLAN/notas/T177_bibliografia_prospectos.md`.
- **Pruebas:** `v2/tests/nursery/test_rules_t177.py`; `test_catalog_data` admite 165 obras. Gate completo por la cola.
- **Abierto:** BACKLOG T177 (1)–(5). Lo principal: la banda semanal no se alcanza con las plantillas vigentes, y `regime` 2.0.
- **Siguiente paso:** T170 trae esta rama, recalibra por la cola con la familia de 42, rehace el pre-registro con el informe y los temas de T177, y pide la aprobación del usuario antes de encender.

## 2026-11-17 · T170: pre-registro `cantera_v1` reconstruido con la familia final de T177
- **Hecho:**
  - El usuario eligió las versiones de T177 frente a los rediseños en su sitio, y se revirtieron (`a6f187e`).
  - Se trajo `claude/t177-reemplazos` (`f3e3bdf`, merge `d099d7c`).
  - El constructor lee los descartes de los expedientes (clave `discarded`) y el examen y los temas de T177.
  - Se recalibró por la cola con los 42 y 8 plazas de reserva: topes de drawdown de 9,6–20,9 %, y 0,0068 promesas falsas esperadas, P(≥ 1) = 0,7 %.
  - El pre-registro quedó en `40a60b7`: 42 entran, 17 descartes, m = 50 y `not_before` 2026-11-17T02:00Z.
- **Pruebas:** las del pre-registro, el escalafón, los expedientes y las reglas de T177 pasan. 9 pruebas de T168/T169 aún esperan 43 prospectos y a `regime`, y fallan igual en la rama de T177: se lo dije a esa sesión para que las corrija allí.
- **Siguiente paso:** traer el arreglo de esas pruebas, pasar el gate completo por la cola, pedir la aprobación de la lista final de 42 y, con ella, fusionar, encender `EIM_NURSERY=1` y anotar el alta.

## 2026-11-17 · T170 cerrada: la cantera opera hacia adelante
- **Hecho:**
  - El usuario aprobó la lista final de 42 y dio permiso para fusionar y encender esta noche.
  - A petición suya, para liberar RAM durante los gates, de 02:39 a 03:24 UTC el servicio de líderes estuvo parado y la tarea «EIM - vigilante del conjunto», deshabilitada. La captura HFT y la de liquidaciones siguieron.
  - Gate final por la cola (`gate-t170-final-56e7`): rc 0, 1 296 s y sin pausas. El de T177 (`gate-t177-8a85`) salió también rc 0.
  - PR #301 fusionado (`c135f52`), que lleva dentro T177: GitHub da #302 por fusionado.
  - La carpeta principal se trajo con `sincronizar_main.ps1 -SinReiniciar` y se fijó `EIM_NURSERY=1` como variable de usuario.
  - Reinicio sin `-Todo`: parada a las 03:24:15 y `servicio_continuo.ps1 -ConWeb` a las 03:24:37 UTC; líderes volvió con él. La tarea del vigilante se habilitó a las 03:25:46.
  - **Alta de `cantera_v1`: 2026-11-17 03:25:17 UTC** (`nursery_prereg` en `data/paper_cantera.duckdb`).
  - `GET /v2/nursery`: activada, sin bloqueo, huella `eef151926036`, m = 50, 42 en guardería y 17 controles.
  - `GET /v2/paper` dio 503 durante el primer ciclo y 200 desde las 03:27:09. Quedaban 3,6 GB libres.
- **Revisiones del escalafón:** días 30, 61, 91, 121, 152 y 182 desde el alta. La primera es el 2026-12-17; la fecha límite, el 2027-05-18.
- **Siguiente paso:** T171 (panel «Cantera»). T172, el informe mensual, tras la primera revisión.

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T128 cerrada, T178 abierta
- **Hecho:** leída la semana de medición de la base de líderes con los manifiestos de las copias diarias (filas por tabla y copia en caliente, sin espacio libre). La poda de los rechazados bajó el crecimiento de ≈ +90 a ≈ +53 MB/día (1 264 → 1 582 MB de datos del 11 al 17-nov), pero la base sigue creciendo en línea recta. Lo que crece: `leader_recon` (+41 300 filas/día, comprobaciones rutinarias, todas correctas), detalle de aprobados y `watch` (`leader_follow` +38 600, `leader_fills` +29 400) y fotos de posiciones (+10 600). ◆ del usuario: cerrar T128 con ese criterio cumplido en parte y abrir T178 para lo que falta.
- **Archivos:** `PLAN/STATUS.md`, `PLAN/T178.md`, `PLAN/00_MASTER.md`, `PLAN/ESTADO_PROYECTO.md`, `.claude/skills/eim-auditoria/SKILL.md` (hito de T128).
- **Pruebas:** las del plan y la documentación (`tests/plan`, `tests/docs`, `tests/repo`, `tests/architecture`); sin cambios de código.
- **Siguiente paso:** T178 (retención de reconciliaciones correctas y fotos de posiciones; ◆ sobre el detalle de aprobados).

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T179: puerta de costo por perfil y marco
- **Hecho:** ◆ de T175 aprobada por el usuario. Al medir, la sombra resultó subestimar lo que paga el libro en 15 m (agresivo 0,132 frente a 0,185 R; moderado 0,106 frente a 0,136): emparejadas idea a idea, mismo stop y misma entrada, pero el libro sale por la escalera como tomador y con más deslizamiento. La puerta de la variante ahora juzga cada perfil con la sombra que él aceptaría calibrada con su libro, y cerrar solo bloquea posiciones nuevas (tramos guardados en disco). Hoy cerraría solo agresivo@15m. Comprobado de paso que la cantera no frena al bróker: mediana del latido 34 s frente a 33 s antes, p90 59 frente a 61.
- **Archivos:** `v2/eim/paper/{tf_calib,tf_gate_profile,desk_gate}.py` (nuevos), `desk.py`, `params.py`, `t143_config.py`, `variant.py`; `v2/tests/paper/test_tf_gate_profile.py`, `test_variant.py`; `PLAN/T179.md`, `STATUS.md`, `00_MASTER.md`.
- **Pruebas:** `tests/paper` entero en verde; gate completo por la cola.
- **Siguiente paso:** fusionar y reiniciar la API cuando el usuario lo autorice (aloja T31); al cerrar T31, leer el efecto en la comparación emparejada.

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T180: pre-registro del carry de BTC
- **Hecho:** ◆ del usuario («dejarlo listo»). Medido con el banco de T131 y velas diarias públicas de spot: P&L diario del carry +1,95 pb (σ 3,07, autocorrelación +0,36); bloques de 30 días +59,2 pb (σ 53,9). Aritmética de costos: a VIP 0 y 3× el carry solo bate el 4 % sobre el capital con funding ≥ 6,6 % anual, así que el disparador del 4 % avisa pero no garantiza. Regla, unidad, criterios y potencia congelados en `PLAN/T180.md`; la auditoría remite allí cuando salte. Funding 12 m 3,49 % y subiendo (3 m 6,02 %).
- **Archivos:** `PLAN/T180.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md` (T145 (3)), `v2/eim/analytics/audit/levers.py` (texto de la acción).
- **Pruebas:** `tests/analytics/test_audit.py`.
- **Siguiente paso:** cuando salte el disparador, ◆ del usuario para arrancar la medición hacia adelante en papel.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · T181 (universo de perpetuos) y pre-registro de T164
- **Hecho:** abierta la vía multiactivo transversal solo de análisis (◆ del usuario, 2026-11-17). T181 descarga despacio el funding y las velas diarias de los 659 perpetuos USDT (`eim/data/perp_universe.py`, 3 s entre llamadas por el límite de funding compartido con el bróker). El pre-registro de T164 quedó congelado antes de mirar ningún retorno, con familia propia (◆ del usuario). Su puerta de potencia, aplicada antes de calcular nada: con la regla de la casa (Sharpe = mitad del publicado), carry y momentum por separado piden 9,7 y 10,4 años frente a ≈ 5,8 de historia, así que no se miden; la combinada cabría en 5,1 años (◆ abierta).
- **Archivos:** `v2/eim/data/perp_universe.py`, `v2/tests/data/test_perp_universe.py`, `PLAN/T181.md`, `PLAN/notas/T164_preregistro.md`, `PLAN/T164.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`.
- **Pruebas:** `tests/data/test_perp_universe.py` (4, sin red).
- **En curso:** la descarga de T181 (≈ 2,6 h).
- **Siguiente paso:** ◆ sobre la combinada; con el universo bajado, la historia disponible por la regla de §1 (sin retornos).


## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · traspaso a otra cuenta en la portátil de Santivego
- **Hecho:** a pedido del usuario, todo queda listo para que otra cuenta siga desde `LAPTOP-I6PF9OVP`: ramas subidas (ninguna con commits solo locales), PR #305 abierto con la integración del día y §0 de `ESTADO_PROYECTO.md` reescrito como punto de entrada (git, ◆ de la sesión, lo que queda en orden, cómo medir T164 y cómo correr el gate en trozos, lo que vive solo en `juanpablo-cpu`).
- **Abierto:** el gate en trozos del #305, la descarga de T181 y la medición única de T164.
- **Siguiente paso:** el de §0, punto 1.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · T164 medida: NO PASA
- **Hecho:** T181 bajó la historia completa (659 perpetuos, 2,70 M liquidaciones de funding, 641 828 velas diarias, 1 error). La medición de T164 corrió una vez con el pre-registro congelado. La puerta de potencia pasó (5,69 años evaluables frente a 5,1) y la combinada **no pasa** (t Newey-West 0,81, p 0,21), neutral al mercado. Informativo: carry solo Sharpe +0,77, momentum +0,24. El informe se regeneró una vez para corregir la beta, que mezclaba unidades; la prueba y el resultado no cambiaron (declarado en el informe).
- **Archivos:** `v2/reports/t164_transversal.{md,json}`, `v2/eim/analytics/transversal{,_report}.py` (beta en retorno), `PLAN/STATUS.md` (T164 y T181 ☑), `PLAN/BACKLOG.md` (T164).
- **Lectura:** con estas reglas y esta historia no hay ventaja transversal demostrada. La pista del carry solo necesita otro pre-registro hacia adelante y los retirados recuperados.


## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · atasco por memoria y primera prueba real de T173
- **Hecho:** con 340–420 MB libres (API 2,4–3,3 GB, sesiones de Claude 2,5 GB, Chrome 1 GB), el ciclo de operación dejó de latir de 03:38 a 03:54 UTC y el bróker de T31 apenas completó un ciclo entre 03:45 y 04:27. El vigilante del conjunto con T173 hizo lo previsto: con la API caída lanzó un intento (03:49, «recuperado» a las 03:54) y, con la API viva y el bróker parado, registró `conjunto_dentro_de_otro` (03:59), sin gastar intentos y con el aviso crítico del remedio. El vigilante propio de la API la relanzó a las 04:08:29 (`proceso_reiniciado`, 909 s sin latido) y el bróker volvió a las 04:27. El usuario autorizó reiniciar la API si seguía parada; no hizo falta. Para no sumar carga se cancelaron los trozos 2–5 del gate del #305 (el 1 pasó).
- **Lección para la cuenta siguiente:** en `juanpablo-cpu` el gate solo cabe con margen de RAM; si no lo hay, correrlo en la portátil (ESTADO §0, punto 2).

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · apagado del equipo, copia completa y gate verde del #305
- **Hecho:** el equipo se apagó de forma ordenada a las 07:15 UTC (evento 1074, desde el menú de inicio) y arrancó a las 12:50: ≈ 5,6 h sin servicios. El vigilante levantó el conjunto y el bróker de T31 volvió a las 13:07. La copia diaria del 18-nov salió sin `leaders.duckdb` (el servicio de líderes no atendió la instantánea con 340 MB libres), así que, con permiso del usuario, se hizo una completa por la cola: `eim_20261118-130754`, íntegra y verificada (6 957 159 filas de líderes, 3 185 MB, ciclo retenido 8 s). Con el margen del arranque pasaron los trozos 2–5 del gate del #305: ruff limpio y 3 821 pasadas, 8 omitidas, 0 fallos.
- **Siguiente paso:** con el sí del usuario, fusionar el #305, traer `main` a la carpeta principal y reiniciar la API para que entre T179.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · #305 fusionado, API reiniciada y corrección de T179
- **Hecho:** con el sí del usuario se fusionó el #305 (`0a73a48`) y se reinició la API a las 13:45:44 UTC (hija de uvicorn detenida, el vigilante la relanzó en 30 s y el bróker volvió en otros 30). T179 se desplegó y cerró agresivo@15m, como se esperaba, y también agresivo@4h, que no se esperaba: el factor en cociente de 4 h salió ×2,12 porque el funding cobrado abarata la gemela. La calibración pasa a ser aditiva (libro − gemela); con los datos del momento cierra solo agresivo@15m (0,173 R).
- **Archivos:** `v2/eim/paper/{tf_calib,tf_gate_profile,desk_gate}.py`, `v2/tests/paper/test_tf_gate_profile.py`, `PLAN/T179.md`, `PLAN/STATUS.md`.
- **Pruebas:** las de la puerta y la variante en verde; gate completo por la cola.
- **Siguiente paso:** con el sí del usuario, fusionar y reiniciar la API otra vez.


## 2026-11-18 · sesión «Mapa a todo el ancho» · arreglo de UI del Mapa del sistema
- **Hecho:** en la vista «Isométrico» el mapa vuelve a ocupar todo el ancho. El plegado del título (commit `8d1d7cb`) metió `.obs-body` dentro de `.obs-fold-body` y los selectores `[data-view="iso"] > .obs-body` dejaron de aplicar: reaparecía la columna lateral de 340 px vacía. Selectores pasados a descendiente y quitado el tope de alto del SVG (`max-height: calc(100vh - 110px)`), que lo dejaba centrado con bandas a los lados; ahora llena el ancho y, en pantallas bajas, se baja con la rueda.
- **Archivos:** `v2/eim/web/src/obs_iso.css`.
- **Pruebas:** solo CSS; comprobado con captura en Chrome sin interfaz sobre la estructura de `obs_view.ts` (sin `node_modules` en la sesión en la nube, falta mirarlo en el panel real).
- **Siguiente paso:** fusionar con el sí del usuario y recargar el panel.


## 2026-11-18 · sesión «Ocultar alcance del bróker» · la franja de auditoría sale de la vista principal
- **Hecho:** a pedido del usuario, la franja bajo la cabecera del Bróker simulado (instantánea, tramo, techo, «La vista NO abarca todo el historial» con los huecos frente al libro fijo y el resumen del universo oficial) ya no se pinta. Sus datos siguen en el backend: scope ya iba en cada instantánea (T118) y ahora también ccounting (universo oficial T144), en paper_view_snapshot, para control, proyección y análisis. Se consultan en GET /v2/paper, /v2/paper/snapshot/{id}, /v2/paper/snapshots y /v2/paper/accounting.
- **Archivos:** 2/eim/web/src/{paper_template,paper_view}.ts, 2/eim/paper/snapshot.py, 2/tests/paper/test_auditable.py, PLAN/UI_SPEC.md.
- **Pruebas:** nueva 	est_la_instantanea_guarda_alcance_y_universo_oficial_aunque_el_panel_no_los_pinte; ruff, 	ests/paper/test_auditable.py, 	ests/api y 
pm run build en el equipo del usuario.
- **Abierto:** la API toma el cambio del backend al reiniciarse (
einiciar_t174.cmd); hasta entonces las instantáneas nuevas siguen sin ccounting (la franja ya no se ve tras el build).
- **Siguiente paso:** ninguno obligatorio; si se quiere ver la franja otra vez, scopeHtml/universeHtml siguen en paper_audit.ts/paper_universe.ts.

## 2026-11-18 · sesión «Mapa solo isométrico» · fuera los botones Mapa / Isométrico
- **Hecho:** a pedido del usuario, el encabezado del Mapa del sistema ya no muestra los botones «Mapa» e «Isométrico»: el mapa se ve solo en isométrico. En `obs_view.ts` se retiró el selector de vista (`MapView`, `setView` y las ramas de la vista de tarjetas que ya no se alcanzaban); `data-view="iso"` se fija al montar para que la leyenda y el detalle sigan flotando dentro del diagrama. CSS de `.obs-panes`/`.obs-views` retirado.
- **Archivos:** `v2/eim/web/src/{obs_view.ts,obs.css,obs_iso.css,obs_trace.css}`, `PLAN/UI_SPEC.md`.
- **Pruebas:** `tsc --noEmit` sin errores nuevos (en la nube faltan `node_modules`; el único error es la dependencia ausente). Falta `npm run build` y mirarlo en el panel del equipo.
- **Abierto:** `routeHtml`/`stageSvg` siguen en `obs_graph.ts` sin uso desde el mapa (se pueden retirar aparte).
- **Siguiente paso:** fusionar, `npm run build` y recargar el panel.
# Bitácora de sesiones

Una entrada por sesión de trabajo, **añadida al final** (git une las entradas de varios equipos
sin conflicto: `merge=union` en `.gitattributes`). `python -m eim.continuity check` muestra la
más reciente por fecha y su siguiente paso. Formato:

```
## AAAA-MM-DD HH:MM UTC · <identidad del equipo> · <tarea>
- **Hecho:** …
- **Archivos:** …
- **Pruebas:** … → resultado
- **Abierto:** …
- **En curso:** …
- **Siguiente paso:** …
```

## 2026-10-30 04:00 UTC · laptop-i6pf9ovp-fce8d9 · T125 continuidad entre equipos
- **Hecho:** auditoría de dónde vive cada dato (`v2/docs/ALMACENAMIENTO.md`); copia completa nueva
  y verificada `eim_20261030-030349` (1 000 MB, 4 bases, 6,18 M filas) y la más antigua apartada en
  `v2/backups/archivo/`; parches de los worktrees con cambios ajenos + memoria de Claude guardados en
  `v2/backups/proteccion_T125_20261030-0310/`; `eim.continuity` (`check`, `publish`, `offsite`);
  arranque seguro de `eim.operation run`; tarea diaria de copia externa (scripts).
- **Archivos:** `v2/eim/continuity/*`, `v2/eim/operation/__main__.py`, `v2/eim/data/share_git.py`,
  `v2/scripts/{copia_externa,instalar_copia_externa,servicio_continuo}.ps1`, `v2/tests/continuity/*`,
  `v2/docs/{CONTINUIDAD,ALMACENAMIENTO}.md`, `PLAN/{ESTADO_PROYECTO,BITACORA,T125}.md`, `CLAUDE.md`.
- **Pruebas:** `tests/continuity` (28) + share + copias + operación → 127 verdes; `check` real contra
  la carpeta viva → CON AVISOS (copia externa aún no publicada, cambios sin confirmar de otras
  sesiones); ida y vuelta LOCAL de la copia real (1 000 MB → 326 MB en 2 partes en 64 s; descarga +
  verificación 37 s; `restore` en carpeta limpia) → filas idénticas en las 4 bases (6,18 M); clon
  limpio en otra carpeta: sin datos → NO SINCRONIZADO y `eim.operation run` sale con 3 sin crear
  bases; con los datos restaurados → CON AVISOS, sin bloqueos. Gate: ruff OK, 2 425 pruebas
  pasadas y 7 omitidas en 13 min (servicios en marcha).
- **Abierto:** la subida real a GitHub (copia externa + experiencia) la bloqueó el control de
  permisos de la sesión: la ejecuta el usuario; equipo de Juan Pablo sin verificar.
- **En curso:** T31, T45, T78, T104, T116, T117, T125.
- **Siguiente paso:** el usuario ejecuta `v2\scripts\copia_externa.ps1` en la portátil; fusionar el PR de T125, actualizar la carpeta principal e instalar la tarea diaria; en `juanpablo-cpu`, `docs/CONTINUIDAD.md` §2 y §3 A.

## 2026-10-30 14:05 UTC · laptop-i6pf9ovp-fce8d9 · T125 primera publicación real
- **Hecho:** `publish` contra la carpeta viva (con el modo de permisos con aprobación; el automático
  de Claude la bloqueaba): copia externa `eim_20261030-030349` en la versión `eim-copias` de
  `Santivego/eim-shared-data` (326 MB en 2 partes + extras) y experiencia `20261030T030349Z` en
  `machine/laptop-i6pf9ovp-fce8d9`, en 334 s. PR #171 fusionado. T125 → ☑.
- **Archivos:** `PLAN/{STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/status.js`.
- **Pruebas:** `offsite list` → completa, 6 183 230 filas; `offsite pull` en una carpeta vacía (36 s,
  partes + zip + copia verificados) + `backup restore` → filas por tabla idénticas a la copia
  original en las 4 bases; extras con los 3 parches, la memoria de Claude y `data/`; `check` en la
  carpeta viva → copia externa OK (CON AVISOS solo por cambios sin confirmar de otras sesiones).
- **Desplegado (14:50 UTC, con permiso):** `git merge --ff-only origin/main` en la carpeta
  principal (sin reiniciar servicios) e `instalar_copia_externa.ps1` → tarea «EIM - copia externa
  diaria» (20:30 hora local); probada con `Start-ScheduledTask` → salida 0 en 54 s (copia ya en
  GitHub, no la vuelve a subir). El registro salía con los acentos rotos (la consola oculta usa
  ibm850): `copia_externa.ps1` fija ahora la salida de la consola a UTF-8 (llega con el PR #172).
- **Abierto:** `juanpablo-cpu` sin verificar.
- **En curso:** T31, T45, T78, T104, T116, T117, T119.
- **Siguiente paso:** fusionar el PR #172 y `--ff-only` en la carpeta principal; en `juanpablo-cpu`,
  `docs/CONTINUIDAD.md` §2 y §3 A.

## 2026-10-30 23:40 UTC · juanpablo-cpu · T125/T117 llegada del equipo, simulacro e importación
- **Hecho:** diagnóstico de `DESKTOP-93R810K`. El clon está en `C:\Users\jo\Desktop\JP\TRADINGBOT`, con `main` 19 commits atrasado y nada sin subir: las ramas locales `t106`/`t107` ya están en `origin/main`, y solo quedan sin seguir `.claude/settings.local.json` y el informe propio `v2/reports/operation/semana_2026-W43.*`. Es el **caso A** (historial propio). El modo automático de T61 apuntaba al repo viejo `jupavego/eim-shared-data` (ramas `machine/juanpablo` y `machine/juanpablo-cpu`). No hay `D:/eim-bots`. Corrían el recolector de microestructura, la captura HFT y Vite; la API, la operación y los líderes estaban parados (último latido de la operación: 2026-10-29 16:31 UTC). La tarea «EIM - servicio continuo (broker simulado)» arrancaba al iniciar sesión.
  - Respaldo en `%USERPROFILE%\EIM_respaldos\20261030-175903`. `-SoloRespaldo` se paró en su verificación (la captura HFT escribe en `micro_hft`, BACKLOG T125 (1)); los mismos pasos, completados a mano, dan 346 archivos y 432 642 449 B idénticos sin `micro_hft`, y el bundle de ramas verificado. Copia del sistema: `eim_20261030-230202` **íntegra**.
  - `git pull --ff-only` (`ebf3900` → `f44cae5`). Locks sin cambios: el simulacro de pip no instala nada, `pip check` y `npm ls` salen bien y se reinstaló el paquete editable; `npm ci` no se ejecutó porque Vite estaba en marcha.
  - Con permiso del usuario: tarea de inicio **desactivada**, `data/share_repo` apartado a `share_repo.jupavego-20261030` (BACKLOG T125 (2)), `share setup --git-url https://github.com/Santivego/eim-shared-data.git --machine juanpablo-cpu`, `export` → rama `machine/juanpablo-cpu` en Santivego (`0105753`, `20261030T231112Z`, 29 s) y `import` en simulacro (100 s).
  - Con el visto bueno del usuario al simulacro: `import --apply --from laptop-i6pf9ovp-fce8d9` con los servicios parados, sobre la misma foto (`730dce4`), en 124 s. Salieron las mismas cifras. Copia previa en `backups/pre-import_20261030T232551Z-juanpablo-cpu`; veredictos recalculados (208 intentos).
- **Archivos:** `PLAN/{BITACORA,ESTADO_PROYECTO,BACKLOG}.md`.
- **Pruebas:**
  - `backup verify` → 4 bases, 561 909 filas (reports 116 631, paper 18 716, leaders 232 639, obs 193 923).
  - `eim.continuity check` → **CON AVISOS**: 2 archivos sin confirmar y sin copia externa propia; datos, copias, código (`main @ f44cae5`) y seguridad OK.
  - `git ls-remote` de Santivego antes del export: solo `machine/laptop-i6pf9ovp-fce8d9` (identidad libre). Después: más `machine/juanpablo-cpu`. La rama del repo viejo no cambió (`a54bc4f`).
  - Simulacro desde `laptop-i6pf9ovp-fce8d9` `20261030T030349Z` (nuevas / ya estaban / conflicto / incompat.): reports 12 517 / 589 / 1 242 / 0 · sim_trades 41 / 3 / 1 / 0 · paper_ctx 35 499 / 8 / 3 449 / 0 · val_versions 0 / 191 / 0 / 0 · val_windows 104 / 87 / 0 / 0 · leaders 15 / 0 / 0 / 0 · leader_fills 2 807 174 · leader_funding 35 772 · leader_leverage 4 · leader_positions 35 444 · leader_follow 2 129 264 · leader_recon 87 924 · leader_gaps 16 623 · copy_journal 33 992 (líderes: todo nuevas). **Total: 5 194 373 nuevas, 878 ya estaban, 4 692 en conflicto, 0 incompatibles.** Las bases y los WAL no cambiaron (mismos bytes y fechas).
  - Gate: ruff OK; 2 425 pruebas pasadas, 7 omitidas y 0 fallidas en 13,4 min, con el recolector y la captura HFT en marcha.
  - Tras aplicar, cada tabla importada creció exactamente en sus «nuevas»: líderes +5 146 212, paper_ctx +35 499, reports +12 517, val_windows +104, sim_trades +41. `share_conflicts` sumó +1 243 (reports) y +3 449 (paper). El recálculo añadió 104 `val_verdicts`, 486 filas de `paper_ledger` y 1 `paper_view_snapshot`. `backup verify` de `eim_20261030-232849` → **íntegra**, 10 955 952 filas (reports 142 992, paper 93 965, leaders 10 525 072, obs 193 923). `leaders.duckdb` pasó de 88 MB a 1,27 GB.
  - Arranque (con permiso, 23:35 UTC). Modo automático **apagado** antes, como en la portátil: `share_config.json` apartado, y `GET /v2/share/status` → `enabled: false`. `servicio_continuo.ps1 -ConWeb` lanzado por WMI. API sana en 8 s (`SIMULADO`, «operando», 19 agentes). El primer ciclo del bróker falló al leer una hora de microestructura que la operación compactaba en ese instante (`micro_compactada`, 23:37:43); el reintento se puso al día con ~31 h de velas en ~17 min, y el cierre de las 00:00 UTC se analizó solo (15m/1h/4h, sin error). Operación: 23 ciclos, 0 fallos. Líderes: 17/17 listos y tablero fresco. Arbitraje: escaneo cada ~11 s. Microestructura y HFT con latido (`dropped` 0). Proyección con 3 escenarios. Operaciones sugeridas: «sin validadas» (89 en observación, 15 rechazadas; puerta T49). La interfaz se dibuja «EN VIVO»; vista del bróker: 38 914 velas (1 105 en vivo) y 270 operaciones, 77 % ganadas. Tras abrir la interfaz se resolvieron los avisos «sin latido» de precio en vivo y difusor. Siguen degradados por datos, como antes del reinicio: liquidaciones (cobertura 54 %), microestructura (huecos de secuencia), VWAP mensual parcial y literatura. Hoja de ruta viva republicada (`build_roadmap.py`: 125 tareas, 79 hechas).
- **Abierto:** la importación manual no anota `data/share/state_*.json` (BACKLOG T125 (5)); con el modo automático apagado no hace falta. Revisar `share_conflicts` fila a fila (nota T117 §6.6). Este equipo no tiene copia externa ni Freqtrade.
- **En curso:** T31 (portátil; aquí corre una operación en papel propia), T45, T78, T104, T116, T117, T119.
- **Siguiente paso:** la portátil hace su simulacro sobre `machine/juanpablo-cpu`; decidir si `juanpablo-cpu` opera a diario (reactivar la tarea de inicio e instalar `instalar_copia_externa.ps1`, que también publica su experiencia).

## 2026-10-31 07:18 UTC · juanpablo-cpu · T31/T78/T116/T117/T119 tareas en curso desde este equipo
- **Hecho:** por decisión del usuario, las tareas que estaban en curso en la portátil siguen desde aquí.
  - **Operación diaria:** la tarea «EIM - servicio continuo (broker simulado)» está reactivada (al iniciar sesión) y se instaló «EIM - copia externa diaria» (20:30 hora local, ~01:30 UTC). La primera copia externa, a mano, es `eim_20261030-232849` (581 MB en 3 partes). La exportación de la experiencia falló con HTTP 408 al subir 243 MB, y el reintento dijo «PUBLICADO» sin subir nada (BACKLOG T125 (6)). Se subió a mano con `http.postBuffer` grande → `machine/juanpablo-cpu` = `87a7426`.
  - **T31:** corrida propia de este equipo desde el 2026-10-30 23:35 UTC hasta el 2026-11-27. La de la portátil sigue en paralelo.
  - **T117:** desde aquí se comprobó la idempotencia y se hizo el simulacro en sentido portátil. La unión es conmutativa.
  - **T119 ☑:** la API y la CLI dan la misma puntuación.
  - **Copias de `leaders.duckdb`:** las copias en caliente `eim_20261031-000042` y `-002221` salieron **sin `leaders.duckdb`**: la instantánea del servicio de líderes se quedó sin memoria con el tope de 1 GB y una base de 1,27 GB. Con permiso: `EIM_DUCKDB_MEMORY=2GB` (variable de usuario) y reinicio solo del servicio de líderes. La API, la operación, el bróker y los recolectores siguieron en marcha y `/v2/health` respondió `ok` todo el rato. Resultado: `eim_20261031-005644` completa (BACKLOG T125 (7)).
  - **T78:** contraste con la QC de la portátil (viaja en su copia externa `eim_20261030-030349`). Aquí rinde mejor; lo que le resta horas es la carga local. Ventana de 72 h: del 2026-10-31T08 al 2026-11-03T07 UTC (72 horas completas: de las 08:00 UTC del 31-oct a las 08:00 UTC del 3-nov), abierta tras los gates de T116 y la copia externa repetida.
  - **T116:** las 3 corridas «con Ollama real» que quedaban pendientes, con `qwen3:4b` generando sin parar y los servicios en marcha. **No salen verdes**, pero todos los fallos son de pruebas con plazo de tiempo o latidos.
  - **Copia diaria del 2026-10-31:** la tarea de las 01:36 UTC falló por la carga de T116: TLS con GitHub agotado, `git ls-remote` a 300 s y `git rev-parse` a 60 s (BACKLOG T125 (8)). La copia local de ese día quedó verificada. Repetida a mano a las 07:09 UTC (la misma copia diaria aprobada): `eim_20261031-005644` subida (589 MB en 3 partes, con líderes) y experiencia `20261031T005644Z` publicada, `machine/juanpablo-cpu` = `35cc71e` (comprobado con `git ls-remote`). Su *bundle* de ramas solo locales falló por una ruta relativa (BACKLOG T125 (9)).
  - **Suspensión:** a petición del usuario se comprobó que no detiene los procesos. Plan «Alto rendimiento»: suspender e hibernar «Nunca», con corriente y con batería; 0 suspensiones, reanudaciones o reinicios en las 24 h previas. Windows Update sin reinicio pendiente (horas activas 8–17 hora local). La app de Claude mantiene el equipo despierto mientras trabaja. No se cambió ningún ajuste del sistema.
- **Archivos:** `PLAN/{BITACORA,STATUS,ESTADO_PROYECTO,BACKLOG}.md` y la hoja de ruta regenerada.
- **Pruebas:**
  - T117, idempotencia: la misma foto sobre la copia posterior da 0 nuevas en las 14 tablas. Sentido portátil (copia `eim_20261030-030349` y exportación `20261030T232849Z`): 217 084 nuevas, 5 195 251 ya estaban (= lo aplicado aquí), los mismos 4 692 conflictos y 0 incompatibles.
  - T119: API viva (`GET /v2/bots/scorecard`, corte 00:00 UTC, `vigente`) frente a la CLI sobre la copia en caliente `eim_20261031-002221` (corte 00:15 UTC). Mismos 24 intentos de Holm (id, veredicto, n, p bruto, p Holm, retirado, control), mismos estados por bot y mismo resumen (11 informan, 0 votan).
  - Copia `eim_20261031-005644`: `backup verify` → **íntegra**, 1 565 MB, líderes 10 589 988 filas. La instantánea de líderes tardó 410 s con el equipo cargado.
  - T78: antes de la ventana, 19 de 32 horas completas (59 %). En las 11 horas en que capturaban los dos equipos (28-oct 23 UTC a 30-oct 01 UTC), la portátil completó 0 (24–122 silencios por hora) y este equipo 6 de las 9 que llevaba capturando. Las 2 horas que fallan en ambos (28-oct 23 y 29-oct 23 UTC, con desconexiones) son eventos de Binance.
  - T116: 3 corridas de 00:32 a 03:38 UTC con 324 generaciones de Ollama. `ruff` limpio en las 3. `pytest`: 2, 1 y 10 fallos, en 63,8, 36,2 y 85,8 min (las de la portátil, 11–20 min). Fallan `test_emit` (sobrecarga del ciclo, las 3; dos procesos), `test_obs_api` (100k eventos), `test_hft_risk` (p99), 3 de `test_service_heartbeats` y 3 de `test_paper_api`. Los 11 casos pasan aislados en 63 s con los servicios en marcha.
- **Abierto:** BACKLOG T125 (6)–(9). T116: decidir si el gate debe aguantar Ollama generando (margen de las pruebas con plazo). T117: revisar `share_conflicts` fila a fila. La copia externa diaria (~01:30 UTC) cae dentro de la ventana de T78. Conviene pausar Windows Update durante la ventana: lo hace el usuario.
- **En curso:** T31 (aquí y en la portátil), T45, T78 (ventana del 2026-10-31T08 al 2026-11-03T07 UTC (72 horas completas: de las 08:00 UTC del 31-oct a las 08:00 UTC del 3-nov), abierta tras los gates de T116 y la copia externa repetida), T104, T116, T117.
- **Siguiente paso:** al cerrar la ventana de T78, leer `data/micro_hft/qc/symbol=BTCUSDT/summary.json` y anotar la aceptación en `STATUS.md`. Después, T104 (corte de red provocado y línea base de 7 días) y T116 con el equipo descargado (◆ permiso para parar servicios).

## 2026-10-31 07:45 UTC · juanpablo-cpu · T62 motores locales (auditoría y banco)
- **Hecho:** T62 de ☐ a ◐, en la rama `claude/t62-motores-locales` (worktree aparte: en la carpeta principal trabajaba la sesión de T116).
  - Auditoría en 5 grupos paralelos, solo lectura (nada instalado ni ejecutado de terceros): captación+ASR, escenas/OCR/VLM, motores, LLM+embeddings y marcos. Licencia de código y de pesos por tamaño concreto, SHA/digest a fijar, red/telemetría, pickle/código remoto e instalación en Windows → `PLAN/notas/T62_auditoria.md`: 14 alertas, veredictos por eslabón, lista aprobada **propuesta** y detalle con evidencia enlazada.
  - Verificado aquí: el `qwen3:4b` instalado es la variante *Thinking* (su plantilla abre `<think>` siempre); `ollama serve` reescribió `~/.ollama/cache/model-recommendations.json` sin la app abierta, y en el código v0.40.11 `OLLAMA_NO_CLOUD` corta esa consulta.
  - Banco `v2/scripts/localai_bench.py` + `localai_bench_{sys,score,llm,engines,frames,vision,audio,report}.py`: LLM (velocidad, memoria, 10 transcripciones es/en con afirmaciones esperadas, dos con texto dirigido al modelo), Ollama frente a `llama-server` con el mismo GGUF (lanzado en 127.0.0.1 con `--offline --no-webui --api-key`), GPU (`num_gpu=0` frente a automático), Pydantic AI frente a la validación propia, escenas sobre un video con cortes conocidos, OCR y VLM sobre 36 fotogramas sintéticos con cifras conocidas (es/en, claro/oscuro, 480p JPEG), ASR (factor de tiempo real y WER contra referencia corregida, un proceso por modelo) y embeddings; presupuesto derivado que separa lo medido de lo supuesto. Sin red salvo 127.0.0.1; nunca descarga.
  - Postura ante YouTube propuesta (`v2/docs/SEGURIDAD.md`), reglas de seguridad de motores locales, instalación mínima (`v2/docs/OPERACION.md` §7 y variables en §2) y extras `[video]`/`[localai]` con versiones exactas (`v2/pyproject.toml`).
- **Medido** (`v2/reports/localai/bench_juanpablo-cpu.md`, servicios de EIM en marcha: API 1,8 GB, líderes 0,9 GB, recolectores 0,2 GB; 5,0 GB libres de 16): el filtro de escenas de ffmpeg halla el 20 % de los cortes con umbral 0,3 y el 43 % con 0,05, sin falsos positivos (0,3 s por minuto de video). **No se pudo medir nada con Ollama:** vive en `Z:` (`\DESKTOP-TVD562Q\USB`), que cayó hacia las 07:00 UTC; el servidor sigue respondiendo, pero una petición de 1 token quedó colgada 150 s sin runner.
- **Archivos:** `PLAN/notas/T62_auditoria.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `v2/scripts/localai_bench*.py`, `v2/scripts/localai_data/claims_cases.json`, `v2/tests/localai/`, `v2/reports/localai/bench_juanpablo-cpu.{json,md}`, `v2/docs/{SEGURIDAD,OPERACION}.md`, `v2/pyproject.toml`.
- **Pruebas:** `tests/localai/test_bench.py` (8: lectura de cifras es/en, WER, normalización, puntuación de afirmaciones con niveles inventados, datos válidos, presupuesto parcial y vacío, fotogramas deterministas, informe con secciones a medias). Gate: ruff OK; 2 433 pasadas, 7 omitidas, 0 fallidas en 12,1 min con los servicios en marcha.
- **Abierto:** ◆ el usuario decide la lista (motores, licencias de pesos) y la postura ante YouTube; permiso para instalar en disco local (`EIM_LOCALAI_DIR`; este equipo no tiene E:) y bajar pesos (≈ 9 GB en total con Ollama); muestras de audio es/en con 3 min corregidos a mano. Nada commiteado.
- **En curso:** T31 (portátil), T45, T62, T78, T104, T116, T117, T119.
- **Siguiente paso:** con el visto bueno, instalar según `OPERACION.md` §7 y correr las tres órdenes de verificación aquí y en la portátil (equipo de referencia); con eso, completar el presupuesto y cerrar T62.

## 2026-10-31 15:00 UTC · juanpablo-cpu · T62 instalación y banco completo
- **Hecho:** el usuario aprobó la lista y la instalación («Sí, instala»); T62 sigue ◐ (rama `claude/t62-motores-locales`).
  - Instalado en `C:\eim-localai` (12 GB; este equipo no tiene E:) según `v2/docs/OPERACION.md` §7: Ollama v0.40.11 (zip con SHA-256 `bda4a493…` = `sha256sum.txt`; firmado por Ollama Inc.), llama.cpp b12018 CPU (`205755a9…` = *digest* de la release; sin firma), Tesseract 5.5.3 extraído con 7-Zip sin ejecutar el instalador (`bee9e343…`) + `eng/spa/osd` de `tessdata_best@e12c65a9` (SHA de blob comprobado); modelos `qwen3:4b-instruct` `0edcdef34593`, `qwen3-vl:2b-instruct-q4_K_M` `afc393e3572c`, `qwen3-embedding:0.6b` `ac6da0dfba84` (= auditoría); faster-whisper small `536b0662…` y turbo `0a363e91…` por revisión; entorno aparte con `[video,localai,library]`, `pip check` y `pip-audit` limpios.
  - El Ollama nuevo corrió en 127.0.0.1:**11435** solo durante el banco (lanzado a mano, `OLLAMA_NO_CLOUD=1`: «Ollama cloud disabled: true»; parado al terminar); el de `Z:` sigue ocupando el 11434 y `EIM_OLLAMA_EXE` apunta a él (sin tocar: ◆).
  - Banco corregido al medir: el prompt tok/s de Ollama salía ×13 inflado (reusa el prompt de su caché y cuenta igual sus tokens) → prefijo único por repetición; el presupuesto tomaba el OCR más rápido y no el que lee → por recall; VLM con subconjunto, lado máximo y corte por RAM libre < 1,5 GB; una sección que falla queda anotada y no tumba la corrida; faster-whisper desde la carpeta con revisión fijada; `av==18.1.0` (PyAV 19 rompe faster-whisper 1.2.1, SYSTRAN/faster-whisper#1589); Pydantic AI 2.x usa `retries`.
- **Medido** (`v2/reports/localai/bench_juanpablo-cpu.md`, con API 1,7 GB, líderes 1,1 GB y recolectores en marcha): `qwen3:4b-instruct` JSON 100 %, precisión 79 %, recall 85 %, 0 niveles inventados, 13 s/caso, prompt ≈ 45 tok/s, generación ≈ 8 tok/s, pico 4,5 GB · Ollama ≈ llama.cpp (8,1 ↔ 7,4 tok/s; 3,4 ↔ 2,6 GB) · GPU ×0,93 · Pydantic AI = validación propia (no se adopta) · RapidOCR 99 % de cifras a 1,5 s (Tesseract 57 %) · escenas ffmpeg 20–43 %, PySceneDetect 20 % · VLM 2B: aciertos altos pero 66 s/fotograma y 8,8 GB (dejó el equipo sin memoria dos veces; se cortó a mano y después con el corte automático) · faster-whisper small ×0,15–0,18 del tiempo real, turbo ×0,52–0,60 (audio sintético con el TTS de Windows sobre los casos del banco: el WER de 19–23 % no vale como calidad) · embeddings 36 s/100 textos · presupuesto ≈ 95 videos de 20 min por noche sin VLM (39 con VLM).
- **Visto al instalar:** el runner que lanza Ollama es un `llama-server` en un puerto efímero de 127.0.0.1 sin clave y con CORS `*` (alerta 10 ampliada, `docs/SEGURIDAD.md`).
- **Archivos:** `PLAN/notas/T62_auditoria.md` (alertas 9, 10, 14 y 15 nueva; tabla de lo medido), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `v2/scripts/localai_bench{,_audio,_engines,_llm,_report,_score,_vision}.py`, `v2/tests/localai/test_bench.py`, `v2/reports/localai/bench_juanpablo-cpu.{json,md}`, `v2/docs/{OPERACION,SEGURIDAD}.md`, `v2/pyproject.toml`.
- **Pruebas:** `tests/localai/test_bench.py` 9 (nueva: sección rota anotada e informe que la muestra; presupuesto sin VLM). Gate: ruff OK (`eim tests scripts`); 2 434 pasadas, 7 omitidas, 0 fallidas en 12,9 min, con los servicios de EIM en marcha.
- **Abierto:** ◆ postura ante YouTube; banco en el equipo de referencia (7,9 GB); muestras de audio reales con 3 min corregidos a mano; ◆ pasar el Ollama del sistema a `C:\eim-localai` (parar el de `Z:`, variables de usuario, puerto 11434). Nada commiteado.
- **En curso:** T31 (portátil), T45, T62, T78, T104, T116, T117, T119.
- **Siguiente paso:** correr las órdenes de `OPERACION.md` §7 en la portátil; con eso y la postura ante YouTube, cerrar T62 y empezar T63.

## 2026-11-01 21:40 UTC · juanpablo-cpu · T126 director de recursos (fase 1)
- **Hecho:** a pedido del usuario, diagnóstico de por qué fallan las corridas de días en este equipo (i5-6400, 4 núcleos, 16 GB) y fase 1 del arreglo en la rama `claude/t126-director-fase1`, **sin desplegar** (los servicios en marcha no se tocaron).
  - **Diagnóstico** (detalle en `PLAN/T126.md`):
    - La ventana de 72 h de T78 se perdió el 31-oct a las 13–14 UTC, cuando el equipo se saturó con la prueba de un modelo de visión de T62.
    - A las 21:46 UTC hubo un apagado forzado: botón de encendido durante una suspensión, con el inicio rápido activo.
    - Después, ~23 h sin servicios: las tareas del EIM solo arrancan al iniciar sesión.
    - La tarea programada dejaba los 26 procesos del EIM en BELOW_NORMAL, captura incluida, por debajo de cualquier programa abierto.
    - 34 alertas falsas de latido al día.
    - Restos de pruebas de juegos (NVIDIA Overlay, FrameView SDK) a decisión del usuario.
  - **Prioridades por nivel** (`eim/operation/priority.py`): captura en vivo en ABOVE_NORMAL, API, líderes y vigilantes en BELOW_NORMAL, mantenimiento, gate, copias y Ollama en IDLE. Se activa solo con `EIM_PRIORITY=on` (lo fija `servicio_continuo.ps1`). Para trabajos a mano: `python -m eim.operation.priority run batch -- <orden>`.
  - **Cadencias reales en el catálogo:** almacén de velas 3600 s y bróker 300 s.
  - **Arranque al encender:** `instalar_inicio_automatico.ps1 -AlEncender` registra una tarea S4U, sin necesidad de iniciar sesión. El lanzador ya no duplica nada con dos arranques a la vez.
  - **T78 por racha:** `hft_ops --streak` y `t78_streak` en el resumen. La mejor racha real es de 9 h (31-oct 04–12 UTC).
- **Archivos:**
  - `v2/eim/operation/priority.py` y los 9 puntos de arranque (`api/main.py`, `collectors/{binance_ws,hft_ws,liq_ws,supervise,hft_supervise}.py`, `leaders/cli.py`, `operation/__main__.py`).
  - `v2/eim/data/collectors/hft_ops.py` y `v2/eim/observability/catalog/components_flow.py`.
  - `v2/scripts/{servicio_continuo,instalar_inicio_automatico}.ps1`.
  - `v2/tests/{operation/test_priority,data/test_hft_streak}.py` y `v2/tests/observability/test_obs_alerts.py`.
  - `v2/docs/OPERACION.md`, `CLAUDE.md`, `PLAN/{T126,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md` y la hoja de ruta.
- **Pruebas:** gate con la herramienta nueva (`priority run batch`, el intérprete real en IDLE, comprobado en vivo) y los servicios en marcha: ruff limpio; 2 436 pasadas, 7 omitidas y 0 fallidas en 12 min 39 s. Pruebas nuevas: niveles en subprocesos (la captura sube, el mantenimiento baja y se restaura, la API queda en BELOW_NORMAL, `run` deja a los hijos en IDLE), todo papel declarado con nivel, racha de T78 (5) y las dos alertas sin saltar a su ritmo normal. Los dos scripts se analizan sin errores, y la detección del vigilante de la API y de Vite encuentra los procesos reales. Racha calculada sobre los JSON de QC de la carpeta viva (solo lectura): 57 horas auditadas, la mejor de 9 h.
- **Abierto:** ◆ desplegar (reiniciar los servicios con el código nuevo) y registrar la tarea al encender desde una consola de administrador. Ajustes de Windows del usuario: inicio rápido, botón de encendido y, opcionalmente, exclusión de `v2\data` en Defender. Fases 2–3 en BACKLOG T126.
- **En curso:** T31, T45, T78 (sin ventana fija: por racha), T104, T116, T117, T126.
- **Siguiente paso:** con permiso del usuario, fusionar el PR, `git merge --ff-only origin/main` en la carpeta principal, reiniciar los servicios por la tarea y comprobar las clases de prioridad. Después, dejar correr la captura y leer `hft_ops --streak` hasta las 72 h.

## 2026-11-01 21:40 UTC · juanpablo-cpu · T126 despliegue de la fase 1
- **Hecho:** con permiso del usuario se desplegó la fase 1.
  - PR #175 fusionado (`efda32c`) y `git merge --ff-only origin/main` en la carpeta principal.
  - A las 21:34 UTC se detuvieron los 4 vigilantes y luego sus 5 servicios: 18 procesos con su lanzador, ninguno quedó vivo.
  - Se relanzó todo con `Start-ScheduledTask` de la tarea de inicio de sesión (resultado 0). Vite, la hoja de ruta, el icono y «equipo despierto» siguieron en marcha y el script no los duplicó.
- **Archivos:** `PLAN/{BITACORA,STATUS,ESTADO_PROYECTO,BACKLOG}.md`.
- **Pruebas:**
  - Prioridades medidas en los procesos reales: `binance_ws`, `hft_ws` y `liq_ws` en **AboveNormal**; la API, `leaders run`, los vigilantes y `eim.operation run` en **BelowNormal**. Antes estaban los 18 en BelowNormal.
  - La API respondió `ok` en SIMULADO, «operando», con 19 agentes, a los 12 s; 4 ciclos sin error y 0 reinicios.
  - A los 4 min: latidos de líderes 11 s y bróker 51 s, sin error. Captura HFT sincronizada, 0 mensajes perdidos, 0 silencios y 1/1 verificación del libro igual a Binance.
  - Un solo Vite, una sola hoja de ruta y un solo vigilante de la API.
  - Alertas al arrancar: «Precio en vivo» y «Difusor» sin latido, que salen en cada arranque hasta que se abre la interfaz, y «Protección en estado inconsistente: agresivo BTCUSDT», el diario de T110 que se repite en cada arranque desde el 31-oct. Ninguna la causa T126.
- **Abierto:** ◆ registrar `instalar_inicio_automatico.ps1 -AlEncender` desde una consola de administrador. Ajustes de Windows del usuario. Fases 2–3 en BACKLOG T126. La hora 21 UTC del 1-nov saldrá incompleta por el reinicio.
- **En curso:** T31, T45, T78 (por racha desde las 22 UTC del 1-nov), T104, T116, T117, T126.
- **Siguiente paso:** leer `python -m eim.data.collectors.hft_ops --root data --streak` a diario; T78 se cumple en cuanto la racha llegue a 72 h, como pronto el 2026-11-04 22 UTC.

## 2026-11-01 21:55 UTC · juanpablo-cpu · T126 tarea al encender
- **Hecho:** el usuario registró «EIM - servicio continuo al encender» desde una consola de administrador. Comprobado: estado `Ready`, S4U con el usuario `jo`, nivel limitado, disparo al arrancar con 2 min de retraso y la acción de `servicio_continuo.ps1 -ConWeb`. La tarea de inicio de sesión se conserva.
- **Pruebas:** `Start-ScheduledTask` con los servicios en marcha. Salió con código 0 en ~3 s: 23 procesos del EIM antes y 23 después, ninguno nuevo y ninguno parado. El registro operativo del Programador está desactivado (lo normal en Windows 10), así que no hay más rastro de la ejecución.
- **Abierto:** el arranque desde cero sin sesión iniciada solo se verá en el próximo reinicio real. Si Vite no levanta (PATH de `npm` en S4U), la interfaz llega al iniciar sesión. Los ajustes de Windows siguen pendientes del usuario.
- **Siguiente paso:** tras el próximo reinicio, comprobar que los servicios arrancaron antes de iniciar sesión (`proceso_lanzado` en `data/operation/logs/op-*.jsonl` unos 2 min después del arranque).

## 2026-11-01 22:00 UTC · juanpablo-cpu · T126 ajustes de Windows
- **Hecho:** el usuario hizo los ajustes de Windows (Claude no cambia ajustes del sistema; solo los comprobó). Desactivó el inicio rápido: `HiberbootEnabled` 0, leído del registro. Excluyó `C:\Users\jo\Desktop\JP\TRADINGBOT\v2\data` del análisis de Defender, comprobado en su captura de Seguridad de Windows. El botón de encendido sigue en «Apagar» (`PBUTTONACTION` 3), que sin inicio rápido es un apagado completo.
- **Causa del 31-oct confirmada:** con el botón en «Apagar» y el inicio rápido activo, pulsarlo inicia una hibernación del núcleo. Por eso el evento 41 marca `SleepInProgress=1`: esa transición se colgó y la segunda pulsación cortó la corriente.
- **Archivos:** `PLAN/{ESTADO_PROYECTO,T126,BITACORA}.md`.
- **Abierto:** ver el primer reinicio real (servicios ~2 min tras encender, sin iniciar sesión). Restos de juegos en NVIDIA App a decisión del usuario.
- **Siguiente paso:** seguir la racha de T78 con `hft_ops --streak`.

## 2026-11-01 22:15 UTC · juanpablo-cpu · T126 en la hoja de ruta
- **Hecho:** a pedido del usuario, el director de recursos entra en la hoja de ruta con su avance. Nueva fase 21 «Capacidad del equipo y procesos largos» con T126 (fase 1, ☑), T127 (fase 2: registro de consumo y cola de trabajos pesados con pausa, reanudación y puntos de control) y T128 (fase 3: un recolector por fuente, retención de líderes, ganchos fuera de la API, menos ruido; ◆ qué historial de líderes se conserva y qué restos se borran). Los ítems de la línea T126 del BACKLOG quedan repartidos entre las dos.
- **Archivos:** `PLAN/{T126,T127,T128,STATUS,00_MASTER,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`.
- **Pruebas:** `build_roadmap.py` sin tareas huérfanas (128 tareas, 81 hechas); hoja de ruta viva comprobada en el navegador.
- **Siguiente paso:** T127 y T128 están «Listas»; empezar por T127, antes comprobando el primer reinicio real.

## 2026-11-01 22:45 UTC · juanpablo-cpu · T126 prueba del reinicio y del arranque desde la sesión 0
- **Hecho:**
  - **Reinicio real a pedido del usuario** (arranque a las 22:08:34 UTC). Windows inició sesión solo a los 8 s (inicio de sesión automático tras un reinicio voluntario), así que actuó la tarea de inicio de sesión: vigilante a las 22:09:57 y API a las 22:10:46. La tarea al encender, a las 22:10:10, esperó el cerrojo y no lanzó nada (salida 0). Al arrancar se disparó también la copia externa diaria, que el 31-oct no llegó a correr: `eim_20261101-221145` publicada (622 MB, salida 0, 733 s).
  - **Arranque en frío desde la sesión 0**, simulado con permiso del usuario. Se detuvieron los 25 procesos (servicios, Vite y «equipo despierto») a las 22:25:03 UTC y se lanzó a mano la tarea al encender. En 19 s escuchaban la API y Vite (salida 0), y luego quedaron API `ok`, líderes, captura HFT sincronizada (1/1 verificación) e identidad `juanpablo-cpu`, sin errores en los registros. Todo en la sesión 0, con la prioridad base correcta: 3 procesos en AboveNormal (los recolectores) y 17 en BelowNormal.
  - **Hallazgo:** desde la sesión del usuario no se puede leer la línea de órdenes, la prioridad ni la hora de inicio de los procesos de la sesión 0 (sí la prioridad base por WMI, los puertos y los cerrojos). `servicio_continuo.ps1` detectaba los servicios por la línea de órdenes, así que al iniciar sesión después de un arranque en frío habría lanzado otro recolector de liquidaciones (sin cerrojo: dos escritores) y otro «equipo despierto». El resto lo frenaban sus cerrojos o los puertos, pero tocando sus registros abiertos.
  - **Arreglo:** cerrojo de instancia en `liq_ws` y en `eim.operation run`, cerrojo global en `mantener_despierto.ps1`, y `Ocupado` en el lanzador, que consulta el cerrojo de cada servicio (visible desde cualquier sesión) antes de lanzarlo. Si el cerrojo global del lanzador no se puede abrir, espera 30 s.
- **Archivos:** `v2/eim/data/collectors/liq_ws.py`, `v2/eim/operation/__main__.py`, `v2/scripts/{servicio_continuo,mantener_despierto}.ps1`, `v2/tests/operation/test_instance_locks.py`, `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`.
- **Pruebas:** la comprobación `Ocupado` contra los cerrojos reales de la sesión 0 da ocupados los 5 que existían y libre un archivo de prueba. 3 pruebas nuevas (vigilante duplicado, liquidaciones duplicadas, y `Ocupado` de PowerShell frente a `instance_lock` de Python) más las relacionadas: 31 pasadas. Los dos scripts se analizan sin errores. Gate en Idle con los servicios en marcha: ruff limpio; 2 439 pasadas, 7 omitidas y 0 fallidas en 14 min 12 s.
- **Abierto:** ◆ desplegar (reiniciar los servicios; hoy corren en la sesión 0 con el código anterior, sin el cerrojo de liquidaciones: no cerrar ni abrir sesión hasta desplegar). La racha de T78 cuenta desde las 23 UTC del 1-nov.
- **Siguiente paso:** fusionar, desplegar y comprobar que una ejecución de la tarea de inicio de sesión con todo en marcha no lanza nada.

## 2026-11-02 02:55 UTC · juanpablo-cpu · T126 despliegue de los cerrojos de instancia (PR #180)
- **Hecho:**
  - Fusionado el PR #180 (`d23d030`) con permiso del usuario, y main actualizada en la carpeta principal.
  - **Detener los servicios de la sesión 0:** desde la sesión del usuario, sin elevar, `Stop-Process` dio «Acceso denegado» en los 25 procesos y no se detuvo ninguno. El usuario ejecutó, en un PowerShell de administrador, un script de un solo uso: detiene los procesos del usuario en la sesión 0 (vigilantes antes que sus hijos), relanza con la tarea al encender y espera a la API.
  - **Relanzado** a las 02:48:07 UTC en la sesión 0: 25 procesos, 3 recolectores en AboveNormal y el resto en BelowNormal; los 5 cerrojos (vigilantes de la API, líderes, microestructura y HFT, y liquidaciones) tomados, y los de la API y las liquidaciones solo existen con el código nuevo. API `ok` (19 agentes, SIMULADO, operando), interfaz y hoja de ruta escuchando.
  - **Prueba sin duplicados:** la tarea de inicio de sesión, lanzada con todo en marcha, terminó en 8 s (salida 0) con los mismos 26 procesos y sin reabrir ningún registro. El lanzador, ejecutado a mano, da «ya corre: no se lanza otro» en cada servicio; el segundo «equipo despierto» sale por su cerrojo global.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`, `v2/docs/OPERACION.md`.
- **Pruebas:** las del PR #180 (gate verde: 2 439 pasadas, 7 omitidas) y las comprobaciones de arriba.
- **Abierto:**
  - **Parar los servicios de la sesión 0 sin elevar:** «Parar servicio» del icono no los alcanza (entregable 5 de T127).
  - Avisos tras el arranque, ninguno del despliegue: dos «sin latido» transitorios (precio en vivo y difusor de la API) y la alerta de protección inconsistente de BTCUSDT, que sale en cada arranque desde el 31-oct.
  - El lanzador avisa de que Ollama no está instalado (`Z:\Ollama`, la unidad Z: no existe): el agente de contexto queda «sin datos».
  - **Racha de T78:** iba en 3 h (23 a 01 UTC); el corte de ~1 min deja incompleta la hora de las 02, así que cuenta de nuevo desde las 03 UTC del 2-nov y se cumple como pronto el 5-nov a las 03 UTC.
- **Siguiente paso:** dejar correr la captura; revisar la racha con `hft_ops --streak`.

## 2026-11-02 03:25 UTC · juanpablo-cpu · T127 registro de consumo (entregable 1)
- **Hecho:**
  - `eim/operation/usage_win.py` lee con `ctypes`, en una llamada de ~4 ms, todos los procesos del equipo (`NtQuerySystemInformation`): padre, sesión, prioridad base, CPU acumulada y RAM privada, sin abrir ninguno. Así se miden también los servicios de la sesión 0. También lee la CPU del equipo, la memoria y los dueños de los puertos.
  - `eim/operation/usage.py` toma una muestra cada 30 s y la escribe en `data/usage/AAAA-MM-DD.jsonl` (~1,7 KB por muestra; los días cerrados se comprimen; 30 días). Cada parte del EIM sale con su papel por su archivo de observabilidad (`obs/spool/<papel>.<día>.<pid>.jsonl`, válido si es posterior al nacimiento del proceso) o por su puerto; los lanzadores del venv (< 4 MB confirmados) y los vigilantes salen por parentesco. Fuera de `data/operation`, porque la copia diaria copia esa carpeta entera mientras retiene el ciclo.
  - `eim/operation/usage_summary.py` resume cada día (CPU media/p95/máx., RAM libre mínima, horas saturadas, gasto por papel y por programa) y lo cruza con las horas incompletas de la captura HFT. Resultado: cuáles coincidieron con el equipo saturado y cuáles no tienen registro. Nueva sección «Consumo del equipo» en el informe semanal.
  - Lo lanza `servicio_continuo.ps1` (cerrojo `data/usage/usage.lock`, nivel `service`); componente `operation.usage` en el catálogo.
  - **Primera medida (03:10 UTC):** equipo al 22 %; el EIM, 14,4 %. De eso, el recolector viejo de microestructura (`collector`, T23) se lleva **11,4 %** del equipo, frente a 1,2 % de la captura HFT y 1,6 % de la API (dato para T128.1).
- **Archivos:** `v2/eim/operation/{usage,usage_win,usage_summary,priority,report,weekly,supervisor}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/scripts/servicio_continuo.ps1`, `v2/tests/operation/test_usage.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 9 nuevas: atribución sin línea de órdenes, PID reutilizado, CPU como parte del equipo, archivo diario, compresión y poda, resumen cruzado con QC, informe, cerrojo y lectura real de Windows. Además, bucle real de 9 s sobre una carpeta temporal (4 muestras, segunda instancia rechazada con salida 4, coste propio 0,1 % del equipo). Gate verde: 2 448 pasadas, 7 omitidas, 0 fallidas (14 min 41 s en Idle, de 03:18 a 03:33 UTC, con los servicios en marcha: su QC de la hora 03 dirá si estorbó a la captura).
- **Abierto:** desplegarlo no reinicia nada (es un proceso nuevo): basta con lanzar la tarea de inicio de sesión, que solo arranca lo que falta. La sección del informe semanal llega con el próximo reinicio de la API. Siguen pendientes los entregables 2–5 de T127.
- **Siguiente paso:** con permiso, desplegar el registro y, después, la cola de trabajos pesados (entregable 2).

## 2026-11-02 04:10 UTC · juanpablo-cpu · T127 cola de trabajos pesados (entregable 2) y despliegue del registro de consumo
- **Hecho:**
  - **Despliegue del registro de consumo** (PR #182, con permiso del usuario): fusionado y lanzado a las 03:38 UTC con la tarea de inicio de sesión. Esa tarea solo arrancó el muestreador (dos procesos, sesión 1, BelowNormal), sin tocar nada más. Escribe en `data/usage/` cada 30 s con los 11 papeles reconocidos; sus registros de errores están vacíos.
  - **El gate en Idle no estorba a la captura:** el del PR #182 (03:18–03:33 UTC) no dejó ni un hueco ni un descarte en la captura HFT; la cola llegó como mucho a 645 mensajes. El QC de la hora 03 lo confirma: completa, libro usable 100 %, sin huecos, 12/12 verificaciones, con el gate y el despliegue del registro dentro.
  - **Corrección:** la hora 02 UTC del 2-nov salió completa en el QC. El corte del despliegue del PR #180 duró menos de 36 s, dentro del 99 % de cobertura por hora (`qc.COVERAGE_MIN`). La entrada de las 02:55 decía que la rompía. La racha de T78 sigue desde las 23 UTC del 1-nov (5 h con la hora 03) y se cumple como pronto al cerrar la hora 22 UTC del 4-nov.
  - **Cola de trabajos pesados:** `python -m eim.operation.jobs submit --name N -- <orden>` (`eim/operation/jobs{,_store,_proc}.py`). Un ejecutor (cerrojo `data/jobs/runner.lock`) corre un trabajo a la vez: lo hace quien encola si no hay otro, y el siguiente que espera toma el relevo si aquel muere. Se admite con RAM libre ≥ 2 GB, CPU ≤ 80 % y la captura sin presión. Se pausa con todo su árbol (`NtSuspendProcess` sobre cada proceso de un objeto de Windows) si la cola de la captura pasa de 1 000, la escritura se atrasa más de 200, hay huecos o descartes nuevos, la captura se reinicia o la RAM libre baja de 1 GB. Se reanuda tras 90 s sin presión, o a los 15 min si la presión no viene de él. El objeto mata el trabajo si el ejecutor muere (`KILL_ON_JOB_CLOSE`), así que nada queda congelado ni huérfano. Arranca en IDLE, suspendido hasta entrar en el objeto. Registro en `data/jobs/log/`, salida en `data/jobs/out/`, 14 días.
- **Archivos:** `v2/eim/operation/{jobs,jobs_store,jobs_proc}.py`, `v2/tests/operation/test_jobs.py`, `v2/eim/continuity/inventory.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 8 nuevas, que pasaron tres veces seguidas. Cubren la presión según el latido, la pausa real de un trabajo con CPU (el contador se congela) y su reanudación sola, la espera sin margen con cancelación, cancelar uno en marcha, los restos de un ejecutor muerto, el código de salida, el relevo de un segundo `submit` y el árbol en IDLE. Gate **por la propia cola** contra los datos reales: admitido al instante, 2 458 pasadas, 7 omitidas, 0 fallidas, 850 s y 0 pausas (la captura no sufrió). Tras endurecer la lectura del estado (Windows niega leer o reemplazar el JSON mientras el otro lado lo usa: reintentos breves en `Store.save` y `Store.get`), un segundo gate por la cola dio lo mismo en 790 s.
- **Abierto:** entregables 3 (puntos de control de la copia externa), 4 (copia externa por la cola) y 5 (parar los servicios sin elevar).
- **Siguiente paso:** puntos de control de la copia externa.

## 2026-11-02 05:00 UTC · juanpablo-cpu · T127 copia externa reanudable y por la cola (entregables 3 y 4)
- **Hecho:**
  - **Puntos de control de la subida** (`eim/continuity/offsite.py`): antes, cada reintento volvía a comprimir y subía todas las partes de 256 MB, porque los extras cambian entre intentos. Ahora, con `work`, el empaquetado queda en `backups/.continuity/pack-<equipo>__<copia>/` con `pack.json` (partes, SHA-256 y cuáles subieron). El intento siguiente lo reutiliza, salta las partes ya subidas que siguen en GitHub con su tamaño y sube el resto y el `meta` al final; luego borra la carpeta. Los extras quedan los del primer intento. Cada parte se reintenta 3 veces (espera de 20 y 60 s), porque la pausa de la cola puede cortar una conexión. Se borran los empaquetados de copias anteriores del mismo equipo y los temporales de antes. Sin `work`, el comportamiento no cambia. `publish` anota «(retomada: N ya subidas)». Alcance: solo se retoma la misma copia; si la pasada siguiente llega tras la copia diaria de las 00:00 UTC, elige la nueva y la sube entera. El beneficio está en repetir el mismo día y en los reintentos por parte.
  - **Por la cola** (`scripts/copia_externa.ps1`): la lanza con `python -m eim.operation.jobs submit --name copia_externa -- … publish`, así que espera margen, corre en IDLE y se pausa si la captura sufre; `-SinCola` la lanza como antes. La tarea de Windows no cambia. Si la tarea la corta a las 3 h, Windows mata el trabajo con el ejecutor (objeto de la cola) y la pasada siguiente retoma.
  - No se probó lanzando el script real: con otra carpeta de datos, `publish` sigue usando `backups/` y subiría la copia de hoy a GitHub. Se comprobó en PowerShell la orden que compone y cómo la entiende la cola.
- **Archivos:** `v2/eim/continuity/{offsite,publish}.py`, `v2/scripts/copia_externa.ps1`, `v2/tests/continuity/test_offsite_resume.py`, `v2/docs/{CONTINUIDAD,OPERACION}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas, todas sin red:
  - un corte tras 2 partes retoma sin repetirlas;
  - una parte que falla una vez se reintenta en la misma pasada;
  - los extras del primer intento se conservan;
  - una parte perdida en remoto o un empaquetado dañado se suben de nuevo;
  - se limpian los restos de copias anteriores;
  - `publish` dice «retomada».
  La suite de continuidad pasa entera (34). Gate por la cola: 2 464 pasadas, 7 omitidas, 0 fallidas (850 s, 0 pausas).
- **Abierto:** entregable 5 (parar los servicios sin elevar: necesita que el usuario registre una tarea desde una consola de administrador). La próxima copia externa diaria (20:30 hora local) será la primera por la cola: revisar `data/operation/logs/copia_externa.log` y `python -m eim.operation.jobs list`.
- **Siguiente paso:** entregable 5.

## 2026-11-02 05:45 UTC · juanpablo-cpu · T127 parar los servicios sin elevar (entregable 5)
- **Hecho:**
  - **Causa confirmada:** desde la sesión del usuario, `OpenProcess` sobre un servicio de la sesión 0 da error 5 incluso solo para consultar (`PROCESS_QUERY_LIMITED_INFORMATION`) o leer sus permisos. Los procesos de la sesión del usuario tienen `D:(A;;0x1fffff;;;<usuario>)(…;BA)(…;SY)`. Los que lanza la tarea S4U nacen con una lista sin el usuario, aunque corren con su misma cuenta. Por eso ni el lanzador ve su línea de órdenes ni «Parar servicio» los para.
  - **Arreglo:** `eim/operation/proc_access.py`. Cada servicio Python, al arrancar con `EIM_PRIORITY=on` (`priority.apply_role`, que ya llaman todos), añade a su propia lista un permiso para su usuario: terminar, consultar, leer su memoria (para la línea de órdenes por WMI), pausar, esperar y leer sus permisos. No incluye escribir en su memoria ni crear hilos. Es lo que ya tiene cualquier programa de la sesión del usuario. Sustituye a la tarea S4U elevada que proponía T127.md, porque una tarea con privilegios que ejecuta un script editable por el usuario sería una puerta para saltarse el UAC.
  - `scripts/detener_servicio.ps1`: para primero los vigilantes y, 2 s después, los servicios, en cualquier sesión. Sin `-Todo` hace lo mismo que el icono (operación, líderes, interfaz, «equipo despierto»); con `-Todo`, también la captura, el registro de consumo y la hoja de ruta. Al final lista lo que en otra sesión no se deja ver. «Parar servicio» del icono lo usa en vez de su bucle sin orden.
- **Archivos:** `v2/eim/operation/{proc_access,priority}.py`, `v2/scripts/{detener_servicio,icono_bandeja}.ps1`, `v2/tests/operation/test_proc_access.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,ESTADO_PROYECTO,T127,BITACORA}.md`.
- **Pruebas:** 3 nuevas, que pasaron 3 veces:
  - **Servicio de la sesión 0 emulado** (lista de permisos solo con SYSTEM):
    - antes es inaccesible y WMI devuelve su línea de órdenes vacía;
    - tras `apply_role` se puede consultar, pausar, leer y terminar, y WMI ve su línea de órdenes;
    - sigue sin poder escribirse ni crearle hilos.
  - Sin `EIM_PRIORITY` no cambia nada.
  - El script para primero el vigilante y luego la API; la captura sigue hasta `-Todo`. `-SoloCon` evita tocar los servicios reales. Gate por la cola: el primero falló solo en `test_emit::test_cycle_overhead_within_budget_even_if_disk_fails`, una prueba de tiempos (68 ms frente a 50 ms con el equipo al 40–75 %, según el registro de consumo). No toca este cambio: aislada pasa 5/5, con y sin él (BACKLOG T127 (1)). El segundo, verde: 2 465 pasadas, 7 omitidas, 0 fallidas (855 s, 0 pausas).
- **Abierto:** ◆ desplegar: hay que reiniciar los servicios, que hoy corren en la sesión 0 con el código anterior, y por tanto parar la captura. Se hará cuando se cumpla T78, como pronto al cerrar la hora 22 UTC del 4-nov; hasta entonces, para pararlos sigue haciendo falta un PowerShell de administrador. Queda la aceptación de T127: una semana del registro de consumo en el informe semanal.
- **Siguiente paso:** tras T78, reiniciar los servicios y comprobar que `detener_servicio.ps1` los para sin elevar.

## 2026-11-02 07:30 UTC · juanpablo-cpu · T128 un recolector por fuente (entregable 1)
- **Hecho:**
  - **Diagnóstico:** el recolector T23 (`binance_ws`) abría dos conexiones más a Binance para BTCUSDT. Llevaba su propio libro (la misma clase `LocalBook` que la captura HFT) y guardaba cada nivel de cada diff como una fila. El registro de consumo le mide ~11 % de la CPU del equipo, frente al ~1 % de la captura. El agente solo necesita los trades, una foto top-10 por segundo y los huecos.
  - **Feed** (`eim/data/collectors/micro_feed.py`): `HftCapture` llama a `on_book` tras cada diff aplicado y al completar una sincronía, como hacía T23 con el primer diff tras el snapshot. El feed guarda en memoria la foto top-10 de cada segundo, y `hft_ws` la vuelca a `data/micro/top` en un hilo desde su latido, así la cola de la captura nunca espera. También escribe `data/micro/heartbeat.json` para `/v2/micro/status`. Un fallo del feed solo cuenta `errores_feed`. **Un solo escritor:** el feed toma el cerrojo de T23 (`micro/collector.lock`). Si la captura se reiniciara con este código antes del despliegue coordinado, mientras T23 siga vivo el feed no escribe nada (dos libros distintos en `micro/top` estropearían el OFI) y lo reintenta en cada latido. Con el feed activo, T23 no puede arrancar.
  - **Lector** (`eim/data/micro.py`): trades de `micro_hft` (un trade repetido tras reconectar cuenta una vez) o de `micro` si no hay captura en la ventana. Huecos de ambas fuentes; de la captura, los tramos de `depth`/`trades` salvo silencios, que dejan incompletas todas las velas que tocan.
  - **Lanzador:** ya no arranca el recolector T23 para BTCUSDT. El módulo sigue para otros símbolos y para validar. Catálogo: `data.micro_collector` sale de la captura.
- **Archivos:** `v2/eim/data/collectors/{micro_feed,hft_capture,hft_ws}.py`, `v2/eim/data/micro.py`, `v2/scripts/servicio_continuo.ps1`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/tests/data/test_micro_feed.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - Los mismos mensajes de Binance (20 min, 1 diff y 1 trade por segundo, con y sin un diff perdido y su resincronía) por el recolector T23 y por la captura con el feed dan **las mismas velas**: OFI, desequilibrio, trades y velas completas. Volúmenes y delta coinciden salvo el último decimal (orden de suma de DuckDB), y el último libro es el mismo.
  - La vela del arranque queda incompleta: no hay libro hasta el primer snapshot.
  - Un trade repetido cuenta una vez.
  - Una desconexión larga deja incompletas todas sus velas, y un silencio ninguna.
  - Un fallo del feed no para la captura.
  - Mientras un T23 siga vivo, el feed no escribe nada; cuando T23 se detiene, toma el relevo.
  Pasan también las de recolector, captura y `hft_ws`. Gate por la cola: el primero falló solo en una prueba de tiempos de la API de observabilidad (p95 120 ms > 100 ms con el equipo cargado; aislada 3/3, BACKLOG T127 (1)). El segundo, verde: 2 470 pasadas, 7 omitidas, 0 fallidas. Con el cerrojo de un solo escritor (y su prueba), otro gate verde: 2 471 pasadas, 7 omitidas, 0 fallidas.
- **Abierto:** ◆ desplegar cuando se cumpla T78: reinicia la captura, y el corte cabe en el 99 % de cobertura por hora. Validar unas horas comparando con el recolector T23 lanzado a mano en otra carpeta. Faltan los entregables 2–5; el 2 y el 5 esperan la decisión de la puerta: qué historial de líderes se conserva y qué restos de `data/` se borran.
- **Siguiente paso:** entregable 3 (ganchos fuera del bucle de la API) o 4 (menos ruido), que no tocan la captura.

## 2026-11-02 16:27 UTC · juanpablo-cpu · T128 ganchos del bróker fuera de su ciclo (entregable 3)
- **Medido:**
  - En el observatorio, el bróker late cada ~62 s (mediana). Al cierre de cada vela de 4 h calla de 90 a 230 s, porque su ciclo esperaba a los ganchos.
  - Sobre una copia de las bases de la copia diaria (por la cola, en IDLE): la validación tarda 2,1 s, la puntuación de bots 2,3 s y los setups 0,3 s. Lo caro es la vista del bróker, que los ganchos rehacen cuando hay contextos nuevos: 37 s (29 s de CPU). La validación la pide cada 4 h, el libro fijo cada hora y los setups, en un hilo aparte, cada 15 min.
  - Un proceso aparte no sirve: DuckDB no deja abrir `paper.duckdb` ni `reports.duckdb` desde otro proceso mientras la API los tiene abiertos.
- **Hecho:**
  - `eim/paper/hooks.py` (`HookRunner`): el ciclo del bróker solo avisa (`kick`) y sigue. Los ganchos corren en orden en su propio hilo. Si llega un aviso durante una pasada, queda una más pendiente, nunca una cola. Un gancho que falla no tumba a los demás y avisa como `paper.hooks`, como mucho cada 15 min.
  - **Latido:** `paper.hooks` late tras cada pasada (muestreado a ~4 min) con lo que tardó cada gancho. La validación y la puntuación laten con su propio componente cuando recalculan (`maybe_run` devuelve True si lo hizo sin error). Estado en `/v2/paper` → `live.hooks`.
  - **Nivel batch dentro de la API:** `priority.lower_thread` baja el hilo de los ganchos y el que rehace la vista a THREAD_PRIORITY_LOWEST. En el proceso BELOW_NORMAL quedan a 4, a la par de los trabajos IDLE y por debajo del resto de la API. Solo con `EIM_PRIORITY` activo.
  - **Catálogo:** `paper.broker` vuelve a «cada 60 s» (cadencia 120 s, aviso a los 6 min). Nuevo `paper.hooks` (300 s). `validation.gate` pasa a cada cierre de 4 h.
- **Archivos:** `v2/eim/paper/{hooks,service,desk}.py`, `v2/eim/operation/priority.py`, `v2/eim/api/main.py`, `v2/eim/validation/service.py`, `v2/eim/bots/scorer.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/tests/paper/test_hooks.py`, `v2/tests/api/test_paper_api.py`, `v2/tests/observability/test_obs_alerts.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - Una pasada corre todos los ganchos en orden y uno que falla no para al resto.
  - Los avisos durante una pasada dejan una sola pasada más.
  - El bróker sigue su ciclo mientras un gancho lento corre.
  - Los ganchos corren a nivel batch y solo su hilo baja.
  - `lower_thread` necesita `EIM_PRIORITY`.
  - En la API, los cuatro ganchos se registran en orden y corren sin errores.
  Se ajusta la prueba de silencio del bróker (T126). Gate en el PR.
- **Abierto:** ◆ entra con el reinicio de la API tras T78 (no toca la captura). Después, comprobar en el observatorio que el bróker late cada minuto también al cierre de 4 h y cuánto tarda cada gancho. Faltan los entregables 2, 4 y 5.
- **Siguiente paso:** entregable 4 (menos ruido y menos gasto).

## 2026-11-02 17:09 UTC · juanpablo-cpu · T128 menos ruido y menos gasto (entregable 4)
- **Medido:**
  - **Ollama:** `EIM_OLLAMA_EXE` apunta a `Z:\Ollama\ollama.exe`, una unidad de red (`\\DESKTOP-TVD562Q\USB`) que la tarea al encender (sesión 0) no ve. El lanzador no arranca Ollama y Contexto queda «sin datos» sin aviso. Hay una copia local en `C:\eim-localai\ollama\ollama.exe` (T62); cambiar la variable es decisión del usuario, porque gasta RAM.
  - **Interfaz:** el registro de consumo da a Vite (`web`, sesión 0) 0,001 % de CPU de media (máx. 0,69 %) y ~170 MB de memoria reservada, casi toda fuera de la RAM. Servirla compilada ahorraría ~150 MB a cambio de recompilar con cada cambio: no se hace.
  - **Arbitraje:** el escáner toma una foto cada ~11 s, de 47 KB cada una (~400 MB de escritura al día), aunque aquí no hay ejecución.
  - **Vigilancia con cliente:** el canal en vivo del Hub solo nace cuando la interfaz se suscribe y ya no se cierra.
- **Hecho:**
  - `local_context.ollama_problem`: el motivo, con la comprobación de la ruta acotada a 2 s (una unidad de red caída tarda minutos). `obs_alerts.llm_conditions` lo convierte en el aviso «LLM local no disponible», que el supervisor añade a sus alertas, como mucho una comprobación cada 10 min. El registro pasa el motivo al agente Contexto (`unavailable`). El lanzador escribe un `Write-Warning`.
  - `obs_conditions(started_ms=…)`: `data.live_ticks` y `api.hub` (`CON_CLIENTE`) no se vigilan hasta su primer evento en este arranque.
  - `Settings`: escáner de arbitraje cada 60 s, o cada 10 s con `EIM_ARB_EXECUTION=testnet`. La alerta de oportunidad sigue pidiendo 60 s seguidos. El agente de arbitraje, que no vota, verá fotos de hasta un minuto con menos confianza. Catálogo ajustado.
- **Archivos:** `v2/eim/data/providers/local_context.py`, `v2/eim/agents/context/agent.py`, `v2/eim/agents/registry.py`, `v2/eim/observability/obs_alerts.py`, `v2/eim/operation/supervisor.py`, `v2/eim/api/config.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/scripts/servicio_continuo.ps1`, `v2/tests/operation/test_t128_ruido.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 6 nuevas.
  - El motivo solo sale si la variable está puesta y la ruta falta; una unidad que no contesta no cuelga la comprobación.
  - El aviso se enciende, se apaga y comprueba como mucho cada 10 min.
  - Contexto dice por qué no tiene LLM.
  - Precio en vivo y Difusor no avisan hasta que alguien se conecta, y sí después.
  - El escáner va cada minuto salvo con ejecución.
  Gate en el PR.
- **Decidido (el usuario lo delegó, opción recomendada):** se quitó la variable de usuario `EIM_OLLAMA_EXE` (era `Z:\Ollama\ollama.exe`). La copia local cargaría un modelo de ~3,5 GB con la RAM libre bajando a 2,5 GB durante T78, y Contexto no vota (sesgo 0). `E:\Ollama\ollama.exe`, la ruta por defecto, no existe: el lanzador no arranca Ollama y no hay aviso. Los servicios en marcha conservan la variable hasta su reinicio. Para activar Contexto con LLM tras T78: `EIM_OLLAMA_EXE=C:\eim-localai\ollama\ollama.exe`, midiendo la RAM.
- **Abierto:** ◆ entra con el reinicio de la API tras T78. Faltan los entregables 2 y 5: esperan la decisión de la puerta (qué historial de líderes se conserva y qué restos de `data/` se borran).
- **Siguiente paso:** la decisión de la puerta para los entregables 2 y 5.

## 2026-11-02 18:40 UTC · juanpablo-cpu · T128 base de líderes, primera parte (entregables 2 y 5)
- **Medido** (copias de la noche, sin tocar la base viva):
  - **Espacio:** `leaders.duckdb` pesa 2,1 GB con 1,34 GB en uso, y ~0,75 GB son bloques libres que DuckDB no devuelve al disco. De lo usado, ~450 MB son datos y ~890 MB índices de las claves primarias.
  - **Crecimiento real:** ~110 MB por día en marcha, no 300.
  - **Quién lo llena:** el 85 % de las ejecuciones (2,67 M de 3,13 M) es de un líder rechazado de alta frecuencia (~50 ejecuciones por operación cerrada). 16 de los 17 líderes capturados están rechazados: son el grupo de control de T41.
  - **Resincronías:** dos líderes rechazados ejecutan órdenes TWAP sin parar (278 y 597 porciones en una hora; API pública, 2026-11-02). `userFills` no las trae, así que su libro nunca cuadraba y se resincronizaba en cada reconciliación.
- **Decisión del usuario:** los rechazados conservan 7 días de detalle. Al leer la evaluación se vio que un resumen por día cambiaría los veredictos (Sharpe por operación, deflactado, caída) y que las fotos de posiciones dan los días observados. El usuario aprobó guardar en su lugar las operaciones cerradas y conservar las fotos (PR aparte).
- **Hecho (esta parte):**
  - `eim/data/duck_compact.py`: compacta una base que nadie tiene abierta si más del 30 % está libre, con la misma copia que la diaria. Comprueba las filas tabla a tabla y luego cambia un archivo por otro (`.old` si se corta). El vigilante de líderes la llama al arrancar, en lote, antes de lanzar `run`. Medido sobre una copia de 1,34 GB: 76 s.
  - **TWAP:** suscripción WS `userTwapSliceFills` junto a `userFills` (mismos usuarios, dentro del límite de 10 por IP). REST `userTwapSliceFillsByTime` paginado en cada relleno, arranque, sondeo y reconciliación (`parse.twap_fills`).
  - **Entregable 5:** con el visto bueno del usuario, a la Papelera (recuperable): la carpeta vacía `leaders.duckdb.tmp`, cerrojos, latido y registros de ETHUSDT (~450 KB) y `ollama.*.log`.
- **Archivos:** `v2/eim/data/duck_compact.py`, `v2/eim/leaders/{cli,parse}.py`, `v2/eim/data/leader_watch.py`, `v2/eim/data/providers/leaders.py`, `v2/tests/data/{test_duck_compact,test_leader_twap,test_leader_watch}.py`, `v2/tests/leaders/helpers.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 7 nuevas.
  - **Compactado:** conserva filas y claves, y después no hay nada que hacer; deja en paz las bases pequeñas; una copia que no cuadra deja el original; un cambio cortado se deshace.
  - **TWAP:** sus porciones por REST cuadran el libro sin resincronizar; las del WS se guardan como `ws`; el REST desenvuelve y pagina.
  Gate en el PR.
- **Abierto:** ◆ entra con el reinicio tras T78: el primer arranque compacta (2,1 → ~1,35 GB, ~1–2 min sin captura de líderes; al arrancar se rellena el último día). Falta la retención por operaciones cerradas.
- **Siguiente paso:** retención por operaciones cerradas, comprobando sobre una copia que los veredictos no cambian.

## 2026-11-02 20:45 UTC · juanpablo-cpu · T128 base de líderes, segunda parte: retención de los rechazados (entregable 2)
- **Hecho:**
  - **Archivo plegado** (`eim/copytrading/trip_archive.py`, puro): por moneda, el corte es el último instante ≤ ahora − 7 d tras el que la posición quedó plana y sin cotizaciones pendientes. Lo anterior se guarda como `SymbolBase`: los viajes con su seguidor (`TripFollow`), el histograma de latencias en vivo (milisegundos enteros: no pierde nada), las tomadoras y el número de ejecuciones. `LeaderFold.restore` arranca de ahí y `rebuild` vuelve a ese punto, no a cero.
  - **Tablas** `leader_archive` y `leader_archive_trips` (`eim/data/leader_archive.py`): columnas y JSON con versión, sin pickle. Los deslizamientos de cada viaje van en una lista de DOUBLE. No viajan en T61.
  - **Poda** (`eim/data/leader_prune.py`): solo líderes `rejected`. Por moneda y en lotes de 200 000 ejecuciones, archiva y borra (`leader_fills` y las cotizaciones de esas ejecuciones en `leader_follow`) en una sola transacción; al final de cada líder, una pasada borra su procedencia T61 huérfana en `share_origin` (lote a lote costaba 314 s en vez de 92). Funding, fotos de posiciones, reconciliaciones y huecos se conservan enteros. Corre en el servicio una vez al día (la primera, 30 min tras arrancar), en `supervise` antes del compactado y con `python -m eim.leaders prune [--days 7]` (servicio apagado; poda y compacta).
  - **Evaluación** (`leader_fold_io.py`): rehacer carga el archivo y lee solo lo posterior a cada corte; el control de ejecuciones suma lo archivado; cada poda cambia la `generation` y el líder se rehace. Una ejecución anterior al corte que reaparezca (unión T61) se ignora y la poda siguiente la borra.
  - **Otros lectores:** `copy-sim` (T42) de un rechazado empieza en la primera foto posterior a su último corte y lo avisa. `history`, `gather`, `fills_fast` documentan que solo ven lo no podado. `report`, la copia en vivo y el arranque del vigilante solo leen lo reciente.
- **Medido** (copias de `backups/eim_20261102-000037/leaders.duckdb`, nunca la base viva, por la cola; 17 líderes capturados, 16 rechazados):
  - **Mismas cifras:** con 7 días y con un corte artificial de 1 día, el tablero entero sale idéntico bit a bit antes de podar, después y tras compactar: veredictos, razones y cifras (`all`, `hist`, `fwd`, `copyability`) de los 17.
  - **7 días:** 7 líderes podados; 590 617 ejecuciones (571 649 del de alta frecuencia), 510 237 cotizaciones y 1,09 M claves de `share_origin` fuera; 15 936 viajes archivados (4 MB). Compactada, de 1 343 a 1 161 MB. Durante la poda el archivo crece a ~1,8 GB (bloques libres que el compactado devuelve). Poda 139 s (92 s sin limpiar `share_origin`; 314 s limpiándola lote a lote, descartado); compactado 65 s.
  - **1 día:** 10 líderes, 1,30 M ejecuciones, 27 800 viajes; 937 MB compactada.
  - **Dónde está el espacio:** ~450 MB son datos; el resto, índices de claves primarias. La tabla más grande es `share_origin` (5,16 M claves de texto de la unión T61, hoy apagada): por eso la poda borra también su procedencia huérfana.
  - **Lo que sigue creciendo:** todas las ejecuciones recientes son de rechazados (el líder en `watch` no opera). Sin poda quedan las fotos de posiciones (~0,7 KB por foto en disco, 1 000–8 000 fotos al día), reconciliaciones, huecos y la bitácora de la copia: unos pocos MB al día frente a ~110.
- **Archivos:** `v2/eim/copytrading/{trip_archive,trip_fold}.py`, `v2/eim/data/{leader_archive,leader_prune,leader_fold_io,leader_service,leader_store,leader_eval,leader_score_store,copy_replay,share_spec}.py`, `v2/eim/leaders/cli.py`, `v2/tests/copytrading/test_trip_archive.py`, `v2/tests/data/test_leader_prune.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 13 nuevas.
  - **Puras:** arrancar del archivo da lo mismo que `build_trips` + `copy_stats` sobre todo el historial, en cinco cortes; por lotes se llega al mismo archivo que de una vez; solo se corta con la posición plana y todo definitivo; las cuentas cuadran con el plegado.
  - **Con la base:** evaluación vuelta a vuelta con poda «diaria» igual a releer todo el historial (y el tablero entero); solo se podan rechazados; con lo podado se va su procedencia en `share_origin` y nada más; una ejecución podada que vuelve se ignora y se vuelve a podar; se archivan todos los campos de `Trip` y otros parámetros avisan; el servicio poda y deja la siguiente para mañana; `supervise` poda antes de compactar y un fallo no le impide arrancar; la CLI poda y compacta; `copy-sim` empieza tras el corte.
  Gate en el PR.
- **Abierto:** ◆ entra con el reinicio tras T78: el vigilante poda y compacta antes de lanzar `run`. Medir una semana que `leaders.duckdb` deja de crecer (aceptación de T128).
- **Siguiente paso:** desplegar los entregables 1–4 con el reinicio tras T78.

## 2026-11-02 21:20 UTC · juanpablo-cpu · T116 gate estable con la cola en IDLE
- **Problema:** desde T127 el gate corre en IDLE. Con el equipo cargado fallaba a veces en
  pruebas de tiempo de reloj que aisladas pasan (`test_emit`, `test_obs_api`; con Ollama además
  latidos, `test_paper_api` y dos procesos). Cada fallo costaba repetir 16 min de gate.
- **Hecho:**
  - **Prioridad:** las pruebas `perf` suben el proceso a NORMAL mientras corren (autouse en
    `tests/conftest.py`, `tests/perf.py::normal_priority`), por debajo de la captura (ABOVE_NORMAL).
  - **Medición:** `measure` entrega la ronda de p95 mediano de 3.
  - **Esperas:** las pruebas con plazos fijos cortos (latidos 0,15–1,4 s, vista del bróker, backtest
    30 s, dos procesos 60 s) esperan hasta que se cumple, con tope amplio.
  - Mismos umbrales (`thresholds.py` intacto), ninguna prueba saltada ni borrada.
- **Medido:** con 3 procesos ocupando CPU en BELOW_NORMAL y las pruebas en IDLE, `main` falla
  `test_obs_api` (p95 189 ms, p99 1 742 ms) y la rama pasa 3 de 3 (147–425 s). La captura (ABOVE_NORMAL)
  no se ve afectada por esa carga.
- **Archivos:** `v2/tests/{perf,conftest}.py`, `v2/tests/observability/{test_emit,test_service_heartbeats}.py`,
  `v2/tests/api/test_paper_api.py`, `v2/tests/hft/test_hft_risk.py`, `v2/docs/RETOMAR_COLABORADOR.md`,
  `PLAN/notas/T116_gate.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Abierto:** gates completos seguidos por la cola (en el PR). Las 3 corridas con el equipo
  descargado necesitan parar los servicios: tras T78.
- **Siguiente paso:** con el PR fusionado, los gates por la cola dejan de fallar por la carga.
- **Tres gates por la cola:** 1.º y 2.º verdes (2 503 pasadas, 950 y 895 s). El 3.º falló en
  `test_proc_access` porque la cola lo pausó dos veces (185 s congelado cada una, por silencios
  de red en la captura) y el plazo de 120 s de un PowerShell caducó durante la pausa. Arreglo:
  `jobs submit --retry-paused N` repite el trabajo que falla tras una pausa; el gate va con 1
  (`CLAUDE.md`, `docs/OPERACION.md`). Prueba nueva en `tests/operation/test_jobs.py`.

## 2026-11-02 23:20 UTC · juanpablo-cpu · Despliegue de #185–#191 y racha de T78 rota
- **Racha de T78:** llegó a 23 h (2026-11-01T23 → 02T21) y se rompió en la hora 02T22. Entre
  22:04 y 22:10 UTC hubo 19 silencios de 3–8 s en todos los flujos a la vez y una desconexión:
  libro útil 98,2 % y precio de marca 98,5 %, por debajo del 99 %.
  - Apunta a la red: la captura tuvo su CPU de siempre (~4 %), varios silencios ocurrieron con el
    gate ya congelado por la cola, y la conexión de liquidaciones de OKX también cayó a las 22:07.
  - La hora 21, con carga sintética de T116 en BELOW_NORMAL, quedó completa (libro útil 100 %).
- **Despliegue:** con la racha en cero, el usuario aprobó desplegar ya en vez de esperar tres
  días. Lo hizo con un PowerShell de administrador (`desplegar_t128.ps1`, fuera del repo): los
  servicios de la sesión 0 se pararon a las 23:12:50 y se relanzaron con la tarea al encender.
  Comprobado:
  - **API:** responde, con 19 agentes y la operación en marcha.
  - **Captura HFT:** volvió a las 23:13:39 (49 s de corte, así que la hora 23 queda incompleta).
    La microestructura sale de ella (`micro/heartbeat.json` con `source: hft_ws`, 87 fotos en el
    primer minuto) y el recolector T23 ya no se lanza (#186).
  - **Bróker:** los ganchos corren en su hilo y laten como `paper.hooks`; primera pasada de 38 s,
    34 de ellos la validación (#187).
  - **Arbitraje:** el escáner toma una foto cada 61 s (#188).
  - **Líderes:** el vigilante podó 7 rechazados y compactó `leaders.duckdb` de 2 151 a 1 267 MB
    en 77 s; el servicio volvió a latir a las 23:17:46 (#189, #190).
  - **Permisos:** desde la sesión del usuario, sin elevar, ya hay permiso de consulta y de
    detención sobre los procesos del EIM (#185); se comprobó el permiso sin parar ninguno.
  - **Prioridades:** captura y liquidaciones en ABOVE_NORMAL; API y vigilantes en BELOW_NORMAL.
- **Aviso que ya existía:** «Protección en estado inconsistente: agresivo BTCUSDT» (la operación
  del 31-oct de `agente_levels`; el recálculo la cerraría antes del estado guardado). Sale en cada
  arranque de la API desde el 2026-11-01; no viene de este despliegue. Resolverlo es decisión del
  usuario.
- **Abierto:**
  - T78 se cumple como pronto al cerrar la hora 23 UTC del 2026-11-05.
  - Validar unas horas la microestructura con el recolector viejo en otra carpeta.
  - Medir una semana el tamaño de `leaders.duckdb`.
  - T116: tres corridas con el equipo descargado.

## 2026-11-03 06:30 UTC · juanpablo-cpu · Operación inconsistente resuelta y T129 (stop dinámico, solo lectura)
- **Comprobación al volver:** continuidad CON AVISOS (sin bloqueo), servicios latiendo, copias del 2026-11-03 locales y externas. La racha de T78 iba en 5 h (desde 2026-11-03T00). Hay que usar el python del `.venv`: el del sistema no tiene pydantic.
- **Aviso «Protección en estado inconsistente: agresivo BTCUSDT»:** era un corto de `agente_levels@1h` del 31-oct. Se fijó el escalón 2 (SL 77 164,5) a las 03:45 con la regla de 15 m sin velas de 1 m completas; con ellas, el recálculo lo cerraba a las 03:41. Las velas de 1 m y los trades HFT confirman el toque del SL a las 03:40:03 UTC. Con permiso del usuario se reconcilió con `recalculo` (nota en el diario): SLD a 77 164,5 y +0,11 R. El Agresivo deja de tener esa posición fantasma.
- **T129 (encargo del usuario, sin cambios de código):** informe `PLAN/notas/T129_sl_dinamico.md`.
  - **Libro:** 307 cierres, acierto 75,6 %, +0,108 R por ganadora frente a −0,964 R por perdedora (PF 0,35).
  - **Causa:** el stop del escalón queda a menos de un incremento del extremo (27–61 USD de BTC, frente a 29 USD de rango mediano en 1 min).
  - **Además:** costos de 0,12 R/op y entradas sin ventaja antes de costos.
  - **Resto del informe:** hallazgos H1–H10, investigación con fuentes y repositorios verificados (`gh api`), arquitectura propuesta y plan T130–T136 (fase 22) con criterios pre-registrados.
- **Archivos:** `PLAN/notas/T129_sl_dinamico.md`, `PLAN/T129.md`–`PLAN/T136.md`, `PLAN/{STATUS,00_MASTER,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/roadmap.html`. Scripts de lectura fuera del repo (scratchpad de la sesión).
- **Pruebas:** no aplica (solo documentos); ruff y las pruebas que leen `PLAN/`.
- **Abierto:** las ◆ de §6 del informe (reabrir la decisión de T111, cierres parciales, geometría del SL inicial, papel de los agentes, dependencias). La historia desde 2023 no está en este equipo: T131 la reconstruye en una copia.
- **Siguiente paso:** decidir las ◆ y empezar T130.
- **◆ de T129 resueltas (2026-11-03, el usuario pidió «hacer todo lo recomendado»):** la escalera queda como referencia provisional hasta T134, sin cambiar la salida en vivo, y el A/B en vivo sale de la sombra. Cierres parciales y SL con piso solo en el banco; agentes como selectores discretos validados; sin dependencias nuevas salvo statsmodels si T133 lo exige. Modelos añadidos (§7 del informe): stop por tiempo, salida por reversión del marco mayor, SL por cuantil del MAE, estimadores OHLC de volatilidad, cociente de varianzas, vida media de OU y momento de serie temporal.

## 2026-11-03 07:40 UTC · juanpablo-cpu · T130 medición honesta de las salidas
- **Hecho:**
  - MFE/MAE desde el llenado (`eim/paper/excursion.py`), con una sola definición en `engine.simulate` y en `simulate_ladder`.
  - Falso positivo de T110 arreglado (`ladder_floor.early`, `floor_superseded`).
  - Calidad de la salida y A/B en vivo frente a la sombra (`eim/paper/exit_quality.py`, `GET /v2/paper/exits`, `python -m eim.paper salidas`).
  - BE+ inerte documentado (`docs/PPP.md` §2.3 y §14).
- **Vista previa con el libro real (JSON del 2026-11-03):**
  - Agresivo: acierto 76,9 % frente a un 90,3 % de equilibrio; los costos se llevan el 80 % de lo ganado en bruto.
  - Frente a la sombra, la escalera pierde en el Agresivo (Δ −0,10 R, 46 pares) y gana en el Moderado (+0,31, 17 pares) y en el control (+0,18, 14 pares). El periodo es lateral y las muestras pequeñas y dependientes.
- **Archivos:** `v2/eim/paper/{excursion,exit_quality,exit_cli,engine,ladder,ladder_floor,__main__}.py`, `v2/eim/api/paper.py`, `v2/docs/PPP.md`, `v2/tests/paper/test_{t130_measurement,exit_quality}.py`, `v2/tests/api/test_paper_api.py`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** ruff limpio; `tests/paper` (331), API del bróker y seguridad verdes; gate completo por la cola (ver PR).
- **Abierto:** panel y despliegue (BACKLOG T130). La API viva sigue con el código anterior hasta fusionar y reiniciar solo la API (con permiso; no toca la captura HFT).
- **Siguiente paso:** T131, banco emparejado con la historia desde 2023 reconstruida en una copia.
## 2026-11-03 16:15 UTC · juanpablo-cpu · Despliegue de T129 y T130 (#194, #197)
- **Antes de desplegar:**
  - Windows se reinició a las 15:56 UTC (no fue el despliegue). La tarea de inicio de sesión relanzó todo a las 15:57, en la sesión 1.
  - La racha de T78 volvió a 0 (iba en 5 h a las 05 UTC).
  - La carpeta principal estaba en la rama de otra sesión, `claude/doc-biblioteca-operacion` (PR #195, subida y sin cambios rastreados). Se devolvió a `main` y se avisó a esa sesión.
- **Despliegue (con permiso del usuario):**
  - #194 y #197 fusionados (`695b2cb`); `git merge --ff-only` en la carpeta principal.
  - Se paró solo el Python real de la API (pid 4656) a las 16:07:53. El vigilante `eim.operation run` (13112) la relanzó en 43 s (pid 3380, BelowNormal); `servicio_iniciado` a las 16:08:31.
  - La captura HFT no se tocó: siguió latiendo.
- **Comprobado:**
  - `GET /v2/paper/exits` responde en modo SIMULADO.
  - `python -m eim.paper salidas` funciona.
  - Diario de protección: 81 cerradas, 0 inconsistentes.
- **A/B en vivo emparejado** (vista 5c4b4251a135, todas las ideas): la escalera **supera** a la salida A de la sombra en los cuatro perfiles en este periodo:

  | Perfil | Pares | Δ | Escalera | Sombra (A) |
  |---|--:|--:|--:|--:|
  | Moderado | 106 | +0,46 R | −0,17 | −0,62 |
  | Agresivo | 147 | +0,15 R | −0,12 | −0,27 |
  | `ppp_btcusdt` | 39 | +0,24 R | — | — |
  | Conservador | 11 | +0,13 R | — | — |

  - Las dos salidas pierden.
  - Cuando A llega al TP, la escalera cobra +0,07…+0,24 R frente a +1,3…+1,4 R. Cuando A pierde por SL, la escalera pierde −0,29…−0,45 R frente a −1,1 R.
  - Coincide con T111 (la escalera gana en lateral y pierde en tendencia): estos 17 días fueron mayormente laterales. Por eso T133 es la pieza clave.
  - La vista previa de antes, con solo 1 000 decisiones, daba Δ −0,10 en el Agresivo: muestra parcial.
- **Abierto:**
  - En `.claude/worktrees/t129-proteccion-falso-positivo` (bloqueado, de otra sesión) hay una «T129» sin confirmar (fase 18) sobre el mismo falso positivo: choca con el número de la T129 de la fase 22 y su arreglo ya está en `main` (T130). Decisión del usuario: descartarla o renombrarla como anexo de T130.
  - Panel de `/v2/paper/exits` (BACKLOG T130 (1)).
- **Siguiente paso:** T131.
## 2026-11-03 16:30 UTC · juanpablo-cpu · Traspaso a otra cuenta de Claude
- El usuario sigue con otra cuenta de Claude en este PC. Traspaso en `PLAN/ESTADO_PROYECTO.md` §0: primeros pasos, estado de git y worktrees a medias, y siguiente tarea (T131, tras integrar `claude/fase22-mejoras-estudio`).
- La «T129» duplicada (fase 18) del worktree `t129-proteccion-falso-positivo` queda superada por T130; su diagnóstico se conservó como `PLAN/notas/T130_anexo_falso_inconsistente.md`, con la causa de raíz (sincronización del 1 m solo en el tick del bróker). Esa carrera queda en BACKLOG T130 (4).
- Se pidió a la sesión «Biblioteca del proyecto» que confirme y suba su trabajo en `claude/fase22-mejoras-estudio` sin fusionar: lo hizo, en el **PR #199** (fusionado en `382d423`). Se quitaron los worktrees fusionados y limpios `wt-t128f` y `wt-t62`.
## 2026-11-03 16:20 UTC · juanpablo-cpu · Fase 22 enriquecida con el estudio de la bibliografía
- **Hecho:** se cruzaron las tareas pendientes de la fase 22 (T131–T136) con tres obras leídas completas en esta sesión: Kelly y Xiu, *Financial Machine Learning*; Sutton y Barto, *Reinforcement Learning*; y Kakushadze, *101 Formulaic Alphas*. Los apuntes con páginas están en `v2/data/library/estudio/`, fuera de git. El informe de T129 ya tenía los métodos; se añadieron 12 mejoras de método (E1–E12) en `PLAN/notas/T129_sl_dinamico.md` §8:
  - purga y embargo entre ajuste y prueba;
  - objetivo de selección pre-registrado;
  - Romano-Wolf además de Holm;
  - estrés de costos ×1,5 y ×2, y calibración del deslizamiento con la captura HFT;
  - MAE de las ganadoras sin fuga ni circularidad (M8, M5);
  - cota del oráculo antes de T133;
  - pruebas múltiples en el régimen;
  - valor económico por encima de la AUC;
  - prueba en papel con potencia calculada;
  - Kelly sobre el límite inferior de E[R];
  - una sola σ para stop y tamaño;
  - freno de drawdown y CVaR dentro de la rejilla, con comprobación del ES.
- **Criterios de §5.4 cambiados antes del pre-registro de T131:**
  - el 1 usa Romano-Wolf (Holm como referencia);
  - el 7 deja «el mismo signo» (una salida sin efecto lo cumple el 50 % de las veces) y pasa a potencia calculada + IC que contiene la estimación de T134;
  - nuevo 8: seguir aprobando con el deslizamiento de los stops ×1,5.
- **Archivos:** `PLAN/notas/T129_sl_dinamico.md` (§5.3, §5.4, §8, fuentes), `PLAN/T131.md`–`PLAN/T136.md`, `PLAN/ESTADO_PROYECTO.md`. Sin cambios de código.
- **Pruebas:** no hay código; solo se regeneró la hoja de ruta.
- **Abierto:** nada nuevo. Sigue descartado el aprendizaje por refuerzo para la salida; el estudio lo confirma (solo se justifica cuando las propias órdenes mueven el precio).
- **Siguiente paso:** T131, ahora con E1–E4 y E12 en su pre-registro.
## 2026-11-03 18:20 UTC · juanpablo-cpu · T131 banco de salidas, pre-registro y historia desde 2023
- **Hecho:**
  - **Banco** `v2/eim/paper/exits/`: interfaz pura `ExitPolicy` + M0 (escalera) y M1 (TP/BE+/tiempo), banco emparejado con tamaño fijo y sin la memoria de los perfiles, métricas de §5.3, pliegues de 12 + 3 meses con purga y embargo (E1), Romano-Wolf con Holm de referencia (E3), PBO por CSCV, objetivo de selección pre-registrado (E2) y estrés de costos ×1,5 y ×2 (E4a).
  - **Pre-registro inmutable** con huella fijada en el código y 107 intentos; confirmado en un commit **anterior** a cualquier resultado. `prereg_t131_v2` corrige la meseta para medirla sobre **la mejora** frente a la base (§5.3 dice «≥ 70 % de la mejora»): con el nivel absoluto no elegía nada, porque todas las variantes pierden. `v1` queda publicada e intacta, como manda el proyecto.
  - **Datos:** historia desde 2023 reconstruida en una COPIA (`v2/backups/t131_banco/`, por la cola de T127, 34 min): 4 h, 1 h, 15 m y 1 m (2 019 972 velas) y 4 209 tasas de funding, **cobertura 100 % y 0 huecos**. Hallazgo que ahorró la parte cara: los **contextos de 1 h ya cubrían 2023-01-11 → hoy** (33 399, llegados con la mezcla de T117), así que no hubo que regenerar ~33 000 contextos (≈ 10 h de CPU).
  - **Regresión con T111:** M0 y M1 **delegan** en `simulate_ladder` y `engine.simulate`, las dos funciones que llamó T111, así que reproducen sus cifras por construcción. Comprobado campo a campo con fixtures (los dos lados, mercado y límite, con y sin costos) y con 500 ideas reales de la copia: 0 diferencias, también con las velas de 1 min cargadas.
- **Primera corrida** (60 720 ideas, 45 814 emparejadas, 29 828 fuera de muestra por variante, 10 pliegues, 18 min; `v2/reports/t131_banco.md`):
  - La escalera queda **confirmada en 3,5 años y fuera de muestra**: acierto 76,1 %, ganadora media +0,127 R, perdedora media −1,048 R, cociente 0,12, PF 0,39. Son las mismas cifras que los 307 cierres del libro real de T129 (75,6 %, +0,108, −0,964, 0,11): no era un artefacto de 17 días laterales.
  - **Las once variantes pierden** (E[R] −0,138 a −0,175 R, costo 0,146 a 0,186 R). El problema está en la entrada, no en la salida (T27/T49/T111).
  - **Nada bate a la salida vigente** tras corregir: la mejor candidata frente a `M0 0.1` es `M0 0.075` con p bruto 0,013 → Romano-Wolf 0,057 y Holm 0,126. Frente a `M1 be=1/0.1`, `M1 be=1.5/0` **pasa Romano-Wolf (0,034) y no Holm (0,064)**: único caso en que discrepan, y E3 obliga a informarlo.
  - **PBO 0,46** frente al 0,2 que pide el pre-registro, con solo las once variantes de M0 y M1; Sharpe deflactado 0,000 en todas. Aviso para T134: el riesgo de adoptar ruido es alto.
  - **Purga y embargo:** 0 fugas en los 10 pliegues. En el primero, de 11 130 operaciones del ajuste se conservan 10 857 (8 purgadas por cerrarse dentro de la prueba, 265 en el embargo de 200 h).
  - **El control aleatorio FALLA** en `M0` con `first_r` 0,075 y 0,1: bruto +0,025 R con IC [+0,004, +0,047] en 2 820 operaciones. Se informa como fallo, sin reinterpretar el criterio. Diagnóstico 2 × 2 (con/sin costos × con/sin velas de 1 min): dos efectos aditivos de ≈ +0,010 R — (a) el motor solo baja al 1 min en las velas **ambiguas** y, con un stop de trinquete, la regla gruesa solo puede sub-proteger, así que la información entra asimétricamente (es el `fine_bias` de T111; el número con 1 min es el correcto); (b) el stop se coloca sobre el **neto** estimado con una reserva conservadora de costos, que infla el bruto pero no el neto. **No hay anticipación:** sobre paseos aleatorios independientes y sin costos, M0 y M1 dan E[R] ≈ 0. Lo que el 1 min aporta sobre datos reales es dependencia serial del BTC, que un paseo aleatorio no tiene. Consecuencia: el nulo del control está mal especificado para salidas dependientes del camino medidas sobre la serie real; hay que cambiarlo a un nulo con la dependencia serial destruida (bloques o fases) **antes** de juzgar las candidatas de T132 → BACKLOG T131 (8).
  - **Estrés de costos:** las once empeoran de forma monótona con ×1,5 y ×2 y ninguna cruza a positivo. El criterio 8 de §5.4 no llega a aplicarse porque ninguna pasa el criterio 1.
- **Archivos:** `v2/eim/paper/exits/{__init__,policy,bench,metrics,stats,walkforward,select,costs,prereg,run,report}.py`, `v2/eim/paper/exits/versions/prereg_t131_v{1,2}.json`, `v2/scripts/{t131_history,t131_bench,t131_t111_diff}.py`, `v2/tests/paper/exits/` (11 archivos), `v2/reports/t131_banco.{json,md}`, `v2/docs/ARQUITECTURA.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/notas/T131_banco_salidas.md`.
- **Pruebas:** 110 nuevas en `tests/paper/exits/`, sin red, con la que exige la aceptación (ninguna operación del ajuste se cierra dentro de su prueba ni de su embargo) y el control aleatorio sobre paseos independientes. Dos defectos los encontraron las propias pruebas: la regla de meseta elegía la **peor** variante de la rejilla (faltaba exigir que la candidata sea competitiva) y una varianza degenerada daba una t absurda en Romano-Wolf (ahora se informa como saltada). **Gate verde** por la cola: `ruff` limpio y `pytest -q` con ~2 641 pruebas y 0 fallos (33 min, de los que 16 pausado en 2 tramos por RAM libre < 1 GB, reanudando solo).
- **Nada tocado en vivo:** ni `data/`, ni la salida del bróker, ni los servicios. La copia del banco vive en `v2/backups/t131_banco/` (no versionada, reconstruible).
- **Efecto real sobre la captura HFT de T78, hora a hora (UTC del 2026-11-03):** 16 (banco sin velas finas) **completa**, libro 1,0000; 17 (descarga del 1 m, 1 347 peticiones y 2 M velas, **más** el banco con las velas finas) **completa**, libro 1,0000; **18 (el gate) INCOMPLETA**, libro 0,9164 y cobertura de `depth` 0,9172; 19–21 completas, 1,0000. Es decir: **las descargas y el banco no le hicieron daño; el gate sí**, y rompió la racha, que volvió a arrancar en la hora 19 (3 h a las 21 UTC). El gate se pausó **dos veces** (16:15 y 18:31, por RAM libre 978 y 1 016 MB) y se reanudó solo, pero la regla de pausa salta con RAM libre < 1 GB y a esa altura el equipo ya estaba al límite: **la pausa llegó tarde para salvar esa hora**. Corrige lo que se anotó al cerrar la sesión («la racha siguió subiendo»), que era cierto con las horas 16 y 17 pero no con la 18. Ajuste pendiente en BACKLOG T127 (3).
- **Abierto:** el nulo del control (BACKLOG T131 (8)) y los puntos (1)–(7) de esa misma entrada. La reproducción del informe de T111 sobre la copia (`scripts/t131_t111_diff.py`, con pruebas) está lista pero no se corrió: su tramo «dentro» no es comparable porque el almacén ganó contextos desde entonces (37 928 → 39 252).
- **Siguiente paso:** T132 y T133, que ya pueden ir en paralelo. En T133 conviene empezar por la cota del oráculo (E6), que puede descartar M4 sin más trabajo.
## 2026-11-03 23:10 UTC · juanpablo-cpu · T133 régimen ex ante: M4 descartada por la cota del oráculo
- **Veredicto: M4 SE DESCARTA.** La tarea se cierra en su **entregable 0**, la cota del oráculo (E6), como manda su ficha: «si incluso así M4 no cumpliría los criterios 1–3 de §5.4 frente a M0 y M1, se descarta sin seguir». Nota `PLAN/notas/T133_regimen_ex_ante.md`, informe `v2/reports/t133_oracle.md`.
- **Hecho:** `eim/paper/exits/oracle.py` (oráculo por día con mapa declarado, envolvente por operación, criterios 1–3 y veredicto) y `oracle_report.py`, más `scripts/t133_oracle.py` (~70 s sobre la copia de T131). Puro, sin red y sin disco; 16 pruebas.
- **Cómo se midió:** con el banco de T131 sobre la copia reconstruida (2 019 972 velas de 1 min desde 2023) y **solo los tramos de prueba** de sus 10 pliegues, con purga y embargo de 200 h: 60 720 ideas, 45 822 emparejadas, **29 828 operaciones fuera de muestra** por serie.
- **Las cifras:**
  - M0 escalera: E[R] −0,154, acierto 76,1 %, cociente 0,12, PF 0,386, DD 4 591 R, CVaR −1,350.
  - M1 TP/BE+/tiempo: E[R] −0,152, acierto 49,2 %, cociente 0,76, PF 0,731, DD 4 560 R, CVaR −1,394.
  - **Oráculo por día** (etiqueta ex post de `ab_conditions`: M0 en lateral, M1 en tendencia, «intermedio» a la escalera): E[R] **−0,093**, acierto 67,8 %, cociente 0,35, PF 0,737, DD 2 812 R, CVaR −1,373. Δ +0,061 frente a M0 (IC [+0,045, +0,076]) y +0,059 frente a M1 (IC [+0,046, +0,073]).
  - Envolvente por operación: E[R] +0,210, PF 1,85, DD **45 R**.
- **Por qué falla, con nombre y apellido:** frente a M0, criterio 2 (cociente 0,35 < 0,50 exigido) y criterio 3 (CVaR −1,373 peor que −1,350); frente a M1, criterio 2 (PF 0,737 < 1,15 × 0,731 = 0,841). Y sobre todo **sigue perdiendo**: conocer el régimen del día decide *cuál* de las dos salidas usar, no cambia la forma de las operaciones (las perdedoras siguen costando ~1,1 R).
- **La envolvente no salva nada, y es importante no leerla mal:** sí cumple los tres criterios, pero su drawdown cae de 4 591 R a **45 R**, que es el termómetro de cuánta información futura usa. Eligió M0 en 28 794 entradas y M1 en 17 028: acierta **operación a operación**, no día a día, y el régimen es una propiedad del día. Mide que estas entradas serían rentables si se supiera de antemano el resultado de cada una, no que haya techo para un selector de régimen. Mi primera versión de `verdict()` juzgaba por la envolvente —la pregunta equivocada— y lo corregí; una prueba lo fija (`test_the_verdict_judges_the_day_oracle_and_not_the_envelope`).
- **Pruebas estadísticas sobre rasgos: 0.** No se construyó ninguno (ni Efficiency Ratio, ni ADX, ni cociente de varianzas, ni OU, ni BOCPD), así que no hubo cribado de Benjamini-Hochberg ni confirmación por Holm o Romano-Wolf. El recuento de intentos de la fase y el Sharpe deflactado quedan limpios (E7). Sin dependencias nuevas: la ◆5 de T129 (statsmodels tras T04) **no se abre**. El agente `regime` no se tocó (fuera de alcance).
- **Consecuencia para la fase 22:** T134 ya no mide M4. **T132 no queda afectada**: M2, M3, M5, M6, M7, M8 y S1 cambian la *geometría* del stop (distancia, unidad de volatilidad, ancla de estructura, fases), no eligen entre las dos salidas de hoy. El pre-registro `prereg_t131_v2` **no se edita**: la rejilla declarada se conserva y M4 queda marcada como descartada aquí y en `STATUS.md`; si T134 quiere recontar intentos (105 en vez de 107), lo hará con una versión nueva.
- **Tercera señal apuntando al mismo sitio:** con el PBO de 0,46 de T131, todas las variantes en E[R] negativo y ahora un oráculo de régimen que tampoco cruza a positivo, la evidencia insiste en que **el problema está en la entrada** (T27, T49, T111). La fase 22 puede mejorar la salida; no va a hacer rentable un conjunto de entradas sin ventaja.
- **Pruebas:** 16 nuevas en `tests/paper/exits/test_oracle.py`. `ruff` limpio y 173 pruebas verdes en los paquetes afectados (`tests/paper/exits`, `test_ladder`, `test_t130_measurement`). **Gate completo pendiente a propósito:** la racha de T78 estaba en 3 h y hoy se midió que el `pytest` entero la rompe (BACKLOG T127 (3)); todo lo añadido es aditivo (dos módulos y un script nuevos, ningún archivo de código existente modificado).
- **Abierto:** nada de T133 a medias. Si en el futuro cambian las **entradas** (T27/T49) y vuelven a tener ventaja, esta cota hay que recalcularla antes de reabrir M4: es específica de este conjunto de entradas y de estas dos salidas. El cribado por FDR de E7 sigue sin implementar en el proyecto (hoy solo Holm y Romano-Wolf, en `eim/paper/exits/stats.py`).
- **Siguiente paso:** T132 (implementar M2, M3, M5, S1 y M6–M8 como `ExitPolicy`), teniendo presente antes de juzgar candidatas el nulo del control de BACKLOG T131 (8).
## 2026-11-04 00:30 UTC · juanpablo-cpu · T132 salidas candidatas implementadas
- **Hecho:** todas las candidatas de §3 y §7 de `PLAN/notas/T129_sl_dinamico.md` como `ExitPolicy` **puras**, sin conectarlas a los perfiles y sin tocar el libro (una prueba lo comprueba en los imports de los nueve módulos):
  - **M2** Chandelier (`extremo − k·σ`, activo desde un avance de `a` R), **M3** estructura (swing confirmado por fractal ± colchón de `b·σ`), **M5** híbrida por fases con **una** política por fase y nunca «el mejor de varios» (H5), **M6** barrera de tiempo, **M7** reversión del marco mayor, **S1** SL inicial con piso de `d_min·σ` y **M8** SL inicial por cuantil del MAE de las ganadoras.
  - **σ:** `sigma.py` con ATR de Wilder, cierre a cierre, Parkinson, Garman–Klass, Rogers–Satchell y Yang–Zhang; `harrv.py` con HAR-RV sobre las velas de 1 min, ajustado **solo con días anteriores**. Todos causales, en σ relativo por vela, y `nan` donde falta ventana: nunca 0 (un σ de 0 pondría el stop encima del precio).
  - **`ExitFeatures` v1** (`features.py`): σ, swings confirmados, dirección del marco mayor y rango mediano, cada campo con su **procedencia y su cobertura real**.
  - **`trail.py`:** el bucle de velas que comparten las candidatas, con la misma mecánica conservadora que `ladder.py` (entrada idéntica reutilizando `_entry`, trinquete, piso de ruido, redondeo al tick en contra, huecos a la apertura, velas ambiguas resueltas con 1 min).
  - **E5 sin fuga ni circularidad** (`winners_mae.py`): cuantil por pliegue calculado solo con ganadoras del tramo de **ajuste**, «ganadora» definida por una salida de **referencia fija** (nunca la que se evalúa, que es el defecto H1) y muestra mínima por estrategia@marco; sin muestra, no se aprieta.
- **Dos defectos que encontraron las pruebas, no yo:**
  1. El motor calculaba el candidato de stop con el extremo de la vela **anterior**, así que el arrastre iba un paso por detrás de `ladder.py`. Ahora la regla recibe el extremo **prospectivo**, igual que `ladder._Run.peek`. Se vio en el caso de 3 velas: el stop salía 99,2 cuando debía ser 109.
  2. Mi `htf_dir` usaba EMAs del **propio camino de 15 m**, no del marco mayor, que es lo que mide `ExecParams.htf` en todo el proyecto. Con el 1 h real, las salidas de M7 bajan de 1 825 a 970 y su E[R] descriptivo de +0,206 a +0,156. Si se hubiera quedado el sustituto, T134 habría medido otra cosa; ahora `source` declara cuándo es el marco mayor y cuándo el sustituto.
- **Un tercer hallazgo, de método:** la propiedad «paseo aleatorio sin costos ⇒ E[R] ≈ 0» fallaba con −0,11 R, y **no era el motor**: `walk_path` pega mechas sorteadas aparte del recorrido, así que el máximo de la vela no corresponde a ningún camino y un arrastre que ancla en el extremo mueve el stop a un nivel que el precio nunca visitó en ese orden. Con un camino **coherente** (15 m agregado de velas de 1 min reales) sale 0,00 con k = 1, 2,5 y 6, con y sin velas finas. Queda `coherent_path` en los helpers para cualquier medición futura de esperanza.
- **Comprobado sobre la copia real** (`v2/reports/t132_smoke.md`, 4 000 ideas de 2023, descriptivo y **sin** criterios de §5.4): las seis corren y cierran sin incidencias. Cobertura de rasgos en 3,5 años: σ 99,9 % (HAR-RV 94,8 %, le faltan los 60 días de ajuste), swings 100 %, marco mayor 100 %. S1 se mide **compuesta con M2**, que es como la usaría T134: sola solo puede perder (sin nada que la cierre en positivo, su E[R] condicionado a cerrar es −1 R por construcción), y así aparece etiquetada.
- **Archivos:** `v2/eim/paper/exits/{sigma,harrv,features,trail,rules,candidates,winners_mae}.py`, `v2/scripts/t132_smoke.py`, `v2/tests/paper/exits/test_{sigma,features,trail,candidates,winners_mae}.py`, `v2/reports/t132_smoke.{json,md}`, `PLAN/{STATUS,BITACORA}.md`.
- **Pruebas:** 212 en `tests/paper/exits/` (sin red), con las de §5.2 a cientos de semillas y la que exige la aceptación: el cuantil de M8 de un pliegue no cambia aunque se reescriba por completo su tramo de prueba. Archivos ≤ 300 líneas. `ruff` limpio.
- **Gate completo pendiente**, junto con el de T133: rompería la racha de T78 (§3 de `ESTADO_PROYECTO.md`, BACKLOG T127 (3)). Todo lo de T132 es aditivo: siete módulos y un script nuevos, sin modificar ningún archivo de código existente.
- **Abierto:** elegir parámetros o ganadora es T134, y necesita una **versión nueva del pre-registro** (`prereg_t131_v3`): poner M2–M8 y S1 como implementadas, quitar M4 (descartada en T133) y arreglar el nulo del control (BACKLOG T131 (8)) antes de juzgar nada. `prereg_t131_v2` no se edita.
- **Siguiente paso:** T134, con esas tres cosas resueltas en su propia versión del pre-registro.
## 2026-11-04 05:45 UTC · juanpablo-cpu · T134 experimento de salidas: 87 de 87 rechazadas
- **Veredicto: no se adopta ninguna salida.** 89 variantes de la rejilla pre-registrada sobre 60 720 ideas, ventana 2023-01-11 → 2026-07-11, 10 pliegues, embargo 200 h, ≈ 29 830 operaciones fuera de muestra por variante, 53 min. Nota `PLAN/notas/T134_experimento_salidas.md`, informe `v2/reports/exits_ab.{md,json,csv}`, reproducible con una orden: `python scripts/t134_exits_ab.py --data backups/t131_banco`.
- **Pre-registro v3** (v1 y v2 quedan publicadas e intactas): políticas de T132 como implementadas; M4 descartada por T133 **sin descontar sus intentos** (declararlas ya fue un grado de libertad gastado: siguen los 107, que es la cuenta conservadora); y el **criterio 6 redefinido**. Además se cerraron dos huecos de la propia v3 **antes de calcular nada con ella** (el historial lo muestra): la salida de referencia de E5 (`M1 be=1/0.1`, que no había nombrado) y el acompañante de S1 y M8 (`initial_stop.companion` = M0, porque las dos solo cambian el SL inicial y con qué se acompañan era un grado de libertad sin declarar).
- **El nulo del control, arreglado y validado.** El de la v1 y la v2 pedía que el R bruto de unas entradas al azar contuviera el 0, y eso solo vale si la serie es una martingala; el BTC no lo es y un arrastre es justo una apuesta a esa dependencia. El nuevo baraja los log-retornos reales de 1 min, rehace el camino de 15 m agregando desde ellos y compara contra esa distribución. Resultado: **todas las variantes pasan** con p = 0,62 y 0,67 (bruto observado +0,026 frente a un nulo de media +0,045, p95 +0,098). El «fallo» que T131 veía era la mala especificación, no un defecto del banco. Cierra BACKLOG T131 (8).
- **Lo que el experimento sí encontró: el SL inicial, no el arrastre.** Las dos únicas variantes que pasan el criterio 1 son de M8 (cuantil del MAE de las ganadoras) y la segunda mejor de todo el banco es de S1 (piso de σ). M8 es monótona: q=0,8 → −0,1404, q=0,9 → −0,1194, q=0,95 → −0,1045. `M8 q=0.95` da ΔE[R] **+0,0493** frente a M0 (IC [+0,0435, …], Romano-Wolf 0,0002), baja el drawdown de 4 591 a 3 121 R y el CVaR de −1,350 a −1,241, y **aguanta el estrés de costos** (×1,5: Δ +0,0595, p 0,0002). Coherente con Lo y Remorov: al alejar el stop, la misma pérdida en R cuesta menos en costos.
- **Por qué ni esa se adopta:** falla el criterio 2 (cociente 0,11 frente a 0,50 exigido y PF 0,475 frente a 0,841), el 4 (10/10 pliegues con Δ > 0 pero **2023 negativo**) y el 5 (no forma meseta), y **sigue perdiendo** −0,1045 R. Apartar el stop mejora la media y la cola pero no cambia la forma de las operaciones: las ganadoras siguen diminutas.
- **PBO 0,129**, por debajo del 0,20 pre-registrado. El 0,46 de T131 salía de medir once variantes casi idénticas; con 89 el CSCV tiene de dónde elegir.
- **Cuatro defectos encontrados por medir antes de lanzar y por desconfiar de los resultados.** Los cuatro habrían falseado el informe:
  1. **El piso de ruido lo decidía el redondeo al tick.** Se medía sobre el candidato ya redondeado, y como el redondeo va en contra del operador, una variante con `k` igual al piso quedaba siempre por dentro y el stop **no se movía nunca**: 15 variantes de M2 inertes, 0 movimientos, 55 221 velas recorridas en balde por idea, 28 de 60 operaciones sin cerrar y 276 s por variante. Ahora el piso se mide sin redondear.
  2. **`min_r = 0` nunca disparaba la barrera de tiempo** («avance < 0» es imposible porque el avance está acotado en 0): 3 variantes de M6 midiendo «no cerrar nunca». Ahora 0 significa sin excepción.
  3. **Las tres variantes de M8 eran la misma política:** salían idénticas hasta el cuarto decimal porque `grid` pasaba la misma función de cuantil a las tres y nunca usaba `q`, que es el parámetro que M8 varía. Entraban además en la corrección como tres copias correlacionadas y su meseta pasaba trivialmente. Ahora `grid.expand` recibe una fábrica de cuantiles.
  4. **El criterio 4 se medía sobre el E[R] absoluto por año en vez del Δ.** El informe decía a la vez «10/10 pliegues con Δ > 0» y «fallan los cuatro años»; esa incoherencia era la pista. §5.4 pide que la MEJORA aguante año a año, como el criterio 1; exigir rentabilidad absoluta cada año es criterio de la entrada (T27).
  El experimento pasó de ~200 h de cómputo a 53 min.
- **Y un fallo de método que atrapó una prueba:** el conjunto emparejado de `bench.run` es la intersección de **todas** las políticas de la corrida, así que al correr por lotes las cifras de una variante dependían de con quién le tocaba lote (la base daba n=112 con el lote completo y n=121 en lotes de uno). Habría invalidado el experimento entero. Ahora cada variante se mide sobre las ideas que ELLA cerró y cada comparación contra una base sobre las que cerraron las dos, con su n a la vista; una prueba compara lotes contra corrida completa y exige que no cambie ni una cifra.
- **Potencia para T135 (E9):** σ de las diferencias emparejadas de `M8 q=0.95` frente a M0 = **0,352 R** → **≈ 315 operaciones emparejadas** para detectar +0,0493 R con α 0,05 a una cola y potencia 0,80. El banco cierra 230 por semana pero con tamaño fijo y sin cupos: el ritmo real por perfil hay que tomarlo del libro en vivo, y esa traducción es de T135.
- **Lo que T134 no podía hacer, y se dice:** no aprobar nada (el criterio 7 es prospectivo y su dato nace en T135, así que el estado máximo era «candidata a T135» y ninguna llegó); el libro completo solo es calculable para M0 y M1, porque las demás exigen conectarlas a los perfiles (T135); S2 y S3 no se corrieron (permiso del usuario y T136) y cuentan como intentos.
- **Archivos:** `v2/eim/paper/exits/{surrogate,grid,verdict,experiment,exits_report}.py`, `v2/eim/paper/exits/versions/prereg_t131_v3.json`, `v2/eim/paper/exits/{prereg,trail}.py`, `v2/scripts/t134_exits_ab.py`, `v2/tests/paper/exits/test_{surrogate,grid,verdict,experiment}.py`, `v2/reports/exits_ab.{json,md,csv}`, `PLAN/{STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/notas/T134_experimento_salidas.md`.
- **Pruebas:** 255 en `tests/paper/exits/`, sin red. `ruff` limpio. **Gate completo pendiente** junto con los de T132 y T133, para no romper la racha de T78 (§3 de `ESTADO_PROYECTO.md`).
- **Nada tocado en vivo:** ni `data/`, ni la salida del bróker, ni los servicios. Nada habilita dinero real.
- **Abierto:** la pregunta ◆ de T134 al usuario (qué salida y qué tamaño adoptan los perfiles). La respuesta que sostiene la evidencia es **ninguna**, y lo del SL inicial es indicación para T136 y T49, no una salida que adoptar.
- **Lectura de conjunto de la fase 22:** cuatro mediciones independientes apuntan a la entrada y no a la salida — el PBO de T131, el oráculo de régimen de T133, las 87 variantes de aquí, y que la única mejora real sea geométrica (apartar el stop) y no de la regla de salida. La fase ha hecho su trabajo: ha descartado con pruebas que el problema esté en cómo se sale.
- **Siguiente paso:** la decisión ◆ del usuario. Según lo que decida, T136 (riesgo por operación con costos, donde encaja lo del SL inicial) o volver a la entrada (T27/T49). T135 solo tiene sentido si se adopta algo, y hoy no hay nada que adoptar.

## 2026-11-04 17:40 UTC · juanpablo-cpu · gate completo de la fase 22, verde
- **Hecho:** el `pytest` entero que T132, T133 y T134 habían dejado pendiente a propósito. Desde `main` @ `2dba569` y **por la cola de T127** (`jobs submit --name gate-fase22 --retry-paused 1 -- python -m pytest -q`, prioridad `batch`): **2 778 pruebas pasadas, 8 omitidas, 0 fallos** en 945 s (17:13–17:28 UTC), **sin ninguna pausa de la cola**. `ruff check eim tests` limpio antes de lanzarlo. Con esto la fase 22 no deja ningún gate pendiente: las 255 pruebas nuevas de `tests/paper/exits/` pasan dentro de la suite completa y no solo en su paquete.
- **Por qué ahora y no al cumplirse T78:** la condición que dejó escrita §3 era «en cuanto T78 cumpla sus 72 h **o si la racha se rompe por otra causa**». La racha estaba en **1 hora** (`hft_ops --streak`: actual 1 h desde 2026-11-04T16, mejor 23 h del 1–2 nov), así que romperla costaba una hora, no 71.
- **Lo que no se sabe todavía, y se dice:** el gate cayó entero dentro de la **hora 17 UTC**, que a esta hora aún no es auditable (el QC audita horas cerradas con margen). Si la 17 sale incompleta, la racha vuelve a 0 y se confirma por segunda vez lo medido el 2026-11-03; si sale completa, es la primera corrida del gate que la captura aguanta, y entonces lo que cambió fue la cola (prioridad `batch`). **Hay que mirarlo en la próxima sesión** con `python -m eim.data.collectors.hft_ops --root data --streak --symbol BTCUSDT`. La regla de §3 sigue en pie mientras no se ajuste el umbral (BACKLOG T127 (3)): no correr el gate completo con una racha ya avanzada.
- **Dato para T116:** es la primera corrida completa **verde** en `juanpablo-cpu` con los servicios en marcha. Las tres no verdes de T116 tenían Ollama generando sin parar; aquí Ollama estaba parado y el gate fue en `batch`. No cierra T116 (le faltan sus 3 corridas con el equipo descargado), pero descarta que el equipo por sí solo haga fallar las pruebas con plazo.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`. Sin cambios de código.
- **Corregido de paso en `ESTADO_PROYECTO.md`:** la cabecera estaba en T131 (ahora dice fase 22 cerrada) y la fila de T131 de §2 seguía citando el **PBO 0,46** como si fuera el número bueno; T134 lo deja en **0,129** y así queda anotado donde se lee primero.
- **Abierto:** la pregunta ◆ de T134, que sigue siendo lo único que la fase 22 espera del usuario (qué salida y qué tamaño adoptan los perfiles; la respuesta que sostiene la evidencia es **ninguna**), y la auditoría de la hora 17 UTC de la captura.
- **Siguiente paso:** la decisión ◆. Según lo que decida, T136 o volver a la entrada (T27/T49).

## 2026-11-05 22:25 UTC · juanpablo-cpu · T136 cierre: riesgo por operación con costos y freno gradual
- **Hecho:** cierre de T136, que venía de otra cuenta con la nota `PLAN/notas/T136_TRASPASO.md`. Rellenados los dos marcadores con el deslizamiento medido contra el libro, tras comprobar cada cifra en `v2/reports/t136_deslizamiento.json`: 114 stops medidos de 129 con cobertura, real mediana 2,08 pb frente a 5,70 del modelo, corto en el 28 %, veredicto «el modelo aguanta»; en la cola, 77,4 pb reales frente a 17,1. **No se cambia el modelo de costos.** Todo el código de T136 sale apagado y ningún perfil cambia.
- **Corregido del traspaso:** (1) el commit `16061ba` había metido `.claude/settings.local.json`, que al fusionar habría chocado con el archivo sin seguimiento del checkout principal: fuera de la rama, aunque sigue en su historia (es la lista de permisos locales, sin claves). (2) La nota estaba en `v2/PLAN/notas/` y todas las referencias apuntan a `PLAN/notas/`: movida. (3) Las filas de `ESTADO_PROYECTO.md` que daban T136 como siguiente tarea y T78 con fecha de cumplimiento ya no valían: actualizadas.
- **Hora 18 UTC del 2026-11-04, auditada: se perdió.** Incompleta, libro útil 98,39 %, 18 silencios, 0 huecos sin detectar; coincide con la primera versión de `t136_deslizamiento.py` (10,2 GB). Ninguno de los 114 stops medidos cae en ella, así que no afecta al resultado.
- **Hora 17 del gate de la fase 22: salió completa**, lo que la bitácora anterior dejaba abierto. El traspaso concluía de ahí que el gate por la cola ya no rompe la racha; **no se da por sentado**, porque el gate de T131 también iba por la cola y rompió su hora. Hay una sola medición a favor, y la regla de §3 se mantiene.
- **Encontrado de paso:** (1) las horas 10–21 UTC de hoy salen incompletas solo por la cobertura de `mark`, con los 3 600 mensajes presentes y el libro útil ≥ 0,99, desde el reinicio de Windows de las 08:11 UTC; parece un artefacto de medición y tiene la racha de T78 en 0 (BACKLOG T78, hipótesis sin demostrar). (2) La publicación externa de las 01:30 UTC terminó incompleta y `continuity check` no lo avisa (BACKLOG T125).
- **Archivos:** código y pruebas de T136 (`v2/eim/paper/{risk_budget,kelly,caps,slip_check,policy,book,params,vetoes}.py`, `v2/eim/paper/exits/{es_check,risk_study,risk_report,stats}.py`, `v2/scripts/t136_{riesgo,deslizamiento}.py`, `v2/tests/paper/`), informes `v2/reports/t136_*`, `PLAN/notas/T136_{riesgo,TRASPASO}.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. La nota de traspaso se conserva como registro; su apartado «sin commitear» ya no describe el estado.
- **Pruebas:** `ruff check eim tests` limpio. `pytest -q` entero por la cola (`gate-t136`, 21:57–22:21 UTC, desde el worktree, con `--data-dir` de los servicios para vigilar la captura real): **rc 0, 2 856 pasadas, 8 omitidas, 0 fallos** en 1 451 s, con una pausa de 115 s por RAM libre de 1 023 MB. El recuento sale del progreso del registro, porque `addopts` ya trae `-q` y con el segundo pytest no imprime la línea de resumen.
- **Abierto:** las tres ◆ de T136 (`risk_includes_costs`, tope de costo a 0,08 R, freno gradual). Auditar la hora 22 UTC de hoy, la del gate, cuando cierre: da una segunda medición de si el gate daña la captura; mirar `book_usable` y `depth`, porque `complete` está falseado por `mark`. El PR de T136 falta por fusionar.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios en esta sesión.
- **Siguiente paso:** fusionar el PR de T136 y responder sus tres ◆. Después, el frente de la entrada: T27 (puerta de edge) y T49 (versiones de estrategia).

## 2026-11-05 22:40 UTC · juanpablo-cpu · T136 fusionada, sus tres ◆ resueltas y T137 abierta
- **Hecho:** PR #208 fusionado (`fe33c1c`) y `main` traído a la carpeta principal **sin reiniciar servicios**: cargarán T136 en su próximo reinicio. El usuario resolvió la ◆1: `risk_includes_costs` se enciende **al cerrar T31** (→ 2026-11-27) y no antes. Queda como sección «Al cerrar» de `PLAN/T31.md`, que es lo que leerá quien cierre esa tarea, con dos trampas anotadas: la prueba que fija el valor apagado y la corrida de la portátil, a la que el cambio le llegaría al traer `main`. El parámetro sigue en `False`. Resuelta también la ◆2: el tope de costo **no se aprieta en los perfiles** y se evalúa junto con el SL inicial más amplio, como versión de estrategia puntuada por la puerta de T49. Y la ◆3: el freno gradual sustituye al de hoy **al cerrar T31**, decidiendo antes con qué regla reanuda, porque con tramo 0 no vuelve a operar. Los dos encendidos están en la misma sección de `PLAN/T31.md`.
- **Corregido:** el «siguiente frente: T27/T49» que venía del traspaso y de esta misma sesión no se sostiene tal cual: las dos están ☑ con veredicto negativo y la ficha de T49 excluye cambiar estrategias. A petición del usuario queda como **T137**, en una fase 23 nueva de la hoja de ruta (`PLAN/T137.md`), pendiente de empezar.
- **Archivos:** `PLAN/T31.md`, `PLAN/T137.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`, `PLAN/notas/T136_riesgo.md`. Sin cambios de código.
- **Pruebas:** sin código nuevo, así que no se repitió el gate; el último es el de T136. `build_roadmap.py` sin errores.
- **Abierto:** la regla de reanudación del freno gradual, antes de encenderlo al cerrar T31. La auditoría de la hora 22 UTC de hoy pasó a la sesión aparte sobre la cobertura de `mark`.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí; la cobertura de `mark` (T78) va en su propia sesión.
- **Siguiente paso:** empezar T137: versiones con SL inicial más amplio y tope de costo, puntuadas por la puerta de T49.

## 2026-11-05 23:20 UTC · juanpablo-cpu · T138: la racha de T78 está en 0 por una forma de contar y por el reloj
- **Hecho:** demostrada la hipótesis de la cobertura de `mark` con crudos: de las horas 09–21 UTC de hoy no falta ningún evento (46 800 de 46 800, intervalo entre eventos ≤ 1,018 s), pero contadas por segundo de llegada dan 5 308 segundos vacíos y 5 308 dobles. El modelo `1 − p(1 − p)` reproduce la cobertura con un error medio de 0,010. Causa de fondo: el reloj del equipo va ~835 ms adelantado desde el arranque de las 08:11 UTC (NTP y, sin NTP, cota por snapshots REST de al menos 624–652 ms). Windows Time sincroniza a diario, pero solo da el salto con más de 1 s de desfase: −1,607 s el 29-oct, menos de 1 ms estos días. Hora 22 auditada: el gate de T136 no dañó la captura (libro útil 1,0).
- **Preparado, sin aplicar:** medida `qc.cadence_coverage` (`QC_VERSION` 2) y `hft_ops --requalify DESDE [--apply]`, que lee solo `mark` y conserva el veredicto original. En una réplica en seco sobre las 150 horas auditadas solo cambian las 13 falsas, todas de no a sí. Ningún JSON escrito, ningún servicio reiniciado, el reloj sin tocar.
- **Archivos:** `v2/eim/data/collectors/{qc,hft_ops}.py`, `v2/tests/data/{hft_helpers,test_hft_qc_cadence}.py`, `PLAN/T138.md`, `PLAN/notas/T138_cobertura_mark.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA,00_MASTER}.md`, `PLAN/roadmap.html`, `PLAN/status.js`.
- **Pruebas:** `ruff check eim tests` limpio. Por la prioridad `batch`, en verde: `test_hft_qc`, `test_hft_qc_cadence`, `test_hft_ops`, `test_hft_capture`, `test_hft_events`, `test_usage`, `test_build_roadmap`, `test_tasks_inventory` y `test_catalog`. **Gate completo pendiente a propósito:** con la medida nueva la racha real lleva 14 h, y uno de cada tres gates la ha roto; no se arriesga antes de que el usuario decida si esas horas cuentan. Se corre al cerrar T138.
- **Corregido de paso:** esta tarea iba a ser T137, pero el PR #209 ya la usa para la entrada. `git merge` a mano porque `sync_with_base_branch` falló con «Committer identity unknown»; ojo también con `build_roadmap.py`: publica si la rama tiene las mismas tareas que el tablero vivo, aunque sean otras.
- **Abierto:** ◆ de T138: ¿se adopta la medida y se recalculan las horas pasadas? ◆ del reloj, con permiso. Sin explicar: por qué el arranque del 2026-11-03 casi no movió el reloj.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T137, sin cambios aquí.
- **Siguiente paso:** la decisión del usuario. Si adopta: fusionar, traer `main` a la carpeta principal sin reiniciar, `hft_ops --requalify 2026-11-05T09 --apply`, `--streak`, y el gate completo por la cola.

## 2026-11-06 00:20 UTC · juanpablo-cpu · T138 cerrada: medida adoptada y horas recalificadas
- **Hecho:** el usuario resolvió la ◆ («Sí, y recalcula»). Gate completo por la cola (`gate-t138`, 23:20:47–23:42:58 UTC, sin pausas). Después, `hft_ops --requalify 2026-11-05T09 --apply`: en seco y aplicado dieron lo mismo, 13 horas de no a sí, y dentro de cada JSON solo cambiaron `version`, `complete`, `coverage_cadence` y `requalified`. Con la hora 23, recalificada igual, la racha de T78 va en **15 h** (faltan 57); se cumple como pronto al cerrar la hora 2026-11-08T08 UTC. Ningún servicio reiniciado.
- **Comprobado de punta a punta:** el vigilante, aún con el código viejo, escribió la hora 23 en versión 1 y `--streak` dijo 0 h. Tras `--requalify`, 15 h. **Hasta reiniciarlo hay que recalificar antes de leer la racha**; `t78_streak` de `summary.json` tiene el mismo retraso.
- **Medición:** el gate de T138 no rompió la hora 23, pero se nota (libro útil 0,9989, 2 silencios, p99 de `bbo` 4 874 ms, con casi el triple de `bbo` que la hora 22). Van 3 gates que no rompen la hora, de 4; la regla no se levanta.
- **Archivos:** `PLAN/{T138,STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/T138_cobertura_mark.md`, `PLAN/status.js`. En el almacén: los JSON de QC de las horas 09–23 del 2026-11-05.
- **Pruebas:** `ruff check eim tests` limpio; `pytest -q` entero: 2 875 pasadas, 8 omitidas, 0 fallos en 1 331 s.
- **Abierto:** ◆ el reloj sigue ~835 ms adelantado (BACKLOG T138 (3)). Sin explicar: por qué el arranque del 2026-11-03 casi no lo movió.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T137, sin cambios aquí.
- **Siguiente paso:** dejar correr la captura hasta 2026-11-08T08 UTC sin gates completos, y recalificar antes de cada lectura de la racha.

## 2026-11-06 00:40 UTC · juanpablo-cpu · T137: versiones de entrada por la puerta de T49, ninguna validada
- **Hecho:** T137 entera, con el pre-registro `prereg_t137_v1` en `213247f`, anterior a todo cálculo. 520 versiones (las 104 estrategia@marco × `m8`, `s1`, `tope`, `m8_tope`, `s1_tope`), cada una con su propia sombra, puntuadas con `validation_v1` sin cambios. **Veredicto oficial: 0 VALIDADA, 484 EN OBSERVACIÓN, 36 RECHAZADA**, y ninguna cumple la regla de lectura pre-registrada para proponer seguimiento.
- **Lo que queda:** apartar el stop no crea ventaja, abarata el costo en R. En el banco el bruto sigue en cero en todas (padre −0,000 R, `m8_tope` −0,005 R); el neto mejora de −0,152 a −0,060 R y el costo baja de 0,152 a 0,054 R. La mejora de T134 y T136 era real, pero es costo diluido.
- **Decisión de diseño, fijada antes de calcular:** `M8 q=0.95`, `S1` y el tope se eligieron mirando T134 y T136, así que esa ventana es ajuste según la definición de T49, y además se heredan las automáticas del padre (hasta 2026-10-22T22:36Z). La lectura oficial queda en ≈ 11 días y 0 de 520 llegan a V1; la reserva tampoco. El banco es solo descriptivo, una cota optimista: llegan 102 de 365 y ninguna pasa V3 con Holm.
- **Cierra:** BACKLOG T134 (1), el control ahora mueve el SL en el 92 % de las ideas al azar con M8 y nada destaca sobre las sustitutas; y BACKLOG T136 (1), 15 m medido, costo ex ante de la idea media 0,490 R y el tope deja fuera el 100 %.
- **Encontrado:** (1) las unidades de M8 no coinciden desde T134 (cuantil en σ de Parkinson aplicado sobre σ ATR14, mediana 1,377); se conservó porque es la geometría con señal, y va a BACKLOG. (2) Un intento registrado podía ser padre de una versión viva y pasarle sus ventanas; lo atrapó una prueba y `ensure` ya no los ve. (3) La primera corrida mezclaba el control en los agregados: se vio porque el padre no daba la cifra de T134.
- **Archivos:** `v2/eim/validation/{entry_prereg,entry_versions,entry_run,entry_control,entry_report,attempts,service,gate,__main__}.py`, `v2/eim/validation/prereg/prereg_t137_v1.json`, `v2/eim/validation/attempts_t137.json`, `v2/eim/data/validation_store.py`, `v2/eim/api/{config,main}.py`, `v2/scripts/t137_entrada.py`, `v2/reports/t137_entrada.{md,json,csv}`, `v2/docs/OPERACION.md`, `v2/tests/validation/test_entry_{prereg,versions,control,registry}.py`, `test_service.py`, `PLAN/notas/T137_entrada.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`. `eim/paper` y el catálogo no se tocaron.
- **Pruebas:** cinco regresiones exactas contra T134 y T136 sobre datos reales. `pytest -q` entero por la cola (`gate-t137`, 00:10–00:30 UTC, desde el worktree @ `f569129`, con el `--data-dir` de los servicios): **rc 0, 2 908 pasadas, 8 omitidas, 0 fallos**, sin pausas. Tras traer `main` (T138) solo se repitieron `tests/validation` y las pruebas de `qc` de T138, porque no comparten código. La hora 00 UTC del gate no se auditó en la captura HFT.
- **Abierto:** la ◆ de T137: ¿se cierra la línea de apartar el stop? Los 520 intentos entran en el registro vivo al próximo reinicio de la API; hasta entonces el registro es `attempts_t137.json`. No se reinició nada.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** responder la ◆. Si se cierra, buscar entradas con bruto positivo, que es una tarea nueva.

## 2026-11-06 00:45 UTC · juanpablo-cpu · T137: el usuario cierra la línea de apartar el stop
- **Hecho:** el usuario resolvió la ◆ de T137: la línea se cierra. No se adopta ninguna versión, los perfiles no cambian y la corrida no se repite al cerrar T31. Los 520 intentos siguen contando en Holm.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/T137_entrada.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** sin código nuevo, así que no se repitió el gate; el último es `gate-t137`. `build_roadmap.py` sin errores.
- **Abierto:** fusionar el PR #211. Los intentos entran en el registro vivo al siguiente reinicio de la API.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** buscar entradas con bruto positivo, que es una tarea nueva todavía sin ficha.

## 2026-11-06 01:05 UTC · juanpablo-cpu · T139: ficha de la búsqueda de entradas con R bruto positivo
- **Hecho:** ficha `PLAN/T139.md`, con fila en `STATUS.md`, fase 23 en la hoja de ruta y en `00_MASTER.md` (no estaba) y una línea en `BACKLOG.md`. **Sin calcular nada sobre datos de mercado ni implementar estrategias:** las cifras nuevas son aritmética sobre lo publicado (`v2/reports/t137_entrada.csv`, costos de T137, criterios de `validation_v1`).
- **Lo que fija:** cinco hipótesis (H1 funding, H2 y H3 flujo agresor, H4 cascada forzada, H5 momento en 1 d) con la salida de `control_aleatorio`. 9 claves, familia de 841, z ≈ 3,85. 2023 → hoy solo descarta; se puntúa antes de 2023, de un solo uso, y en vivo desde el pre-registro. Regla de lectura de cinco condiciones y parada P0–P3 con fecha límite de 6 meses.
- **Hallazgos al calcular los mínimos:** V3 mide el bruto y V2 el neto, así que el costo manda sobre Holm desde n ≈ 160 en 1 h y n ≈ 560 en 4 h, y reducir la familia apenas ayudaría. 15 m no puede pasar V6 sea cual sea la entrada. La evidencia de 4 h son solo 114 días de contextos. V3 no controla la deriva. Que `taker_buy_v` esté en el banco de T131 y la historia anterior a 2023 **no se ha comprobado**: es el paso 4 de la ficha.
- **Archivos:** `PLAN/{T139,STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,00_MASTER}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** sin código nuevo. `ruff check eim tests` limpio y `test_build_roadmap` + `test_tasks_inventory` en verde (10 pruebas); **gate completo sin correr a propósito**, para no arriesgar la racha de T78 (como pronto hasta 2026-11-08T08 UTC) por un cambio solo de documentos. `continuity check` da CON AVISOS desde la carpeta principal; desde este worktree da NO SINCRONIZADO solo porque el worktree no tiene `v2/data`.
- **Abierto:** las cuatro ◆ de la ficha: abrir o parar ya, lista de hipótesis, parada vinculante, Holm completo.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, sin cambios aquí.
- **Siguiente paso:** responder las ◆. Si se abre, el primer commit es `prereg_t139_v1.json`, antes de descargar nada.

## 2026-11-06 05:40 UTC · juanpablo-cpu · T139: la lectura limpia da P1
- **Hecho:** el usuario respondió «lo recomendado» a las cuatro ◆. Pre-registro `3d396f7` antes de descargar; reglas y pruebas `8a599e7`; revisión de código `b56993e`; descarga de 2019-09-08 → hoy a `backups/t139_banco` por la cola; cobertura, regresión y banco con los intentos confirmados en `0d04ab3`; lectura limpia una vez, 770 s.
- **Resultado:** P1, ninguna clave sigue, y las 9 salen RECHAZADA. `flujo_sigue@4h` es la única cerca (+0,182 R netos, IC [+0,0002, +0,366], n = 152) y solo falla V3 con Holm (p 0,0016). Con una familia de 9 sí seguiría: consta en la nota, §2. No se reabre: se decidió antes de calcular. Se debilita en el banco (+0,018 R) y no podría validarse antes de la fecha límite.
- **Corregido:** la primera ficha leía el p95 de +0,096 R del control de T137 como si fuera con n ≈ 1 800; son 300 ideas por serie. Corregido antes del pre-registro.
- **Archivos:** `v2/eim/validation/hypotheses/`, `v2/eim/validation/{attempts.py,attempts_t139.json,__main__.py}`, `v2/eim/validation/prereg/prereg_t139_v1.json`, `v2/eim/api/main.py`, `v2/eim/data/timeframes.py` (1 d solo de almacén), `v2/scripts/t139_entradas.py`, `v2/tests/validation/{t139_market,test_t139_*}.py`, `v2/reports/t139_*`, `PLAN/notas/T139_entradas.md` y el plan.
- **Pruebas:** `ruff check eim tests` limpio y `tests/validation` en verde, a prioridad `batch`. **Gate completo sin correr** para no arriesgar la racha de T78. Las horas 03 y 04 UTC, con mis trabajos, salieron completas; la 05 sin auditar al escribir esto. Otra sesión corrió `gate-t135` a las 05:00 UTC, no es de aquí.
- **Sin desplegar:** la API sigue con el código anterior. Los 9 intentos entran en el registro al reiniciarla.
- **Abierto:** ◆ ¿se cierra la búsqueda con P1? Gate completo. Etapa en vivo sin implementar, porque ninguna clave sigue.
- **En curso:** T31, T45, T62, T104, T78, T116, T117, T127, T128, T139.
- **Siguiente paso:** la respuesta del usuario; después, el gate cuando no haya racha en juego, y T139 a ☑.

## 2026-11-06 05:30 UTC · juanpablo-cpu · T135 motor de la posición, construido y apagado
- **Hecho:** el usuario pidió empezar T135 «mientras no interrumpa lo que se está llevando a cabo». Su condición era que T134 aprobara una salida, y no aprobó ninguna; T137 además cerró la línea de apartar el stop. Se construyó lo que no depende de elegir: `exit_mode="adaptativo"` con M2, M3, M5, M6 y M7, por la autoridad de T114, con el suelo del diario T110, fase, motivo, fuente y versión, panel en «Perfiles» y cálculo de potencia (E9). **Ningún perfil lo usa y el A/B no empezó:** no hay salida que comparar. Todo en un worktree propio, sin reiniciar nada ni tocar la base.
- **Comprobado que no cambia nada de lo vigente:** contra `main`, con `PYTHONHASHSEED=0`, las huellas de los 4 perfiles, sus volcados y las 111 versiones de T49 son idénticos. La solución obvia lo habría roto: un `"adaptive": null` en el volcado cambia la versión de los cuatro perfiles.
- **Revisión de código (nivel alto, la que pide la ficha):** 10 hallazgos, 5 corregidos con prueba (`check_profiles`, `sigma` sin validar, tope de peso, plan de potencia editado a mano, fuente de `htf_dir` en el panel). Los otros 5 quedan en BACKLOG T135 y en la nota.
- **Encontrado de paso:** (1) **la API no abre el puerto 8000 desde las 01:41 UTC**, cuando el vigilante la reinició por «latido detenido 932 s»; el proceso vive y los latidos siguen, pero la interfaz no carga datos. No lo causó esta sesión y no se reinició. Hay alertas críticas a las 01:50 UTC («el recálculo bajaría el stop guardado»). (2) `params_fingerprint` cambia entre procesos, desde antes de T135 (BACKLOG T135 (2)).
- **Archivos:** `v2/eim/paper/{adaptive,adaptive_params,params,policy,book,summary,desk,service,ladder_book,protection_sync,versioning,ab_gate}.py`, `v2/eim/paper/exits/{trail,trail_limits,candidates,power}.py`, `v2/eim/{core,risk}/authority.py`, `v2/eim/web/src/paper_{adaptive,chart,fmt,profiles,protect,tables,types}.ts`, `v2/scripts/t135_potencia.py`, pruebas en `v2/tests/paper` y `v2/tests/architecture`, `PLAN/notas/T135_motor.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `ruff check eim tests` limpio; `tsc --noEmit` limpio; `pytest -q` entero por la cola (`gate-t135`, desde el worktree, vigilando la captura real): **rc 0, 3 006 pasadas, 8 omitidas, 0 fallos** en 945 s, sin pausas. El panel se comprobó en el navegador con datos de prueba, porque ningún perfil genera datos reales. **No probado:** la unión del libro y el diario con datos reales.
- **Abierto:** auditar la hora 05 UTC de hoy, la del gate, cuando cierre: es otra medición de si el gate daña la captura. Diagnosticar la API. El roadmap vivo no recoge el ◐ de T135 hasta fusionar, porque la rama de T139 ya publicó más tareas.
- **En curso:** T135 (◐), T139 en su propia sesión y sus trabajos en la cola; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** T135 queda parada hasta que haya una salida aprobada por §5.4; hoy el frente es la entrada (T139). Lo urgente es la API.

## 2026-11-06 13:55 UTC · juanpablo-cpu · Diagnóstico y reinicio de la API sin puerto; abiertas T140, T141 y T142
- **Hecho:** T135 fusionada en #213, con el motor apagado y sin traer `main` a la carpeta principal. El usuario pidió decidir y se diagnosticó la API solo leyendo. **Después, con su permiso y ya terminado el gate de T139, se reinició solo la API a las 13:51:18 UTC:** relanzada a las 13:51:31 y escuchando a las 13:51:54, con el mismo código (`d1921eb`). Los otros 14 procesos de servicio siguieron vivos y la captura siguió escribiendo. Interfaz comprobada en el navegador: EN VIVO y precio en movimiento. Las 5 alertas críticas volvieron a salir a las 13:52:37, como se esperaba hasta cerrar T142.
- **Causa:** `asyncio` cierra el socket de escucha cuando falla un `accept` (`WinError 64`; `proactor_events.py:864-871`) y el vigilante solo mira el latido, que sigue al día. Pasó en las dos instancias que recoge el registro. Debajo hay otro problema: el equipo saturado por `python.exe` ajenos sin identificar deja parada a la API y causó 3 reinicios en 46 h. Las alertas «el recálculo bajaría el stop guardado» son 5 operaciones congeladas desde el 2026-11-04, siguen abiertas en los libros de T31 y repiten el patrón del falso positivo del 31-oct. Evidencia en `PLAN/notas/T140_api_sin_puerto.md`.
- **Correcciones a lo escrito antes:** la API sí arrancó tras las 01:41 y perdió el socket hacia las 02:00. Ese reinicio no fue durante la copia, que empezó a las 01:48. Y fusionar T135 no bastaba para ver su ◐ en el roadmap vivo: hacía falta que la rama de T139, con más tareas, trajera `main`.
- **Captura T78:** el gate de T135 (05:10–05:26 UTC) no la dañó, la hora 05 salió completa. Las horas 06 y 07 salieron incompletas por silencios y desconexiones con el equipo libre y la cola vacía, lo que apunta a la red, sin poder asegurarlo. La hora 13, la del reinicio, salió completa. Racha de 6 h desde las 08 UTC; como pronto llega a 72 h el 2026-11-09 hacia las 08:00 UTC.
- **Archivos:** `PLAN/notas/T140_api_sin_puerto.md`, `PLAN/T140.md`, `PLAN/T141.md`, `PLAN/T142.md`, `PLAN/{00_MASTER,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** no aplica, son documentos. Lo leído: registros de operación y del vigilante, `data/usage`, velas de 1 m y la copia `backups/eim_20261106-000006`, abierta en solo lectura.
- **Abierto:** reconciliar las 5 operaciones (◆ de T142). Qué procesos saturan el equipo (T141). Reproducir el `WinError 64`, porque su relación con el bloqueo es una hipótesis (T140). **El fallo puede repetirse hasta cerrar T140:** el remedio está en `ESTADO_PROYECTO.md` §3.
- **En curso:** T135 (◐), T139 en su propia sesión; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** T140, que evita que vuelva a pasar en silencio, y T142, que importa para T31 porque esas posiciones siguen en sus libros.

## 2026-11-06 15:25 UTC · juanpablo-cpu · T140: la API no vuelve a quedarse sin puerto en silencio
- **Hecho:** T140 entera en la rama `claude/t140-puerto`, apilada sobre las fichas de `claude/t140-api-sorda` (PR #214). **Reproducido el fallo:** con el bucle bloqueado y un cliente que corta con RST, Proactor cierra el socket; Selector lo conserva, y se adopta. **El vigilante reinicia** tras 2 min sin escuchar (20 min si no llegó a abrirse), mirando la tabla de puertos y sin conectarse. **Registros** con hora y `vigilante.*` conservados entre arranques. **`continuity check` y el icono** distinguen «sin puerto» de «parada». `RUNBOOK.md` §16.
- **Se aparta de la ficha:** tabla de puertos en vez de conexión TCP, porque una sonda que cortara con RST podría provocar el fallo. La reproducción es `python -m eim.operation.accept_check`, dentro del paquete para que las pruebas la usen, y no un script suelto.
- **Revisión de código:** 10 hallazgos: 4 corregidos (falso «sin puerto» durante 15 min tras una parada, en el check y en el icono; documentación equivocada; prueba que no cubría `anyio`), 5 sin aplicar, la mayoría en BACKLOG T140, y 1 que no pedía cambios. Mirarlos destapó algo más: `Watchdog` también vigila la captura y los líderes, así que pasar stdout por tubería habría atado la captura de T78 al vigilante; ahora solo lo hace la API.
- **Archivos:** `v2/eim/operation/{port_watch,event_loop,accept_check,watchdog,__main__}.py`, `v2/eim/continuity/check.py`, `v2/scripts/{servicio_continuo,icono_bandeja}.ps1`, `v2/docs/{RUNBOOK,OPERACION}.md`, `v2/tests/operation/test_{port_watch,event_loop,service_logs}.py`, `v2/tests/continuity/test_check.py`, `PLAN/notas/T140_api_sin_puerto.md` §1 y §6, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `pytest -q` entero por la cola (`gate-t140`, desde el worktree, 14:59–15:18 UTC): **rc 0, 3 042 pasadas, 8 omitidas, 0 fallos**, una pausa de 125 s; `ruff` limpio. Ensayo con la API real en el puerto 18140 sobre datos vacíos: rutas, WebSocket, un ciclo de análisis, 60 RST sin perder el puerto y parada con `detener_servicio.ps1 -SoloCon`. **No probado:** el relanzamiento con `servicio_continuo.ps1` ni horas seguidas con Selector.
- **Medido:** la falta de puerto no alteró T31 (665 ciclos, reconciliación bien en los 665, capital igual). Otra sesión lo midió y reprodujo el fallo por su cuenta; ciclos, decisiones y capital se recontaron aquí.
- **Captura T78, con posible responsabilidad de esta sesión:** la hora 14 salió incompleta y la racha de 6 h volvió a 0. Hay un silencio a las 14:34 ajeno a la carga, pero la tanda de las 14:39–14:40 empieza 4 s después de mi `git worktree add`, y mi ensayo coincide con otro hueco a las 14:57. No se puede aislar la causa (nota §6). La cola pausó el gate a las 15:14 por 2 huecos más.
- **Abierto:** fusionar #214 y este trabajo. **Desplegar:** reiniciar vigilante y API (◆ permiso), porque hasta entonces el fallo puede repetirse. Leer el QC de la hora 15.
- **En curso:** T135 (◐), T139 en su PR #212; T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** el despliegue de T140 y después T142, que es lo que sí toca a los libros de T31.
## 2026-11-06 14:15 UTC · juanpablo-cpu · T139 cerrada: la búsqueda de entradas se para
- **Hecho:** el usuario delegó la ◆ de cierre («toma tu la mejor decision») y Claude decidió cerrar con P1, aplicando la regla de parada que el usuario hizo vinculante antes de calcular. Seguir `flujo_sigue@4h` habría sido una excepción justo ante un resultado cercano. T139 a ☑. Se trajo `origin/main` (T135) a mano, porque `sync_with_base_branch` falló con «Committer identity unknown»; conflictos solo en `BACKLOG`, `ESTADO_PROYECTO` y `status.js`.
- **Archivos:** `PLAN/{T139,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T139_entradas.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** `ruff` limpio y gate completo por la cola sobre el código fusionado: `gate-t139`, rc 0, **3 054 pasadas, 8 omitidas, 0 fallos**, 1 105 s, sin pausas. Contadas en el registro de puntos, porque `addopts = "-q"` más `-q` oculta el resumen (BACKLOG T139 (10)).
- **Gate y racha de T78:** se corrió a sabiendas con la racha en 5 h, porque era lo más barato que iba a estar. **La hora 13 salió completa,** con libro 1,0 y sin huecos. La hora 05, la que dejó abierta la sesión de T135, también. Con estas van cuatro horas de gate sanas y una rota; el registro está en `ESTADO_PROYECTO` §3.
- **T78:** con `mark` recalificado, la racha llegó a 21 h (2026-11-05T09 → 2026-11-06T05) y se rompió en las horas T06 y T07, sin ningún trabajo en la cola; causa sin investigar (BACKLOG). La actual va en 6 h desde T08 y T78 se cumple como pronto al cerrar la hora 2026-11-09T07 UTC. No se aplicó `--requalify --apply`.
- **Abierto:** PR #212 sin fusionar. ◆ del usuario, posterior a esta: para qué sirve entonces el sistema. La API escucha desde las 13:51 UTC y `/v2/health` da 200 (comprobado a las 14:48 UTC); el diagnóstico y las fichas están en el PR #214 y el fallo puede repetirse hasta desplegar T140. **Corrección:** una versión anterior de esta línea decía que seguía caída a las 14:09 UTC, por una prueba mía contra `/api/health`, ruta que no existe y da 404. Los 9 intentos entran en el registro al primer reinicio de la API después de fusionar este PR: el de las 13:51 fue sin ellos.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135.
- **Siguiente paso:** fusionar con permiso del usuario, y traer `main` a la carpeta principal, hoy en `b935cde`, sin reiniciar nada que no se decida aparte.
## 2026-11-06 20:00 UTC · juanpablo-cpu · T141: quién ahoga a la API, y opciones para decidir
- **Hecho:** el registro de consumo identifica a los programas ajenos que pasan de un umbral, por árbol para que un conjunto de trabajadores cuente como uno, con su orden recortada y sin secretos y su carpeta (`usage_foreign.py`). También guarda los fallos de página y la edad del latido. `usage incidents` cruza cada ciclo lento, reinicio y arranque lento con el consumo. `usage_alert.py` avisa con umbrales medidos. Informe con opciones en `PLAN/notas/T141_carga_ajena.md`.
- **Hallazgos:** (1) 4 de los 5 bloqueos coinciden con scripts de `OPERACION/PROTOTIPO` con 4–7 procesos, por hora y número de procesos (`--procesos 7` lanzado en el mismo segundo que el último latido de las 01:25:47); el quinto fue memoria acumulada. La cola no estuvo en ninguno. Es indicio fuerte, sacado de los registros de las sesiones, no lectura directa. (2) **Todo el EIM, captura incluida, corre con prioridad de memoria 2 y E/S baja;** los programas del usuario, con 5 y normal. (3) La CPU llena no dañó a la captura y la presión de memoria sí, con 3 horas incompletas: correlación con pocas horas. (4) El arranque de 7 min hace el mismo trabajo a menos del 9 % de un núcleo.
- **Aviso, repasado sobre 4,6 días con el código real:** los 3 reinicios, con 644, 2 705 y 967 s de margen; 8 de 10 ciclos de más de 120 s; 2,4 avisos al día. La condición de latido no se pudo repasar. La revisión de código encontró que un silencio de 30 min entre avisos dejaba sin notificar el tramo previo al reinicio de las 04:14: se quitó.
- **Archivos:** `v2/eim/operation/{usage,usage_win,usage_roles,usage_foreign,usage_alert,usage_incidents}.py`, `v2/tests/operation/test_usage_{foreign,alert,incidents}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/continuity/inventory.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `CLAUDE.md`, `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** `ruff` limpio y gate completo por la cola: `gate-t141`, rc 0, **3 102 pasadas, 8 omitidas, 0 fallos**, 965 s, sin pausas. Revisión de código a nivel medio: 10 hallazgos, corregidos. Una muestra real con `usage run --once`, sin escribir nada. Sin notificación real ni prueba desde la sesión 0. Cambios de prioridad probados solo en un proceso hijo propio.
- **Abierto:** T141 sigue ◐. Falta fusionar, reiniciar el registro de consumo (pide permiso; no toca la captura) y medir 3 días, hasta el 2026-11-10 si es hoy. Opciones ◆A–◆E del usuario. **Ninguna prioridad cambió y no se reinició nada.** No editados, por ser de T140: `watchdog`, `__main__`, `continuity/check`, los scripts y `RUNBOOK`.
- **En curso:** T140 en su sesión; T31, T45, T62, T78, T104, T116, T117, T127, T128, T135.
- **Siguiente paso:** con el registro ya reiniciado, `python -m eim.operation.usage incidents --days 7`. El usuario decidió ◆A y ◆B justo después: entrada siguiente.
## 2026-11-06 19:55 UTC · juanpablo-cpu · T142: las 5 comprobadas, efecto medido y causa arreglada
- **Hecho:** las 5 operaciones comprobadas una por una con velas de 1 min y trades de la captura: son falsos positivos y el recálculo las cierra con +22,22 USDT, que **ya están en el libro fijo**, porque `_record_ledger` corre antes que la pasada que las congela. Medida la distorsión reconstruyendo los libros con y sin ellas, hasta 2026-11-06 00:00 UTC: **16 entradas no tomadas y −167,10 USDT** (Moderado +17,30, Agresivo −171,26, PPP −13,14). La congelación favoreció a estos libros, y eso es suerte de la muestra. Arreglada la causa: el diario espera a tener las 15 velas de 1 min antes de guardar lo que dependa de esa vela de 15 m. El efecto va en los informes de T31 de este equipo.
- **Archivos:** `v2/eim/paper/{protection_settle,protection_ops}.py` (nuevos), `v2/eim/paper/{protection_sync,protection_desk,desk,ladder_floor}.py`, `v2/eim/operation/distortions.py` (nuevo), `v2/eim/operation/{report,weekly,supervisor}.py`, `v2/tests/paper/{test_protection_settle,test_t142_real_cases}.py`, `v2/tests/operation/test_distortions.py`, `v2/tests/fixtures/paper/t142_cases.json`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{T31,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `ruff` limpio y gate por la cola: `gate-t142`, rc 0, **3 093 pasadas, 8 omitidas, 0 fallos**, 1 075 s, sin pausas. Tras el gate solo cambió una cifra en un texto de `distortions.py` y se repitió su prueba. Casos reales del 31-oct y de los dos grupos del 4-nov, con velas de 1 min incompletas y completas: sin congelar y sin stop bajado; sin la espera reproducen el mismo escalón, stop y hora que el diario real. Huellas idénticas a `main` con `PYTHONHASHSEED=0`: 4 perfiles, volcados, mecánica y 104 versiones de T49. Libros A y B idénticos entre `main` y la rama. `code-review` (high): 9 hallazgos, 6 corregidos y 3 anotados.
- **Sin escribir en `data/paper.duckdb`:** todo sobre copias de `backups/eim_20261106-000006` en el directorio temporal de la sesión.
- **Abierto:** **las 5 siguen congeladas.** Falta, con permiso del usuario: fusionar, reiniciar la API y reconciliar (◆). Al hacerlo, poner `t1` en `distortions.py` y repetir la medida. Lo dejado fuera está en BACKLOG T142, sobre todo que el libro fijo no pasa por la espera (no observado: 91 de 91 filas coinciden).
- **En curso:** T142 (◐), T140 y T141 en sus sesiones; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** decisión del usuario sobre el PR de T142, y coordinar el reinicio con T140 y T141 para reiniciar la API una sola vez.

## 2026-11-06 19:20 UTC · juanpablo-cpu · T140: trae main y queda lista para el PR
- **Hecho:** se fusionaron #212 (T139) y #214 (las fichas), así que la rama trajo `main`. Solo chocaban `PLAN/{BACKLOG,STATUS,ESTADO_PROYECTO}.md` y `PLAN/status.js`: se conservó lo de ambos lados. Ningún archivo de código se solapa con T139.
- **Captura T78:** la hora 15, la del gate de T140, salió completa (libro útil 99,5 %) pese a sus 2 huecos, y la 16 también (1,0). La racha cuenta desde la 15, iba en 3 h a las 19:11 UTC y T78 se cumple como pronto al cerrar 2026-11-09T14 UTC.
- **Pruebas:** tras traer `main` se repitieron `ruff` y las pruebas de T140 y de continuidad, porque el resto no comparte código; la de los usos de `asyncio` que Selector no admite ya recorre también el código de T139. El gate completo es el de antes de traer `main` (`gate-t140`).
- **Abierto:** fusionar este PR. **Desplegar:** reiniciar vigilante y API (◆ permiso); la API sigue con el proceso de las 13:51 UTC y el fallo aún puede repetirse.
- **En curso:** T135 (◐); T31, T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** el despliegue de T140 y después T142.
## 2026-11-06 20:15 UTC · juanpablo-cpu · T141: el usuario decide ◆A y ◆B, y se aplican
- **Hecho:** ◆A, regla en `~/.claude/CLAUDE.md`, fuera del repositorio: lo pesado que se lance desde sesiones de Claude va por la cola y con 2 procesos como máximo; la orden se probó desde otra carpeta. ◆B, memoria y E/S de `hft_collector` y `liq_collector` de 2 y baja a **5 y normal**, a las 20:01:48 UTC, en marcha y sin reiniciar, comprobado hilo a hilo. `priority.apply_role` lo repite al arrancar. Herramienta nueva: `python -m eim.operation.priority_memory show|apply`. Se trajo `origin/main` (T140) a mano: `sync_with_base_branch` falló con el mismo «Committer identity unknown»; conflictos solo en `ESTADO_PROYECTO`, `STATUS` y `status.js`.
- **Sin tocar:** la API y los demás servicios siguen en memoria 2 y E/S baja, a propósito; hay pruebas que fallan si suben. No se reinició nada.
- **Corrección:** el informe decía que T78 podía cumplirse hacia el 2026-11-09 08:00 UTC. La racha se rompió en la hora T14 del 6-nov, también con el criterio recalificado, y va desde T15: como pronto al cerrar la hora 2026-11-09T14 UTC.
- **Archivos:** `v2/eim/operation/{priority,priority_memory}.py`, `v2/tests/operation/{test_priority,test_priority_memory}.py`, `v2/docs/OPERACION.md`, `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`; fuera del repositorio, `~/.claude/CLAUDE.md`.
- **Pruebas:** `ruff` limpio y gate completo por la cola antes de traer T142: `gate-t141-b`, rc 0, **3 154 pasadas, 8 omitidas, 0 fallos**, 1 471 s, con 1 pausa de 95 s (1 hueco nuevo en la captura; la hora 20 salió completa). Auditoría de la captura antes y después en el informe.
- **Abierto:** T141 sigue ◐. Falta fusionar el PR #216 y reiniciar el registro de consumo (pide permiso) y medir 3 días. **La mejora de ◆B no está demostrada:** hace falta un episodio en el que la API caiga y la captura no. Si la captura se reinicia antes de desplegar, vuelve a memoria 2. Las sesiones ya abiertas no leen la regla de ◆A.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141.
- **Siguiente paso:** fusionar con permiso del usuario, y después `python -m eim.operation.usage incidents --days 7`.
## 2026-11-06 20:25 UTC · juanpablo-cpu · T142: desplegada y las 5 reconciliadas, con una sexta congelada
- **Hecho, con permiso del usuario («Sí, los tres»):** PR #217 fusionado (`b1a0a11`), carpeta principal al día, reinicio de la API (solo la hija de `uvicorn`, a las 20:04:33 UTC) y las 5 reconciliadas a las 20:07 UTC con `--decision recalculo`. Cerradas en el diario al precio previsto.
- **Efecto real en el capital realizado:** Moderado +17,79, Agresivo −147,51, PPP −13,14 USDT. 18 entradas nuevas en el libro fijo, marcadas `retro`. Antes de reconciliar, las 390 operaciones eran iguales con el código viejo y el nuevo.
- **No previsto:** al bajar el capital de Agresivo, su única operación abierta (`15m:1793981700000:agente_technical`) quedó con otra cantidad (0,125 frente a 0,122) y se congeló a las 20:08 UTC. La nota no lo había previsto. El permiso cubría las 5, así que no se ha tocado.
- **Coordinación:** la sesión de T140 esperó a la reconciliación para reiniciar vigilante y API; se le avisó de que al arrancar debe salir 1 alerta, no 5.
- **Archivos:** `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** comparación de libros antes y después por la API. Gate por la cola sobre T140 + T142 juntas: `gate-t142-cierre`, rc 0, 3 129 pasadas, 8 omitidas, 0 fallos, 1 100 s, sin pausas.
- **Abierto:** permiso para reconciliar la sexta (◆); hasta entonces T142 queda ◐. Comprobar «sin alertas al arrancar» cuando no quede ninguna congelada.
- **En curso:** T142 (◐), T141 en su PR #216; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** decisión del usuario sobre la sexta.
## 2026-11-07 02:40 UTC · juanpablo-cpu · T142: la sexta reconciliada, 0 congeladas
- **Hecho:** con permiso del usuario, reconciliada `agresivo|BTCUSDT|BTCUSDT:15m:1793981700000:agente_technical` a las 02:33 UTC. **0 congeladas y 0 alertas de protección activas.** Cerró en su stop, 76 159,55, con −93,75 USDT (−1,17 R). La foto de antes y la de después solo difieren en esta operación: sin más cascadas.
- **Mientras esperaba:** el precio tocó su stop el 2026-11-06 a las 22:02 UTC y siguió abierta. El permiso llegó antes, pero la sesión se cortó y el usuario pidió repetirlo; se comprobó el estado y solo entonces se reconcilió.
- **Archivos:** `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py`, `PLAN/notas/T142_posiciones_fantasma.md`, `PLAN/{T31,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** tras el gate combinado solo cambiaron un texto y `t1` de `distortions.py` y documentos: `ruff` limpio y `tests/operation/test_distortions.py`.
- **«Sin alertas al arrancar», comprobado:** la sesión de T140 reinició el vigilante y la API a las 02:35:48 UTC, para desplegarla. A las 02:37:08 `/v2/paper` respondía con 0 congeladas, sin recuperaciones, 0 alertas desde el arranque y ninguna activa, y con el mismo capital en los 4 perfiles. T142 ☑.
- **Abierto:** PR #218, a la espera de permiso para fusionar: solo lleva la distorsión cerrada y documentos.
- **En curso:** T141 en su PR #216, que ahora tiene conflictos; T31, T45, T62, T78, T104, T116, T117, T127, T128 y T135 sin cambios aquí.
- **Siguiente paso:** fusionar #218 con permiso del usuario y traerlo a la carpeta principal; no hace falta reiniciar para esto hasta el próximo arranque, porque el texto del informe se carga al arrancar.

## 2026-11-07 02:45 UTC · juanpablo-cpu · T140 desplegada
- **Hecho:** vigilante y API reiniciados con permiso del usuario, a las 02:35–02:36 UTC, tras esperar a que T142 acabara de reconciliar y a un gate de T141. El puerto volvió a escuchar a los 42 s, con `--loop eim.operation.event_loop:selector_loop`. Detalle en `PLAN/notas/T140_api_sin_puerto.md` §7.
- **Comprobado:** 2 ciclos correctos con el mismo capital, WebSocket con ticks, 0 alertas de protección al arrancar, los otros 15 procesos con los mismos PID y `continuity check` dice que la API escucha. Registros anteriores conservados y los nuevos con hora.
- **Tropiezos:** la comprobación previa del despliegue traía `main` aunque no parara nada, y así entró T142 en la carpeta antes de saberlo; T142 reinició la API por su cuenta y con permiso a las 20:04 UTC, justo entonces. Después, mi sesión se cortó esperando un gate y el reinicio se retrasó 6 h. En ese tiempo la API siguió sin protección, sin que pasara nada.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `PLAN/notas/T140_api_sin_puerto.md` §7, `v2/docs/RUNBOOK.md`. Sin código, así que no se repitió el gate.
- **Abierto:** leer la hora 02 de la captura, la del reinicio. Vigilar la API con Selector unos días.
- **En curso:** T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** los PR #218 (T142) y #216 (T141) siguen abiertos en sus sesiones.
## 2026-11-07 02:55 UTC · juanpablo-cpu · T141: auditoría de ◆B y rama al día
- **Hecho:** auditoría de la captura hasta las 02:44 UTC: racha de 11 h (T15 a T01), horas T20 a T01 completas, cola máxima 100 y sin descartes. ◆B sigue aplicada (mismo arranque de la captura, todos los hilos en 5 y normal) y la API, ya con T140 y otro PID, sigue en 2 y baja. Ningún bloqueo desde el cambio. **◆A ya se usó:** `24_facetas_radio.py --procesos 2` fue por la cola y esta lo pausó dos veces por RAM. La rama trae `main` con T140 y T142, a mano y con conflictos solo en `ESTADO_PROYECTO`, `STATUS` y `status.js`.
- **Sin hacer:** el registro de consumo sigue con el código viejo, sin órdenes ni aviso, hasta fusionar y reiniciarlo. La sesión anterior se cortó con el gate ya terminado y la auditoría sin rellenar; los dos procesos en segundo plano no dejaron nada a medias.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`.
- **Pruebas:** tras traer T142, `ruff` y `tests/operation` por la cola: rc 0, 179 pasadas, 0 omitidas, 0 fallos, 135 s, sin pausas. **No se repitió el gate completo**, para no cargar el equipo con la racha de T78 en marcha: `gate-t142-cierre` y `gate-t141-b` salieron verdes por separado y esta fusión no toca código en conflicto.
- **Abierto:** fusionar el PR #216 y reiniciar el registro de consumo, con permiso del usuario. ◆C, ◆D y ◆E sin decidir.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141, T142.
- **Siguiente paso:** con el registro reiniciado, `python -m eim.operation.usage incidents --days 7` hasta el 2026-11-10.
## 2026-11-07 03:10 UTC · juanpablo-cpu · T141 desplegada: el registro ya nombra a los procesos
- **Hecho, con permiso del usuario:** PR #216 fusionado a las 03:00:21 UTC y carpeta principal en `85f02f5`. Se detuvo solo el registro de consumo (PID 7368) a las 03:00:45 y se volvió a lanzar la tarea programada, que solo completa lo que falta: nació a las 03:00:50 (PID 30816), en la sesión 1, con prioridad 6, memoria 2 y E/S baja como antes. La captura, la API y los demás servicios conservaron sus PID.
- **Comprobado en el servicio real:** un proceso de prueba de 350 MB salió en `data/usage` con su orden (`python.exe -I prueba_t141.py --procesos 1 --token ***`) y su carpeta; la clave falsa no quedó ni allí ni en el registro de operación. Las muestras traen `api_beat_age_s` y `faults`, cada 30 s, sin errores en `consumo.err.log`. Captura en el arranque de siempre, cola 0 y sin descartes; recolectores aún en memoria 5 y E/S normal.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/{roadmap.html,status.js}`. Sin cambios de código.
- **Pruebas:** no aplica, son documentos; lo probado es el servicio desplegado (arriba). Sin notificación real ni prueba desde la sesión 0.
- **Abierto:** medir hasta el 2026-11-10 03:00 UTC y cerrar T141. La mejora de ◆B sigue sin demostrarse. ◆C, ◆D y ◆E sin decidir.
- **En curso:** T31, T45, T62, T78, T104, T116, T117, T127, T128, T135, T141.
- **Siguiente paso:** a partir del 2026-11-10 03:00 UTC, `python -m eim.operation.usage incidents --days 7` y completar el informe, nombrando los procesos de cada bloqueo o diciendo que no los hubo.

## 2026-11-07 03:45 UTC · juanpablo-cpu · T135 reabierta: A/B de M8 congelado, empieza el 2026-11-08
- **Hecho:** el usuario pidió reabrir T135 midiendo M8. Se congeló un A/B prospectivo emparejado: tabla de 42 estrategia@marco, inicio 2026-11-08 00:00 UTC y mínimos de 4 semanas, 315 operaciones y 21 días. Sin adoptar nada.
- **Cambio de diseño:** se había hablado de un perfil aparte, y se descartó al leer §5.4: el criterio 7 compara con T134, que midió otra población. Un perfil tampoco era necesario y tocaba T31. El A/B corre sobre una copia, sin reiniciar nada.
- **Comprobado:** reproduce T134 hasta el último decimal (E[R] −0,10448885991888382, n 29 841). La potencia por día da 21 días y un efecto detectable de 0,042 R con 28. La cadena corrió con datos reales en un ensayo que **no cuenta** como resultado.
- **Revisión de código:** 10 hallazgos, 8 corregidos, entre ellos el veredicto, que se podía cambiar con solo seguir corriendo, y la mecánica sin fijar. Los otros 2, en BACKLOG T135. Por eso se congeló de nuevo: el primer archivo nunca se confirmó ni contó ninguna idea.
- **Captura T78:** la hora 02 de hoy, la del reinicio de T140, salió completa (libro útil 1,0).
- **Archivos:** `v2/eim/paper/exits/ab_live.py`, `v2/eim/paper/exits/versions/t135_ab_m8_v1.json`, `v2/scripts/t135_ab_m8.py`, `v2/scripts/t135_ab_semanal.ps1`, `v2/reports/t135_regress.json`, `v2/tests/paper/exits/test_ab_live.py`, `v2/tests/operation/test_service_logs.py`, `PLAN/notas/{T135_ab_m8,T135_motor}.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `pytest -q` entero por la cola (`gate-t135-m8`, 03:36–03:54 UTC, desde el worktree): **rc 0, 3 215 pasadas, 8 omitidas, 0 fallos**, sin pausas; `ruff` limpio. La hora 03 de la captura, la del gate, aún no tenía QC.
- **Abierto:** ◆ la tarea semanal de los lunes, que pide permiso. Sin ella, la pasada se lanza a mano.
- **En curso:** T135 (◐); T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** primera pasada a partir del 2026-11-09 y veredicto como pronto el 2026-12-06.

## 2026-11-07 04:05 UTC · juanpablo-cpu · T135: tarea semanal del A/B instalada
- **Hecho:** PR #221 fusionado y carpeta principal al día; solo entraron archivos nuevos que nada del vivo importa, así que no hizo falta reiniciar. Con permiso del usuario, tarea «EIM - informe semanal A-B M8 (T135)»: lunes 02:30 UTC, primera el 2026-11-09. Corre con la sesión del usuario iniciada y se pone al día si se perdió la hora.
- **Comprobado:** pasada completa con `v2\scripts\t135_ab_semanal.ps1`: copia actualizada, cobertura 100 %, informe EN CURSO con 0 ideas y su línea en el registro. Ese informe es anterior al inicio y no cuenta. La tarea programada en sí aún no se ha disparado.
- **Captura T78:** la hora 03, la de `gate-t135-m8`, aún no tenía QC. La racha iba en 12 h, con la hora 02 como última auditada.
- **Archivos:** `PLAN/{ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T135_ab_m8.md`. Sin código.
- **Abierto:** mirar el primer informe el 2026-11-09 y su línea en el registro. Veredicto como pronto el 2026-12-06.
- **En curso:** T135 (◐); T31 (→ 2026-11-27), T45, T62, T104, T78, T116, T117, T127 y T128 sin cambios aquí.
- **Siguiente paso:** nada en T135 hasta el veredicto. Las cifras semanales son provisionales.

## 2026-11-07 15:00 UTC · juanpablo-cpu · Decisiones delegadas: T62 y T117 cerradas, ◆ de T128 resuelta, T45 aparcada
- **Pedido:** el usuario delegó en Claude las cuatro tareas que la página «Vigía de tareas EIM» marcaba en rojo por esperar su decisión: T45, T62, T117 y el permiso de T128.
- **Hecho:**
  - **T62 ☑:** postura frente a YouTube = cumplir sus Términos (`v2/docs/SEGURIDAD.md`); equipo de referencia `juanpablo-cpu`.
  - **T117 ☑:** 4 692 conflictos revisados en la copia `eim_20261107-000047` (nota §8); se conserva lo local. T61 sin ◆.
  - **T128:** validación sin el recolector viejo. 38 de 39 velas de 1 h y 239 de 242 de 15 min idénticas, y donde difieren tiene más la captura (`PLAN/notas/T128_validacion_fuente.md`).
  - **T45:** aparcada hasta que haya claves de testnet.
  - Página del móvil: reglas actualizadas en `C:\Users\jo\.claude\eim-vigia\estado_tareas.py`, fuera del repo.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/{T117_primera_mezcla,T62_auditoria,T128_validacion_fuente}.md`, `v2/docs/SEGURIDAD.md`, `v2/scripts/t128_validar_fuente.py`.
- **Pruebas:** gate por la cola (resultado en el PR). Las lecturas fueron de solo lectura, en prioridad `batch` y sobre copias o Parquet ya cerrados. Nada del vivo se tocó.
- **Abierto:** en T128, la semana de `leaders.duckdb` (→ 2026-11-09 23:13 UTC; hoy pesa 2 676 MB frente a 1 267 MB) y la alerta «sin latido» de liquidaciones con el proceso vivo.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo documentos y un script, sin reinicio).

## 2026-11-07 15:25 UTC · juanpablo-cpu · Hoja de ruta con capítulos desplegables
- **Pedido del usuario:** que cada capítulo (fase) de `PLAN/roadmap.html` se pueda desplegar y que las tareas no se vean salvo al desplegarlo.
- **Hecho:**
  - Cada fase arranca plegada. Su cabecera es un botón (`aria-expanded`) con número, nombre, hechas/total y una flecha; debajo quedan la barra de avance y un resumen («Completo», «N en curso», «N listas», «N en espera»).
  - «Desplegar todos» y «Plegar todos» sobre la cuadrícula.
  - Lo desplegado se recuerda en el navegador (`localStorage`, `eim-phases-open`) y sobrevive al refresco de cada 4 s.
  - `PHASES` no cambia, así que `orphans()` de `build_roadmap.py` sigue igual.
- **Comprobado:** en http://127.0.0.1:8765/roadmap.html (publicado desde la rama). Al cargar: 24 fases y 0 tareas visibles. Al pulsar una se ven sus tareas, y sigue abierta tras `render()`. «Desplegar todos» muestra las 142 tareas y «Plegar todos», ninguna. Sin errores de consola.
- **Archivos:** `PLAN/roadmap.html`, `PLAN/BITACORA.md`.
- **Pruebas:** `tests/plan` y `tests/continuity` en verde. No hay código de `eim/`.
- **Siguiente paso:** fusionar el PR.

## 2026-11-07 15:45 UTC · juanpablo-cpu · Hoja de ruta: capítulos completos arriba
- **Pedido del usuario:** poner los capítulos ya completos arriba, bajo el avance general, para leer mejor los que tienen tareas en curso o en espera al desplegarlos.
- **Hecho (`PLAN/roadmap.html`):**
  - Sección «Capítulos completos · N» entre las tarjetas de arriba y los hitos, con tarjetas compactas que se pueden desplegar.
  - Debajo, «Capítulos por terminar · N» con su resumen. «Desplegar todos» y «Plegar todos» actúan solo sobre esta sección.
  - Un capítulo pasa solo de una sección a otra en cuanto se completa: `full` = todas sus tareas hechas.
- **Comprobado:** en el 8765, publicado desde la rama. Quedan 16 completos arriba y 8 por terminar abajo, todos con algo en curso, listo o en espera. Sin errores de consola.
- **Archivos:** `PLAN/roadmap.html`, `PLAN/BITACORA.md`.
- **Pruebas:** `tests/plan` y `tests/continuity` en verde.
- **Ajuste pedido a mitad de tarea:** se quita la tarjeta «Listas para empezar». Arriba queda solo «Avance general», a todo el ancho, y bajo él los capítulos completos. Comprobado en el 8765: una sola tarjeta arriba y ningún error de consola.
- **Segundo ajuste:** la línea de tiempo de hitos sube encima de «Capítulos completos». Orden final: avance general, hitos, capítulos completos, capítulos por terminar. Comprobado en el 8765, sin errores de consola.

## 2026-11-07 15:50 UTC · juanpablo-cpu · Bróker simulado: «Capital por perfil» legible y a lo ancho
- **Pedido del usuario:** el gráfico «Capital por perfil» no se leía (los nombres de los perfiles tapaban las curvas). Pasarlo a horizontal y ponerlo encima de «Velas · operaciones del perfil».
- **Hecho (`v2/eim/web/src/`):**
  - `paper_template.ts` y `paper.css`: el gráfico sale de la columna lateral y pasa a un panel propio a todo el ancho, entre las tarjetas de perfil y las velas. Las curvas van a la izquierda (270 px de alto) y la leyenda en columna a la derecha. Por debajo de 900 px se apila y la leyenda queda en 2 columnas. «Cuenta» se queda junto a las velas.
  - `paper_chart.ts` (`EquityChart`): las curvas ya no llevan el nombre del perfil; el eje muestra solo el último valor. La leyenda dice nombre, capital y % frente al capital inicial, con una línea punteada en el capital inicial. Al pasar el cursor por un perfil se resalta su curva y se atenúan las demás. Con un clic se oculta o se muestra, y el eje se reescala (siempre queda una curva visible).
  - Correcciones de paso:
    - El cursor sobre el gráfico daba a cada curva su valor actual cuando no tenía un punto en ese instante. Ahora da el último valor conocido hasta esa hora.
    - Al cambiar el tamaño de la ventana, el tramo se quedaba arrinconado hasta el siguiente refresco (`lockVisibleTimeRangeOnResize`).
    - Si cambia el conjunto de perfiles, se quitan las curvas que sobran.
- **Comprobado:** con un Vite temporal del worktree (5174) contra la API en marcha. Las cifras coinciden con la cuenta (Conservador 9.839,97 · −1,60 %). En 2026-10-28 15:00 COT los cuatro valores de la leyenda coinciden con la curva cruda de `/v2/paper`. Ocultar Agresivo separa las otras tres curvas. Se revisó a 1440 px y a 375 px, sin desbordes horizontales. Se corrigió un error de consola de la primera versión: la leyenda se pintaba antes de que llegaran los datos.
- **Archivos:** `v2/eim/web/src/{paper_template.ts,paper.css,paper_chart.ts}`, `PLAN/BITACORA.md`.
- **Pruebas:** `tsc --noEmit` y `ruff` en verde. El gate de pytest se corrió por la cola; su resultado va en el PR. No hay código Python.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal. El Vite del usuario (5173) recarga solo.

## 2026-11-07 16:15 UTC · juanpablo-cpu · T121: documentación, variables y tablero al día
- **Pedido del usuario:** «Ejecuta PLAN/T121.md».
- **Hecho:**
  - **Variables:** `v2/docs/OPERACION.md` §2 nombra ahora cada variable `EIM_*` del código con su defecto y su uso. Faltaban 18, no 10. Eran 8 de las 10 del diagnóstico (`EIM_CONTEXT_LLM` y `EIM_LOCAL_LLM_HOST` ya estaban) y además `EIM_REPORTS_DB`, `EIM_PRIORITY`, `EIM_NOTIFY`, `EIM_COPY_SIM`, `EIM_TESTNET_WS_API_URL`, `EIM_BOT_FREQTRADE_ENGINE`, las dos de Passivbot y las dos opcionales de `tests/opt_in.py`. Otras 9 solo estaban abreviadas (`/ _SECRET / _URL`, `EIM_SHARE_*`) y ahora llevan su nombre completo. Corregido el defecto de `EIM_OLLAMA_EXE`: el código no tiene ninguno; `E:\Ollama\ollama.exe` solo lo prueba `servicio_continuo.ps1`. `v2/tests/docs/test_env_vars.py` falla si el código (`eim/`, `scripts/`, `tests/opt_in.py`) nombra una variable sin fila, o si la tabla lista una que ya nadie lee.
  - **Tablero:** `PLAN/build_roadmap.py` saca las fases del plan. Cada tarea va a la fase de la cabecera de su `Txx.md`, en el orden de `STATUS.md`, y el nombre sale de la tabla «Fases y orden» de `00_MASTER.md`. Se le añadieron las filas 13 y 20 y se metieron en ella las 21–23, que habían quedado fuera. Las fases viajan en `status.js` (`phases`), y `roadmap.html` ya no tiene `var PHASES`. Si una tarea no declara fase, el script termina con código 1 sin tocar `status.js`. Una fase sin nombre se dibuja como «Fase N» con aviso. La red de huérfanas se conserva: avisa también si `roadmap.html` vuelve a traer una lista a mano. Las 142 tareas declaraban ya su fase y el orden de `STATUS.md` reproduce el tablero anterior.
  - **Árbol:** `v2/tests/repo/test_hygiene.py` mira lo que subiría un `git add -A` y falla si hay una base `.duckdb` (también una suelta fuera de `v2/data/` aunque esté ignorada), un `.env` o `env_EIM*`, un volcado `"EIM_X": "…"` o una clave `EIM_*KEY|SECRET|TOKEN` en claro. Otra prueba planta esos archivos en un repo temporal. En su primera corrida se cazó a sí misma: la clave de ejemplo iba literal. Hoy pasa en el worktree y en la carpeta principal (`v2/EIM_migracion/` está ignorada).
  - **Dependencias y guías:** `ONBOARDING.md` §3 dice ahora que `scipy` es obligatoria, explica el lock fijado a propósito (el re-fijado del 21-oct bajó `fastapi`, `numpy`, `pandas` y `pillow`) y cuáles son los extras opcionales. `RETOMAR_COLABORADOR.md` corrige el paso 5, que no coincidía con el script (lock + `-e . --no-deps`), y pide activar el entorno. También dice que no se arranque la API a mano si el equipo usa el servicio continuo (chocan en el 8000) y explica qué hacer si fallan las pruebas nuevas. Las tres guías (instalar, cambiar de equipo, volver) se enlazan desde `CLAUDE.md` y entre sí.
- **Comprobado:** tablero vivo en http://127.0.0.1:8765/roadmap.html (publicado desde la rama tras traer #224): 24 fases, las 142 tareas, «95 de 142» y sin aviso. Los capítulos plegables de #224 funcionan con las fases nuevas, y T121 sale «en curso» en la 20.
- **Archivos:** `CLAUDE.md`, `ONBOARDING.md`, `PLAN/{00_MASTER.md,build_roadmap.py,roadmap.html,status.js,STATUS.md,BACKLOG.md,BITACORA.md,ESTADO_PROYECTO.md}`, `v2/docs/{OPERACION,RETOMAR_COLABORADOR,MIGRACION_EQUIPO}.md`, `v2/tests/docs/test_env_vars.py`, `v2/tests/repo/test_hygiene.py`, `v2/tests/plan/test_build_roadmap.py`.
- **Pruebas:** gate completo por la cola (`gate-t121`, IDLE, 1 471 s, sin pausas): **3 225 pasadas, 8 omitidas, 0 fallos**; ruff limpio. Nuevas: `tests/docs/test_env_vars.py` (3), `tests/repo/test_hygiene.py` (2) y 5 en `tests/plan/test_build_roadmap.py`.
- **Abierto:** BACKLOG T121 (1)–(4): la columna «Tareas» de `00_MASTER.md` sigue a mano, `python-binance` falta en el lock, `ONBOARDING` §6.3 llama generado a `roadmap.html`, y hay líneas largas viejas en `build_roadmap.py`. No se pudo seguir `RETOMAR_COLABORADOR.md` de punta a punta: pararía los servicios de T31 y T78. Se revisó paso a paso contra `actualizar_colaborador.ps1` y `servicio_continuo.ps1`, y la interfaz con precio en vivo que da como resultado es la que ya sirve este equipo.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (documentos, pruebas y el script del tablero; sin reinicio de servicios).

## 2026-11-07 20:45 UTC · juanpablo-cpu · Bróker simulado: métricas de perfil en la leyenda de «Capital por perfil»
- **Pedido del usuario:** llevar las métricas de cada tarjeta de perfil (ops, acierto, PF, DD máx., abiertas, órdenes, riesgo, apalancamiento) a los perfiles de la leyenda de «Capital por perfil», en forma compacta. Elegido por el usuario: quitar las tarjetas y que la leyenda sea el selector de perfil.
- **Hecho (`v2/eim/web/src/`):**
  - `paper_eqleg.ts` (nuevo): cada perfil de la leyenda tiene dos botones. El grande lo elige (velas, cuenta y pestañas lo siguen, como hacían las tarjetas) y muestra nombre (con «agotada» si aplica), capital, % frente al capital inicial y las métricas en dos líneas. La línea de color oculta o muestra su curva. Cada dato va en un bloque que no se parte al saltar de línea.
  - `paper_chart.ts` (`EquityChart`): `set(perfiles, elegido)` rellena las métricas y marca el elegido (`select`, también al instante del clic). El clic solo oculta la curva si es sobre la línea de color.
  - `paper_template.ts`, `paper_view.ts`, `paper_head.ts`: fuera las tarjetas (`cardsHtml`) y su franja. El texto de ayuda del panel explica los dos clics.
  - `paper.css`: fuera las reglas `.pp-card*`. La leyenda pasa a 300 px. El elegido lleva contorno de su color, el resaltado un fondo tenue y el oculto va atenuado y tachado. La curva toma el alto de la leyenda (`contain: size`, mínimo 270 px) y por debajo de 900 px sigue apilada con la leyenda en 2 columnas.
- **Comprobado:** con un Vite temporal del worktree (5174) contra la API en marcha. Las cifras de la leyenda son las de las tarjetas (Moderado 9.308,38 · −6,92 % · 158 ops · acierto 80 % · PF 0,32 · DD máx. 8 %). Clic en Agresivo → «Cuenta · Agresivo» y su contorno verde. La línea de Conservador oculta su curva y lo atenúa. A 1024 px cada perfil ocupa 83 px y la curva crece a 372 px. A 375 px no hay desborde horizontal. Ningún error de consola. `tsc` y `vite build` limpios.
- **Pruebas:** gate completo por la cola (`gate-capital-leyenda`, IDLE, 1 306 s, sin pausas): **3 225 pasadas, 8 omitidas, 0 fallos**; ruff limpio. No hay pruebas de la web (solo `tsc`).
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo web; sin reinicio de servicios).

## 2026-11-07 21:30 UTC · juanpablo-cpu · T123: colas acotadas, ninguna etapa arrastra al resto
- **Pedido del usuario:** «Ejecuta PLAN/T123.md».
- **Inventario primero** (`PLAN/notas/T123_colas.md` §1): 15 fronteras de la tubería, con la cola que las separa, su tamaño real y qué pasa al llenarse. Cuatro fallos reales: (1) el escritor de la captura HFT tenía una cola **sin tope** (con el disco lento la memoria crecía sin límite); (2) el ejecutor de agentes esperaba el plazo **agente por agente** (k colgados = k × 30 s, contra su propio docstring) y dejaba **un hilo nuevo por vela** por cada agente colgado, hilos que además impedían cerrar el proceso; (3) el **pronóstico no tenía plazo** ni en la API ni en el ciclo: uno colgado paraba decisiones, reconciliación y kill-switch; (4) el difusor de la API **esperaba al análisis** de cada cierre, y durante ese rato la pantalla no veía el precio. Además, descartes que no se contaban (pantallas lentas, filas de un volcado fallido).
- **Hecho:** registro de fronteras con tope, política escrita y contadores por proceso (`v2/eim/observability/queues.py`), emitidos al observatorio como pieza nueva `observability.queues` y servidos en `GET /v2/obs/queues` (`v2/eim/api/obs_queues.py`); escritor HFT con freno a 200 000 filas sin escribir; ejecutor de agentes con plazo común desde el envío, hilos daemon y uno colgado como mucho por (agente, versión, símbolo, marco); `call_with_deadline` para el pronóstico (60 s) en la API y el ciclo; difusor con buzón de 1 por canal (gana la vela más reciente; la vela se guarda igual); `max_queue` declarado en todas las conexiones WebSocket; la interfaz muestra «Colas entre etapas» en el «Mapa del sistema» y en el detalle de cada pieza, con fuente y cobertura.
- **Medido en este equipo** (§4 de la nota): con un productor 10×, la recepción sin tope pasaba de 263 a 718 MB en 10 s y con tope se queda plana en 225 MB, con 4,3 M descartes contados; con el disco parado, el escritor crecía 3,5 MB/s sin fin y ahora se queda plano en 259 MB. En la prueba de la suite los descartes cuadran exactos en tres sitios (cola, marcas `overflow` y registro).
- **Comprobado en el navegador** con una API temporal del worktree (8011, datos vacíos) y un Vite temporal (5174): los contadores de la API llegaron al observatorio y se ven en la lista y en el detalle de «Difusor de la API»; las fronteras de la captura salen «sin datos» con su motivo. Servidores temporales parados y entradas de `launch.json` quitadas.
- **Archivos:** `PLAN/notas/T123_colas.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,CONTRATOS}.md`, `v2/docs/{ARQUITECTURA,OPERACION}.md`, `v2/eim/observability/{queues,emit}.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/api/{live,sources,obs,obs_queues}.py`, `v2/eim/agents/runner.py`, `v2/eim/operation/cycle.py`, `v2/eim/data/collectors/{hft_ws,hft_writer,writer,binance_ws,liq_ws}.py`, `v2/eim/web/src/{obs_queues,obs_types,obs_detail,obs_view}.ts`, `obs.css`, `v2/scripts/t123_carga.py` y las pruebas nuevas.
- **Pruebas:** gate completo por la cola (`gate-t123`, IDLE, 1 085 s, sin pausas): **3 253 pasadas, 8 omitidas, 0 fallos**; ruff limpio; `tsc --noEmit` limpio. Nuevas: `tests/observability/test_queues_bounded.py` (16), `tests/observability/test_queues.py` (3), `tests/data/test_backpressure_load.py` (3), `tests/api/test_hub_backpressure.py` (2), `tests/operation/test_cycle_forecast_deadline.py` (1) y 3 en `tests/agents/test_runner.py`; ninguna con `skip`.
- **Abierto:** BACKLOG T123 (1)–(6).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal, **sin reiniciar servicios**. Desplegar (reiniciar captura HFT, API y ciclo) es ◆ del usuario y conviene hacerlo después de la hora 2026-11-09T14 UTC, cuando la racha de T78 puede haberse cumplido; entonces medir en vivo con `/v2/obs/queues` y anotarlo en §5 de la nota.

## 2026-11-09 04:10 UTC · juanpablo-cpu · T124: instantáneas de datos versionadas; todo backtest se puede repetir
- **Pedido del usuario:** «PLAN/T124 execution».
- **Hecho:**
  - **Instantánea** (`v2/eim/data/snapshots.py`, `snapshot_view.py`): tabla `data_snapshots` en `data/snapshots/snapshots.duckdb` con id derivado del contenido. Es inmutable: con otros datos sale otra. **Congelada** = copia Parquet en `frozen/<id>/`, comprobada contra su hash al leerla. **Ligera** = solo identidad. `SnapshotView` imita `Store` y corta en su fecha: una vela posterior lanza `LookaheadError` (entregable 5).
  - **Revisiones** (`revisions.py`, llamado desde `Store._upsert` y `add_history`): una fila ya guardada que cambia queda en `data/snapshots/revisions/AAAAMMDD.<pid>.jsonl`, con antes, después, momento y fuente. Rellenar un hueco o reescribir lo mismo no cuenta. `affected` dice qué instantáneas toca: las de su rango creadas antes de la revisión.
  - **Resultados** (`results.py`): `data_results` y `repro_checks`. Registran resultados la puerta de edge (cada ventana; `result_id` en el JSON), `backtest.cli` y `calibration.cli` (los tres calculan desde la instantánea) y la puntuación de bots (`bots/score_inputs.py`: lee lo de siempre y fija exactamente lo leído en instantáneas ligeras). Sello común `reproducibility` (`repro/stamp.py`). Sin él, el informe y la interfaz dicen **«No reproducible (T124)»**: escuadrón, «Backtest / VRM» (a la carta, siempre no) e informe semanal (T27).
  - **`python -m eim.repro`** (`repro/{cli,replay,kinds,text,code,adopt}.py`): `instantanea`, `instantaneas`, `revisiones`, `resultados`, `repetir` y `adoptar-t27`. `repetir` toma como base los datos de la instantánea, los parámetros grabados y el código de hoy, y cambia un factor cada vez para separar **código**, **datos** (copia alterada, o almacén distinto que cambia la cifra) y **parámetros** (los vigentes cambian la cifra). Las velas distintas se cuentan como anotadas o sin anotar.
  - **Documentado** en `v2/docs/OPERACION.md` §4, «Instantáneas de datos y `repetir`», incluido **por qué no ArcticDB** (BSL 1.1, uso gratuito solo no comercial), y en `ALMACENAMIENTO.md`, `PLAN/CONTRATOS.md` (fase 20) y §6 de `v2/reports/edge_gate.md`.
- **Aceptación, con datos reales** (por la cola, IDLE): las 7 ventanas de BTCUSDT de T27, adoptadas desde `backups/t131_banco` (4 880 velas sin huecos cada una), **se repiten exactas, 8 de 8 cifras**. Detecta además que el modelo de costos ganó `slip_entry_base_bps` y `slip_entry_vol_k` y que con ellos la cifra no cambia. En una copia del almacén, la vela 2023-03-04 16:00 UTC alterada a mano da «NO SE REPITE · causas: DATOS» (1 vela sin anotar; cambia el Sharpe de comprar y mantener). El almacén vivo de este equipo solo tiene BTC 1h desde agosto y nada de ETH desde 2023: ETH no se adoptó.
- **Comprobado en el navegador** (Vite temporal 5174 contra la API viva, que aún corre el código viejo): el escuadrón muestra «No reproducible (T124): sin instantánea de datos.». Con la respuesta nueva simulada en el navegador muestra «Reproducible (T124): datos fijados en 2 instantáneas · repetir con …». «Backtest / VRM» muestra «No reproducible (T124): cálculo a la carta…»; las cifras de esa captura son de prueba, inyectadas en el navegador. Vite parado, `launch.json` restaurado y enlace a `node_modules` quitado.
- **Archivos:** `v2/eim/data/{snapshots,snapshot_view,revisions,results,store}.py`, `v2/eim/repro/*`, `v2/eim/bots/{score_inputs,scorer,scorecard_report}.py`, `v2/eim/calibration/{gate_cli,cli,report}.py`, `v2/eim/backtest/{cli,report}.py`, `v2/eim/api/more.py`, `v2/eim/operation/weekly.py`, `v2/eim/web/src/{squad_ui,squad_types,more_market}.ts`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `v2/reports/edge_gate.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO,CONTRATOS}.md`.
- **Pruebas:** gate completo por la cola (`gate-t124`, IDLE, 1 300 s, sin pausas): **3 282 pasadas, 8 omitidas, 0 fallos**; ruff limpio; `tsc --noEmit` limpio. Nuevas: `tests/data/test_snapshots.py` (8, con la del lookahead), `tests/data/test_revisions.py` (5), `tests/repro/test_repetir.py` (11: cada causa sola, las tres juntas, copia alterada, ligera, solo datos, recálculo que falla), `tests/repro/test_producers.py` (3: puerta de edge y `backtest.cli` reales) y 2 en `tests/bots/test_scorer.py`.
- **Carga del equipo:** la cola pausó la demostración 95 s a las 03:28 UTC por «2 huecos nuevos en la captura». En ese momento corrían, fuera de la cola y en IDLE, pruebas sueltas de bots y de los productores. No se pudo atribuir: el consumo del día no marca horas saturadas. Desde entonces todo fue por la cola, de uno en uno.
- **Abierto:** BACKLOG T124 (1)–(6): `data/snapshots/` fuera de las copias (T115), sin recálculo de calibración ni de bots, las ligeras no reconstruyen, revisiones solo por consola, ETH de T27 sin adoptar y el sincronizador no vuelve a pedir velas guardadas.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal **sin reiniciar servicios**. La instantánea de la puntuación de bots, la anotación de revisiones y la marca de «Backtest / VRM» entran al reiniciar la API y el ciclo: es ◆ del usuario y va junto con el despliegue de T123, después de la hora 2026-11-09T14 UTC. Las 7 ventanas adoptadas ya están en `data/snapshots/` de este equipo: `python -m eim.repro resultados`.

## 2026-11-09 05:10 UTC · juanpablo-cpu · Diagnóstico de rentabilidad y apertura de la fase 24 (T143–T146)
- **Pedido del usuario:** «con base en todo lo aprendido por el sistema y sus algoritmos podríamos hacer un análisis senior de qué está pasando con nuestro proyecto para que aún no sea rentable, teniendo en cuenta que ya la cantidad de operaciones ganadas superan las operaciones perdidas», y después «sí, nota y tareas».
- **Hecho (solo lectura y documentos; ni una línea de código de operación):**
  - **Lectura del libro vivo** por `GET /v2/paper/ledger.csv` (la API tiene `data/paper.duckdb` abierta en exclusiva, así que no se puede leer en paralelo): 3 449 cierres, 411 con peso y 3 038 en sombra; de los de peso, 214 vividos y 197 `retro`. Corregido un error de clasificación que habría invalidado el análisis: `pnl_usdt` vale 0 en las operaciones sin peso, así que todo se clasifica por **`r > 0`** y se separa con peso / sombra / `retro`.
  - **La paradoja, resuelta:** acierto **66,4 %** (142 ganadas, 72 perdidas), ganador medio **+0,349 R**, perdedor medio **−1,071 R**, cociente **0,33** → punto de equilibrio en **75,4 %**. Esperanza **−0,129 R** (−6,72 USDT por operación). El patrón se repite en los cuatro perfiles, así que no es configuración de uno.
  - **El mecanismo:** la escalera cierra el **58,4 %** de las operaciones en +0,108 R (aporte total +0,063 R, menos de lo que cuestan en comisiones) y el lado perdedor se va al stop completo, −1,144 R. TP solo el 9,3 %, a +1,790 R. Truncamos los ganadores y dejamos correr los perdedores, por código.
  - **La fricción (1 630,1 USDT) es mayor que la pérdida neta (−1 438,5):** 14,1 pb del nocional con el SL a 1,21 % = **0,125 R por operación**; 15 m 0,157 · 1 h 0,123 · 4 h 0,091. 256 de 411 entradas son `market`.
  - **Debajo no hay nada que recuperar:** bruto del libro **−0,004 R**; T137 −0,128 R; T139 como mucho +0,060 R contra un mínimo necesario de 0,19–0,50 R; T27 con la entrada al azar mejor que la estrategia (−0,43 frente a −0,49 R) y comprar y mantener en +188 %; calibración de W45 con 46,5 % de acierto direccional. Razón mecánica en T44: 6 de 14 agentes al 100 % `no_data` y los que votan correlacionados 0,44–0,68.
  - **Dos contaminaciones de la medición:** el informe semanal de T31 ve 1, 0 y 1 operación con resultado en W43–W45 mientras el libro cierra 43, 30, 118 y 23 con peso (solo 45 de 411 llevan `floor_trade`); y las 197 `retro` de T142 siguen dentro del libro.
- **Abierta la fase 24** en `PLAN/00_MASTER.md`: **T143** (fricción: maker medido antes de adoptarse, `risk_includes_costs` y retirada de 15 m) ‖ **T144** (una sola contabilidad) → **T145 ◆** (qué clase de ventaja se persigue: microestructura propia, arbitraje/funding, market making pasivo o solo análisis; se elige una) → **T146** (la síntesis deja de sumar cinco veces el mismo voto, solo si queda línea direccional). No reabre T139 (P1 es vinculante) ni adopta salidas (T134 rechazó 87 de 87).
- **Archivos:** `PLAN/notas/diagnostico_rentabilidad_2026-11-09.md` (nuevo), `PLAN/{T143,T144,T145,T146}.md` (nuevos), `PLAN/{00_MASTER,STATUS,BITACORA,ESTADO_PROYECTO}.md`, `PLAN/status.js`.
- **Pruebas:** ninguna. No se tocó código, así que no se corrió el gate; `python PLAN/build_roadmap.py` sí (146 tareas, 98 hechas, 25 fases, publicado en `v2/data/roadmap_live`).
- **Abierto:** T143, T144, T145 y T146, ninguna empezada. La ◆ de T145 es la que `ESTADO_PROYECTO.md` §0 tenía anotada como pendiente desde T139.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal. **Sin despliegue ni reinicio de servicios:** esta sesión no cambió código. T143 no se puede desplegar mientras T31 cuente semanas sin ◆ del usuario.

## 2026-11-10 02:30 UTC · juanpablo-cpu · T143: entregables 3, 4 y 5 y revisión
- **Pedido del usuario:** «atácalos», sobre lo que faltaba de T143 y T145.
- **Hecho:** retomado el entregable 3, que una sesión anterior dejó escrito sin commit: la puerta de marcos por costo (`tf_gate.py`), con comprobación al arrancar. Entregable 4: el costo vivido sale del libro fijo con el método del diagnóstico y se ve en el panel (bajo el balance, junto a la puerta de marcos) y en el informe semanal de T31 (sección «Costo medido»). Entregable 5: contrafactual sobre las 224 operaciones vividas.
- **Resultado del 5:** el costo baja de 0,123 a 0,083 R (−33 %, no los ~0,06 estimados) y la esperanza neta **no mejora** (−0,150 → −0,153 R). En lo vivido, 15 m era el mejor marco (−0,048 ± 0,140, n = 64), pero la sombra, con 1 378 operaciones, lo pone como el peor (−0,344 ± 0,039): lo vivido es ruido y su salida se sostiene.
- **Revisión de código (high):** 9 hallazgos. Corregidos 4 (la puerta avisa si cierra todos los marcos; el costo vivido se cachea por filas del libro; el filtro `retro` acepta el texto del CSV; el registro de arranque aclara que usa la línea base). Quedan para la ◆ los tres que cambian T31 al desplegar: el riesgo con costo encendido en los PROFILES por defecto, la puerta y maker sin versión de perfil, y SimBroker de 4 a 5 pb. También queda sin tocar que el riesgo con costo usa `est_cost_frac` fijo.
- **Archivos:** `v2/eim/paper/{tf_gate,cost_ledger,cost_whatif,desk,summary,params,catalog,ideas,maker_ab,versioning}.py`, `v2/eim/operation/{report,report_costs,weekly,supervisor}.py`, `v2/eim/web/src/{paper_cost,paper_balance,paper_types}.ts`, `paper.css`, pruebas en `v2/tests/paper/`, `v2/scripts/t143_antes_despues.py` y `v2/reports/t143_antes_despues.{md,json}`.
- **Pruebas:** ruff limpio, `tsc --noEmit` limpio, pruebas de paper y operation verdes. Gate completo por la cola: ver STATUS.
- **Abierto:** la ◆ de despliegue (¿se fusiona ahora, cambiando T31, o en una corrida aparte o al cerrar T31?).
- **Siguiente paso:** decisión del usuario sobre T143 y T145.
## 2026-11-09 09:50 UTC · juanpablo-cpu · T147 abierta: por qué la puerta de T78 no se cierra
- **Pedido del usuario:** ponerse al día del proyecto tras avanzar en otras cuentas y, al ver que T78 seguía corriendo cuando se había proyectado terminar «a más tardar el 7», averiguar si había una inconsistencia que estuviera deteniendo el avance de otras tareas. Luego: «Sí, escribe T147».
- **Auditoría (solo lectura) de las 232 horas de QC en disco** (`data/micro_hft/qc/symbol=BTCUSDT`, 2026-10-28T23 → 2026-11-09T08). Hay inconsistencia, y es de medición, no de captura:
  - **El código es más estricto que el criterio escrito.** §Aceptación de `PLAN/T78.md` pide cobertura, 0 huecos sin detectar y ≥ 99 % de top-10; `qc.py::_complete` exige además `bbo` ≥ 99 % y cadencia de `mark` ≥ 99 % por hora. Con el criterio escrito la racha es de **51 h**; con el del código, de **31 h**. Tres horas cortaron su racha cumpliendo el criterio escrito: 2026-11-08T01 (libro 99,86 %, top-10 100 %, 0 huecos sin detectar, rechazada por `bbo` 98,31 %), 2026-11-06T14 y 2026-11-06T00 (libro y `bbo` al 100 %, rechazada solo por `mark`).
  - **Contradice el diseño de T78**, cuyo §3 dice que los tramos con hueco «se marcan, no se arreglan», y la puerta rechaza la hora por tener un tramo marcado.
  - **La recalificación de T138 nunca se aplicó:** 15 de 232 horas en `QC_VERSION = 2`; 217 siguen con la regla vieja de `mark`.
  - **La puerta es inalcanzable:** 18,1 % de horas incompletas (9,9 % en los últimos 7 días; 4,2 % en el mejor día observado) → espera media de 756 días para 72 seguidas, 20 incluso al mejor ritmo visto. 22 rachas en once días, mediana 6 h, máxima 31 h. **15 de los 21 cortes fueron roces y 6 caídas reales.** Por eso falló la proyección al 7 de noviembre: suponía cero cortes.
  - **Castiga arreglar el sistema:** desplegar exige reiniciar, reiniciar rompe la racha y la racha bloquea el despliegue de T123 y T124, hechas desde el 7 y el 9.
  - **Lo que está impecable y no se toca:** 0 huecos sin detectar y 100 % de coincidencia top-10 en las 232 horas, sin una excepción; libro útil agregado de 99,954 % en las últimas 57 h. 13 días contiguos en disco, 916 MB/día, retención de 45 días, 468 GB libres.
  - **Costo del bloqueo:** T79 y T80 declaran `T78` como prerrequisito, así que la cadena T79→T86 entera (8 tareas) está detrás, más el despliegue de T123/T124 y las corridas limpias de T116.
- **Escrita `PLAN/T147.md`** (fase 21, depende de T78 T126 T138): alinear `_complete` con el documento (`bbo` y `mark` informan, no vetan), aceptación por ventana (≥ 72 h con ≥ 99 % de horas completas) en vez de racha frágil, atribución de cada hora incompleta a causa nuestra o del exchange, ventana de mantenimiento declarada para poder desplegar sin perder la corrida, recalificación de las 232 horas con veredicto honesto y documentación en `T78.md`, `RUNBOOK.md` y `OPERACION.md`. El veredicto es **◆ del usuario**: si sale que T78 ya está cumplida, abrir T79–T86 lo decide él.
- **Archivos:** `PLAN/T147.md` (nuevo), `PLAN/{STATUS,00_MASTER,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** `ruff` limpio; gate completo por la cola (`gate-t143`). Nada que probar todavía: la tarea está escrita, no implementada. `python PLAN/build_roadmap.py` → 143 tareas, 98 hechas, 24 fases, roadmap vivo publicado.
- **Abierto:** el informe semanal del A/B de M8 (T135) falló el lunes a las 02:31 UTC con `rc=1` por un `UnicodeEncodeError` al imprimir la `Δ` en cp1252 (`v2/scripts/t135_ab_m8.py:258`); el informe sí quedó escrito en `reports/t135_ab/semana_2026-11-09.md`. Arreglo de una línea, sin tarea propia: va a BACKLOG T135.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` a la carpeta principal (solo documentos; sin reinicio de servicios). Luego, decisión del usuario: ejecutar T147 (y con ella la recalificación pendiente de T138), o desplegar antes T123 y T124 aceptando que la racha actual se pierde.

## 2026-11-09 11:20 UTC · juanpablo-cpu · T147 ejecutada: el criterio de T78 vuelve a ser el de su §Aceptación
- **Pedido del usuario:** «Sí, ejecuta T147», tras aprobar la tarea escrita esta misma mañana.
- **Hecho (entregables 1–6 de `PLAN/T147.md`):**
  - **E1, la regla de hora completa** (`qc.py::_complete`, `QC_VERSION = 3`): libro útil ≥ 99 %, 0 huecos sin detectar y **coincidencia top-10 ≥ 99 %**, que el documento pedía y el código no miraba por hora. `bbo` y la cadencia de `mark` se siguen midiendo y publicando, pero **ya no vetan**: miden presencia de mensajes por segundo (actividad del mercado y silencios del exchange), no si nuestra captura funcionó.
  - **E2, aceptación por ventana** (`eim/data/collectors/hft_window.py`, nuevo): el tramo contiguo más largo con ≥ 99 % de horas completas, 0 huecos sin detectar y ≥ 99 % de top-10. No vuelve a cero con un tropiezo, que es lo que hacía la racha. Sale en `--window`, en `t78_window` del resumen y en el informe semanal; la racha de T126 queda como lectura informativa (`t78_streak`, `--streak`).
  - **E3, atribución:** cada hora incompleta queda en «nuestra» (reinicio, cola llena, salto de reloj, proceso caído), «ajena» (silencio o desconexión del exchange), «mantenimiento» o «sin causa», con lo que ya se guardaba en el JSON.
  - **E4, mantenimiento declarado:** `--maintenance DESDE HASTA --nota "…"` (`maintenance.json`, idempotente por tramo, exige nota). Esas horas no cuentan ni cortan la ventana: desplegar deja de costar la corrida, que era el bucle que tenía presas a T123 y T124.
  - **E5, recalificación y veredicto:** 233 horas recalificadas a la versión 3 en 9 s (la de T138 llevaba pendiente desde el 5-nov; 217 horas seguían en versión 1). **Tres cambian de veredicto**, las tres con libro y top-10 intactos: 2026-11-06T00 (libro 100 %, `bbo` 100 %), 2026-11-06T14 y 2026-11-08T01 (libro 99,86 %, rechazada por `bbo` 98,31 %). Ninguna hora caída se salva.
  - **E6, documentación:** §Aceptación de `PLAN/T78.md` con el criterio corregido y por qué cambió, `v2/docs/RUNBOOK.md` §17 (leer el veredicto, declarar mantenimiento, recalificar) y tres sitios de `v2/docs/OPERACION.md`.
- **Veredicto, sin maquillar: T78 TODAVÍA NO SE CUMPLE.** Mejor ventana **52 h** (2026-11-07T06 → 2026-11-09T09): 52 de 52 horas completas, top-10 100 %, 0 huecos sin detectar, libro útil agregado 99,973 %, peor hora 99,36 %. **Faltan 20 h** → como pronto al cerrar la hora **2026-11-10T06 UTC**. Con la regla vieja la lectura de hoy era de 31 h. La racha y la ventana coinciden ahora porque el tramo vivo no tiene ninguna hora incompleta; en cuanto haya una, la racha vuelve a cero y la ventana sigue.
- **De quién son las horas perdidas:** de las 233 auditadas, 53 nuestras, 27 ajenas y 1 sin causa; pero las nuestras están casi todas antes del 2-nov (apagado forzado, horas sin servicios, saturación). **Desde el 6-nov no hay ninguna hora perdida por causa nuestra**: lo que queda son silencios y desconexiones de Binance. La tasa de horas incompletas baja sola: 16,7 % en todo, 8,1 % desde el 2-nov, 3,7 % desde el 6 y 1,7 % desde el 7.
- **Archivos:** `v2/eim/data/collectors/{hft_window.py (nuevo),qc.py,hft_ops.py}`, `v2/eim/operation/report.py`, `v2/tests/data/{test_hft_window.py (nuevo),test_hft_qc_cadence.py}`, `PLAN/{T78.md,T147.md,STATUS.md,BACKLOG.md,ESTADO_PROYECTO.md,BITACORA.md,status.js}`, `PLAN/notas/T147_criterio_t78.md`, `v2/docs/{RUNBOOK,OPERACION}.md`.
- **Pruebas:** gate completo por la cola (`gate-t143-final`, 1 195 s, 0 pausas): **3 292 pasadas, 8 omitidas, 0 fallos**; `ruff` limpio. Nuevas: `tests/data/test_hft_window.py` (10: 72 h al 98,6 % que no cumple y 125 h al 99,2 % que sí, hueco sin detectar que corta, top-10 por debajo del 99, mantenimiento que une dos tramos de 40 h, atribución, ventana viva, sin horas, resumen y CLI). Cuatro pruebas de T138 cambian de intención, no de cobertura: un hueco real de `mark` ya no rompe la hora pero se sigue viendo, y la recalificación funciona sin crudos.
- **Lo que este cambio deja expuesto** (§5 de la nota, BACKLOG T147 (1)): una pérdida prolongada de `bbo` o de `mark`, ella sola, ya no hace incompleta la hora. Hoy la exposición real es de 1,7 puntos (peor caso 98,31 % y 98,63 % entre las horas completas). Poner un suelo del orden del 95 % es una línea; no se hizo porque no es lo que T147 aprobó. Tampoco se adoptó la lectura por cobertura agregada (99,973 %), con la que T78 ya estaría cumplida: cambiar el criterio para que dé el resultado que uno quiere es lo que prohíbe el F0.
- **Choque de numeración, resuelto:** otra cuenta abrió a la vez **T143–T146** (fase 24, «Diagnóstico de rentabilidad», PR #232, rama `claude/t143-diagnostico-rentabilidad`) y hay una tercera rama local `claude/t143-maker`. Mi commit era 6 min anterior y mi PR es la #231, pero renumerar esta tarea costaba un archivo y renumerar las suyas, cuatro tareas, una fase y una nota. **Decisión del usuario: esta tarea pasa a T147** (fase 21); T143–T146 y la fase 24 quedan para la otra cuenta. La rama y los trabajos de la cola conservan el nombre `t143` porque ya existían. Al fusionar las dos ramas no hay conflicto de números, solo de líneas en `STATUS.md`, `00_MASTER.md` y `ESTADO_PROYECTO.md`.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR y traer `main` **sin reiniciar servicios**. Antes de desplegar T123 y T124, declarar sus horas con `--maintenance`. T78 se vuelve a leer con `--window` a partir de la hora 2026-11-10T06 UTC.

## 2026-11-09 16:40 UTC · juanpablo-cpu · T147 renumerada y fusionada; T123 y T124 desplegadas sin perder la ventana de T78
- **Pedido del usuario:** «Renumerar a T147» (el choque con la otra cuenta) y, después, «haslo» sobre el orden que quedó escrito: fusionar el PR, traer `main`, declarar las horas del despliegue y reiniciar.
- **Renumeración:** la tarea pasa de T143 a T147 (fase 21) porque otra cuenta abrió a la vez T143–T146 y la fase 24 («Diagnóstico de rentabilidad», PR #232); renumerar esta costaba un archivo y renumerar las suyas, cuatro tareas, una fase y una nota. `git mv` de `PLAN/T143.md` y de la nota, y las referencias en documentos, código y pruebas (el resumen ya dice `"rule": "ventana (T147)"`). **La rama `claude/t143-criterio-t78` y los trabajos `gate-t143*` conservan el nombre** para no romper la trazabilidad con `data/jobs/out/`.
- **Fusionado:** PR #231 → `main` (merge `21f120c`, 2026-11-09 16:24 UTC) y `main` traído a la carpeta principal con `pull --ff-only`.
- **Desplegado (16:31 UTC), con el mantenimiento declarado por primera vez de verdad:** ventana de T78 antes del corte, **58 h** (2026-11-07T06 → 2026-11-09T15, 58 de 58 completas, top-10 100 %, libro útil agregado 99,968 %, faltan 14 h) → `--maintenance 2026-11-09T16 2026-11-09T16 --nota "…"` → `detener_servicio.ps1 -Todo` + `servicio_continuo.ps1 -ConWeb`. **La ventana no se cortó**, que es lo que T147 venía a arreglar: hasta hoy este reinicio costaba la corrida entera y por eso T123 y T124 llevaban dos días hechas y sin desplegar.
- **Comprobado tras el reinicio:** captura sincronizada en ≈ 30 s (`snap_synced` 1, 3 conexiones, 0 descartes, 0 errores de escritura) y el latido ya publica `queue_max: 499`, que es T123 en vivo; API escuchando en 127.0.0.1:8000; `continuity check` con los cinco latidos al día (operación, líderes, bróker simulado, captura HFT, microestructura) y sin aviso nuevo. El vigilante ya corre con el código de T147, así que **deja de hacer falta recalificar antes de leer**.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código (el renumerado y el código fueron en el #231).
- **Pruebas:** gate completo por la cola sobre el árbol renumerado (`gate-t147`, 1 380 s, 1 pausa provocada por el propio reinicio: T127 funcionando): **3 292 pasadas, 8 omitidas, 0 fallos**; antes de fusionar, `ruff` limpio y verdes las pruebas que miran esas cadenas (`test_hft_window.py`, `test_hft_qc_cadence.py`, `tests/operation`). El gate del código, idéntico, ya había salido verde: 3 292 pasadas, 8 omitidas, 0 fallos.
- **Abierto:** la hoja de ruta viva **no se publica** porque la carpeta viva tiene las 146 tareas de la rama de la otra cuenta y esta tiene 143; se arregla cuando se fusione el PR #232. Queda por ver, al cerrar la hora 2026-11-09T16, que el QC la marque incompleta y la ventana la cuente como `maintenance_h` sin cortarse (es lo que prueba `test_el_mantenimiento_declarado_no_cuenta_ni_corta`, pero en vivo todavía no ha pasado).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** leer la ventana a partir de la hora 2026-11-10T07 UTC (`--window`): si aguanta, T78 se cumple ahí. T141 se cierra con `usage incidents --days 7` a partir del 2026-11-10 03:00 UTC.

## 2026-11-09 17:15 UTC · juanpablo-cpu · T147: la hora declarada, comprobada en vivo
- **Hecho:** al cerrar la hora 2026-11-09T16 (la declarada como mantenimiento para desplegar T123 y T124) se leyó su control de calidad y la ventana de T78. **El vigilante reiniciado escribe en versión 3**, así que el código de T147 está en vivo y deja de hacer falta recalificar antes de leer. La hora salió **completa a pesar del reinicio**: libro útil 99,08 %, 0 huecos sin detectar, top-10 12/12, 1 reinicio y 2 tramos; la única marca es el `sin_libro` del arranque. **La ventana no se cortó** y sigue en 58 h (2026-11-07T06 → 2026-11-09T15), faltan 14 h.
- **Lo que NO quedó comprobado en vivo:** la otra mitad del mecanismo, una hora declarada que además salga incompleta. No hubo ninguna porque el reinicio no dañó la hora; sigue cubierta solo por `test_el_mantenimiento_declarado_no_cuenta_ni_corta`.
- **◆ nueva, en BACKLOG T147 (5):** `_spans` salta toda hora declarada, también si sale completa, así que declarar la hora 16 costó una de las 72 que no hacía falta pagar. Contarla cuando cumple la regla por su cuenta, y saltarla solo si sale incompleta, es una condición y no afloja nada. Cambia la regla de aceptación de T78, así que es decisión del usuario.
- **Archivos:** `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura de datos reales (`--window` y el JSON de la hora).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135, T141 y T144 (abierta en otra sesión).
- **Siguiente paso:** leer `--window` a partir de la hora 2026-11-10T07 UTC: si el tramo aguanta, T78 se cumple ahí.

## 2026-11-09 18:20 UTC · juanpablo-cpu · T144: una sola contabilidad, declarada, para la puerta de T31
- **Hecho:** cerrada **T144** (fase 24). El informe semanal de T31 veía **1, 0 y 1** operación con resultado en W43–W45 mientras el libro de perfiles cerraba **43, 30, 118 y 23**, y en ningún sitio se decía cuál manda. Ahora manda una sola función declarada.
- **◆ del usuario (las dos de la ficha):** (1) el universo oficial de T31 es **el libro de los cuatro perfiles excluyendo las `retro`**, con la corrida de operación como vista dentro de él; (2) **sí se reexpresan** W43–W46, añadiendo la lectura corregida junto a la original, sin borrar nada.
- **Código:** `v2/eim/paper/universe.py` (la ÚNICA función que responde «¿cuenta como resultado?», con la regla escrita dimensión a dimensión, los códigos de exclusión y el recuento declarado; los perfiles salen de `paper.params`, no de una lista a mano) y `v2/eim/paper/accounting.py` (las cifras, calculadas solo sobre lo que cuenta, con las `retro` aparte y el dinero que NO suman, el drawdown con su base declarada y `counted_digest`, la huella de qué operaciones entraron; `cuadre()` compara dos lados por `ledger_id`). Pasan por ahí el informe semanal (`official` + `operation_view`), el panel (`desk._payload`), `/v2/paper/ledger(.csv)` con veredicto por fila, la nueva `GET /v2/paper/accounting` y el escuadrón, que declara que puntúa en SOMBRA. `fee_rate` y `hft_qc` se movieron de `supervisor.py` a `report.py` (límite de 300 líneas).
- **Medido en el libro vivo:** 421 filas de perfil, **197 `retro`**. No son solo las 19 de T142: 178 las trajo el estreno y la puesta al día del libro (21–30 de octubre), con retardo mediano de 34 h y máximo de 275 h. La regla publicada dice exactamente eso en vez de «son de T142».
- **Publicado:** W43–W46 reexpresadas en `v2/reports/operation/` (`python -m eim.operation.restate`, bloque delimitado al final de cada informe + `semana_*_t144.json`; W46 aún no tiene informe, así que va en `semana_2026-W46_t144.md`): **43 de 161** (PnL +511,67), **30 de 87** (−1 310,21), **118 de 140** (−642,56) y **33 de 33** (−272,94). Los informes originales quedan intactos encima.
- **Revisión de código (medio), tres arreglos:** la línea de desviación comparaba un agregado de varios símbolos contra la línea base del primero (ahora declara qué símbolos incluye y solo compara con uno); una fila que no declaraba `retro` contaba como vivida por omisión (ahora `sin_declarar`); y el recuento de entradas de suelo reimplementaba la lectura del booleano.
- **Archivos:** `v2/eim/paper/{universe,accounting,ledger,desk}.py`, `v2/eim/operation/{weekly,report,supervisor,restate}.py`, `v2/eim/api/{paper,main}.py`, `v2/eim/bots/scorecard.py`, `v2/eim/web/src/paper_{universe,types,view}.ts`, `v2/tests/paper/{test_universe,test_universe_single,test_cuadre_w43_w46}.py`, `v2/tests/operation/test_restate.py`, `v2/tests/api/test_paper_api.py`, `v2/tests/fixtures/paper/ledger_w43_w46.csv`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/notas/T144_contabilidad.md`.
- **Pruebas:** 31 nuevas. La regla caso a caso; una **guardia** que falla si alguien publica una cifra sin pasar por la función o lee la columna `retro` por su cuenta (AST sobre todo `eim/`); y el **cuadre con las 421 filas reales de W43–W46**, que nombra la operación cuando falta o sobra. Gate completo por la cola (`gate-t144b`, 1 481 s, 1 pausa): **3 323 pasadas, 8 omitidas, 0 fallos**. `ruff` limpio, `tsc --noEmit` limpio y panel verificado en el navegador con las 421 filas reales (API temporal en 8011 + Vite en 5174, sin tocar los servicios vivos).
- **Abierto:** el panel sigue mostrando capital, equity y drawdown de la vista recalculada, que incluye las `retro`; T144 pone la cifra oficial al lado y declara la diferencia, pero no cambia la mecánica del motor (sería reabrir T142). Eso y tres cosas más, en BACKLOG T144 (1)–(4).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** fusionar el PR de T144 y traer `main`. El informe semanal de W46 (lunes 2026-11-16) ya saldrá con su universo declarado sin tocar nada. Sigue pendiente T143 (otra sesión) y, tras ella, las ◆ de T145.

## 2026-11-09 23:40 UTC · juanpablo-cpu · Apagón del conjunto de 5 h 26 min; T144 fusionada y T148 abierta
- **Pedido del usuario:** fusionar el PR de T144 y, al ver el diagnóstico del apagón, «Sí, ábrela» sobre la tarea del vigilante del conjunto.
- **T144 fusionada** (PR #235, merge `80244af`) y **desplegada** en el arranque de los servicios de las 23:21 UTC; ☑ comprobada en el `main` del remoto, hoja de ruta viva con 147 tareas y 100 hechas. Antes de fusionar se verificó su cierre contra el remoto, no solo su informe.
- **Apagón, encontrado al leer la ventana de T78:** los cinco servicios (captura HFT, API, bróker simulado, líderes y registro de consumo) parados a la vez de **17:55:42 a 23:21 UTC**, **5 h 26 min**. Windows no se reinició, no hubo evento de apagado y el último ciclo del bróker salió `ok`. **Sin causa atribuible:** el registro de bloques de script de PowerShell no está activado. Descartados midiendo: el reinicio de las 16:31 (se paró su shell a propósito y los servicios siguieron en pie), el `Stop-Process` filtrado de la sesión de T144 (dejó el 8000 en 200 y fue antes de las 17:38:27) y los trabajos ajenos `recuapp-build-prod` (encolados a las 17:58:24 y 18:08:07, **después** de la muerte). Única coincidencia en el segundo exacto: Chrome pasó de 15 a 22 procesos y de 382 MB a 1 202 MB, con 3 073 MB libres — coincidencia, no causa.
- **Recuperado y verificado:** `servicio_continuo.ps1 -ConWeb` a las 23:21; captura sincronizada en ≈ 30 s (3 conexiones, `snap_synced` 1), API 200, interfaz 200, hoja de ruta 200, ciclo del bróker girando, `continuity check` con latidos.
- **T148 abierta** (fase 21) con los tres agujeros que lo hicieron caro: nada levanta el conjunto, el registro de consumo muere con los demás (`usage incidents` da cero incidentes tras las 17:00) y la atribución de T147 devuelve «ajena» para la hora 17, truncada porque nuestro proceso murió. Evidencia completa en `PLAN/notas/T148_apagon_2026-11-09.md`.
- **Lo que costó:** la ventana de T78 murió con 58 h hechas y 14 por delante; horas 18–22 sin ningún dato, la 17 al 92,28 %; hueco de 5 h 26 min en `data/usage/`, justo en los datos con los que T141 iba a cerrar el 2026-11-10 a las 03:00 UTC.
- **Corrección de lo dicho esa tarde:** «desde el 6 de noviembre no hay ninguna hora perdida por causa nuestra» ya no es cierto, y la métrica lo escondería porque la hora 17 sale «ajena».
- **Archivos:** `PLAN/T148.md` (nuevo), `PLAN/notas/T148_apagon_2026-11-09.md` (nuevo), `PLAN/{STATUS,00_MASTER,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura de registros, del QC real y de los eventos de Windows. Las horas del apagón **no se declararon** como mantenimiento, a propósito.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** ejecutar T148 (empieza por el entregable 1, el vigilante del conjunto) y cerrar T141 diciendo que su medición tiene el hueco del apagón.

## 2026-11-09 23:45 UTC · juanpablo-cpu · Parche provisional del vigilante del conjunto
- **Pedido del usuario:** «Sí, instálalo», sobre el parche de diez minutos para no pasar la noche con el agujero de T148 abierto.
- **Hecho:** tarea programada `EIM - vigilante del conjunto (T148)`, cada **10 min**, que corre `v2\scripts\servicio_continuo.ps1` **sin `-ConWeb`** (solo los servicios de datos, como recomienda la ◆2 de la ficha). Ajustes copiados de `instalar_inicio_automatico.ps1` (arranca con batería, `StartWhenAvailable`), más `MultipleInstances IgnoreNew` y un tope de ejecución de 10 min para que una pasada colgada no tape la siguiente. Repetición de 3 650 días.
- **Probado, no supuesto.** (1) Con los 18 procesos en pie, la tarea no duplicó nada: 18 antes y 18 después. (2) Se mató el servidor de la hoja de ruta del 8765 (comprobado caído) y la tarea lo volvió a levantar: **200**, `LastTaskResult` 0, siguiente pasada a las 23:47:47 UTC. Se eligió ese servicio a propósito: es el único cuya muerte no cuesta ningún dato.
- **Lo que el parche NO hace**, y sí hará el entregable 1 de T148: no avisa a nadie, no deja constancia de cuánto estuvo caído cada servicio, no tiene tope de intentos ni espera creciente si el arranque falla, y **no está en `instalar_inicio_automatico.ps1`**, así que un equipo nuevo no la tendría. Tampoco cubre la sesión de Windows cerrada: para eso sigue estando `EIM - servicio continuo al encender`.
- **Archivos:** `v2/docs/RUNBOOK.md` (§18 nueva), `PLAN/{STATUS,BITACORA}.md`. Sin cambios de código: la tarea vive en el programador de Windows, no en el repo, y por eso queda documentada.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** ejecutar T148, que sustituye este parche por el vigilante de verdad.

## 2026-11-10 01:00 UTC · juanpablo-cpu · T148 hecha: vigilante del conjunto, silencio del registro y atribución
- **Pedido del usuario:** retomar T148 donde la dejó la sesión anterior, cortada por falta de créditos con los entregables 1, 2, 3 y 5 escritos y sin commit (◆ ya resueltas: cada 5 min, levantar tras 10 min sin latido, solo los cinco servicios de datos).
- **Hecho:** revisado lo escrito y corregidos dos fallos: el vigilante contaba el tiempo caído desde que lo veía (en la primera pasada habría dicho «0 min») y el instalador programaba la primera pasada para la medianoche siguiente. Entregable 4 sobre los datos reales (88 horas incompletas: 59/28/1 → 67/21/0) y entregable 6 (RUNBOOK §18 reescrita).
- **Segundo apagón en vivo**, a las 00:33:49 UTC, con la misma firma (bróker `ok`, API 200 y luego los cinco callados; 8765 y Vite vivos; nada en el registro de Windows). El parche provisional lo levantó a las 00:37:37 y a las 00:39 estaban los cinco en pie. Dejó en el registro de consumo un hueco de 284 s que el umbral de 300 s no veía: `GAP_S` queda en 240 s, medido sobre todo el registro. Nota §7–8.
- **Archivos:** `v2/eim/operation/{fleet_watch,fleet_alert,usage_gaps}.py` (nuevos), `v2/eim/data/collectors/hft_attrib.py` (nuevo), `v2/eim/data/collectors/{hft_window,hft_ops}.py`, `v2/eim/operation/{usage_incidents,usage_summary,report}.py`, `v2/scripts/vigilante_conjunto.ps1` (nuevo), `v2/scripts/instalar_inicio_automatico.ps1` (`-Vigilante`), pruebas `v2/tests/operation/{test_fleet_watch,test_usage_gaps}.py`, `v2/tests/data/test_hft_attrib.py` y ajustes en `test_usage_incidents.py`; `v2/docs/RUNBOOK.md`, `PLAN/notas/T148_apagon_2026-11-09.md`, `PLAN/{STATUS,BITACORA,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** gate completo por la cola (ver STATUS); servicios caídos simulados levantados y registrados, arranque fallando sin bucle (4 intentos y pausa de 6 h), calibración del umbral con los casos reales de 284 s y 182 s.
- **Abierto:** fusionar e instalar con `v2\scripts\instalar_inicio_automatico.ps1 -Vigilante` desde la carpeta principal (retira el parche provisional); reiniciar el vigilante de la captura para que `summary.json` publique la atribución nueva. ◆ en `BACKLOG.md`: activar algún rastro (registro de bloques de script o auditoría de terminación) para que un tercer apagón sí deje causa.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T127, T128, T135 y T141.
- **Siguiente paso:** instalar el vigilante tras la fusión y cerrar T141 diciendo que su medición tiene los dos huecos.
## 2026-11-10 00:45 UTC · juanpablo-cpu · Cierre de T127
- **Pedido del usuario:** el vigía marcaba T127 al 100 %; «Sí, revisa y cierra» tras proponer revisar las horas de la captura que coincidían con trabajos de la cola.
- **Hecho:** revisada la aceptación contra los datos reales de la ventana (2026-11-02 03:38 → 2026-11-09 03:38 UTC). El informe W45 trae los siete días del registro de consumo. Con el QC actual (ya recalificado por T147) hay 14 horas incompletas; 11 sin ningún trabajo de la cola en marcha. Las otras tres, muestra a muestra: **2-nov 22** fue la red (silencios en todos los flujos que siguieron con el gate congelado y corte del WebSocket de OKX a la vez); **3-nov 18**, un salto de la API de 784 a 1 369 MB en 90 s sobre un equipo con ~5 GB de programas ajenos, con el gate en 366 MB y congelado por la cola 2 s después de empezar el silencio de 299 s; **7-nov 05**, carga ajena (`node`, `claude`, `chrome`, 457 MB libres) 10 min después del último trabajo. **T127 ☑.**
- **Corrección:** la bitácora del 2026-11-03 y BACKLOG T127 (3) culpaban al gate de la hora 18 y decían que llega a «varios GB»; el registro de consumo no lo sostiene. Corregido en BACKLOG y matizado en `ESTADO_PROYECTO.md`, sin quitar la regla prudente de no correr el gate con una racha de T78 en juego.
- **Avisos:** el informe W45 lista como incompletas tres horas que la recalificación de T147 dejó completas (6-nov 00 y 14, 8-nov 01). La reanudación de la copia externa solo está probada con pruebas sin red: ninguna subida real se cortó en la semana.
- **Archivos:** `PLAN/notas/T127_cierre.md` (nuevo), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin cambios de código.
- **Pruebas:** ninguna nueva; solo lectura del QC, de la cola y del registro de consumo. Gate no relanzado (sin código); el último completo por la cola fue el de T144 (3 323 pasadas, 0 fallos).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** T148 (vigilante del conjunto) y cerrar T141 tras su medición del 2026-11-10 03:00 UTC.

## 2026-11-10 04:00 UTC · juanpablo-cpu · T143: corrida aparte desde ya y automejora acotada
- **Pedido del usuario:** «hagamos lo más recomendado» (T31 intacta) y «que todo vaya quedando ajustado desde ya», con adaptaciones según lo que midan la automejora y los orquestadores. ◆ por pregunta: **corrida aparte ya** y **automejora solo de costo y riesgo**.
- **Hecho:** los valores por defecto vuelven a ser los de T31: `ExecParams` sin entrada maker y con la puerta de marcos apagada (`None`), `PROFILES` sin riesgo con costo y `SimBroker` a 4 pb (`fees.T31_TAKER`). T143 pasa a `eim/paper/t143_config.py` (`EXEC_T143`, `PROFILES_T143`, `AUTO_ADAPT`). Nueva mesa variante `eim/paper/variant.py`: reutiliza los contextos de la principal (no corre agentes), escribe en `data/paper_t143.duckdb` (que entra en la copia) y no registra intentos de validación, no emite al Observatorio ni a `op_alerts` y no late como `paper.broker`. Rutas de solo lectura `eim/api/paper_variant.py` y variable `EIM_PAPER_VARIANTS` (vacía por defecto).
- **Gate anterior:** 7 fallos, todos por los dos motivos que esto corrige: el costo semanal no usaba la regla única de `retro` de T144, y la entrada maker se aplicaba a todo el catálogo, incluido T139. Las pruebas que daban por encendido el riesgo con costo volvieron a su versión de `main`, y su aceptación ahora recorre `PROFILES_T143`.
- **Archivos:** `v2/eim/paper/{t143_config,variant,cost_ledger,cost_whatif,tf_gate,params}.py`, `v2/eim/api/{paper_variant,main,config}.py`, `v2/eim/execution/sim_broker.py`, `v2/eim/core/fees.py`, `v2/eim/web/src/{paper_cost,paper_types}.ts`, `v2/tests/paper/test_variant.py` y otras, `v2/docs/OPERACION.md`, `PLAN/{T143,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 349 pasadas en las suites tocadas (paper, execution, api, validation T139), ruff y tsc limpios. Gate completo por la cola: ver STATUS.
- **Abierto:** desplegar (encender `EIM_PAPER_VARIANTS=t143` y reiniciar la API, con permiso y midiendo la RAM) y, al cerrar T31, comparar las dos corridas.
- **Siguiente paso:** gate completo, PR y despliegue.
## 2026-11-10 01:45 UTC · juanpablo-cpu · T128: la base de líderes seguía creciendo; poda por fecha y compactado en marcha
- **Pedido del usuario:** «Sí, revisa T128» al terminar su semana de medición, y «Sí, arréglala» sobre la retención de líderes.
- **Revisión:** la base NO quedó acotada. Copias de cada noche: datos de 1 172 a 1 781 MB del 3 al 10-nov (≈ 87 MB/día, todo de los 22 rechazados), archivo vivo en 2 764 MB. La poda solo cortaba con la posición plana: un líder que nunca la cierra no se podaba. Fuente nueva de microestructura y alertas «sin latido» (ninguna el 8-nov) cumplen; la CPU en reposo no tiene vara común con T126.
- **Hecho (rama `claude/t128-retencion`):** corte por fecha con el viaje abierto archivado ya plegado (`SymbolBase.open`, fila `seq = -1` sin cambiar el esquema; la marca por grupo no copia los deslizamientos para no volverse cuadrática); compactado con el servicio en marcha (tras la poda, con > 30 % libre, sale con el código 75 y el vigilante compacta y relanza sin tratarlo como caída ni avisar). `leader_recon` (6 MB) no necesita retención; `leader_positions` se deja entera porque la leen la evaluación y la copia simulada (BACKLOG T128 (1)).
- **Medido sobre una copia de la base del 10-nov** (por la cola, 8 min): ejecuciones 4 540 936 → 2 399 373, 81 viajes abiertos archivados, detalle de los rechazados desde el 2-nov, **tablero idéntico** y base compactada 1 781 → 1 205 MB. Nota `PLAN/notas/T128_retencion.md`.
- **Archivos:** `v2/eim/copytrading/{trip_archive,trip_fold}.py`, `v2/eim/data/{leader_archive,leader_prune,leader_service}.py`, `v2/eim/leaders/cli.py`, `v2/eim/operation/watchdog.py`, `v2/tests/copytrading/test_trip_archive.py`, `v2/tests/data/test_leader_prune.py`, `v2/tests/leaders/test_cli.py`, `v2/tests/operation/test_units.py`, `PLAN/notas/T128_retencion.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** 5 nuevas o reescritas (líder que nunca queda plano: pura y en la base, con tablero igual; corte con posición abierta solo con todo definitivo; salida para compactar solo cuando compensa; reinicio planificado del vigilante sin aviso y con fallo del mantenimiento). `ruff` limpio y **gate completo por la cola** (`gate-t128-retencion`, 1 380 s, sin pausas): **3 328 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** ◆ desplegar (reiniciar el servicio de líderes, ~5 min sin capturar líderes; no toca la captura HFT) y medir otra semana; definir la vara de la CPU en reposo (BACKLOG T128 (2)).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** fusionar, desplegar y abrir la nueva semana de medición de T128.
## 2026-11-10 02:00 UTC · juanpablo-cpu · T145: informe de clase de ventaja (◆ pendiente)
- **Pedido del usuario:** «atácalos», sobre lo que faltaba de T143 y T145.
- **Hecho:** regla de lectura versionada antes de la tabla (`613cd99`). Luego la tabla de las cuatro clases con sus seis puntos, todo desde informes ya versionados (`hft_cost_bound`, `hft_latency`, `arbitrage_edge`, `edge_gate`, `t139_entradas`). Resultado: no entra ninguna de A, B ni C. B es el único neto positivo medido, pero no llega a un veredicto en vivo en 6 meses. C es imposible en VIP 0: maker paga 2 pb y el diferencial es de 1 tick, lo que corrige el enunciado de T145. Recomendación: **D, solo análisis**.
- **Archivos:** `v2/reports/t145_clase_de_ventaja.md`, `PLAN/notas/T145_clase_de_ventaja.md`, `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código.
- **Pruebas:** ninguna; solo lectura. El gate no aplica: no hay código.
- **Abierto:** la ◆ del usuario (A, B, C o D; T31; publicar el diagnóstico en la interfaz). Al resolverla, T145 pasa a ☑, ESTADO §0 deja de listar la ◆ de T139 y T146 sale de la fase.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135, T141, T143 y T145.
- **Siguiente paso:** decisión del usuario sobre T145; revisión y PR de T143.

## 2026-11-10 03:00 UTC · juanpablo-cpu · T145 cerrada: D, solo análisis
- **Pedido del usuario:** «D, solo análisis», como respuesta a la ◆ de T145.
- **Hecho:** T145 ☑. La decisión queda escrita en ESTADO §0, que da por resuelta la ◆ que T139 dejó abierta. T146 pierde su condición y pasa al BACKLOG. En BACKLOG T145 quedan el disparador de B, la revisión de A en 2027-10 y publicar el diagnóstico en «Operaciones sugeridas».
- **Archivos:** `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T145_clase_de_ventaja.md`, `v2/reports/t145_clase_de_ventaja.md`. Sin cambios de código.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135, T141 y T143 (falta la ◆ de despliegue).
- **Siguiente paso:** la ◆ de despliegue de T143 y el gate completo de su rama.

## 2026-11-10 02:35 UTC · juanpablo-cpu · T128 desplegada (poda por fecha y compactado en marcha)
- **Pedido del usuario:** «Sí, fusiona y despliega» sobre el PR #241.
- **Hecho:** PR #241 fusionado (`9bd7a6f`) y `main` traído a la carpeta principal. Parados solo los procesos de líderes (`detener_servicio.ps1 -SoloCon eim.leaders`, 02:20:42 UTC) y relanzados con `servicio_continuo.ps1`. La tarea `EIM - vigilante del conjunto` no los levantó en el primer intento (sin rastro en `lideres.*.log`); el lanzador directo sí.
- **Medido al arrancar:** la poda en frío borró 2 172 148 ejecuciones (1,82 M de un solo líder de alta frecuencia) y 1,67 M cotizaciones; el compactado dejó la base en 1 206 MB desde 2 507 (33 s). Archivo vivo: 2 764 → 1 206 MB. La captura de líderes volvió a las 02:29 UTC (~8 min parada) y late; arrancando sin errores.
- **Archivos:** `PLAN/{STATUS,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **Abierto:** nueva semana de medición de `leaders.duckdb` hasta el 2026-11-17 02:29 UTC; comprobar que la primera poda en marcha (a los 30 min) y, cuando toque, la salida para compactar funcionan solas. Por qué la tarea del vigilante del conjunto no levantó los líderes queda para T148.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** T148 y, el 2026-11-17, cerrar T128 con la medición.

## 2026-11-10 04:25 UTC · juanpablo-cpu · T143 desplegada como corrida aparte
- **Pedido del usuario:** «Sí, despliégala».
- **Hecho:** PR #243 fusionado (`0d84326`) y `main` traído a la carpeta principal. `EIM_PAPER_VARIANTS=t143` fijada como variable de usuario (`servicio_continuo.ps1` copia las `EIM_*`). `detener_servicio.ps1` sin `-Todo` (04:17:26 UTC: vigilante, API, líderes e interfaz; la captura siguió, así que no se declaró mantenimiento) y `servicio_continuo.ps1 -ConWeb`. Las dos vistas respondieron 200 a las 04:19:47.
- **Comprobado:** T31 sin cambios: la puerta está apagada y opera en los tres marcos. En `t143`, la sombra mide 15 m a 0,387 R y 1 h a 0,159 R (los dos fuera) y 4 h a 0,083 R (opera). La API pasó de 1 933 a 2 433 MB, con 3,9 GB libres. `data/paper_t143.duckdb` creada y latido `heartbeat_t143.json` al día.
- **Visto:** 1 h sale por el costo de toda la sombra (0,159 R), aunque en el libro vivido de perfiles costaba 0,127 R. Anotado en BACKLOG T143 (4) para decidirlo con el usuario.
- **En curso:** T31 (hasta el 2026-11-27), T143 en su corrida aparte, T78, T104, T116, T128, T135 y T141.
- **Siguiente paso:** al cerrar T31, comparar las dos corridas con la contabilidad de T144.

## 2026-11-10 04:45 UTC · juanpablo-cpu · T141 cerrada: la carga ajena ya no tumba la API
- **Pedido del usuario:** «Sí, ciérrala», al preguntar si T141 estaba lista para cerrar.
- **Hecho:** medida la ventana del 7-nov 03:00 al 10-nov 03:00 UTC con `usage incidents --days 7` y `usage summary --days 4`, cruzada con `data/jobs/log` y las muestras crudas del 9-nov.
  - **0 reinicios por latido, 0 arranques lentos y 0 salidas de la API** (antes, 3, 2 y 3).
  - **◆B demostrada:** en 3 episodios la API bajó a 40–125 MB y la captura conservó 135–190 MB, sin perder ninguna hora.
  - **12 ciclos lentos, todos con culpable:** 7, el `ng serve` de `RECUAPP`; 5, `t143-maker`, que la cola pausó 32 veces por RAM baja mientras él mismo retenía 6–8 GB. Así estuvo 5 h 39 min; relanzado con el equipo libre, tardó 350 s. `usage incidents` lo nombró como el `submit` que hacía de ejecutor.
  - ◆C, ◆D y ◆E no se aplican. Se abre **T149** (☐) para el bucle de pausas y la atribución.
- **Archivos:** `PLAN/notas/T141_carga_ajena.md` (§8 y resumen arriba), `PLAN/T149.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código.
- **Pruebas:** ninguna; solo lectura de registros. El gate no aplica: no hay código.
- **Abierto:** punto ciego de los apagones del 9-nov (5 h 26 min) y del 10-nov (5 min), sin muestras; lo cubre T148 al desplegarse. Siguen en BACKLOG T141 los puntos (1) a (6).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** desplegar T148; T149 cuando el usuario la priorice.

## 2026-11-10 05:00 UTC · juanpablo-cpu · T143: la puerta mide lo tomable, y 15 m vuelve
- **Pedido del usuario:** «Sí, ajústala», sobre medir la puerta de marcos solo con lo que los perfiles pueden tomar.
- **Hecho:** `tf_gate.takeable` filtra la sombra con el mismo costo estimado del veto `max_cost_r` de cada perfil; prueba nueva. Gate completo por la cola verde (`20261110-042504-t143-puerta-gate-0394`, rc 0, una pausa). PR #246 fusionado y la operación en papel reiniciada a las 04:53:42 UTC (sin `-Todo`, la captura siguió).
- **Resultado en vivo:** en `t143` operan los tres marcos (15 m 0,127 R con n = 189; 1 h 0,108 R; 4 h 0,082 R). Sobre lo tomable, 15 m ya no cruza 0,15 R. T31 sin cambios (puerta apagada). La API quedó en 2,7 GB, con 3,8 GB libres.
- **Abierto:** 15 m sigue siendo el peor marco en neto de sombra (−0,344 R), pero eso es ventaja, no costo, y la regla de automejora del usuario no deja que la puerta lo juzgue. Si se quiere sacar por resultado, tiene que pasar por un pre-registro.
- **Siguiente paso:** al cerrar T31 (≥ 2026-11-27), comparar las dos corridas con la contabilidad de T144.

## 2026-11-10 05:55 UTC · juanpablo-cpu · T149: la cola ya no retiene la memoria que la pausa
- **Pedido del usuario:** «Ejecuta PLAN/T149.md». ◆ del entregable 1: **cancelar y reencolar** (frente a tope de memoria al lanzar o recortar el conjunto de trabajo al pausar).
- **Hecho:** la cola mide la RAM privada del árbol del trabajo. Con RAM libre < 1 GB, si él retiene ≥ 512 MB y sin él quedaría ≥ 1 GB, se mata y vuelve al final de la cola pidiendo pico × 1,25 + 1 GB (espera como mucho 2 h); reencola mientras aprende y falla con la cifra a pedir si deja de crecer o no cabe. Nunca más de 2 pausas por memoria seguidas. Registro: memoria en cada pausa, `pico_ram_mb`, `reencolado_por_memoria`, `cancelado_por_memoria` y `pidio_menos_ram`. `usage incidents` y el aviso temprano nombran el trabajo de la cola (nombre e id de `data/jobs/log`), no el `submit` ejecutor: sobre el 9-nov, los 5 ciclos lentos de 11 a 16 h salen como `t143-maker`.
- **Archivos:** `v2/eim/operation/{jobs,jobs_memory,jobs_monitor,jobs_proc,usage_jobs,usage_incidents,usage_alert}.py`, `v2/tests/operation/{test_jobs_memory,test_usage_jobs}.py`, `v2/docs/OPERACION.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T141_carga_ajena.md` §9.
- **Pruebas:** reproducción del 9-nov con monitor falso (0 pausas, reencolado, sale del bucle) y presión ajena (2 pausas como mucho). `code-review` alto: 6 hallazgos arreglados (suelo de 1 GB en lo pedido, tope que aprende, espera acotada, duración total, muestreo cada 30 s, aviso temprano). Gate por la cola verde: `20261110-053021-gate-t149-30f4`, 3 437 pruebas, 0 fallos, 0 pausas, pico 917 MB.
- **Abierto:** BACKLOG T149 (1)–(4).
- **En curso:** sin cambios respecto a la entrada anterior.
- **Siguiente paso:** fusionar; entra en vigor con cada `submit` desde código que lo lleve, sin reiniciar servicios.
## 2026-11-10 06:45 UTC · juanpablo-cpu · T120 hecha: ninguna esfera dice «sin datos» sin motivo (cierra T104)
- **Pedido:** ejecutar `PLAN/T120.md` (sesión lanzada desde otra). Comprobado antes que nadie la había empezado (☐ en STATUS, sin rama en el remoto).
- **Hecho:** estado único del recolector (`health.LABELS`/`collector_state`: unidad ausente · apagado · sin datos recientes · disco bajo · capturando) usado por vigilante, `/v2/micro/status`, esfera y RUNBOOK §19; pausa del vigilante si falta la unidad (`Watchdog(hold=…)`) y `JsonLog` que guarda las líneas sin unidad; `checkout` y `proc_started_at` en cada latido (`eim/operation/origin.py`), `components` en `/v2/health` y `python -m eim.operation.components`, que `servicio_continuo.ps1` corre al final; contexto con motivos `sin motor de contexto` / `… calculando` / `… caído` y «sin catalizadores» explicado; etiquetas legibles para todas las esferas (sin etiqueta: primera frase del motivo); OI, long/short y basis de 4 h muestreados de 1 h; `python -m eim.analytics.why_no_data` como paso 0 de la skill `eim-diagnose-agent`.
- **Pruebas:** `tests/operation/test_t120_esferas.py` (14); prueba real con `subst X:` y Binance real (tabla en la nota); web del worktree verificada en un Vite temporal 5174 contra la API viva (captura «después»); gate completo por la cola verde (`20261110-061033-gate-t120-278c`, rc 0, 1 616 s, 2 pausas por RAM). Dos retoques posteriores (poda sin unidad, `disk=false`) con sus tests de zona y ruff.
- **Archivos:** `v2/eim/data/collectors/{health,supervise}.py`, `v2/eim/operation/{watchdog,notify,origin,components}.py`, `v2/eim/api/{main,micro}.py`, `v2/eim/data/{snapshot,leader_service}.py`, `v2/eim/data/providers/{local_context,claude_context}.py`, `v2/eim/agents/context/agent.py`, `v2/eim/analytics/why_no_data.py`, `v2/eim/web/src/{no_data_label,api,main,river}.ts`, `v2/scripts/servicio_continuo.ps1`, `v2/docs/RUNBOOK.md` §19, `.claude/skills/eim-diagnose-agent/SKILL.md`, `PLAN/notas/T120_esferas.md` (+2 capturas).
- **Abierto:** BACKLOG T120 (1)–(6): línea base marginal de 7 días, huecos de microestructura (38 %/69 % de velas), Contexto sin motor en este equipo, 15 m sin OI.
- **En curso:** T31, T45 (aparcada), T78, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** ◆ desplegar T120 (relanzar API y vigilantes desde la carpeta principal, declarando la hora para T78), con permiso del usuario.
## 2026-11-10 06:20 UTC · juanpablo-cpu · T148 desplegada
- **Pedido:** desplegar T148 (sesión lanzada desde otra). El usuario autorizó en el chat reiniciar la captura HFT declarando la hora 06 como mantenimiento.
- **Hecho:** comprobado en el remoto que el PR #239 ya está en `main` y en la carpeta principal. La tarea `EIM - vigilante del conjunto` ya estaba registrada desde la carpeta principal desde las 01:23 UTC, con el parche `(T148)` retirado: 58 pasadas «ok» hasta las 06:00. Hora `2026-11-10T06` declarada con `hft_ops --maintenance`. A las 06:00:23 UTC se mataron `hft_supervise` y `hft_ws`, y `servicio_continuo.ps1` (sin `-ConWeb`) relanzó solo la captura; los demás servicios no se tocaron.
- **Comprobado:** captura sincronizada a las 06:02 (top-10 1/1, 0 descartes). La pasada de mantenimiento de las 06:02:54 ya escribe `summary.json` con la atribución nueva (68 nuestra / 22 ajena). `continuity check`: los cinco latidos al día y la API en 8000 (los avisos son cambios sin confirmar de otras ramas). `usage summary --days 2`: cobertura 0,773 el 9-nov (hueco de 17:55:45 a 23:22:14) y 0,985 el 10-nov (hueco de 284 s a las 00:33:49). La mejor ventana sigue en 58 h.
- **Visto:** la ventana viva (desde 2026-11-10T01) se rompió en la hora **05**, antes del despliegue: de 05:14:41 a ~05:20 UTC no se podía ni abrir el handshake con Binance. Hubo 24 desconexiones con 1 corrida y 0 reinicios, el libro útil quedó en 91 % y la hora se atribuyó a «ajena». A la vez hubo un `ciclo_lento` (CPU al 66 %, Chrome arriba) y ningún trabajo de la cola. La ventana cuenta desde la hora 07, así que T78 se cumple como pronto al cerrar la hora 2026-11-13T06 UTC.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`. Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** ver en la próxima intervención real del vigilante que levanta el conjunto y lo avisa; T149 cuando el usuario la priorice.

## 2026-11-10 07:00 UTC · juanpablo-cpu · T120 desplegada
- **Pedido del usuario:** «Sí, despliégala» y, tras bloquearse la fusión automática, «Fusiónalo tú».
- **Hecho:** PR #249 fusionado (`36c3acc`) y traído a la carpeta principal. Hora 2026-11-10T06 declarada como mantenimiento para T78 (`hft_ops --maintenance … --nota "despliegue de T120"`). `detener_servicio.ps1 -Todo` a las 06:49:13 UTC y `servicio_continuo.ps1 -ConWeb`; servicios arriba a las 06:49:35.
- **Comprobado:** `/v2/health` trae `checkout` y `components`; API, líderes y captura HFT declaran `C:\Users\jo\Desktop\JP\TRADINGBOT\v2` y arranque 06:49 UTC. `components` sale con código 0 (nada ajeno). `/v2/micro/status?disk=false` dice `capturando` con `label` y `age_s`. Web (5173) y hoja de ruta (8765) responden; Ollama no existe en este equipo (BACKLOG T120 (3)).
- **Visto:** `components` mostraba el bróker simulado y el registro de consumo como «código anterior a T120», cuando el bróker corre dentro de la API y el registro no tiene archivo de latido. Corregido en la rama `claude/t120-componentes` (pruebas de zona: 126 pasadas, ruff limpio); el CLI ya lo dice bien y `/v2/health` lo dirá al siguiente reinicio de la API.
- **Siguiente paso:** comprobar al cerrar la vela de las 07:00 UTC que Contexto dice «sin motor de contexto».

## 2026-11-10 08:00 UTC · juanpablo-cpu · T128: vara común para la CPU en reposo
- **Pedido:** retomar T128 (sesión lanzada desde otra). Ramas `t128-despliegue`, `t128-lideres-b` y `t128-retencion` ya fusionadas en `main`; nada sin fusionar.
- **Hecho:** BACKLOG T128 (2). `eim_cpu_median` en `usage_summary.day_summary` (mediana diaria de la CPU del EIM; la cola y los programas ajenos no tienen papel y no cuentan, la mediana deja fuera los picos periódicos) y en el informe semanal («X % en reposo»). Nota `PLAN/notas/T128_cpu_reposo.md`.
- **Medido** con el registro de consumo: antes del despliegue del 2-nov, 21,2 % (el recolector viejo solo, 12,3 %); del 3 al 9-nov, 7,5 / 10,6 / 11,3 / 10,2 / 9,4 / 9,7 / 14,0 %. Criterio de CPU cumplido; el ~10 % de T126 era una foto de 60 s.
- **Archivos:** `v2/eim/operation/{usage_summary,report}.py`, `v2/tests/operation/{test_usage,test_usage_foreign}.py`, `PLAN/notas/T128_cpu_reposo.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** gate completo por la cola (19 min, sin pausas): todo verde salvo `test_usage_foreign.py::test_windows_reads_the_command_line_and_folder_of_another_process` (T141), que fallaba 2 de cada 3 veces también aislada: leía la carpeta del hijo justo al nacer, sin esperar. Arreglada la prueba (espera a las dos lecturas): 5/5. Ruff limpio.
- **Abierto:** semana de medición de `leaders.duckdb` hasta el 2026-11-17 02:29 UTC (única aceptación pendiente; T128 sigue ◐). BACKLOG T128 (1), retención de `leader_positions`, fuera de alcance. Sin despliegue: el cambio solo afecta a informes y entra con el próximo reinicio o al generar el informe semanal.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** el 2026-11-17, medir la base con las copias de cada noche y cerrar T128.

## 2026-11-10 · juanpablo-cpu · T146 cerrada sin hacer
- **Pedido:** «Ejecuta PLAN/T146.md».
- **Hecho:** paso 1 del plan de T146: confirmar con T145 si queda línea direccional. T145 se resolvió con **D, solo análisis** (◆ del usuario, 2026-11-10), y T146 dice que con B, C o D «no tiene objeto y se cierra sin hacerla». Marcada ☑ como cerrada sin hacer. Ningún entregable construido.
- **Queda:** la mejora del análisis (sin datos no se vota, cobertura publicada, penalización por correlación y votos efectivos) sigue en BACKLOG T145 (1); antes de medir votos, revisar BACKLOG T120 (2), los huecos de `microstructure`.
- **Archivos:** `PLAN/{STATUS,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js` (roadmap regenerado). Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Después, decisión delegada por el usuario («toma la mejor decisión tú»):** abierta **T150** (fase 24) desde BACKLOG T145 (1). Con D, el panel es el producto y publicar más confianza de la que hay es un defecto por sí mismo. Mismos entregables que T146 para el análisis, pero medidos por la calibración (Brier y fiabilidad) en lugar de la esperanza en R; prerrequisito BACKLOG T120 (2). Archivos: `PLAN/T150.md`, `PLAN/{STATUS,00_MASTER,BACKLOG}.md`.
- **Siguiente paso:** T150, empezando por los falsos huecos de `microstructure`.

## 2026-11-10 15:40 UTC · juanpablo-cpu · T150: la síntesis del panel dice cuánto sabe
- **Pedido:** «Ejecuta PLAN/T150.md». Worktree propio `.claude/worktrees/t150`, rama `claude/t150-sintesis-calibrada`.
- **Hecho:** (1) BACKLOG T120 (2): el falso hueco de `microstructure` eran las reconexiones del recolector de liquidaciones apuntadas en `micro/gaps` (`liq:*`); la lectura las ignora (1 h: 38,9 % → 25,2 % de velas incompletas; 4 h: 67,4 % → 48,3 %). (2) Síntesis v2 para el panel: sin datos en 48 velas no vota, cobertura por agente con fuente y ventana, penalización por correlación medida en 200 velas, votos efectivos en la API y en la interfaz. La v1 sigue intacta para el bróker simulado, el plan y T49. (3) Calibración en `v2/reports/t150_calibracion.md`: desfavorable para las dos (acierto direccional 46,1 % a 24 h, confianza sin información), v2 adoptada igual. (4) ◆ del usuario, «lo recomendado»: `seasonality` y `liquidations` informativos, `smart_money` retirado del voto del panel. `code-review` alto: 10 hallazgos, 5 arreglados y 5 al BACKLOG T150.
- **Archivos:** `v2/eim/synthesis/{evidence,synth,params}.py`, `v2/eim/core/forecast.py`, `v2/eim/api/{synthesis_live,reports_db,live,main,trades}.py`, `v2/eim/data/micro.py`, `v2/eim/web/src/{types,river,river_tips}.ts`, `style.css`, `v2/scripts/t150_calibracion.py`, `v2/reports/t150_calibracion.{md,json,csv}`, `v2/tests/synthesis/test_t150_evidence.py`, `v2/tests/{api/test_api,data/test_collector}.py`, `PLAN/notas/T150_*`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** gate completo por la cola: 3 457 pasadas, 8 omitidas, 0 fallos (24 min, sin pausas); `tsc --noEmit` limpio. Las pruebas de los entregables 1 y 3 fallan con v1 (comprobado). Interfaz verificada con capturas (API temporal 8011 sobre copias, Vite 5174).
- **Abierto:** despliegue (◆): el arreglo de huecos también cambia lo que lee el bróker simulado vía `microstructure`. BACKLOG T150 (1)–(5).
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** fusionar y decidir el despliegue de T150; BACKLOG T145 (2), decir en el panel por qué no hay operaciones validadas.
## 2026-11-10 · juanpablo-cpu · T63 capa de motores locales (◐)
- **Pedido:** «Ejecuta PLAN/T63.md».
- **Hecho:** paquete `v2/eim/localai/`: interfaces (`engines.py`), resultados con procedencia (`results.py`), lista aprobada de T62 con pesos fijados y RAM por etapa (`catalog.py`), configuración solo por `EIM_LOCALAI_*` (`config.py`, todo apagado por defecto, hosts solo en 127.0.0.1), guardas (`guards.py`: contenido externo en `<untrusted_data>`, JSON validado y 1 reparación), gestor de recursos (`resources.py`: un modelo a la vez, aplazar si falta RAM, tope por llamada, cola con prioridad, presupuesto de cómputo), registro `localai_calls` con resumen de salud (`health.py`), fachada `LocalAI` (`facade.py`), backends Ollama, llama.cpp, faster-whisper, RapidOCR y Claude API (`backends/`), motor simulado (`fake.py`) y CLI `python -m eim.localai check|summary|smoke` (con `--set`, porque la cola no hereda el entorno). El componente `localai.engines` pasa a «construido» en el catálogo del observatorio. `servicio_continuo.ps1` lanza Ollama con `OLLAMA_NO_CLOUD=1` y `OLLAMA_HOST=127.0.0.1:11434` (BACKLOG T62 (1)).
- **Archivos:** `v2/eim/localai/**`, `v2/tests/localai/{test_layer,test_backends}.py`, `v2/eim/observability/catalog/{components_flow,components_planned}.py`, `v2/tests/observability/test_catalog.py`, `v2/scripts/servicio_continuo.ps1`, `v2/docs/{ARQUITECTURA,SEGURIDAD,OPERACION}.md`, `v2/reports/localai/smoke_juanpablo-cpu.json`, `PLAN/{CONTRATOS,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 34 en `tests/localai/` (selección de backend, SHA en la salida y en el registro, aplazamiento por RAM y por presupuesto, reintento acotado, reparación única, esquema inválido ⇒ `degraded`, transcrito malicioso como dato, motor caído o colgado sin tumbar al llamador, cola con prioridad). Gate completo por la cola: el primero falló en 2 pruebas de documentación y catálogo (variables `_MODEL` sin fila, `localai` aún «planeado»), arregladas; la repetición, en este registro tras su resultado. Prueba real del OCR por la cola: válida con SHA y 164 MB de pico.
- **Abierto:** la prueba manual completa con motores reales (ASR, LLM y embeddings) necesita ≥ 5,5 GB libres y Ollama en marcha; hoy el equipo tenía 2,2–3,3 GB libres. Fuera de alcance en BACKLOG T63 (1)–(6) (migrar el agente `context` es T71).
- **En curso:** T31, T45 (aparcada), T63, T78, T104, T116, T128, T135 y T143.
- **Siguiente paso:** con memoria libre y Ollama arrancado (`OPERACION.md` §7), `python -m eim.localai smoke` por la cola con `--set` para los cuatro motores; si todo sale `ok` bajo los topes de T62, ☑ T63 y sigue T65/T66.

## 2026-11-10 · juanpablo-cpu · T64: catálogo y cola de video
- **Pedido:** «Ejecuta PLAN/T64.md».
- **Hecho:** lista de vigilancia versionada (`v2/eim/video/{watchlist,models,relevance}.py`, `versions/watchlist_v1.json`), descubrimiento por la Data API v3 con presupuesto de cuota, catálogo point-in-time `data/video.duckdb`, puntuación con desglose y tope diario, respaldo histórico, CLI y servicio opcional `EIM_VIDEO=1` con latido (`v2/eim/data/video/{discover,parse,catalog,pipeline,service}.py`). La postura de T62 manda: nada se descarga, el RSS queda apagado (404) y solo entran a la cola los canales con permiso de transcripción.
- **Archivos:** lo anterior + `v2/tests/video/` (36 pruebas), `v2/tests/fixtures/video/`, `v2/tests/test_param_versions.py` (hash de la lista), `v2/eim/operation/priority.py` (papel `video` en batch), `v2/scripts/servicio_continuo.ps1`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** `tests/video` 36/36; gate completo por la cola (20 min, sin pausas): todo verde salvo `tests/observability/test_catalog.py::test_built_vs_planned_matches_status_md`, porque `video.watcher` seguía «planeado". Pasa a construido en `components_planned.py` y las zonas afectadas (observatorio, video, versiones, prioridad) dan 172/172. Ruff limpio. CLI real sin clave: cada canal sale con «sin fuente», el latido dice `sin_fuente` y nada se cae.
- **Abierto:** aceptación con canales reales (falta `EIM_YOUTUBE_API_KEY`), lista definitiva y permisos (BACKLOG T64). T64 queda ◐.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** con la clave del usuario, `python -m eim.video discover` y `backfill` sobre la lista y declarar la cobertura; después T65 solo sobre material con permiso.

## 2026-11-10 15:40 UTC · juanpablo-cpu · T64: aceptación con canales reales y cierre
- **Pedido:** abrir el PR (#254) y luego, con la clave nueva del usuario en `TRADINGBOT\EIM_YOUTUBE_API_KEY.txt`, terminar la aceptación.
- **Hecho:** el archivo de la clave estaba en la carpeta del repo y git no lo ignoraba: añadido `EIM_YOUTUBE_API_KEY*` a `.git/info/exclude` (local, no se sube). La clave se cargó solo en el entorno de cada orden, sin mostrarla. Dos `discover` sobre `v2/data/video.duckdb`: 4/4 canales ok, 200 videos, 0 duplicados. `backfill --since 2026-10-01`: 2127 videos; cobertura declarada en STATUS. Cuota usada: 116 de 2000.
- **Visto:** la cola oficial no admite nada porque ningún canal tiene permiso de transcripción (postura T62). El tope diario se comprobó con los videos reales en una copia simulada con permiso: 30 admitidos, 3,997 de 4 h. El usuario había pegado la primera clave en una captura; la regeneró a petición.
- **Archivos:** `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`. Sin cambios de código.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143 en su corrida aparte.
- **Siguiente paso:** fusionar #254; decidir la lista definitiva y los permisos (`watchlist_v2`) y cómo lee la clave el servicio (BACKLOG T64 (2), (7)).

## 2026-11-10 15:50 UTC · juanpablo-cpu · T64: clave fuera del repo y lista v2
- **Pedido:** «toma tu la mejor decision» sobre lo que quedó abierto (lista definitiva y cómo lee la clave el servicio).
- **Decidido y hecho:** (1) la clave se movió de `TRADINGBOT\EIM_YOUTUBE_API_KEY.txt` a `~/.eim/youtube_api_key.txt`, sin leerla; `eim/data/video/discover.load_key` usa `EIM_YOUTUBE_API_KEY` y, si falta, ese archivo (o `EIM_YOUTUBE_API_KEY_FILE`). Fuera del repo no puede acabar en git ni en la copia entre equipos, y el servicio no depende de una variable de usuario. (2) `watchlist_v2` (vigente): mismos 4 canales, ids comprobados, ninguno con permiso (la elección de canales solo afecta al catálogo de metadatos mientras rija T62) y respaldo de 40 páginas. No se añadieron canales nuevos sin comprobarlos.
- **Comprobado:** `discover` y `backfill --since 2026-10-01` sin la variable, leyendo el archivo: 4/4 ok, 3173 videos, un título editado de Bloomberg guardado como fila nueva, 274 unidades en el día.
- **Archivos:** `v2/eim/data/video/{discover,service}.py`, `v2/eim/video/{watchlist.py,versions/watchlist_v2.json}`, `v2/tests/video/*`, `v2/tests/test_param_versions.py`, `v2/docs/{OPERACION,SEGURIDAD}.md`, `PLAN/{STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** zonas de video, versiones, observatorio y prioridad en verde; ruff limpio.
- **Siguiente paso:** fusionar #254 (lo aprueba el usuario); activar `EIM_VIDEO=1` solo después de fusionar.
- **Después (decisión delegada, «toma tú la mejor decisión»):** PR #256. El arreglo de huecos queda detrás de `EIM_MICRO_IGNORE_LIQ_GAPS=1` (apagado, documentado en `docs/OPERACION.md` §2) para no cambiar T31 antes de su cierre; se enciende entonces (BACKLOG T150 (6)). La v2 del panel no toca el bróker y entra en el próximo reinicio de la API.

## 2026-11-10 16:00 UTC · juanpablo-cpu · T64 fusionada y servicio de video activado
- **Pedido:** «Sí, fusiónalo» y luego «Sí, actívalo».
- **Hecho:** PR #254 fusionado (`3c90768`) y traído a la carpeta principal; hoja de ruta regenerada; worktree y rama de T64 borrados. `EIM_VIDEO=1` fijada como variable de usuario. Servicio lanzado a mano igual que lo hace `servicio_continuo.ps1` (oculto, `EIM_PRIORITY=on`), sin reiniciar los demás servicios.
- **Comprobado:** primera pasada `ok`, 4/4 canales, un borrado detectado, cuota del día 306 de 2000; el proceso real corre en prioridad Idle con ≈ 127 MB. La clave sale de `~/.eim/youtube_api_key.txt`.
- **Abierto:** que la tarea al encender (sesión 0, S4U) vea `EIM_VIDEO` y el archivo de la clave se comprobará en el próximo reinicio; si no, el latido dirá `sin_fuente` o no habrá latido. Resto en BACKLOG T64 (1), (3)–(6).
- **Siguiente paso:** tras el próximo reinicio, mirar `data/video/heartbeat.json`.

## 2026-11-10 · juanpablo-cpu · T63 cerrada (decisión delegada)
- **Pedido:** «esta tarea ya está cerrada, ¿falta algo?»; tras explicar que faltaba la prueba manual completa, «hazlo tú».
- **Hecho:** T63 ◐→☑. La prueba manual con ASR, LLM y embeddings no cabe en `juanpablo-cpu` sin parar servicios (2,5 GB libres al comprobarlo; Ollama apagado) y la regla del equipo protege la captura, así que pasa a BACKLOG T63 (7) con la orden lista. Mismo criterio que el cierre de T62.
- **Archivos:** `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, hoja de ruta regenerada. Sin cambios de código; el gate no aplica.
- **En curso:** T31, T45 (aparcada), T78, T104, T116, T128, T135 y T143.
- **Siguiente paso:** T65/T66 (dependen de T63 y T64, ya hechas); antes de transcribir de verdad, BACKLOG T63 (7).

## 2026-11-11 03:05 UTC · juanpablo-cpu · T151–T158: biblioteca digital (fase 11)
- **Pedido:** ampliar «Biblioteca de trading» con ~100 fuentes consultables en línea y ocho tareas nuevas (catálogo digital, investigación, contraste, diagnóstico, aprendizaje, perfiles, consenso y panel), sin romper T52–T55.
- **Hecho:** 115 obras verificadas contra OpenAlex, arXiv o su sitio oficial (`v2/eim/library/digital/`), fichas de lo leído (15 completas, 72 resumen, 28 metadatos; 81/115 posturas comprobadas), motores puros de consenso, contraste, diagnóstico, lentes por perfil y aprendizaje, API `/v2/library/digital/*`, CLI `python -m eim.library.digital` y panel bajo la biblioteca local. Investigación con texto completo y gate por la cola.
- **Visto:** 7 DOI de la lista inicial estaban mal (corregidos por título); la API de OpenAlex pide a los agentes registrar el correo del usuario: no se hizo. Al leer textos completos se corrigieron 3 afirmaciones curadas. Con el libro real (250 operaciones), las respaldadas por la literatura rinden −0,110 R (IC −0,236…+0,016) con 74 % de acierto y ninguna sale contradicha: el respaldo no aporta ventaja medible. Dos fallos de diseño corregidos antes de cerrar: juzgar por acierto y que cada ficha local votara aparte.
- **Archivos:** `v2/eim/library/digital/*`, `v2/eim/data/library_{digital,research}.py`, `v2/eim/api/{library_digital,main}.py`, `v2/eim/web/src/library_{digital_ui,digital_api,ui}.ts`, `library_digital.css`, `v2/tests/library/digital/*`, `v2/docs/OPERACION.md`, `PLAN/T151–T158.md`, `PLAN/notas/T151_biblioteca_digital.md`, `PLAN/{STATUS,00_MASTER,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/library/digital` (17) y `tests/api/test_security.py` en verde; gate completo por la cola; panel verificado en el navegador con API y Vite temporales del worktree.
- **Abierto:** BACKLOG T151 (1)–(6); la API viva sirve las rutas nuevas tras fusionar y reiniciarla.
- **Siguiente paso:** fusionar el PR y reiniciar la API (junto con lo pendiente de T150); ◆ al cerrar T31, si el bróker anota el diagnóstico en cada idea.

## 2026-11-11 04:00 UTC · juanpablo-cpu · T159: auditoría periódica (fase 25)
- **Pedido:** fase de revisión, auditoría y calibración con todo lo hecho, como skill para repetirla sin gastar tantos tokens y encontrar oportunidades que aumenten la rentabilidad.
- **Hecho:** `v2/eim/analytics/audit/` (`python -m eim.analytics.audit`, solo lectura por la API) y skill `.claude/skills/eim-auditoria/SKILL.md` con las decisiones vigentes, línea base, hitos y procedimiento de 5 pasos. Primera auditoría = línea base en `v2/reports/audit/audit_2026-11-11.{md,json}`.
- **Visto:** reproduce el diagnóstico de la fase 24 (E[R] −0,131 R, bruto −0,009, costo 0,123 R). Límite −0,050 R frente a mercado −0,174. 15 m, el marco más caro, es el menos malo y la puerta de costo lo retiraría. Calibración BTC 1 h sin skill y «bull» sobrestimado 12 pp. Funding de BTC 3,54 %, cerca del disparador de 4 %.
- **Archivos:** `v2/eim/analytics/audit/*`, `v2/tests/analytics/test_audit.py`, `.claude/skills/eim-auditoria/SKILL.md`, `PLAN/{T159,T160,STATUS,00_MASTER,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`, hoja de ruta.
- **Pruebas:** 10 nuevas en verde; ruff limpio; gate completo por la cola.
- **Abierto:** T160 ◆ y BACKLOG T159 (1)–(4).
- **Siguiente paso:** fusionar el PR; ◆ programar la auditoría semanal.

## 2026-11-11 · juanpablo-cpu · T159: auditoría programada y ◆ de T160 resuelta
- **Pedido:** «Sí, prográmala» y luego, sobre T160, «tomemos la más acertada».
- **Hecho:** tarea de Claude `eim-auditoria-semanal` (domingo 22:00 local = lunes 03:00 UTC, modo Auto; solo abre PR si hay algo nuevo y no lo fusiona). ◆ de T160 resuelta: se abre, familia de Holm propia de calibración con 2 intentos pre-registrados, adopción no antes del cierre de T31.
- **Archivos:** `PLAN/{T160,STATUS,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `.claude/skills/eim-auditoria/SKILL.md`, hoja de ruta.
- **Siguiente paso:** fusionar #260; T160 empieza por su pre-registro.

## 2026-11-11 04:50 UTC · juanpablo-cpu · T160: recalibración de escenarios (cerrada, ninguna pasa)
- **Pedido:** «Sí, empieza T160».
- **Hecho:** pre-registro (`PLAN/notas/T160_preregistro.md`, commit `92f6e12`) antes del código (`eim/forecast/recal.py`, `recal_eval.py`, `scripts/t160_recalibracion.py`) y del resultado. Medición por la cola: 135 s, sin pausas.
- **Visto:** M1 +0,0029 (p 0,24) y M2 +0,0058 (p 0,096) en el banco, ninguno pasa Holm; en vivo empeoran (−0,012 y −0,003). El motor ya está casi calibrado en 3,8 años (ECE 0,024); el «bull» de más en vivo es del régimen bajista.
- **Archivos:** `v2/eim/forecast/{recal,recal_eval}.py`, `v2/scripts/t160_recalibracion.py`, `v2/tests/forecast/test_recal.py`, `v2/reports/t160_recalibracion.{md,json}`, `v2/eim/analytics/audit/levers.py`, skill `eim-auditoria`, `PLAN/{T160,STATUS,ESTADO_PROYECTO,BITACORA}.md`, hoja de ruta.
- **Pruebas:** 6 nuevas; gate por la cola.
- **Siguiente paso:** fusionar #260 y el PR de T160.

## 2026-11-11 · juanpablo-cpu · Fase 27 abierta: la cantera de perfiles por agente (T167–T172)
- **Pedido:** un «criadero, guardería o casa de talentos» donde cada uno de los 19 agentes desarrolle sus propios perfiles de inversión desde sus datos y su teoría (no un algoritmo genérico), que operen en un campo de entrenamiento para ver cuáles podrían tener éxito, conjugado con lo aprendido y con la bibliografía.
- **Visto:** hoy los agentes solo entran al bróker con la regla genérica `agente_{id}` (8 de 19, `paper/strategies_ind.py`) y el contexto solo guarda sesgo, confianza y estado: las variables propias (p. ej. las 44 FRM de `ema`) no llegan a ninguna estrategia.
- **Hecho:** diseño en `PLAN/notas/T167_cantera.md` (reglas de la casa, escalafón guardería → cantera → promesa → primer equipo o baja, boceto de los 19 agentes con sus obras del catálogo T151, retroalimentación) y fichas T167–T172; fila de la fase 27 en `00_MASTER.md` y filas en `STATUS.md`. Sin código; el gate no aplica.
- **Decisiones de diseño:** solo hacia adelante (la historia no asciende: la lectura limpia se gastó en T139), ≤ 4 prospectos por agente con hermano simple obligatorio («a empate asciende el simple»), parámetros canónicos sin optimizar, familia propia pre-registrada (precedente T160), miradas mensuales secuenciales, libro aparte sin tocar T31 y nada opera con D (T145).
- **Abierto:** T160 y T161 (de las que dependen T169/T170) siguen en ramas sin fusionar; la fila de la fase 27 chocará con las de las fases 25 y 26 al fusionar.
- **Siguiente paso:** T167 (expedientes) y su ◆: la lista de prospectos y el techo de la familia.
- **Aclaración del usuario (misma sesión):** los perfiles operan de forma simulada e interna sobre el mercado real en vivo y se miden por la **rentabilidad** que dejan. Ajustado: cada prospecto tiene su propia cuenta simulada (mismo capital, 1 % de riesgo, costos reales) y la medida principal es su rentabilidad neta acumulada, comparada siempre con el perfil al azar y con comprar y mantener; el R queda como vara estadística interna (nota §3, T168, T170, T171, T172).
## 2026-11-10 · Investigación de herramientas no exploradas → fase 26 (T161–T166)
- **Hecho:** investigación en cinco líneas (datos alternativos, validación, modelos, estrategias, repos), cada una contrastada con `v2/eim` y `PLAN/` en el commit 61cbcd3. Conclusión: a EIM le faltan piezas de rigor y de volatilidad, no señales; casi nada crea ventaja. Se abren T161 (MinTRL + SPA), T162 (HAR-RV + ACI en el cono), T163 ◆ (TSMOM en cartera), T164 ◆ (carry y momentum transversales, tras T93), T165 (DVOL de Deribit) y T166 (régimen por saltos). Numeración comprobada en el remoto (T159 y T160 ya existían en ramas).
- **Archivos:** `PLAN/T161–T166.md`, `PLAN/notas/T161_investigacion_herramientas.md` (informe completo con fuentes), `PLAN/{STATUS,00_MASTER,BACKLOG}.md`, `PLAN/status.js`.
- **Pruebas:** no aplica (solo plan); hoja de ruta regenerada.
- **Abierto:** BACKLOG T161 (1)–(3): licencia de data.binance.vision para T27, extra `hft` ausente en pyproject, pendientes menores. La fila de la fase 25 llega con la rama de T159/T160.
- **Siguiente paso:** T161 primero (las demás usan su MinTRL y su SPA); T162 puede ir en paralelo pero no se adopta antes del cierre de T31 (2026-11-27).

## 2026-11-11 · T161 hecha: potencia a priori y SPA
- **Hecho:** MinTRL, n a priori, SPA y MCS (`arch`), bloque de Politis-White y Benjamini-Hochberg. Se rehízo la simulación de las 9 claves de T139 (idéntica a lo publicado) y se aplicó el SPA: **ninguna supera a no operar** (p 0,459 oficial, 0,886 banco; ni el bruto: 0,212/0,649) y «no operar» queda en el MCS. `flujo_sigue@4h` parecía significativa sola (MinTRL 110 < n 152) y deja de serlo al corregir la selección. Detectar +0,10 R exige ≈ 800 operaciones: 4–46 años al ritmo de las claves y ≈ 14 semanas al de T31.
- **Archivos:** `v2/eim/validation/{power,spa}.py`, `v2/eim/backtest/edge.py`, `v2/tests/validation/test_power_spa.py`, `v2/scripts/t161_potencia_spa.py`, `v2/reports/t161_potencia_spa.{md,json}`, `v2/pyproject.toml` (extra `stats`), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/validation/test_power_spa.py` (11) y `tests/backtest/test_edge.py` en verde; gate completo por la cola.
- **Abierto:** BACKLOG T161 (1)–(4); `arch` instalada en el venv de `juanpablo-cpu`, falta en el otro equipo.
- **Siguiente paso:** T162 (cono de volatilidad), que ya puede usar el MCS; T163/T164 solo si su MinTRL cabe en 6 meses.

## 2026-11-11 · juanpablo-cpu · T167: expedientes de la cantera + automejora (◐, ◆ pendiente)
- **Pedido:** T167 ampliada con «principios de automejora y retroalimentación con parte de lo que ya hemos hecho».
- **Hecho:** 19 expedientes en `v2/eim/nursery/dossiers/` con variables y fuente, historia comprobada, cadencia, obras T151 con su consenso T157 y prospectos (12 agentes, 31 prospectos, 12 base, 9 con su teoría opuesta). Sección §4 de la nota reescrita con la tabla final y §9 nueva («Automejora y retroalimentación»: solo `AUTO_ADAPT` dentro de las cuentas e igual para todas, con evento en el libro; baja → diagnóstico T154/T155 → versión nueva = prospecto nuevo con ◆ y plaza de reserva; variantes aparte con `EIM_PAPER_VARIANTS` sin sumar intentos; qué vuelve a biblioteca, agentes, síntesis y auditoría, y qué nunca cambia solo). T168, T170 y T172 lo recogen.
- **Visto al verificar:** `seasonality` calcula meses (no horas) y da `no_data` en 1 h; `smart_money` `no_data` el 100 % (sin líderes aprobados); `microstructure` degradado el 95 %; `regime` y `calendar`, sesgo siempre 0; `literature`, degradada en 1 h. La historia larga está en el banco T131 (2023-01 → 2026-11) y no en `data/`; OI desde 2026-10-01, liquidaciones propias desde 2026-10-21 y señales de bots desde 2026-04-19.
- **Archivos:** `v2/eim/nursery/dossiers/*.json` (19), `v2/tests/nursery/test_dossiers.py`, `PLAN/notas/T167_cantera.md`, `PLAN/{T167,T168,T170,T172,STATUS,BACKLOG,BITACORA}.md`, hoja de ruta.
- **Pruebas:** 15 nuevas (forma, presupuesto, citas en el catálogo y sin rendimiento); gate por la cola.
- **Abierto:** ◆ de T167, que el usuario apruebe la lista y el techo de 36. BACKLOG T167 (1)–(5).
- **Siguiente paso:** con la ◆, marcar T167 ☑ y empezar T168.
- **Ampliación (misma sesión):** el usuario pidió «ampliemos a 40 a 50». Se añadieron 9 prospectos desde variables que el agente ya expone: `tec_compresion_bb`, `vwap_anclado`, `niveles_canal_extremos`, `niveles_canal_tendencia`, `estructura_retroceso`, `pa_bos_patron`, `lit_nison_giro`, `lit_murphy_rsi` y `deriv_largos_cortos`. Quedan 40 prospectos y un techo de 50 (10 de reserva); 33 se examinan en el banco, 2 sobre las señales de los bots y 5 solo hacia adelante. Los excluidos siguen fuera. Falta la aprobación final.
- **◆ aprobada (misma sesión):** «Apruebo». T167 ☑ con 40 prospectos y techo de 50; T170 congela esta lista. **Siguiente paso:** T168 (motor de la cantera).
- **Investigación profunda (misma sesión):** cómo incuban y gradúan los profesionales (fábricas de alphas, pods, Quantopian/Numerai, prop firms, estadística secuencial). Informe en `PLAN/notas/T167_investigacion_incubacion.md` con 24 recomendaciones para T168–T172 (pendientes de que el usuario decida aplicarlas). Notas crudas en `research_notes/` (sin versionar).
- **Recomendaciones aplicadas (misma sesión, «Sí, aplícalas»):** nota §3 (controles con gemelos aleatorios pareados, e-BH mensual para Promesa, StepM final, baja por futilidad frente a +0,10 R, consistencia, contribución marginal, drawdown calibrado, persistencia del orden en vez del PBO, el ◆ solo confirma o veta) y §10 nueva con las 24 recomendaciones; T168 (gemelos, maker conservador, funding real), T169 (≥ 5 operaciones/mes, «sin opción a primer equipo»), T170 (pre-registro con todo lo anterior, hipótesis por tema, promesas falsas esperadas, prueba del control con ≥ 1 000 semillas), T171 (R encogido, MinTRL corregido) y T172 (tres veredictos en la biblioteca, ventaja recortada al presentar un graduado). Solo plan; sin código.
- **Horizontes (misma sesión):** el usuario pidió perfiles de scalping, intradía, tres días y semanal. Bandas en la nota §3 con su unidad (operación o día) y su cadencia mínima; campo `horizon` en los expedientes: 3 scalping (`vwap_reversion`, `liq_agotamiento` y `liq_cascada` pasan de 1 h a 15 m, con `max_bars`), 18 intradía, 11 de tres días y 8 semanales. T168, T169 (umbrales por banda y tenencia medida), T170 (bandas y puerta de costo de la cantera propuesta en 0,3 R) y T171 (filtro por banda) actualizadas; prueba nueva que exige las cuatro bandas.
- **Más scalping (misma sesión, «Añadir 2–3 más»):** `micro_ofi` y `micro_absorcion` (vuelve `microstructure`, solo con la captura completa) y `liq_cascada_multibolsa`, todos en 15 m y solo hacia adelante. Quedan 43 prospectos en 13 agentes (6 scalping, 18 intradía, 11 de tres días y 8 semanales) y 7 plazas de reserva del techo de 50.

## 2026-11-11 · T162 hecha: volatilidad del cono (HAR, GARCH estimado, ACI)
- **Hecho:** pre-registro en un commit anterior a los resultados (`ebaae60`). Cuatro pronósticos de la varianza del día siguiente sobre 2 135 días de BTCUSDT (2021–2026): **M1 Log-HAR-RV pasa la regla** (QLIKE −9,6 % frente al GARCH fijo del cono, Holm 0,004, único en el MCS, cobertura con ACI 80,1 %/80,3 %); GJR-GARCH diario y la combinación fallan. Matiz: en la distribución del retorno M0 y M1 empatan (mismo CRPS): la ventaja es de nivel, M1 es insesgado y M0 se queda corto un 21 %.
- **Archivos:** `v2/eim/forecast/{vol_models,vol_eval}.py`, `v2/eim/validation/spa.py`, `v2/tests/forecast/test_vol_models.py`, `v2/scripts/t162_volatilidad.py`, `v2/reports/t162_cono_volatilidad.{md,json}`, `PLAN/notas/T162_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/forecast/test_vol_models.py` (6, incluidas las de sin fuga) en verde; gate completo por la cola.
- **Abierto:** BACKLOG T162 (1)–(5); la adopción espera al cierre de T31.
- **Siguiente paso:** T165 (DVOL) puede usar este banco: ¿mejora el QLIKE de M1?; o T166 (régimen por saltos).


## 2026-11-11 · T165 hecha: DVOL de Deribit y prima de varianza
- **Hecho:** pre-registro en un commit anterior a los resultados (`5f8ba0f`), con M1 (Log-HAR-RV de T162) como referencia a batir. Sobre 1 770 días de BTCUSDT (2022-01-01 → 2026-11-05) y el DVOL de Deribit al 100 % desde 2021-03-24: **A2, el HAR-IV con la pendiente de 5 días del DVOL, pasa las tres condiciones** (QLIKE −6,7 %, IC −0,032…−0,010, Holm 0,0006, único en el MCS con M1 fuera, cobertura con ACI 80,2 %/80,3 %) y su mejora supera la mínima detectable declarada de antemano (0,021 frente a 0,014). **El nivel del DVOL por sí solo no gana:** A1 —que es, en logaritmos, el modelo de la prima de varianza— mejora un 1,0 % y no se distingue de M1 (p 0,33). La prima es positiva y persistente (76,2 % de días, AR(1) 0,41), pero no aporta al pronóstico. Un control añadido **después** del resultado avisa de que con el DVOL de ayer el modelo es **peor que el HAR sin DVOL**: toda la ventaja está en la lectura de las 00:00.
- **Archivos:** `v2/eim/data/dvol.py`, `v2/eim/data/providers/deribit.py`, `v2/eim/forecast/vol_models.py` (`log_har_x`, `daily_implied_var`, `log_slope`, `har_row`), `v2/scripts/t165_dvol.py`, `v2/tests/data/test_dvol.py`, `v2/tests/forecast/test_vol_models.py`, `v2/tests/fixtures/dvol/`, `v2/reports/t165_dvol.{md,json}`, `PLAN/notas/T165_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/data/test_dvol.py` (9, con recorte grabado de la API y sin red) y `tests/forecast/test_vol_models.py` (12) en verde; **gate completo verde por la cola** (`gate-t165`, 3 613 pruebas, 0 fallos, 8 omitidas, rc 0).
- **Después, a pedido del usuario:** PR #268 (el informe de T162 nunca se había añadido al repo: `reports/` está en `.git/info/exclude`), fusión de #268 y #267, y **el colector del DVOL quedó programado**: `v2/scripts/dvol_colector.ps1 -Instalar` registra una tarea horaria de Windows que corre `python -m eim.data.dvol` en prioridad de lote y anota cada pasada en `data/operation/logs/dvol.log`; documentado en `docs/OPERACION.md` y `docs/ALMACENAMIENTO.md`.
- **Abierto:** BACKLOG T165 (1)–(6). El DVOL no se muestra en la interfaz y `data/dvol/` no entra en la copia diaria. La adopción de A2 espera al cierre de T31 y va junto con la de M1 + ACI de T162.
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.


## 2026-11-11 · T168 hecha: motor de la cantera, con una cuenta simulada por prospecto
- **Hecho:** rescate y cierre de una tarea que otra sesión empezó a las 02:12 y dejó sin confirmar (unas 1 765 líneas). El paquete `v2/eim/nursery/` da a los 43 prospectos de T167 un contrato con **huella** (agente@versión + el código normalizado de la regla + parámetros + variables + marco + plantilla + tope de velas: cambiar cualquiera es otro prospecto, con cuenta nueva desde cero y sin heredar operaciones), **13 módulos de reglas nativas puras** que solo ven las variables que su prospecto declaró y nunca la vela siguiente, el contexto del bróker con esas variables (`nat`, solo con `EIM_NURSERY=1`), y un **libro aparte** en `data/paper_cantera.duckdb`: una cuenta de 10 000 USDT por prospecto y por control, 1 % de riesgo, costos de T48b/T143, **gemelos aleatorios pareados** (K = 200, semilla fija, resueltos con dos simulaciones en vez de 200 porque solo hay dos lados), comprar y mantener, el `agente_{id}` genérico, simulación **maker conservadora** (la límite solo llena si el precio atraviesa), *markout*, funding a la frecuencia real del símbolo y la **puerta de costo de `AUTO_ADAPT` con sus eventos**. Lectura en `GET /v2/nursery`, sin POST. **Lo que dejó la sesión caída tenía tres fallos**, los tres arreglados: (1) `compute(now=0)` tomaba la hora del reloj y el libro salía **vacío**; (2) la puerta de costo heredaba los **0,15 R de T143**, que cierra 15 m en el primer ciclo (el punto de partida de T136 es 0,157 R) y **mataba la banda de scalping antes de medirla** → **0,3 R, el límite V6 de T49**, como propone la nota §3, y T170 congela el valor; (3) el tope `max_bars` del scalping no se aplicaba con `atr_ladder` ni con `rule_flip`.
- **Archivos:** `v2/eim/nursery/` (`prospect.py`, `params.py`, `native.py`, `sim.py`, `book.py`, `signals.py`, `summary.py`, `desk.py`, `store.py`, `rules/` con 13 módulos + `base.py`), `v2/eim/api/nursery.py`, `v2/eim/api/{config,main,paper_variant}.py`, `v2/eim/paper/{context,generate}.py`, `v2/eim/nursery/dossiers/{elliott,levels}.json` (variables que las reglas necesitaban y el agente ya publicaba; sin parámetros nuevos), `v2/tests/nursery/{helpers,test_sim,test_book,test_native_desk}.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/notas/T168_motor_cantera.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 45 de la cantera en verde (incluidas las 10 que pide la ficha: sin futuro, huella, libros de T31 intactos, variable no expuesta, controles, saldo cuadrado, puerta por marco, sin peso aprendido ni freno, gemelos reproducibles, límite que solo toca no llena) y **gate completo verde por la cola, dos veces** (`gate-t168`, rc 0, 1 481 s, 3 641 pruebas; y tras la segunda fusión de `main`, `gate-t168-2`, rc 0, 1 411 s, 3 645 pruebas, 3 637 pasadas, 8 omitidas, 0 fallos).
- **Aceptación:** con datos reales en una copia, los contextos con `nat` menos `nat` son idénticos a los de siempre, el **libro de T31 sale con el mismo digest** con y sin cantera, y la cantera no escribe en `paper.duckdb`. El costo en disco de las variables nativas, medido sobre reportes reales: **+2,0 a +2,6 KB por contexto, ≈ 262 KiB al día** (el contexto se duplica, de ~2,1 a ~4,4 KB). La corrida de la **semana entera** sigue por la cola y costó tres intentos, los dos primeros informativos para T169: (1) leer una parte parquet de `micro/top` de la hora en curso mientras el colector la compacta revienta (`IOException`) → ventana cortada un día atrás; (2) con 2 procesos el pico fue de 1 807 MB y, al bajar la RAM libre a 844 MB, **la cola lo mató** tras reencolarlo pidiendo 3 328 MB que nunca hubo → un solo proceso, reanudable y con la ventana congelada en un archivo.
- **Abierto:** BACKLOG T168 (1)–(5). La cantera **no se enciende aquí**: `EIM_NURSERY=0` hasta el pre-registro de T170. Nada de examen físico (T169), ascensos (T170), panel (T171) ni informe (T172). Solo BTCUSDT.
- **En curso:** la corrida de aceptación de la semana entera, por la cola.
- **Siguiente paso:** T169, el examen físico de los 43 prospectos en el banco de T131 (por la cola, 2 procesos como máximo, y con reintentos al leer el tramo vivo del almacén).
## 2026-11-11 · T165: el DVOL entra en la copia diaria y el alcance se fija en BTC
- **Hecho:** a pedido del usuario. (1) `data/dvol/` viaja en **toda** copia de seguridad, no solo con `--with-market`: va en su propia carpeta `dvol/` del `eim_*` y `restore` la devuelve a `data/dvol/`. Es redescargable, pero son ~0,9 MB frente a los ~90 MB de las velas y congelarla es lo que hace repetible la medición de T165 si Deribit recorta su historia. (2) **El alcance es BTC**: el colector pasa a `-Monedas "BTC"` por defecto (nació con `"BTC,ETH"`), ETHUSDT sale del siguiente paso de T165 y las 49 402 velas de ETH ya bajadas **se borraron** a pedido del usuario y la tarea horaria se volvió a registrar con `-Monedas BTC` (comprobado: la pasada siguiente solo trae BTC y no recrea ETH).
- **Archivos:** `v2/eim/data/backup.py`, `v2/eim/data/backup_restore.py`, `v2/tests/data/test_backup.py`, `v2/scripts/dvol_colector.ps1`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,BACKLOG,status.js}.md`.
- **Pruebas:** dos nuevas en `test_backup.py` (el DVOL viaja sin `--with-market`; `restore` lo devuelve) y la lista de `test_restore` ampliada con `dvol/`; 38 en verde entre copia y DVOL. Gate completo por la cola.
- **Abierto:** BACKLOG T165 (5) el panel, (7) la prueba que analice los `.ps1`; comprobar en la próxima subida que el DVOL viaja también en la copia externa.
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.

## 2026-11-11 · T166: régimen por saltos frente a HMM y BOCPD — sin potencia, la hipótesis no se abre
- **Hecho:** pre-registro en dos commits anteriores a cualquier cifra del banco (v1 `d5ae85e`; v2 `9c6cce2`, que corrige con el procedimiento del pre-registro v3 de T134 dos defectos que destapó un ensayo con series sintéticas, los dos del lado del candidato: la regla de asignación en línea declarada no saltaba nunca con penalización moderada, y la rejilla λ ∈ {1, 10, 100} dejaba **un solo estado** en dos de los tres intentos, es decir dos candidatos idénticos al suelo sin régimen por construcción). **Veredicto: SIN POTENCIA y no se construye ningún modelo de régimen.** Con 1 037 días de evaluación del banco de T133 (BTCUSDT, 1 381 días usables de 2023-01-22 a 2026-11-02, cobertura 100 %, cero huecos), la mejora de QLIKE mínima detectable es **0,146**, siete veces la puerta pre-registrada de 0,020 y el 35 % del nivel de la referencia; para 0,020 harían falta ≈ 55 065 días (151 años). El motivo es de forma: la σ de las diferencias emparejadas de QLIKE es **1,89**, contra ≈ 0,43 deducida del IC de T162 entre dos modelos continuos y parecidos. Prueba de que el orden observado es ruido: en evaluación los cuatro candidatos parecen mejores que el BOCPD y **en el tramo de potencia el orden se invierte por completo**. No se calculó el MCS ni ninguna p, que es lo que manda el pre-registro y BACKLOG T161 (3). **Lo que sí se contesta:** (a) **persistencia** — el modelo de saltos aplasta al HMM gaussiano con los mismos rasgos y el mismo K (permanencia 51,9 días y 19 cambios frente a **2,6 días y 393 cambios**, entropía 0,132 frente a 0,933, que el propio agente marcaría como «esquema inestable»), así que si se retoma el régimen el candidato es el de saltos y no el HMM de T77; el BOCPD de hoy segmenta pero pasa el 92 % del tiempo en una sola etiqueta; (b) **R del banco** — sobre las 29 828 operaciones fuera de muestra de T133 (las mismas, R medio −0,1538) el estado del día anterior separa el banco con ΔR de 0,035 a 0,063 e IC que excluyen 0, y **todas las mitades pierden** (la mejor, −0,1043 R), igual que el oráculo perfecto de T133 (−0,093 R): no reabre M4 ni ninguna salida. Ningún etiquetador se acerca al Log-HAR-RV de T162 (QLIKE 0,2713 frente a 0,35–0,42): la vía medible para una etiqueta es **como regresor del HAR**, no como pronóstico propio.
- **Archivos:** `v2/eim/agents/regime/{jump,hmm,daily}.py`, `v2/eim/validation/spa.py` (`mcs_with_aliases`), `v2/scripts/{t166_regimen,t166_r_por_estado}.py`, `v2/tests/agents/regime/{test_jump_hmm,test_daily}.py`, `v2/tests/validation/test_power_spa.py`, `v2/reports/t166_regimen.md`, `v2/reports/t166_{regimen,r_por_estado}.json`, `PLAN/notas/T166_preregistro.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** 27 nuevas en `tests/agents/regime` y 2 en `tests/validation/test_power_spa.py`; cada pieza se prueba recortando la serie y exigiendo que lo ya calculado no cambie, porque una fuga del futuro es lo único que podría invalidar la comparación sin que se note. El DP se contrasta contra fuerza bruta. **Gate completo verde por la cola sobre el árbol exacto que se empujó** (`gate-t166-final`: **3 635 pruebas pasadas, 8 omitidas, 0 fallos**, 1 847 s, rc 0, una pausa de la cola) y `ruff check eim tests` limpio. Un primer `gate-t166` ya había dado 3 633/8/0 y rc 0 sobre el árbol anterior a fusionar `main`; las 2 pruebas que faltaban ahí son las de `tests/test_scripts_ps1.py`, que llegó con el PR #273.
- **Nada en vivo:** no se tocó el agente `regime` ni su voto, ni el riesgo, ni la ejecución, ni la corrida de papel T31. `jumpmodels` (Apache 2.0 por clasificador OSI y README; `info.license` vacío en PyPI) **no se instaló**: exige `scikit-learn`, que no está en el venv, así que el modelo va en NumPy siguiendo el algoritmo publicado, sin copiar código.
- **Abierto:** BACKLOG T166 (1)–(11). Lo más importante: la comparación por QLIKE diaria no se vuelve a intentar así, y el estado como regresor del HAR es otro intento con su propio pre-registro.
- **En curso:** nada.
- **Siguiente paso:** fase 26 queda con T163 y T164, las dos ◆ (gastan intento de Holm); el frente real sigue siendo T27/T49, la entrada.
## 2026-11-11 · T165: los .ps1 del proyecto pasan por el gate
- **Hecho:** `v2/tests/test_scripts_ps1.py` pide al propio PowerShell que **analice** (no ejecute) los 16 scripts de `v2/scripts/` con `[Parser]::ParseFile`; 1,3 s y se omite donde no haya PowerShell. Cierra el agujero que dejó ver `dvol_colector.ps1`, que se fusionó con un error de sintaxis (`"$py:"`, que PowerShell lee como variable con unidad) y pasó el gate en verde porque solo mira Python. Una segunda prueba reproduce ese error exacto en un script de ejemplo, así que el análisis no puede quedarse vacío sin que falle. Comprobado además rompiendo a propósito el script real: la prueba lo caza nombrando archivo y línea.
- **Archivos:** `v2/tests/test_scripts_ps1.py`, `PLAN/BACKLOG.md`.
- **Pruebas:** 2 nuevas en verde; gate completo por la cola.
- **Abierto:** el gate analiza los scripts pero no juzga **lo que hacen**: eso solo lo ve ejecutarlos (BACKLOG T165 (7)).
- **En curso:** nada.
- **Siguiente paso:** T166 (régimen: saltos frente a HMM y BOCPD) sobre el banco de T133.

## 2026-11-11 · T173 abierta: el vigilante de T148 gastó sus cuatro intentos en una red caída
- **Hecho:** al repetir la reatribución de T148 sobre los datos de hoy (279 horas: 61/34 → **74 nuestra / 23 ajena**, 13 horas cambian de veredicto, todas hacia nuestra) salieron tres horas nuevas del 2026-11-10 y, al mirar qué había hecho el vigilante esa noche, apareció un agujero que no estaba anotado. **El 2026-11-10 de 20:07:55 a 23:46:33 UTC este equipo se quedó sin resolución de nombres** (164 `datos_fallidos` con `getaddrinfo failed`, alerta crítica «Sin datos de BTCUSDT» a las 20:12:03, resuelta a las 23:46:33). El bróker simulado dejó de latir a las ~20:05 porque su ciclo se quedó agotando reintentos **dentro de la API**. El vigilante del conjunto lo detectó bien (20:19:22, 851 s sin latido) y se portó como se diseñó —4 intentos con espera 0/5/15/30 min, rendirse a las 21:19 y alerta crítica—, pero **ninguno de los cuatro podía servir**: `servicio_continuo.ps1` devolvió `rc=0` sin tocar nada (la API escuchaba en el 8000 y el bróker vive dentro de ella) y, aun reiniciándola, el problema era la red. Recuperado a las 23:54:17 tras 3 h 49 min. Tres distinciones que faltan: muerto frente a **bloqueado**, **lanzado** frente a arreglado (`rc=0` no prueba nada; lo prueba el latido de la pasada siguiente) y **nuestra red** frente a la del exchange (576 tramos `desconexion` en las horas 20–23 que fueron nuestro DNS; la regla de T148 solo salva las horas 21 y 22, y de rebote). De paso: la captura siguió latiendo cada ~28 s con `runs: 0` y `book_usable 0.0`, así que un latido fresco tampoco prueba que haya datos.
- **Archivos:** `PLAN/T173.md` (nueva), `PLAN/STATUS.md`, `PLAN/00_MASTER.md` (fase 21: + T149 y T173), `PLAN/BACKLOG.md`, `PLAN/roadmap.html` y `PLAN/status.js`.
- **Pruebas:** ninguna (tarea abierta, sin código). Nada ejecutado sobre los servicios: todo salió de leer `data/operation/logs/` y el QC de la captura. Los cinco latidos están al día y el estado del vigilante está limpio.
- **Abierto:** T173 con sus dos ◆ (si el vigilante se queda quieto mientras dura el corte; si un corte de red local cuenta como hora nuestra para T78). Por qué cayó el DNS queda en `PLAN/BACKLOG.md`: el EIM solo ve el síntoma.
- **En curso:** nada.
- **Siguiente paso:** decidir las dos ◆ de T173 y ejecutarla, o seguir con T166 según prefiera el usuario.

## 2026-11-11 · T163: la cartera TSMOM con volatilidad objetivo no se puede probar con la historia que existe
- **Hecho:** ◆ abierta por el usuario («la más recomendada» de las dos pendientes) **con la condición de calcular el MinTRL antes del pre-registro** (BACKLOG T161 (3)). Puerta declarada en `PLAN/notas/T163_potencia.md`, commit `483915b`, **anterior a cualquier cifra**: una sola especificación (cartera continua de BTCUSDT perpetuo, señal = promedio de los signos a 20/60/120 días, σ objetivo 30 % anual con tope 3×, rebalanceo los lunes a las 00:00 UTC manteniendo la cantidad entre lunes, costos de T25 con taker 5 pb, `perp.slippage_frac` sobre la vela de 1 h de ejecución y funding cada 8 h del banco), métrica = Sharpe neto anualizado, tramos (potencia 2020, evaluación 2021 → final, subtramo 2024–2026 aparte) y **ventaja mínima a detectar `S_min` = 0,70**, que es la mitad del único Sharpe fuera de muestra publicado (1,41 en *majors*, con sesgo de supervivencia admitido por sus autores y sin superar un umbral de pruebas múltiples; y las cifras publicadas son de carteras multiactivo, mientras esta es una sola pata). **Veredicto: SIN POTENCIA.** Detectar 0,70 con α = 0,05 y potencia 0,80 exige **4 605 días (12,62 años)** y hay **2 135 (5,85)** en el tramo de evaluación, **2 494 (6,83)** si se usa toda la vida del instrumento: falla por un factor 2,2 y el veredicto no depende del tramo. El subtramo 2024–2026 (1 040 días) tiene un mínimo detectable de **1,473**, así que **no detectaría ni el 1,41 publicado**. La potencia real para 0,70 es **51,9 %** (32,2 % en el subtramo): el MinTRL de significación sí cabe (1 711 días; un Sharpe observado > 0,680 sería significativo), pero una prueba que acierta la mitad de las veces es una moneda al aire, que es lo que T161 prohibió y T166 acató esta misma jornada. **κ no es la causa**: el factor de Newey-West sin suelo es 0,8397 (autocorrelación de retardo 1 −0,149, los días se compensan) y aun con él harían falta 3 867 días. Así que **no se escribió el pre-registro, no se calculó ningún Sharpe del tramo de evaluación y no se gastó el intento de la familia de Holm: sigue en 841.** **Matiz para T136**, que la tarea pedía decir: allí la σ objetivo salió peor en esperanza, dispersión y cola porque los stops de las ideas no estaban en unidades de σ; aquí no hay stops y la σ objetivo **sí** controla la dispersión (32,94 % realizada frente al 30 % pedido, con σ̂ rezagada 60 días y tope 3×), pero la cola no desaparece, se concentra: asimetría +4,6 y curtosis 54 en 2020, con el desplome del 12 de marzo dentro, que es la fragilidad que señala el preprint en contra («el bruto depende de un único dato atípico») y la razón estadística de que haga falta más historia.
- **Archivos:** `v2/eim/backtest/tsmom.py` (nuevo, 171 líneas: señal, σ, pesos, benchmarks y cartera continua con costos de T25), `v2/tests/backtest/test_tsmom.py` (nuevo), `v2/scripts/t163_tsmom.py` (nuevo), `v2/reports/t163_tsmom.{md,json}`, `PLAN/notas/T163_potencia.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`, `PLAN/roadmap.html` y `PLAN/status.js`.
- **Pruebas:** 10 nuevas en `tests/backtest/test_tsmom.py`: el día de la semana cuadra con el calendario, la señal es causal y acotada, la σ es la desviación anualizada, los pesos se recortan, el precio plano sin costos no mueve el capital, el peso se cumple al rebalancear, los costos solo pueden restar y solo se opera los lunes, el funding se cobra con el signo del motor (el corto cobra), **no hay look-ahead en el capital** (cambiar el futuro no cambia el pasado) y la ruina para la simulación. `ruff check eim tests` limpio y gate completo verde por la cola.
- **Nada en vivo:** modo solo análisis. No se tocó riesgo, ejecución, los perfiles del bróker simulado ni la corrida de papel T31; solo BTC, sin ampliar a ETH. El script lee **solo la copia estática** del banco `backups/t139_banco` (nada del almacén vivo, que el colector HFT compacta) y corrió en prioridad IDLE, un proceso, 4 s.
- **Abierto:** BACKLOG T163 (1)–(4). Lo importante: ninguna hipótesis de Sharpe sobre **un solo activo** cripto es comprobable con la historia que existe —(2,4865/S)² años, 12,6 para S = 0,70 y 24,7 para 0,50— y la única vía que la haría comprobable es **multiactivo** (universo de T93–T96), porque N patas suben el Sharpe sin pedir más calendario. La medición queda sin hacer, con el motor continuo escrito y probado.
- **En curso:** nada.
- **Siguiente paso:** fase 26 queda con T164, bloqueada por T93; el frente real sigue siendo T27/T49, la entrada.
## 2026-11-11 · T168: la corrida de aceptación de una semana real, y tres decisiones de plan de la fase 27
- **Hecho:** cerrado lo que la entrada anterior dejaba en curso. (1) **La semana entera salió a la tercera**, con datos reales del almacén vivo y todo lo escrito en una copia temporal: **882 contextos** (560 de 15 m, 168 de 1 h, 42 de 4 h, hasta el 2026-11-10T12:15Z), 5 187 s con **un solo proceso**. Las tres comprobaciones de la aceptación en verde: los contextos con `nat` menos `nat` son idénticos campo a campo a los de siempre, el **libro de T31 sale con el mismo digest** (`efc21670…`, 1 318 filas, 1 413 ideas, 1 087 cerradas) y la cantera no escribe en `paper.duckdb`. **Operan 32 de los 43 prospectos** (scalping 5/6 con 56 operaciones, intradía 16/18 con 144, tres días 6/11 con 26, semanal 5/8 con 13; 494 operaciones con los controles, 475 cerradas); los 11 que callaron quedan nombrados en la nota para T169. (2) **El hallazgo: la puerta de costo se cerró sola.** Los tres marcos abrieron con el punto de partida de T136 (0,157 / 0,123 / 0,091 R) y al tercer día, con sus **50 operaciones de sombra** medidas, 15 m dio **0,342 R** y el marco quedó cerrado para sus nueve cuentas. Con la puerta en los 0,15 R de T143 el scalping no habría llegado a medirse; con la de 0,3 R se midió y no pasó, que es lo que la nota de T167 §3 quería. Son 50 operaciones de una semana y no deciden nada: es dato para T169 y aviso de que el scalping es la banda en riesgo real de baja por costo. (3) **El costo en disco, corregido con la medida real:** la base pasó de 4,99 a 9,71 MB (**+94,5 %**, 674 KB al día) para 272 KB de JSON al día, así que DuckDB añade 2,5 veces la carga útil a esta escala; un año de cantera encendida añade **entre ~0,1 y ~0,25 GB**, y la proporción sobre la base viva no se ha medido. La nota decía antes que el JSON era el techo: era falso y está corregido. (4) **Tres decisiones del usuario de hoy, escritas en el plan** y llegadas por otra sesión: los **veredictos de la fase 27 han de ser muy sensibles** (`T167_cantera.md` §3 y `PLAN/T170.md`: dos capas, sensibilidad por menos varianza y más n, ninguna puerta de potencia estilo T163, falsas promesas declaradas) y la **contabilidad de la cantera es aparte** de los cuatro perfiles, con la panorámica por agente como vista de entrada (`PLAN/T171.md`).
- **Archivos:** `PLAN/notas/T168_motor_cantera.md` (§3 y §4 rehechos), `PLAN/notas/T167_cantera.md` (§3, apartado nuevo), `PLAN/T170.md`, `PLAN/T171.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`, `PLAN/{status.js,roadmap.html}`. Sin tocar código: los tres arreglos del motor ya estaban en la entrada anterior.
- **Pruebas:** **tercer gate completo verde por la cola, sobre el árbol exacto que va en el PR** (`gate-t168-3`: rc 0, 1 416 s, **3 671 pruebas, 3 663 pasadas, 8 omitidas, 0 fallos**) y `ruff check eim tests` limpio. Hizo falta porque `main` avanzó con los PR #275 y #276 (T166 y los archivos de T173) y el gate anterior ya no correspondía a este árbol. La fusión de `main` chocó **solo en plan**, nada de código.
- **Abierto:** BACKLOG T168 (1)–(5), y el crecimiento en disco como punto a mirar al encender (T170). La cantera sigue **apagada** (`EIM_NURSERY=0`).
- **En curso:** nada. PR #274 abierto y sin fusionar: lo decide el usuario.
- **Siguiente paso:** T169, el examen físico de los 43 prospectos en el banco de T131. Dos lecciones de esta corrida para esa tarea: **un solo proceso y trabajo reanudable** (la cola mató el segundo intento con un pico de 1 807 MB), y **cortar la ventana un día atrás** para no leer las partes parquet que la captura HFT está compactando.

## 2026-11-11 · UI: la mesa sin gráfico de velas ni simulador, y el bróker simulado bajo el mapa del sistema
- **Hecho:** a pedido del usuario se quitaron de la mesa principal el **simulador de operación** (`#simbar`) y el **gráfico de velas** de debajo (`.chart-wrap`: capas, tarjeta de evento, marcas de operaciones, línea de fuente y deslizador de reproducción). La pestaña/botón **«Bróker simulado»** deja de ser una vista de pantalla completa: su contenido completo (cabecera con «Modo: Simulado», capital por perfil, velas por perfil, cuenta y pestañas) vive ahora en la mesa, **debajo del mapa del sistema**, siempre visible. Efectos ligados al gráfico: Escenarios pierde «Ver escenario como velas» y «Contexto Fib/Elliott» (las tarjetas siguen); Operaciones sugeridas pierde «Cargar en el simulador» y «Ver la validación en Bróker simulado» ahora baja hasta la sección; la traza del mapa pierde «Abrir en la mesa en ese instante» (dependía del deslizador). El aviso de conexión pasa a franja bajo la barra superior.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/{main,obs_trace_view,paper_view,scenarios_ui,setups_cards,setups_ui}.ts`, `v2/eim/web/src/style.css`. Quedan sin importar (no se borraron, por si se quiere volver): `sim_ui.ts`, `sim.css`, `layers_ui.ts`.
- **Pruebas:** `tsc --noEmit` limpio. Sin cambios de Python. Pendiente: `npm run build` y ver la mesa con screenshot en el equipo.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: fuera de la mesa principal «Operaciones sugeridas intradía»
- **Hecho:** a pedido del usuario se quitó de la interfaz principal el panel **«Operaciones sugeridas intradía»** (`#setups`, `SetupsPanel`). La API `GET /v2/setups`, el ranking y la pestaña inferior **«Historial»** de sugerencias (T51) siguen igual.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/main.ts`. `setups_ui.ts` queda sin importar (no se borró, por si se quiere volver); `setups.css` se conserva porque lo usa el historial.
- **Pruebas:** `tsc --noEmit` sin errores en `main.ts` (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: vista «Isométrico» del mapa del sistema (salas por etapa)
- **Hecho:** a pedido del usuario el «Mapa del sistema» (T75) suma una vista **Isométrico**, que abre por defecto (el botón **Tarjetas** vuelve a la vista de siempre; la elección se recuerda). Las 7 etapas de `graph.stages` son salas sobre **un solo piso**, cada una con personalidad según su actividad (Centro de recolección, Sala de analistas, Sala de escenarios, Sala de estrategia, Control de riesgo, Mesa de operaciones, Laboratorio de aprendizaje) y cada pieza del catálogo es un puesto cuyo mueble depende de su `kind`. Estados de `stateOf` dichos en tres colores: verde al día; rojo error, dato viejo y, si la casilla está marcada, ▲ incompleto; gris sin datos o en pausa; lo planeado, translúcido. Las líneas son pistas sobre el piso, agregadas de `graph.edges` entre etapas, con flechas y chevrons en el sentido del flujo; el tono es el de la pieza que entrega (gris + vista hace < 3 h en `observed` = verde). Cierre del ciclo Validación → Datos dibujado aparte: el catálogo no declara esa conexión y toma el estado de Validación. En esta vista el mapa ocupa todo el ancho y «Cómo leer este mapa» y el detalle flotan en la esquina superior derecha; solo se redibuja si cambió algo visible (las animaciones no saltan cada 10 s).
- **Archivos:** nuevos `v2/eim/web/src/{obs_iso,obs_iso_geo,obs_iso_props}.ts` y `obs_iso.css`; cambia `obs_view.ts` (alternador de vista, lista de piezas de la sala elegida).
- **Pruebas:** `tsc` estricto sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota); render verificado con screenshot con los 83 componentes reales del observatorio y, dentro de la app en Vite, con datos de prueba (clics, alternador, casilla). Sin cambios de Python. Pendiente: `npm run typecheck` completo y verlo con datos en vivo (el navegador integrado de Claude bloquea la llamada de la web a la API).
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · UI: fuera el botón «Más análisis»; sus análisis pasan a las pestañas inferiores
- **Hecho:** a pedido del usuario se quitó de la barra superior el botón **«Más análisis»** y su vista de pantalla completa (`#more`). Sus seis análisis (T11) son ahora pestañas de la barra inferior de la mesa, a continuación de Escenarios, Calibración, Plan, Operación, Arbitraje…: **Backtest / VRM, VWAP por periodos, Multi-activo, Liquidaciones, Estacionalidad y Bitácora de trading**. Solo se pinta la pestaña activa (al salir se vacía y se liberan sus gráficos) y siguen el símbolo/marco elegidos arriba. La API `/v2/more/*` no cambia.
- **Archivos:** `v2/eim/web/index.html`, `v2/eim/web/src/{main,more,more_market,more_other}.ts`, `v2/eim/web/src/{style,cyber}.css`, `legacy/README.md` (referencia).
- **Pruebas:** `tsc --noEmit` sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.
## 2026-11-11 · Diagnóstico del mapa del sistema y T174: sin falsos «sin datos»
- **Hecho:** diagnóstico con la API viva del equipo (`/v2/obs/components`, `/v2/obs/graph`): 83 piezas, 40 al día, 34 «sin datos», 9 planeadas. **Causa raíz aparte del código: la API del puerto 8000 corre código anterior al 1-nov** (`/v2/obs/queues` → 404; catálogo sin `paper.hooks`, `operation.usage`, `observability.queues`; `data.store` aún con cadencia 60 s → la alerta «sin latido» del almacén es falsa). El vigilante (`operation.watchdog`) lleva 153 reinicios y su último evento (hace ≈22 h) es «el proceso terminó (código 1)»: encaja con una API vieja que retiene el 8000 y el guardia de `servicio_continuo.ps1` («Ya hay un servicio en el puerto 8000», ver T173) que salta el arranque. **T174** resuelve el resto: interruptores de configuración (`switches.py`) → «Pausado» con motivo, estado «En espera» para lo de uso a demanda, emisores nuevos o renombrados, calendario sin falso degradado y síntesis con sus informantes declarados.
- **Archivos:** `v2/eim/observability/{switches,hooks}.py`, `v2/eim/observability/catalog/{model,components_flow,components_agents,components_planned}.py`, `v2/eim/api/{obs,main,setups,arbitrage}.py`, `v2/eim/bots/service.py`, `v2/eim/data/copy_live.py`, `v2/eim/web/src/obs_{types,graph,iso,legend,detail}.ts`, `obs.css`, `v2/tests/observability/test_t174_map.py`, `v2/tests/api/test_obs_api.py`, `PLAN/{T174,STATUS,BACKLOG}.md`.
- **Pruebas:** en la sesión remota (sin duckdb, fastapi, websockets ni ruff instalables): `tests/observability tests/bots tests/suggestions tests/arbitrage tests/copytrading` → 351 pasadas frente a 344 antes, **los mismos 8 fallos y 26 errores de colección, todos por módulos ausentes**; las 7 nuevas pasan. TS: sintaxis comprobada con `node --experimental-strip-types --check` (sin `tsc`). **Falta el gate completo, `ruff` y `npm run build` en el equipo.**
- **Abierto:** BACKLOG T174 (1)–(3). Quedan fuera, por decisión o dependencia: encender testnet/arbitraje (exige la puerta de edge), claves (LLM, YouTube, testnet) que solo pone el usuario, y lo planeado (T46, T65–T70).
- **En curso:** nada.
- **Siguiente paso:** en el equipo: gate → `npm run build` → detener la API vieja del 8000 y relanzar los servicios desde la carpeta principal con `main` al día → `python -m eim.continuity check` → mirar el mapa.

## 2026-11-11 · UI: el Mapa del sistema como tablero en vivo que termina en el bróker simulado
- **Hecho:** a pedido del usuario el encabezado del «Mapa del sistema» pierde el distintivo de modo (lo sigue diciendo la barra superior y el bróker simulado, justo debajo), el texto «indexador al día hace N s», los botones **Trazas y calidad**, **Tarjetas**, **▶ Ver la última vela** y **?** (recorrido guiado). Queda solo el mapa isométrico. Más en vivo: sondeo cada **5 s** (antes 10 s; = cadencia del indexador) y «Último evento hace N s» avanza cada segundo y se pone en rojo si pasan 3 min sin eventos. El detalle de una pieza ya no enlaza a la traza.
- **Flujo:** el panel «Operaciones sugeridas intradía» ya no existe, y el catálogo lo refleja: `paper.broker` declara ahora lo que de verdad usa en cada vela (`paper/generate.py`): opinión conjunta (`synthesis.thesis`), plan (`agent.plan`) y escenarios (`forecast.engine`), además de velas y propuestas. En el mapa aparecen las conexiones Análisis/Proyección/Plan → Ejecución (bróker simulado). `validation.setups_publisher` pasa a «Registro de oportunidades» y `setups_followup` a «Seguimiento de oportunidades» (solo constancia e historial; la API `/v2/setups` y la pestaña Historial no cambian).
- **Archivos:** `v2/eim/web/src/{obs_view,obs_detail}.ts`, `v2/eim/web/src/obs.css`, `v2/eim/observability/catalog/components_flow.py`.
- **Pruebas:** `tests/observability/test_catalog.py` verde salvo dos pruebas que ya fallaban en la sesión remota por falta de `duckdb`; `tsc` sin errores en los archivos tocados (sin dependencias instaladas). Pendiente: gate completo y verlo con datos en vivo en el equipo.
- **Abierto:** las nuevas aristas hacia `paper.broker` saldrán como «declarada y nunca vista» en Desvíos hasta que el bróker emita eventos con esos padres. **En curso:** nada.
- **Siguiente paso:** reiniciar la API (toma el catálogo nuevo) y recompilar la web (`cd v2/eim/web && npm run build`).
## 2026-11-11 · UI: río de decisión sin haces hacia la esfera ni pestañas de filtro
- **Hecho:** a pedido del usuario, en el **Río de decisión** de la mesa principal se quitaron los canales dinámicos (haces con pulsos de luz) que unían cada agente con la esfera central, y de la cabecera las pestañas de filtro por tipo (Todos/Dirección/Riesgo/Derivados/Carril propio/Contexto) y los contadores (compra/neutral/venta/«se contradicen»). Los nodos, su sesgo, confianza y etiquetas, la esfera, los % de subida/bajada y el satélite de arbitraje siguen igual; el río muestra siempre todos los agentes.
- **Archivos:** `v2/eim/web/src/river.ts`. `filterBar`/`loadFilter`/`saveFilter` de `agent_roles.ts` quedan sin uso en el río (no se borraron).
- **Pruebas:** `tsc --noEmit` sin errores nuevos (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.
## 2026-11-11 · UI: el Mapa del sistema se pliega y despliega
- **Hecho:** a pedido del usuario, el título «▾ Mapa del sistema» es un botón: al pulsarlo el mapa se pliega (queda solo el encabezado con «Último evento hace N s» y un resumen por estado en pastillas, p. ej. «✓ 40 · … 34») y al pulsarlo otra vez se despliega. La elección se recuerda entre visitas (`localStorage` `eim.obs.folded`). Plegado no se dibuja el diagrama isométrico; el sondeo sigue para que el resumen esté en vivo. Accesible con teclado (`aria-expanded`).
- **Archivos:** `v2/eim/web/src/obs_view.ts`, `v2/eim/web/src/obs.css`.
- **Pruebas:** `tsc --noEmit` sin errores en los archivos tocados (sin dependencias instaladas en la sesión remota). Sin cambios de Python.
- **Abierto:** nada. **En curso:** nada.
- **Siguiente paso:** recompilar la web (`cd v2/eim/web && npm run build`) en el equipo que sirve la interfaz.

## 2026-11-11 · Operación: el icono del escritorio se mantiene al día con main
- **Hecho:** a pedido del usuario, el acceso «EIM» del escritorio y el icono de la bandeja traen solos lo que se fusiona en `main` (p. ej. los PR de Claude). Nuevo `sincronizar_main.ps1`: solo fast-forward; no toca nada con cambios sin confirmar ni ramas con trabajo sin fusionar (pasa a `main` si la rama ya está fusionada); tras avanzar reinicia solo la API si cambió Python de `v2/eim/` (la relanza el vigilante), corre `npm install` si cambió `package-lock.json` y avisa si cambiaron dependencias de Python. `abrir_interfaz.ps1` lo corre antes de abrir (`-SinActualizar` lo salta); `icono_bandeja.ps1` cada 5 min (`-SyncMin`), con opción «Actualizar desde GitHub (main)» y aviso al actualizar o al no poder.
- **Archivos:** nuevo `v2/scripts/sincronizar_main.ps1`; `v2/scripts/{abrir_interfaz,icono_bandeja}.ps1`; `v2/docs/OPERACION.md`.
- **Pruebas:** sin PowerShell en la sesión remota: revisado a mano, sin ejecutar. Sin cambios de Python.
- **Abierto:** probarlo en el equipo (primera vez: `git pull` a mano y reiniciar el icono de la bandeja).
- **Siguiente paso:** ver el globo «EIM actualizado desde GitHub» tras el próximo PR fusionado.

## 2026-11-12 · T174: arreglo del gate (gancho «setups»)
- **Hecho:** el gate completo en el equipo (3 700 pruebas) dio **un solo fallo**, de T174: `tests/api/test_paper_api.py::test_hooks_are_registered_in_order_and_run_outside_the_cycle` fija que el gancho «setups» no tiene componente y que no figura en `ran` en cada pasada. Se vuelve a ese contrato: el gancho se registra sin componente y `tick()` late por su cuenta como `validation.setups_followup` (muestreado a 60 s).
- **Archivos:** `v2/eim/api/{setups,main}.py`.
- **Pruebas:** gate del equipo con salida guardada en `_gate_t174.txt` (fuera del repo): 1 fallo, el de arriba; resto verde. Falta repetirlo tras fusionar (lo hace `actualizar_t174.cmd`).
- **Siguiente paso:** fusionar y correr `actualizar_t174.cmd` (gate → build → reinicio).

## 2026-11-12 · Río de decisión: agentes como sistema solar, sin plataforma
- **Hecho:** a pedido del usuario se quita la plataforma de anillos bajo la esfera y los agentes dejan las columnas: ahora son planetas de un sistema solar alrededor de la esfera central: 5 órbitas a distinta distancia (205–470), cada una con su inclinación y desplazamiento vertical y con su trayectoria tenue dibujada; las cercanas giran más rápido (vuelta de 2,5 a 5,5 min) y cada planeta tiene su tamaño. Los de opinión más decidida (|sesgo| × confianza) van en las órbitas cercanas y los sin datos en las lejanas. En la mitad delantera pasan por delante de la esfera (SVG `rfront` sobre el canvas) y en la trasera por detrás. Fuera del agente solo queda su icono; nombre, sesgo, confianza y demás están dentro, en el detalle que abre al tocarlo. Con el puntero encima o con un detalle abierto la órbita se detiene (fácil de tocar); la fase persiste entre re-renderizados y respeta «reducir movimiento». El nombre aparece al pasar el puntero. El satélite de arbitraje queda fijo abajo a la izquierda con su texto también al pasar el puntero.
- **Archivos:** nuevo `v2/eim/web/src/river_orbit.ts`; `river.ts`, `river_holo.ts` (sin `platform`), `river_arb.ts`, `style.css`; `PLAN/UI_SPEC.md`.
- **Pruebas:** sin `node_modules` en la sesión remota: `tsc` de la cadena del río sin errores propios; verificado con capturas en Chrome sin interfaz (órbitas en movimiento, paso por delante/detrás de la esfera, pausa al pasar el puntero y con detalle abierto, detalle del agente, arbitraje).
- **Abierto:** `npm run build` en el equipo.
- **Siguiente paso:** ver el río en vivo y ajustar órbitas, velocidades o tamaños (`ORBITS` y `SIZES` en `river_orbit.ts`) si hace falta.
## 2026-11-12 · T174 desplegada; latido del vigilante
- **Hecho:** gate completo verde en el equipo (tras #290) y servicios reiniciados con `main @ f675298` (`reiniciar_t174.cmd`: build OK, puerto 8000 libre, `/v2/obs/queues` → 200). Mapa vivo: **86 piezas** → 52 al día, 14 en espera, 8 pausadas por configuración, 7 planeadas, 1 degradada (literature: reglas sin velas suficientes), 2 con «sin datos» de su propio agente (plan: sin plan por R:R; microstructure: sin datos de recolección en las velas recientes), 1 con error (alertas: «protección en estado inconsistente» de dos ideas de 15 m del bróker simulado) y **1 sin datos: el vigilante**, que solo emitía al reiniciar. Arreglo: `Watchdog._watch` late como `operation.watchdog` (muestreado a 60 s).
- **Archivos:** `v2/eim/operation/{watchdog,supervisor}.py`. La central de alertas (`operation.alerts`) tenía el mismo defecto (solo emitía al haber avisos): ahora late con el latido del supervisor (degradado si hay condiciones activas). Verificado en pantalla (Chrome del equipo): la vista Isométrico dibuja «◌ en espera» y «❚❚ pausa» por sala y la leyenda los explica.
- **Abierto:** BACKLOG — revisar la alerta de protección inconsistente del bróker simulado y por qué `agent.microstructure` no ve recolección reciente aunque `data.micro_collector` late.
- **Siguiente paso:** fusionar; el vigilante toma el cambio en el próximo reinicio del servicio.

## 2026-11-12 · Mapa del sistema (Isométrico): piso común, área común y avatares
- **Hecho:** a pedido del usuario, la vista Isométrico pasa a ser una planta de oficinas: todas las salas sobre un mismo piso gris claro (sin suelos de color por sala), con el nombre de cada área pintado en negro en su franja del frente («1. DATOS», «2. ANÁLISIS»…); puestos, muebles, plantas y tableros tomados de 5 ilustraciones SVG que aportó el usuario (`obs_iso_art.ts`, generado con `v2/scripts/iso_art/`); un criterio por sala (paredes pintadas, ventanales); el centro es un área común (salita, descanso, café, rincón verde) colocada solo en huecos que no pisan salas, pistas ni etiquetas; y dos avatares a los costados, SV y JP, cuya cabeza es la esfera «red de nodos» de la interfaz en azul y quieta. Análisis se corre a la izquierda para que se vea su pista hacia Proyección. Colores de estado algo más oscuros para leerse sobre el piso.
- **Archivos:** `v2/eim/web/src/obs_iso{,_props}.ts`, `obs_iso.css`; nuevos `obs_iso_art.ts`, `obs_iso_lounge.ts`, `obs_iso_avatar.ts`; `v2/scripts/iso_art/`.
- **Pruebas:** sin `node_modules` en la sesión remota: `tsc` de los archivos del mapa sin errores propios; verificado con capturas en Chrome sin interfaz con el catálogo real (86 piezas, estados de prueba). Sin cambios de Python.
- **Abierto:** `npm run build` en el equipo y ver el mapa en vivo.
- **Siguiente paso:** ajustar posiciones (`RING` en `obs_iso.ts`) o espacios del área común (`KINDS` en `obs_iso_lounge.ts`) si hace falta.

## 2026-11-16 · T174: el recolector de liquidaciones late en calma
- **Hecho:** en el mapa vivo `data.liq_collector` salía «sin datos» (último latido hace 18 h) mientras seguía guardando en `data/micro/liqs/` (carpeta de la hora en curso escrita al minuto). Causa: solo latía al conectar cada bolsa, y con las tres conexiones estables no volvía a latir; el mismo defecto que el vigilante (#292). Arreglo: `LiqCollector.alive` (la marca de vida de cada 30 s) late también, como mucho una vez por minuto y solo con alguna bolsa conectada; el catálogo pasa su cadencia de 3600 s a 60 s, así una caída se ve en 3 min y no en 3 h.
- **Archivos:** `v2/eim/data/collectors/liq_ws.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/tests/agents/liquidations/test_flow.py`.
- **Pruebas:** `test_marca_de_vida_late_en_el_mapa_sin_reconectar` (late con bolsas conectadas, no late sin ninguna); gate completo por la cola.
- **Abierto:** en `juanpablo-cpu` el supervisor (`eim.operation run`) y los recolectores corren desde el 10-nov 13:09, con código anterior a T174 (la API sí se reinició el 14-nov): el vigilante y este recolector siguen «sin datos» hasta «Parar» + «Arrancar servicio». Con la cadencia nueva, si solo se reinicia la API (p. ej. `sincronizar_main.ps1`) el recolector viejo seguirá «sin datos» igual que hoy.
- **Siguiente paso:** fusionar y reiniciar el servicio cuando convenga a la captura.

## 2026-11-16 · T78 cerrada: la captura HFT cumplió su ventana de 72 h
- **Hecho:** revisión de las tareas que esperaban tiempo de observación. T78 cumple §Aceptación desde el cierre de la hora 2026-11-14T07 UTC (72 h seguidas completas desde la 2026-11-11T08) y lo sostiene: `python -m eim.data.collectors.hft_ops --root data --window` da una ventana de 127 h (2026-11-11T00 → 2026-11-16T06), 126 completas (99,2 %), top-10 100 %, 0 huecos sin detectar, libro útil 99,921 %, `passed: true`; la única hora incompleta (2026-11-11T07) es del exchange. Últimas 72 h: 72/72, 863/863 verificaciones REST, 0 descartes, reinicios ni saltos de reloj. Disco: 1 099 MB/día ⇒ 33,0 GB a 30 d y 49,4 GB a 45 d (426 GB libres). Marcada ☑.
- **Cola:** el trabajo `20261116-013003-copia_externa-3478` llevaba desde las 02:53 UTC esperando 3,8 GB libres (reencolado por T149 mientras exportaba la experiencia, con la copia externa ya publicada) y no dejaba correr nada detrás. Cancelado con permiso del usuario; la experiencia de hoy se exporta en la copia de esta noche. Hallazgo: tras reencolarlo, su plazo de 2 h (`REQUEUE_WAIT_S`) no se cumplió (el ejecutor que lo reencoló murió con la tarea programada y el plazo vivía en su memoria) → BACKLOG T149 (5).
- **Archivos:** `PLAN/STATUS.md`, `PLAN/ESTADO_PROYECTO.md`, `PLAN/BACKLOG.md`, `PLAN/BITACORA.md`.
- **Pruebas:** gate por la cola verde (`20261116-074427-gate-t78-cierre-478c`, rc=0): `ruff` limpio, 3 686 pruebas pasadas y 8 omitidas; 9 pausas por RAM (la API llegó a 8,4 GB comprometidos desde las 07:41 UTC) y una repetición por `--retry-paused`.
- **Abierto:** T128 — la base de líderes sigue creciendo ~53 MB/día en las copias de cada noche (1 264 → 1 528 MB del 11 al 16-nov); su semana termina el 2026-11-17 02:29 UTC. Quedaban para después de T78: ◆ reiniciar los servicios con el código de parada sin elevar, ◆ el reloj adelantado ~835 ms (BACKLOG T138 (3)) y las 3 corridas de T116 con el equipo descargado.
- **Siguiente paso:** cerrar la semana de T128 y diagnosticar qué sigue creciendo; T31 cierra el 2026-11-27.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T176: lectura que sobrevive a la compactación
- **Hecho:** diagnosticado en vivo el atasco del bróker simulado (26 min sin ciclo, 07:44 → 08:10 UTC, API lenta con 0,5–2 GB libres) y el ciclo caído a las 08:04:40 por leer una parte de `micro_hft/trades` que la compactación acababa de sustituir; `read_micro` reintenta con la lista nueva solo en ese caso. Se recuperó solo, sin reiniciar nada.
- **Archivos:** `v2/eim/data/micro.py`, `v2/tests/data/test_micro_feed.py`, `PLAN/T176.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md`.
- **Pruebas:** 16 de microestructura y recolector en verde; gate completo por la cola.
- **Abierto:** BACKLOG T176 (1) la cola no mira al bróker; (2) avisar al usuario de la memoria de `NVIDIA Overlay`.
- **Siguiente paso:** fusionar; entra en el bróker con el próximo reinicio de la API.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T175: auditoría semanal y su herramienta corregida
- **Hecho:** auditoría del 2026-11-16 (n = 410, E[R] −0,110 R, IC −0,179…−0,042; bruto +0,016; costo 0,126 R; Δ desde el 11-nov: +160 operaciones, E[R] +0,021, PnL −878 USDT). Revisada con criterio de experto, la herramienta daba tres lecturas falsas y T175 las corrige: la variante t143 se comparaba sin emparejar (−0,032 → **+0,011 R/op** emparejada, 115 comunes); 4 estrategias iban a ◆ por perder en neto cuando ninguna de las 13 legibles se distingue del azar en bruto (Holm 1,00); y la palanca «15 m caro: vía auto» no comprobaba que la variante lo cerrara (no lo cierra: 0,157 R vividos frente a 0,129 en la sombra tomable).
- **Archivos:** `v2/eim/analytics/audit/{build,kpis,levers}.py`, `v2/tests/analytics/test_audit.py`, `.claude/skills/eim-auditoria/SKILL.md`, `v2/reports/audit/audit_2026-11-16.{md,json}`, `PLAN/T175.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md`.
- **Pruebas:** 14 de la auditoría en verde; gate completo por la cola.
- **◆ abiertas:** puerta de costo por perfil y marco en la variante (T175). Sin disparadores: funding de BTC 3,51 % frente al 4 %.
- **Siguiente paso:** fusionar; la próxima auditoría semanal ya usa la herramienta nueva.

## 2026-11-16 · sesión «Retroalimentación, calibración y ajustes» · T173 rescatada y cerrada
- **Hecho:** T173 estaba a medias desde el 2026-11-11 en `.claude/worktrees/t148-vigilante-conjunto-cb8831` (10 archivos sin confirmar, sin pruebas y con `attribute()` sin el parámetro que la ventana le pasaba). Se confirmó tal cual, se puso al día con `main` y se terminó: sin red no se relanza, lo que vive dentro de la API no se intenta levantar, un intento se juzga por su efecto, la captura que late sin datos avisa y el corte de red local cuenta como hora nuestra (`red_local`).
- **Medido con datos reales:** reparto de T78 74/23 → 76/21 en 393 horas; 2026-11-06T07, que constaba «sin causa confirmada», fue un corte de DNS de este equipo (07:55:03–07:58:23 UTC).
- **Visto en vivo esta madrugada (no es de T173, va a su tarea):** el bróker simulado estuvo 26 min sin latir dentro de la API (07:44 → 08:10 UTC) con la API viva pero lenta por falta de RAM, y un ciclo falló con `IOException` al abrir una parte de `micro_hft/trades` que la compactación acababa de borrar. El vigilante gastó el intento 1 de 4 sin efecto (`rc=0`), que es exactamente lo que T173 corrige.
- **Archivos:** `v2/eim/operation/fleet_{watch,cause,state,cli,alert}.py`, `v2/eim/data/collectors/hft_{attrib,ops,window}.py`, `v2/tests/operation/test_fleet_{cause,watch}.py`, `v2/docs/RUNBOOK.md` §18.1, `PLAN/T173.md`, `PLAN/STATUS.md`.
- **Pruebas:** 77 de los módulos tocados en verde; gate completo por la cola.
- **Siguiente paso:** fusionar (se despliega sola: la tarea del vigilante corre el código de la carpeta principal cada 5 min).

## 2026-11-16 · T169 cerrada: examen físico de la cantera (sin rendimiento)
- **Hecho:**
  - El plan de muestreo y costo quedó declarado en `PLAN/T169.md` antes de correr: 4 h en toda la historia, 1 h en 16 bloques de 28 días y 15 m en 14 días de esos bloques, con las seis celdas de régimen representadas.
  - La generación de `nat` se hizo sobre una copia del banco (`v2/backups/t169_examen/banco`), por la cola, con un proceso y de forma reanudable: 40 132 contextos en 3,5 h de cálculo, 4 pausas por RAM, sin reencolar y con un pico de 135 MB.
  - Resultado: de 32 prospectos con historia, **16 descartados** por razones mecánicas y **16 siguen**, 4 de ellos sin opción a primer equipo. 19 cambian de banda por su tenencia.
  - Hallazgos para T170, detallados en `PLAN/notas/T169_examen_fisico.md`:
    - 4 reglas no pueden cumplirse por cómo emite su agente: las dos de Elliott (etiqueta posicional), `estructura_ruptura` (convicción 47–50 frente a un mínimo de 60) y `tec_acuerdo_marcos` (no existe un marco de 1 d a 1 h).
    - `regimen_tramo_estable` es gemelo de `regimen_tramo`.
    - 5 descartes dependen de la reasignación de banda: `atr_ladder` en 1 h da scalping y `rule_flip` en 4 h no da semanal.
- **Archivos:**
  - `v2/eim/nursery/exam/{plan,gen,physical,verdict,checks,report}.py` y `v2/scripts/t169_examen.py`.
  - `v2/tests/nursery/test_exam_*.py`.
  - `v2/reports/t169_examen_fisico.{md,json}`.
  - `PLAN/T169.md`, `PLAN/notas/T169_examen_fisico.md`, `PLAN/STATUS.md`, `PLAN/BACKLOG.md`, `PLAN/ESTADO_PROYECTO.md`.
- **Pruebas:**
  - Comprobaciones: identidad del subconjunto de agentes 9/9 y no anticipación 0 diferencias en 18 cortes (162 contextos).
  - Una prueba falla si el informe muestra R neto, acierto o PF, y otra si el código del examen lee resultados del motor.
  - Gate por la cola (`20261116-192326-gate-t169-dbee`, rc=0, 1 236 s, sin pausas): `ruff` limpio, 3 765 pruebas pasadas y 8 omitidas, tras fusionar `origin/main`.
- **Abierto:** BACKLOG T169 (1)–(5): rediseñar o retirar las 4 reglas imposibles y el gemelo, decidir las bandas, acelerar la generación si se amplía la muestra, y darle historia a `deriv_funding_contrario` con un modo que funcione solo con funding.
- **Siguiente paso:** ◆ T170, pre-registro `cantera_v1`, con las decisiones de la nota de T169.

## 2026-11-16 · T170: pre-registro `cantera_v1` aprobado y escalafón de la cantera
- **Hecho:**
  - ◆ del usuario, en una sola pregunta:
    - se rediseñan `estructura_ruptura` (sin filtro de convicción) y `tec_acuerdo_marcos` (1 h y 4 h);
    - las dos de Elliott, de baja;
    - los gemelos de `regime` cuentan como dos;
    - manda la banda medida;
    - familia propia con m = los que entran + 7.
  - Re-examen de las dos rediseñadas con la ficha de T169 y los contextos guardados (10 s por la cola): las dos siguen (`v2/reports/t170_reexamen.md`).
  - Calibración por la cola (3,8 min, `v2/reports/t170_calibracion.json`):
    - topes de drawdown de 13–21 %;
    - 0,011 promesas falsas esperadas bajo la nula global, P(≥ 1) = 1,0 %;
    - potencia con +0,25 R: 60 % a 250 operaciones y 90 % a 400.
  - Pre-registro completo aprobado por el usuario y confirmado en el commit `a9cefd6`, antes de cualquier operación: entran 29, caen 14, m = 36 y techo 50.
- **Archivos:**
  - `v2/eim/validation/prereg/prereg_cantera_v1.json` (huella en `v2/eim/nursery/prereg.py`).
  - `v2/eim/nursery/{ladder,ladder_rules,ladder_stats,ladder_final,ladder_io,evalue,themes,calibrate}.py`.
  - La cantera solo corre los 29 con su huella (`desk.py`, `api/paper_variant.py`), y el alta queda en `nursery_prereg` (`store.py`).
  - Reglas y expedientes de `structure` y `technical`.
  - `v2/scripts/t170_{prereg,prereg_text,reexamen}.py`.
  - `PLAN/notas/T170_cantera_v1.md`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md` y `PLAN/BACKLOG.md`.
- **Pruebas:**
  - `v2/tests/nursery/test_{ladder,ladder_final,ladder_desk,prereg_cantera}.py`.
  - Control al azar en 1 000 semillas: llega a promesa el 2,8 %, por debajo del α = 0,10.
  - Consistencia, ventaja grande, hermano simple, una baja que sigue contando, no anticipación, inactividad sin los días de puerta cerrada, drawdown, StepM e inmutabilidad.
  - Gate completo por la cola.
- **Abierto:** BACKLOG T170 (1)–(5): Elliott 2.0, la huella que no firma los ayudantes de una regla, congelar en el panel las cuentas dadas de baja, el anexo de reentradas y el estado de los descartados en los expedientes.
- **En pausa:** la sesión de T169 avisó de que el usuario quiere que prospectos nuevos (T177) reemplacen a los descartados y entren en v1. PR #301 pasa a borrador, no se fusiona ni se enciende, y la familia queda como parámetro del constructor. Quedan 14 descartados, porque las dos rediseñadas entran. Hay que decidir si son 14 o 16 reemplazos.
- **Siguiente paso:** con la lista de T177, rehacer la calibración por la cola, volver a fijar la huella, pasar el gate, pedir la aprobación de la lista final y luego fusionar, encender `EIM_NURSERY=1` y anotar el alta.
## 2026-11-17 · T177 cerrada: 50 obras nuevas y 16 reemplazos de los descartados de T169
- **Hecho:**
  - Protocolo fijado antes de buscar (`PLAN/T177.md`).
  - 50 obras nuevas en la biblioteca digital, sin repetir las 115 de T151. Las 165 pasan `verify` y se leyó el resumen de cada una. 21 de las 50 objetan o condicionan su idea.
  - 16 reemplazos formulados con lo aprendido en T169: la banda medida, que la regla pueda cumplirse, que el filtro filtre, el costo en 15 m, parámetros de canon, el hermano simple y variables que el agente ya calcula.
  - `regime` excluido: la sonda por la cola dio 1,1, 4,6 y 5,3 pasos a tendencia al mes en 4 h, 1 h y 15 m.
    - Plaza base → `elliott`, el agente con más respaldo bibliográfico entre los que tienen hueco.
    - Segunda plaza → `bots_contrario` (◆ del usuario).
  - Duplicados con T170 (`estructura_ruptura` y `tec_acuerdo_marcos`): el usuario eligió las versiones de T177, y T170 revirtió las suyas.
  - Examen físico con el código y los umbrales de T169, por la cola, sobre la copia del banco: 14 de 15 siguen.
    - `elliott_tendencia_dow` cae con 4,7 al mes y su plaza va a la reserva.
    - Comprobaciones limpias: no anticipación 0/108, identidad 6/6, sin gemelos.
- **Archivos:**
  - `v2/eim/library/digital/{seed,catalog,cards}.json`.
  - `v2/eim/nursery/rules/*.py` (reglas nuevas, sin tocar las de los supervivientes) y `v2/eim/nursery/dossiers/*.json` (los descartados en `discarded` con su huella).
  - `v2/scripts/t177_examen.py` y `t169_examen.py` (`--task`, `--notes` y salto de los marcos sin agentes).
  - `v2/reports/t177_examen_fisico.{md,json}`.
  - `PLAN/notas/T177_bibliografia_prospectos.md`.
- **Pruebas:** `v2/tests/nursery/test_rules_t177.py`; `test_catalog_data` admite 165 obras. Gate completo por la cola.
- **Abierto:** BACKLOG T177 (1)–(5). Lo principal: la banda semanal no se alcanza con las plantillas vigentes, y `regime` 2.0.
- **Siguiente paso:** T170 trae esta rama, recalibra por la cola con la familia de 42, rehace el pre-registro con el informe y los temas de T177, y pide la aprobación del usuario antes de encender.

## 2026-11-17 · T170: pre-registro `cantera_v1` reconstruido con la familia final de T177
- **Hecho:**
  - El usuario eligió las versiones de T177 frente a los rediseños en su sitio, y se revirtieron (`a6f187e`).
  - Se trajo `claude/t177-reemplazos` (`f3e3bdf`, merge `d099d7c`).
  - El constructor lee los descartes de los expedientes (clave `discarded`) y el examen y los temas de T177.
  - Se recalibró por la cola con los 42 y 8 plazas de reserva: topes de drawdown de 9,6–20,9 %, y 0,0068 promesas falsas esperadas, P(≥ 1) = 0,7 %.
  - El pre-registro quedó en `40a60b7`: 42 entran, 17 descartes, m = 50 y `not_before` 2026-11-17T02:00Z.
- **Pruebas:** las del pre-registro, el escalafón, los expedientes y las reglas de T177 pasan. 9 pruebas de T168/T169 aún esperan 43 prospectos y a `regime`, y fallan igual en la rama de T177: se lo dije a esa sesión para que las corrija allí.
- **Siguiente paso:** traer el arreglo de esas pruebas, pasar el gate completo por la cola, pedir la aprobación de la lista final de 42 y, con ella, fusionar, encender `EIM_NURSERY=1` y anotar el alta.

## 2026-11-17 · T170 cerrada: la cantera opera hacia adelante
- **Hecho:**
  - El usuario aprobó la lista final de 42 y dio permiso para fusionar y encender esta noche.
  - A petición suya, para liberar RAM durante los gates, de 02:39 a 03:24 UTC el servicio de líderes estuvo parado y la tarea «EIM - vigilante del conjunto», deshabilitada. La captura HFT y la de liquidaciones siguieron.
  - Gate final por la cola (`gate-t170-final-56e7`): rc 0, 1 296 s y sin pausas. El de T177 (`gate-t177-8a85`) salió también rc 0.
  - PR #301 fusionado (`c135f52`), que lleva dentro T177: GitHub da #302 por fusionado.
  - La carpeta principal se trajo con `sincronizar_main.ps1 -SinReiniciar` y se fijó `EIM_NURSERY=1` como variable de usuario.
  - Reinicio sin `-Todo`: parada a las 03:24:15 y `servicio_continuo.ps1 -ConWeb` a las 03:24:37 UTC; líderes volvió con él. La tarea del vigilante se habilitó a las 03:25:46.
  - **Alta de `cantera_v1`: 2026-11-17 03:25:17 UTC** (`nursery_prereg` en `data/paper_cantera.duckdb`).
  - `GET /v2/nursery`: activada, sin bloqueo, huella `eef151926036`, m = 50, 42 en guardería y 17 controles.
  - `GET /v2/paper` dio 503 durante el primer ciclo y 200 desde las 03:27:09. Quedaban 3,6 GB libres.
- **Revisiones del escalafón:** días 30, 61, 91, 121, 152 y 182 desde el alta. La primera es el 2026-12-17; la fecha límite, el 2027-05-18.
- **Siguiente paso:** T171 (panel «Cantera»). T172, el informe mensual, tras la primera revisión.

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T128 cerrada, T178 abierta
- **Hecho:** leída la semana de medición de la base de líderes con los manifiestos de las copias diarias (filas por tabla y copia en caliente, sin espacio libre). La poda de los rechazados bajó el crecimiento de ≈ +90 a ≈ +53 MB/día (1 264 → 1 582 MB de datos del 11 al 17-nov), pero la base sigue creciendo en línea recta. Lo que crece: `leader_recon` (+41 300 filas/día, comprobaciones rutinarias, todas correctas), detalle de aprobados y `watch` (`leader_follow` +38 600, `leader_fills` +29 400) y fotos de posiciones (+10 600). ◆ del usuario: cerrar T128 con ese criterio cumplido en parte y abrir T178 para lo que falta.
- **Archivos:** `PLAN/STATUS.md`, `PLAN/T178.md`, `PLAN/00_MASTER.md`, `PLAN/ESTADO_PROYECTO.md`, `.claude/skills/eim-auditoria/SKILL.md` (hito de T128).
- **Pruebas:** las del plan y la documentación (`tests/plan`, `tests/docs`, `tests/repo`, `tests/architecture`); sin cambios de código.
- **Siguiente paso:** T178 (retención de reconciliaciones correctas y fotos de posiciones; ◆ sobre el detalle de aprobados).

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T179: puerta de costo por perfil y marco
- **Hecho:** ◆ de T175 aprobada por el usuario. Al medir, la sombra resultó subestimar lo que paga el libro en 15 m (agresivo 0,132 frente a 0,185 R; moderado 0,106 frente a 0,136): emparejadas idea a idea, mismo stop y misma entrada, pero el libro sale por la escalera como tomador y con más deslizamiento. La puerta de la variante ahora juzga cada perfil con la sombra que él aceptaría calibrada con su libro, y cerrar solo bloquea posiciones nuevas (tramos guardados en disco). Hoy cerraría solo agresivo@15m. Comprobado de paso que la cantera no frena al bróker: mediana del latido 34 s frente a 33 s antes, p90 59 frente a 61.
- **Archivos:** `v2/eim/paper/{tf_calib,tf_gate_profile,desk_gate}.py` (nuevos), `desk.py`, `params.py`, `t143_config.py`, `variant.py`; `v2/tests/paper/test_tf_gate_profile.py`, `test_variant.py`; `PLAN/T179.md`, `STATUS.md`, `00_MASTER.md`.
- **Pruebas:** `tests/paper` entero en verde; gate completo por la cola.
- **Siguiente paso:** fusionar y reiniciar la API cuando el usuario lo autorice (aloja T31); al cerrar T31, leer el efecto en la comparación emparejada.

## 2026-11-17 · sesión «Retroalimentación, calibración y ajustes» · T180: pre-registro del carry de BTC
- **Hecho:** ◆ del usuario («dejarlo listo»). Medido con el banco de T131 y velas diarias públicas de spot: P&L diario del carry +1,95 pb (σ 3,07, autocorrelación +0,36); bloques de 30 días +59,2 pb (σ 53,9). Aritmética de costos: a VIP 0 y 3× el carry solo bate el 4 % sobre el capital con funding ≥ 6,6 % anual, así que el disparador del 4 % avisa pero no garantiza. Regla, unidad, criterios y potencia congelados en `PLAN/T180.md`; la auditoría remite allí cuando salte. Funding 12 m 3,49 % y subiendo (3 m 6,02 %).
- **Archivos:** `PLAN/T180.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`, `PLAN/BACKLOG.md` (T145 (3)), `v2/eim/analytics/audit/levers.py` (texto de la acción).
- **Pruebas:** `tests/analytics/test_audit.py`.
- **Siguiente paso:** cuando salte el disparador, ◆ del usuario para arrancar la medición hacia adelante en papel.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · T181 (universo de perpetuos) y pre-registro de T164
- **Hecho:** abierta la vía multiactivo transversal solo de análisis (◆ del usuario, 2026-11-17). T181 descarga despacio el funding y las velas diarias de los 659 perpetuos USDT (`eim/data/perp_universe.py`, 3 s entre llamadas por el límite de funding compartido con el bróker). El pre-registro de T164 quedó congelado antes de mirar ningún retorno, con familia propia (◆ del usuario). Su puerta de potencia, aplicada antes de calcular nada: con la regla de la casa (Sharpe = mitad del publicado), carry y momentum por separado piden 9,7 y 10,4 años frente a ≈ 5,8 de historia, así que no se miden; la combinada cabría en 5,1 años (◆ abierta).
- **Archivos:** `v2/eim/data/perp_universe.py`, `v2/tests/data/test_perp_universe.py`, `PLAN/T181.md`, `PLAN/notas/T164_preregistro.md`, `PLAN/T164.md`, `PLAN/STATUS.md`, `PLAN/00_MASTER.md`.
- **Pruebas:** `tests/data/test_perp_universe.py` (4, sin red).
- **En curso:** la descarga de T181 (≈ 2,6 h).
- **Siguiente paso:** ◆ sobre la combinada; con el universo bajado, la historia disponible por la regla de §1 (sin retornos).


## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · traspaso a otra cuenta en la portátil de Santivego
- **Hecho:** a pedido del usuario, todo queda listo para que otra cuenta siga desde `LAPTOP-I6PF9OVP`: ramas subidas (ninguna con commits solo locales), PR #305 abierto con la integración del día y §0 de `ESTADO_PROYECTO.md` reescrito como punto de entrada (git, ◆ de la sesión, lo que queda en orden, cómo medir T164 y cómo correr el gate en trozos, lo que vive solo en `juanpablo-cpu`).
- **Abierto:** el gate en trozos del #305, la descarga de T181 y la medición única de T164.
- **Siguiente paso:** el de §0, punto 1.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · T164 medida: NO PASA
- **Hecho:** T181 bajó la historia completa (659 perpetuos, 2,70 M liquidaciones de funding, 641 828 velas diarias, 1 error). La medición de T164 corrió una vez con el pre-registro congelado. La puerta de potencia pasó (5,69 años evaluables frente a 5,1) y la combinada **no pasa** (t Newey-West 0,81, p 0,21), neutral al mercado. Informativo: carry solo Sharpe +0,77, momentum +0,24. El informe se regeneró una vez para corregir la beta, que mezclaba unidades; la prueba y el resultado no cambiaron (declarado en el informe).
- **Archivos:** `v2/reports/t164_transversal.{md,json}`, `v2/eim/analytics/transversal{,_report}.py` (beta en retorno), `PLAN/STATUS.md` (T164 y T181 ☑), `PLAN/BACKLOG.md` (T164).
- **Lectura:** con estas reglas y esta historia no hay ventaja transversal demostrada. La pista del carry solo necesita otro pre-registro hacia adelante y los retirados recuperados.


## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · atasco por memoria y primera prueba real de T173
- **Hecho:** con 340–420 MB libres (API 2,4–3,3 GB, sesiones de Claude 2,5 GB, Chrome 1 GB), el ciclo de operación dejó de latir de 03:38 a 03:54 UTC y el bróker de T31 apenas completó un ciclo entre 03:45 y 04:27. El vigilante del conjunto con T173 hizo lo previsto: con la API caída lanzó un intento (03:49, «recuperado» a las 03:54) y, con la API viva y el bróker parado, registró `conjunto_dentro_de_otro` (03:59), sin gastar intentos y con el aviso crítico del remedio. El vigilante propio de la API la relanzó a las 04:08:29 (`proceso_reiniciado`, 909 s sin latido) y el bróker volvió a las 04:27. El usuario autorizó reiniciar la API si seguía parada; no hizo falta. Para no sumar carga se cancelaron los trozos 2–5 del gate del #305 (el 1 pasó).
- **Lección para la cuenta siguiente:** en `juanpablo-cpu` el gate solo cabe con margen de RAM; si no lo hay, correrlo en la portátil (ESTADO §0, punto 2).

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · apagado del equipo, copia completa y gate verde del #305
- **Hecho:** el equipo se apagó de forma ordenada a las 07:15 UTC (evento 1074, desde el menú de inicio) y arrancó a las 12:50: ≈ 5,6 h sin servicios. El vigilante levantó el conjunto y el bróker de T31 volvió a las 13:07. La copia diaria del 18-nov salió sin `leaders.duckdb` (el servicio de líderes no atendió la instantánea con 340 MB libres), así que, con permiso del usuario, se hizo una completa por la cola: `eim_20261118-130754`, íntegra y verificada (6 957 159 filas de líderes, 3 185 MB, ciclo retenido 8 s). Con el margen del arranque pasaron los trozos 2–5 del gate del #305: ruff limpio y 3 821 pasadas, 8 omitidas, 0 fallos.
- **Siguiente paso:** con el sí del usuario, fusionar el #305, traer `main` a la carpeta principal y reiniciar la API para que entre T179.

## 2026-11-18 · sesión «Retroalimentación, calibración y ajustes» · #305 fusionado, API reiniciada y corrección de T179
- **Hecho:** con el sí del usuario se fusionó el #305 (`0a73a48`) y se reinició la API a las 13:45:44 UTC (hija de uvicorn detenida, el vigilante la relanzó en 30 s y el bróker volvió en otros 30). T179 se desplegó y cerró agresivo@15m, como se esperaba, y también agresivo@4h, que no se esperaba: el factor en cociente de 4 h salió ×2,12 porque el funding cobrado abarata la gemela. La calibración pasa a ser aditiva (libro − gemela); con los datos del momento cierra solo agresivo@15m (0,173 R).
- **Archivos:** `v2/eim/paper/{tf_calib,tf_gate_profile,desk_gate}.py`, `v2/tests/paper/test_tf_gate_profile.py`, `PLAN/T179.md`, `PLAN/STATUS.md`.
- **Pruebas:** las de la puerta y la variante en verde; gate completo por la cola.
- **Siguiente paso:** con el sí del usuario, fusionar y reiniciar la API otra vez.


## 2026-11-18 · sesión «Mapa a todo el ancho» · arreglo de UI del Mapa del sistema
- **Hecho:** en la vista «Isométrico» el mapa vuelve a ocupar todo el ancho. El plegado del título (commit `8d1d7cb`) metió `.obs-body` dentro de `.obs-fold-body` y los selectores `[data-view="iso"] > .obs-body` dejaron de aplicar: reaparecía la columna lateral de 340 px vacía. Selectores pasados a descendiente y quitado el tope de alto del SVG (`max-height: calc(100vh - 110px)`), que lo dejaba centrado con bandas a los lados; ahora llena el ancho y, en pantallas bajas, se baja con la rueda.
- **Archivos:** `v2/eim/web/src/obs_iso.css`.
- **Pruebas:** solo CSS; comprobado con captura en Chrome sin interfaz sobre la estructura de `obs_view.ts` (sin `node_modules` en la sesión en la nube, falta mirarlo en el panel real).
- **Siguiente paso:** fusionar con el sí del usuario y recargar el panel.

## 2026-11-18 · sesión «Retomar lo que quedó en proceso» · comprobación en vivo de T179 y de la fluidez (#308)
- **Contexto:** la sesión «Retroalimentación…» se quedó sin cuota a las 14:13 UTC con el último trozo del gate de la corrección de T179 corriendo. Después se fusionaron el #307 (corrección aditiva) a las 14:37 y el #308 (fluidez de la interfaz) a las 14:57, y se reinició la API a las 14:38, pero nada de eso se comprobó ni se anotó.
- **Hecho:** comprobada en vivo la calibración **aditiva** de T179 sobre la variante t143 (`GET /v2/paper/variant/t143`, `cost.by_profile`): el único marco cerrado es **agresivo@15m** (0,173 R = sombra 0,130 + corrección 0,042, frente a 0,15), y **agresivo@4h vuelve a estar admitido** (0,105 R); `data/paper/tf_gate_t143.json` registra la reapertura de 4 h a las 14:30 UTC. Los otros ocho pares perfil×marco siguen admitidos. Era justo el error que la corrección venía a arreglar (el factor en cociente cerraba 4 h por el funding cobrado).
- **Fluidez (#308), comprobada en el panel real** (Vite 5173, que la sesión en la nube no pudo ver): el panel carga, el Río de decisión dibuja la esfera y las 14 esferas de agentes, y el Mapa del sistema en «Isométrico» ocupa todo el ancho (1 345 px de 1 400). En la página ya **no queda ningún `filter` en SVG ni ningún `backdrop-filter`** en paneles y barra superior, que es lo que el PR decía haber quitado. Los cuadros por segundo **no se pueden dar por buenos**: el panel del navegador estaba oculto (el navegador frena la animación) y el equipo iba cargado.
- **Visto de paso (no es del #308):** con la API en 3,2 GB y 2,4 GB libres, `GET /v2/snapshot` con `n=500` **no contesta en 60 s** y con `n=120` tarda 9 s; el panel tarda ~30 s en poblarse. Es la presión de memoria de siempre (T123/T141), no una regresión de la interfaz.
- **Archivos:** solo documentación (`PLAN/BITACORA.md`, `PLAN/ESTADO_PROYECTO.md`).
- **Abierto:** T178 (base de líderes) sigue sin empezar; el panel va lento mientras la API siga en 3 GB.
- **Siguiente paso:** T178, o lo que el usuario prefiera.

## 2026-11-18 · sesión «Lo vivo manda» · T182: fuera el botón de backtest del bróker simulado
- **Hecho:** a pedido del usuario (el objetivo es que cada operación real alimente las siguientes, sin depender de un botón), fuera el botón «Reconstruir historial (backtest)», sus dos selectores y las rutas `POST /v2/paper/backtest(/stop)`. Detrás de `ExecParams.live_first` (apagado hasta cerrar T31): puesta al día automática de huecos (`service.catch_up`), libros solo con lo vivo (`live_books.py`) y lo reconstruido como opinión inicial acotada a 8 operaciones que se diluye con cada cierre vivo (`prior.py`). Diagnóstico: el 95 % de lo que aprendían los perfiles era reconstruido.
- **Archivos:** `v2/eim/paper/{prior,live_books}.py` (nuevos), `v2/eim/paper/{service,desk,book,ladder_book,feedback,summary,insights,params,__main__}.py`, `v2/eim/api/{paper,main}.py`, `v2/eim/web/src/paper_{template,view,head,fmt,types}.ts`, `paper.css`, `v2/tests/paper/{test_live_first,test_catchup}.py`, `v2/tests/api/test_paper_api.py`, `v2/docs/OPERACION.md`, `PLAN/{T182,T31,STATUS,UI_SPEC}.md`.
- **Pruebas:** `ruff check eim tests` limpio; 17 pruebas nuevas en verde (la 18.ª, de la API, necesita `fastapi`); `tests/paper`, `nursery`, `validation` y `analytics` sin fallos nuevos (en la nube faltan `duckdb`, `fastapi`, `httpx` y `arch`: los fallos que quedan son los mismos que antes del cambio). `tsc` sin errores nuevos (faltan `node_modules`).
- **Abierto:** gate completo y `npm run build` en el equipo; encender `live_first` al cerrar T31 (o antes, si el usuario lo decide) y esperar el aviso único de la conciliación y del diario de la protección (`PLAN/T182.md`).
- **Siguiente paso:** fusionar con el sí del usuario, `npm run build` y reiniciar la API.

## 2026-11-18 · sesión «Lo vivo manda» (2) · #311 fusionado y encendido automático al cerrar T31
- **Hecho:** con el sí del usuario se fusionó #311 en `main` (botón de backtest fuera). Pidió que lo demás quede en el cerebro interno, automático y sin tocar T31: «lo vivo manda» ya no espera a que alguien cambie el código; `ExecParams.live_first_on(ahora)` con `live_first_from_ms`, que la API fija al cierre de T31 (**2026-11-28 00:00 UTC**, `EIM_PAPER_LIVE_FIRST_FROM`; `off` lo apaga, otra fecha lo mueve). Hasta entonces T31 sigue intacta.
- **Archivos:** `v2/eim/paper/{params,desk,service,live_books}.py`, `v2/eim/api/{config,main}.py`, `v2/tests/paper/test_live_first.py`, `v2/tests/api/test_paper_live_first_config.py`, `v2/docs/OPERACION.md`, `PLAN/{T182,T31,STATUS,BACKLOG}.md`.
- **Pruebas:** ruff limpio; 18 pruebas de T182 en verde aquí (+1 de configuración con un sustituto de `fastapi`); mismos fallos de entorno que antes en `tests/{paper,nursery,validation,analytics,literature,operation}`.
- **Abierto:** en cada equipo, traer `main`, `npm run build` y reiniciar la API una vez (carga el código nuevo; el encendido del 28 ya no necesita reinicio). Si T31 se alarga, mover `EIM_PAPER_LIVE_FIRST_FROM` antes del 28.
- **Siguiente paso:** el 28 de noviembre, comprobar en el panel que la cabecera dice «reconstruidas, solo como opinión inicial del aprendizaje» y revisar el aviso único de la conciliación.


## 2026-11-18 · sesión «El cerebro integrado» (T183–T185) · las pestañas por pilar
- **Hecho:** a pedido del usuario se clasificaron las 17 pestañas inferiores por su conexión con el mapa del sistema y se aprobaron «los 7 pasos» con el enfoque de los pilares (control, proyección, validación, retroalimentación, mejora continua, automatización). **T183:** el multi-activo entra al cerebro como agente informante `intermarket` 0.1.0 (oro, S&P 500, Nasdaq y la cripto en diario: impulso de 20 sesiones, tendencia sobre la media de 50 y correlación de 60), con datos sincronizados por el ciclo cada 6 h por activo (`eim/data/intermarket.py`) y `MarketSnapshot.intermarket`; peso 0 y nunca `degraded`, así que la síntesis v1, el riesgo y T31 no cambian. **T184:** vigía de calibración como gancho del bróker (cada 6 h, reglas declaradas, historial en `data/calibration/watch.jsonl`, latido en el mapa, ámbar con alerta sostenida) que repite en sombra M1/M2 de T160 con Holm; no enciende ninguna recalibración (T160 las rechazó). **T185:** VWAP, liquidaciones, estacionalidad y multi-activo son ahora la lupa de su esfera; salen Backtest/VRM (pestaña y `/v2/more/backtest`) e Historial de sugerencias de la barra; las conectadas llevan su pilar y las documentales van tras «Documental».
- **Archivos:** `v2/eim/agents/intermarket/`, `v2/eim/data/{intermarket,snapshot}.py`, `v2/eim/core/market.py`, `v2/eim/operation/cycle.py`, `v2/eim/synthesis/params.py`, `v2/eim/agents/registry.py`, `v2/eim/forecast/calib_watch.py`, `v2/eim/api/{calib_watch,calibration,main,more}.py`, `v2/eim/observability/{hooks,switches}.py` y catálogo, `v2/eim/web/{index.html,src/*}`, `v2/docs/OPERACION.md` (`EIM_INTERMARKET`), fichas `PLAN/T183.md`–`T185.md`, fase 28 en `00_MASTER.md`, `UI_SPEC.md`, `ESTADO_PROYECTO.md` §4.
- **Pruebas:** nuevas `tests/agents/intermarket/test_intermarket.py`, `tests/data/test_intermarket_store.py`, `tests/forecast/test_calib_watch.py`, `tests/api/test_calib_watch.py`; ajustadas `test_more.py` (backtest → 404), `test_t174_map.py` (interruptor encendido por defecto), `conftest.py` y `test_suite_env.py` (`EIM_INTERMARKET=0` en la suite). Gate completo y `npm run build` por `aplicar_cerebro_integrado.cmd` en el equipo del usuario.
- **Abierto:** el intermercado y el vigía empiezan al reiniciar la API (`reiniciar_t174.cmd`). Medir el aporte marginal del intermercado con ≥ 3 meses de reportes; una recalibración solo con pre-registro nuevo y tras T31 (BACKLOG T183/T184).
- **Siguiente paso:** reiniciar la API cuando convenga y comprobar en el mapa `data.intermarket`, `agent.intermarket` y `forecast.calibration` latiendo.

- **Corrección (2026-11-18, mismo día):** el primer gate dio 3 fallos. Dos eran del agente nuevo: 	ests/agents/test_runner.py no lo tenía entre los que dicen «sin datos» con el CSV de prueba, y la cantera (T167) exige un expediente por agente (eim/nursery/dossiers/intermarket.json, «excluido» hasta medir su aporte). El tercero, 	est_ladder_final, ya fallaba antes en esta portátil porque al entorno le faltaba rch==8.0.0 (extra stats de T161): se instaló en el .venv.
## 2026-11-18 · T190–T193 · El acierto de la entrada (Claude, PC de Santivego)

**Pedido del usuario:** «lo que de verdad movería la rentabilidad es acertar la dirección en las
entradas»; balance del cerebro y, sin una pieza que apunte a eso, ejecutar el plan de acción.

**Balance.** El cerebro ya midió la dirección una vez y la cerró (T27, T137, T139 P1, T150: 46,1 %;
decisión D de T145). Lo que faltaba era el control continuo: ningún componente calificaba, sin parar
y por informante, si lo que cada agente dice en vivo acierta la dirección.

**Hecho (solo mide; no toca síntesis, bróker ni T31):**
- Pre-registro `direccion_v1` congelado antes de mirar: `PLAN/notas/T190_preregistro.md` y
  `v2/eim/direction/params.py`. Familia propia declarada; la nula es la de P1.
- T190 `eim/direction/{board,score,stats}.py`: boleta por informante (lo guardado en
  `reports.duckdb` contra las velas), horizontes 1/4/12 velas, sin solape, Wilson, Holm, veredicto.
- T191 `eim/direction/watch.py` + `eim/api/direction_watch.py`: vigía cada 6 h, historial en
  `data/direction/watch.jsonl`, pieza `validation.direction` en el mapa, `GET /v2/direction/watch`.
- T192/T193 `eim/direction/shadow.py`: sombras walk-forward de abstención y de pesos por acierto,
  comparadas con la síntesis v1 (McNemar, Holm, puerta sostenida).

**Siguiente:** primera lectura formal el 2026-11-28 (cierre de T31). Bloque en la interfaz pendiente.
## 2026-11-18 · sesión «Retomar lo que quedó en proceso» · T178: dónde crece la base de líderes y qué se retiene
- **Hecho:** medido sobre la copia completa de las 13:07 UTC (nunca sobre la base viva), el diagnóstico de la ficha cambia: la **poda de T128 está al día** (de 2,67 M ejecuciones de rechazados solo 2 371 tienen más de 7 días; `leader_fills` y `leader_follow` están en régimen) y los **+53 MB/día son casi enteros las fotos de posiciones**: ≈ 6,5 KB cada una en disco × 10 600/día ≈ 52 MB/día, frente a 0,4 MB/día de las 41 300 reconciliaciones diarias (9,6 B por fila). Además, **el 66 % de las fotos de más de 7 días son cambios de forma de verdad** (102 771 de 155 698), así que deduplicar apenas tiene qué quitar.
- **Entregado** (`eim/data/leader_retention.py`): reconciliaciones con más de 7 días → se quedan todas las que no cuadran o resincronizaron y una por líder cada 2 min (por debajo del `recon_gap_ms` de 5 min de la copia simulada, para no inventar huecos de flujo), y de las borradas queda el resumen por día y líder en `leader_recon_daily`, que `leader_report.summary` vuelve a sumar; fotos con más de 7 días → cada cambio de forma y una por hora, guardando antes en `leader_photo_cover` el tiempo que cubrían las originales para que el `observed_ms` que mide T49 no cambie (`leader_eval.context` lo lee de ahí). Corre tras la poda diaria del servicio y en frío antes de compactar; se lee y se borra en la misma transacción, en tandas de 5 000 filas.
- **Archivos:** `v2/eim/data/{leader_retention,leader_store,leader_eval,leader_report,leader_score_store,leader_service}.py`, `v2/eim/leaders/cli.py`, `v2/tests/data/test_leader_retention.py`, `PLAN/notas/T178_retencion.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 7 propias; `tests/data`, `tests/leaders` y `tests/copytrading` entre ellos; **gate completo verde por la cola: ruff limpio, 3 886 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** con esto el crecimiento baja de 53 a ≈ 32 MB/día, no a cero. **◆ del usuario:** recodificar la foto de posiciones (hoy repite `leader_id`, `address`, `source`, `t` y `observed_at` en cada posición, que ya son columnas de la fila) la deja en el 25 % y, con la poda por hora, en el **9 % (≈ 5 MB/día)**; medido en disco con 20 000 fotos reales. Sin esa decisión, T178 queda en ◐.
- **Siguiente paso:** la ◆; luego fusionar y medir una semana con las copias diarias (criterio de aceptación).

## 2026-11-18 · sesión «Retomar lo que quedó en proceso» · T178: ◆ resuelta, la foto se recodifica
- **Hecho:** el usuario eligió recodificar la foto de posiciones, así que T178 entrega también eso. `eim/data/leader_photos.py` guarda la foto como `{"v":2,"h":{…},"p":[[…],…]}`: lo que se repetía en cada posición (`leader_id`, 65 caracteres; `address`, 42; `source`, `t` y `observed_at`) sale **una vez por foto**, y ningún campo se pierde; si alguna foto trajera posiciones que no comparten cabecera, se guarda en el formato de antes antes que perder nada. `decode` lee los dos formatos, así que las fotos viejas se siguen leyendo tal cual, y `recode_photos` las migra: 50 000 por vuelta con el servicio en marcha (tandas de 5 000, cada una en su transacción) y sin tope en frío, donde el compactado que viene detrás devuelve el espacio. Escriben y leen por el códec `leader_store.save_positions`/`positions_at`, `leader_score_store.positions_near` y `copy_replay`.
- **Cifras (medidas en disco con 20 000 fotos reales):** como estaban 129,2 MB · solo con la poda por hora 78,9 · solo recodificadas 32,0 · **las dos cosas 11,5 MB**. El crecimiento pasa de ≈ 53 MB/día a **≈ 5 MB/día**, y rehacer las 227 338 fotos guardadas devuelve ~800 MB.
- **Archivos:** `v2/eim/data/{leader_photos,leader_retention,leader_store,leader_score_store,copy_replay}.py`, `v2/eim/leaders/cli.py`, `v2/tests/data/test_leader_photos.py`, `PLAN/notas/T178_retencion.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 15 propias entre las dos tareas; **gate completo verde por la cola en 7 trozos, ya con main (T183-T185) fusionado: ruff limpio, 3 886 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** T178 sigue en ◐ hasta desplegar y medir una semana con las copias diarias (su criterio de aceptación). La recodificación en frío (`python -m eim.leaders prune` con el servicio parado) devolvería los ~800 MB de una vez en lugar de a 50 000 fotos por vuelta.
- **Siguiente paso:** fusionar el PR #314 con el sí del usuario y, en `juanpablo-cpu`, reiniciar el servicio de líderes para que la retención empiece a correr.

## 2026-11-18 · sesión «Libro central entre equipos» (T195–T196)
- **Hecho:** a la pregunta del usuario «¿por qué 87 operaciones si el panel muestra más de 1 000?» se midió en la API de la portátil: el balance del panel salía de la vista recalculada desde todos los contextos (**1 620 = 1 500 reconstruidas + 120 vividas**, neto −9 890 USDT en «Todo») y se saltaba T144; el universo oficial cuenta **87 de 124 filas (37 `retro`)**, neto −49,9 USDT. La experiencia compartida estaba apagada (`enabled: false`) y el libro fijo no viajaba: lo de otro equipo quedaba `retro` y nunca contaba. **T195:** el panel muestra por defecto la cifra oficial y deja «todo lo calculado» aparte con su desglose por origen. **T196:** `paper_ledger` viaja por `ledger_id` (una vela = una operación, gana lo local, `retro` del equipo que la vivió), procedencia por equipo (`by_machine`, `machines=all|local`), conciliación solo con lo propio, encendido programado (`setup --start`, el mapa lo pinta pausado con la fecha) y enmienda de los pre-registros T187/T190 antes de mirar (huella `e35b229cb592`). El usuario decidió: solo BTCUSDT, solo la portátil y `juanpablo-cpu` (el tercer equipo fuera); encender cuando convenga → el 28-nov al cerrar T31.
- **Archivos:** `v2/eim/paper/{provenance,balance_lens,accounting,ledger,desk,desk_audit}.py`, `v2/eim/data/{share_spec,share_auto,share}.py`, `v2/eim/observability/switches.py`, `v2/eim/api/paper.py`, `v2/eim/web/src/paper_{balance,view,types}.ts`, `paper.css`, `v2/scripts/activar_libro_central.ps1`, `v2/docs/OPERACION.md` §3.1, `PLAN/{T195,T196}.md`, `PLAN/notas/T196_enmienda_preregistros.md`; en la carpeta de la portátil, `aplicar_libro_central.{cmd,ps1}`.
- **Pruebas:** nuevas `tests/share/test_t196_ledger.py` (4), `tests/paper/test_t195_balance_lens.py` (2), una más en `tests/observability/test_t174_map.py`; ajustada `tests/api/test_paper_api.py`. Aquí (sin DuckDB ni red) ruff limpio, tipos de la interfaz sin errores propios y en verde lo que no necesita DuckDB (guardias de T144, encendido programado, libro ilegible, interruptores del mapa) más la lógica contra almacenes simulados; **el gate completo se corre en la portátil** con `aplicar_libro_central.cmd`.
- **Abierto:** desplegar después de T187 (tocan los mismos archivos del bróker); en `juanpablo-cpu`, traer `main` y correr `activar_libro_central.ps1`; confirmar que ese equipo sigue corriendo el bróker (si no corre, el libro central no gana operaciones).
- **Siguiente paso:** el 2026-11-28 comprobar que `GET /v2/share/status` pasa a `dormant=false`, la primera importación y `by_machine` en `GET /v2/paper/accounting`.


## 2026-11-18 · sesión «El cerebro integrado» (T183–T185) · las pestañas por pilar
- **Hecho:** a pedido del usuario se clasificaron las 17 pestañas inferiores por su conexión con el mapa del sistema y se aprobaron «los 7 pasos» con el enfoque de los pilares (control, proyección, validación, retroalimentación, mejora continua, automatización). **T183:** el multi-activo entra al cerebro como agente informante `intermarket` 0.1.0 (oro, S&P 500, Nasdaq y la cripto en diario: impulso de 20 sesiones, tendencia sobre la media de 50 y correlación de 60), con datos sincronizados por el ciclo cada 6 h por activo (`eim/data/intermarket.py`) y `MarketSnapshot.intermarket`; peso 0 y nunca `degraded`, así que la síntesis v1, el riesgo y T31 no cambian. **T184:** vigía de calibración como gancho del bróker (cada 6 h, reglas declaradas, historial en `data/calibration/watch.jsonl`, latido en el mapa, ámbar con alerta sostenida) que repite en sombra M1/M2 de T160 con Holm; no enciende ninguna recalibración (T160 las rechazó). **T185:** VWAP, liquidaciones, estacionalidad y multi-activo son ahora la lupa de su esfera; salen Backtest/VRM (pestaña y `/v2/more/backtest`) e Historial de sugerencias de la barra; las conectadas llevan su pilar y las documentales van tras «Documental».
- **Archivos:** `v2/eim/agents/intermarket/`, `v2/eim/data/{intermarket,snapshot}.py`, `v2/eim/core/market.py`, `v2/eim/operation/cycle.py`, `v2/eim/synthesis/params.py`, `v2/eim/agents/registry.py`, `v2/eim/forecast/calib_watch.py`, `v2/eim/api/{calib_watch,calibration,main,more}.py`, `v2/eim/observability/{hooks,switches}.py` y catálogo, `v2/eim/web/{index.html,src/*}`, `v2/docs/OPERACION.md` (`EIM_INTERMARKET`), fichas `PLAN/T183.md`–`T185.md`, fase 28 en `00_MASTER.md`, `UI_SPEC.md`, `ESTADO_PROYECTO.md` §4.
- **Pruebas:** nuevas `tests/agents/intermarket/test_intermarket.py`, `tests/data/test_intermarket_store.py`, `tests/forecast/test_calib_watch.py`, `tests/api/test_calib_watch.py`; ajustadas `test_more.py` (backtest → 404), `test_t174_map.py` (interruptor encendido por defecto), `conftest.py` y `test_suite_env.py` (`EIM_INTERMARKET=0` en la suite). Gate completo y `npm run build` por `aplicar_cerebro_integrado.cmd` en el equipo del usuario.
- **Abierto:** el intermercado y el vigía empiezan al reiniciar la API (`reiniciar_t174.cmd`). Medir el aporte marginal del intermercado con ≥ 3 meses de reportes; una recalibración solo con pre-registro nuevo y tras T31 (BACKLOG T183/T184).
- **Siguiente paso:** reiniciar la API cuando convenga y comprobar en el mapa `data.intermarket`, `agent.intermarket` y `forecast.calibration` latiendo.

- **Corrección (2026-11-18, mismo día):** el primer gate dio 3 fallos. Dos eran del agente nuevo: 	ests/agents/test_runner.py no lo tenía entre los que dicen «sin datos» con el CSV de prueba, y la cantera (T167) exige un expediente por agente (eim/nursery/dossiers/intermarket.json, «excluido» hasta medir su aporte). El tercero, 	est_ladder_final, ya fallaba antes en esta portátil porque al entorno le faltaba rch==8.0.0 (extra stats de T161): se instaló en el .venv.
## 2026-11-18 · T190–T193 · El acierto de la entrada (Claude, PC de Santivego)

**Pedido del usuario:** «lo que de verdad movería la rentabilidad es acertar la dirección en las
entradas»; balance del cerebro y, sin una pieza que apunte a eso, ejecutar el plan de acción.

**Balance.** El cerebro ya midió la dirección una vez y la cerró (T27, T137, T139 P1, T150: 46,1 %;
decisión D de T145). Lo que faltaba era el control continuo: ningún componente calificaba, sin parar
y por informante, si lo que cada agente dice en vivo acierta la dirección.

**Hecho (solo mide; no toca síntesis, bróker ni T31):**
- Pre-registro `direccion_v1` congelado antes de mirar: `PLAN/notas/T190_preregistro.md` y
  `v2/eim/direction/params.py`. Familia propia declarada; la nula es la de P1.
- T190 `eim/direction/{board,score,stats}.py`: boleta por informante (lo guardado en
  `reports.duckdb` contra las velas), horizontes 1/4/12 velas, sin solape, Wilson, Holm, veredicto.
- T191 `eim/direction/watch.py` + `eim/api/direction_watch.py`: vigía cada 6 h, historial en
  `data/direction/watch.jsonl`, pieza `validation.direction` en el mapa, `GET /v2/direction/watch`.
- T192/T193 `eim/direction/shadow.py`: sombras walk-forward de abstención y de pesos por acierto,
  comparadas con la síntesis v1 (McNemar, Holm, puerta sostenida).

**Siguiente:** primera lectura formal el 2026-11-28 (cierre de T31). Bloque en la interfaz pendiente.
## 2026-11-18 · sesión «Retomar lo que quedó en proceso» · T178: dónde crece la base de líderes y qué se retiene
- **Hecho:** medido sobre la copia completa de las 13:07 UTC (nunca sobre la base viva), el diagnóstico de la ficha cambia: la **poda de T128 está al día** (de 2,67 M ejecuciones de rechazados solo 2 371 tienen más de 7 días; `leader_fills` y `leader_follow` están en régimen) y los **+53 MB/día son casi enteros las fotos de posiciones**: ≈ 6,5 KB cada una en disco × 10 600/día ≈ 52 MB/día, frente a 0,4 MB/día de las 41 300 reconciliaciones diarias (9,6 B por fila). Además, **el 66 % de las fotos de más de 7 días son cambios de forma de verdad** (102 771 de 155 698), así que deduplicar apenas tiene qué quitar.
- **Entregado** (`eim/data/leader_retention.py`): reconciliaciones con más de 7 días → se quedan todas las que no cuadran o resincronizaron y una por líder cada 2 min (por debajo del `recon_gap_ms` de 5 min de la copia simulada, para no inventar huecos de flujo), y de las borradas queda el resumen por día y líder en `leader_recon_daily`, que `leader_report.summary` vuelve a sumar; fotos con más de 7 días → cada cambio de forma y una por hora, guardando antes en `leader_photo_cover` el tiempo que cubrían las originales para que el `observed_ms` que mide T49 no cambie (`leader_eval.context` lo lee de ahí). Corre tras la poda diaria del servicio y en frío antes de compactar; se lee y se borra en la misma transacción, en tandas de 5 000 filas.
- **Archivos:** `v2/eim/data/{leader_retention,leader_store,leader_eval,leader_report,leader_score_store,leader_service}.py`, `v2/eim/leaders/cli.py`, `v2/tests/data/test_leader_retention.py`, `PLAN/notas/T178_retencion.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 7 propias; `tests/data`, `tests/leaders` y `tests/copytrading` entre ellos; **gate completo verde por la cola: ruff limpio, 3 886 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** con esto el crecimiento baja de 53 a ≈ 32 MB/día, no a cero. **◆ del usuario:** recodificar la foto de posiciones (hoy repite `leader_id`, `address`, `source`, `t` y `observed_at` en cada posición, que ya son columnas de la fila) la deja en el 25 % y, con la poda por hora, en el **9 % (≈ 5 MB/día)**; medido en disco con 20 000 fotos reales. Sin esa decisión, T178 queda en ◐.
- **Siguiente paso:** la ◆; luego fusionar y medir una semana con las copias diarias (criterio de aceptación).

## 2026-11-18 · sesión «Retomar lo que quedó en proceso» · T178: ◆ resuelta, la foto se recodifica
- **Hecho:** el usuario eligió recodificar la foto de posiciones, así que T178 entrega también eso. `eim/data/leader_photos.py` guarda la foto como `{"v":2,"h":{…},"p":[[…],…]}`: lo que se repetía en cada posición (`leader_id`, 65 caracteres; `address`, 42; `source`, `t` y `observed_at`) sale **una vez por foto**, y ningún campo se pierde; si alguna foto trajera posiciones que no comparten cabecera, se guarda en el formato de antes antes que perder nada. `decode` lee los dos formatos, así que las fotos viejas se siguen leyendo tal cual, y `recode_photos` las migra: 50 000 por vuelta con el servicio en marcha (tandas de 5 000, cada una en su transacción) y sin tope en frío, donde el compactado que viene detrás devuelve el espacio. Escriben y leen por el códec `leader_store.save_positions`/`positions_at`, `leader_score_store.positions_near` y `copy_replay`.
- **Cifras (medidas en disco con 20 000 fotos reales):** como estaban 129,2 MB · solo con la poda por hora 78,9 · solo recodificadas 32,0 · **las dos cosas 11,5 MB**. El crecimiento pasa de ≈ 53 MB/día a **≈ 5 MB/día**, y rehacer las 227 338 fotos guardadas devuelve ~800 MB.
- **Archivos:** `v2/eim/data/{leader_photos,leader_retention,leader_store,leader_score_store,copy_replay}.py`, `v2/eim/leaders/cli.py`, `v2/tests/data/test_leader_photos.py`, `PLAN/notas/T178_retencion.md`, `PLAN/{STATUS,BACKLOG}.md`.
- **Pruebas:** 15 propias entre las dos tareas; **gate completo verde por la cola en 7 trozos, ya con main (T183-T185) fusionado: ruff limpio, 3 886 pasadas, 8 omitidas, 0 fallos**.
- **Abierto:** T178 sigue en ◐ hasta desplegar y medir una semana con las copias diarias (su criterio de aceptación). La recodificación en frío (`python -m eim.leaders prune` con el servicio parado) devolvería los ~800 MB de una vez en lugar de a 50 000 fotos por vuelta.
- **Siguiente paso:** fusionar el PR #314 con el sí del usuario y, en `juanpablo-cpu`, reiniciar el servicio de líderes para que la retención empiece a correr.

## 2026-11-18 (noche) · T187–T189 y T194 · La asimetría ganancias/pérdidas, medida en sombra y con encendidos automáticos
- **Hecho:** pregunta del usuario: «con más operaciones ganadas que perdidas, ¿cómo pueden las pocas pérdidas llevarse el capital?». Diagnóstico vivo con el libro fijo de la portátil (87 operaciones, 24-oct → 18-nov; doc del proyecto `claude/asimetria_ganancias_perdidas_2026-11-18.md`): 86,2 % de acierto con equilibrio en 86,0 %, ganadora media +0,121 R (máxima +0,433 R) y 7 stops completos a −1,17 R; bruto +0,145 R y costo 0,143 R por operación; las perdedoras llevan más tamaño. Decisiones del usuario: fase 1 (T187 lado de la pérdida, T188 corredor, T189 entrada límite) en sombra con pre-registro; fase 2 al cerrar T31; fase 3 automática solo para costo y riesgo; y que lo que tenga fecha quede programado. ◆ del freno: parada en 10 % y **nunca se detiene del todo** (último tramo ×0,25), lo que resuelve BACKLOG T136 (4).
- **Pre-registro** `t187_asimetria_v1` (`PLAN/notas/T187_preregistro.md`, huella `0d4977fa…` fijada por prueba), escrito antes de medir: solo cuentan operaciones abiertas desde 2026-11-19 00:00 UTC; tres miradas fijas (2026-12-17, 2027-01-14, 2027-02-11), IC 98,33 % por bloques de día; el primer veredicto no se revisa.
- **Archivos:** `v2/eim/paper/asym/{prereg,loss_side,runner,maker_live,verdict,adoption}.py`, `v2/eim/api/asym_watch.py` (gancho cada hora, `GET /v2/paper/asymmetry`, `data/paper/asym/`), `v2/eim/paper/{params,caps,policy,book,catalog,desk}.py` (fase 2 por instante: `costs_in_risk`, `caps_at`, `phase2_caps` con `fresh_peak`; fase 3: `asym_from_ms`, `maker_from_ms`, `same_bet`, `edge_backed`; nada entra en las firmas), `v2/eim/api/{config,main}.py` (`EIM_PAPER_PHASE2_FROM`, `EIM_ASYM_ADOPT`), catálogo del mapa (`paper.asymmetry`), `v2/docs/OPERACION.md` §2, fichas `PLAN/T187.md`–`T194.md`, fase 29 en `00_MASTER.md`, `T31.md`, `BACKLOG.md`.
- **Pruebas:** 43 nuevas (`tests/paper/asym/`, `tests/api/test_asym_watch.py`); las de T136 «apagado por defecto» siguen valiendo. Gate completo por `aplicar_t187.cmd` en el equipo del usuario.
- **Abierto:** T188 no se adopta solo aunque pase (◆ del usuario). La adopción es de un solo sentido (BACKLOG T187–T189 y T194).
- **En curso:** las sombras miden desde el 19-nov; la fase 2 se enciende sola el 2026-11-28 00:00 UTC, junto con «lo vivo manda» (T182).
- **Siguiente paso:** correr `aplicar_t187.cmd` y `reiniciar_t174.cmd`; tareas programadas verifican la fase 2 el 28-nov y leen cada mirada.

## 2026-11-19 · sesión «Traer lo del colaborador» · El gate de T195/T196 y la API caída desde el reinicio
- **Hecho:** no había nada que traer (main local, `origin/main` y GitHub los tres en `d9af5c7`; lo de Santivego ya estaba aquí). Corrido el **gate completo** por la cola (21,6 min, pico 821 MB, 0 pausas: la captura no sufrió): falló **una** prueba, `tests/docs/test_env_vars.py::test_every_variable_the_code_reads_is_documented`, porque `EIM_SHARE_FROM` (T196, #316) entró sin su fila en `docs/OPERACION.md` §2. Añadida la fila; `tests/docs` y `tests/operation/test_usage_alert.py` (las dos únicas que leen ese documento) pasan y ruff queda limpio. **T195 cerrada** y verificada en vivo: la vista sirve `balance` oficial (441 operaciones), `balance_all` (722) y `balance_lens`. T196 con gate y despliegue hechos, a la espera del encendido del 28-nov (`GET /v2/share/status` → `enabled: false`, dormido).
- **Incidente (lo gordo):** el equipo se reinició a las 08:29 local y **la API no arrancó en toda la mañana**. Tras el apagado sucio, `data/operation/state_simulado.json` quedó en **9 372 bytes de ceros** (NTFS confirmó el tamaño del archivo, no sus datos) y `eim/operation/state.py::load` hace `json.loads` sin red, así que el arranque abortaba; el vigilante la relanzó **21 veces** cada 5 min, en silencio, con T31 y las sombras de T187–T189 paradas ≈ 6,5 h. Restaurado el archivo desde `backups/eim_20261119-000032` (6 operaciones vivas, balance 9 809,69), con el dañado al lado como `state_simulado.json.antes-de-restaurar-20261119-095650`; descartado el `restore` completo del RUNBOOK porque habría revertido las tres bases 9 h por un solo JSON. API arriba en el intento 22 (15:00:36 UTC). El mismo apagón truncó **6 parquets** de la captura (`micro/liqs`, `micro/top`, `micro_hft/{bbo,depth,mark,trades}`, todos de `hour=13`): los apartó **otra sesión de Claude que trabajaba el mismo incidente en esta misma carpeta** renombrándolos a `corrupto-20261119-*`; esa sesión atribuye además a uno de ellos la caída dura de la API de las 15:04:35 UTC (código 3221226505 = 0xC0000409, caída nativa de DuckDB que Python no atrapa), y dejó sin confirmar cambios propios en `eim/operation/{state,supervisor}.py` (fsync al guardar y cuarentena del estado ilegible). No los toqué.
- **Archivos:** `v2/docs/OPERACION.md` (fila de `EIM_SHARE_FROM`), `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`. fuera del repo, `~/.claude/eim-vigia/estado_tareas.py` (reglas de las 12 tareas ◐).
- **Pruebas:** gate completo por la cola (1 fallo, el de arriba); tras el arreglo, `tests/docs` + `tests/operation/test_usage_alert.py` verdes y `ruff check eim tests` limpio. Verificación en vivo por la API, no solo por consola: `/v2/paper` (T195), `/v2/paper/accounting` (T196), `/v2/paper/asymmetry`, `/v2/direction/watch`, `/v2/calibration/watch` y `/v2/share/status`, las cuatro últimas a 200.
- **Abierto:** cuatro huecos anotados en BACKLOG, uno verificado en el código: `eim/continuity/check.py::_api_port` hace `return` **en silencio** cuando «operación» no tiene latido —justo cuando el servicio está muerto—, por eso `continuity check` dio «CON AVISOS» sin mencionar que la API llevaba horas caída. Los otros tres: `load()` sin reserva ante un estado ilegible, `save()` sin `fsync` antes del `replace`, y el vigilante sin avisar de N reinicios seguidos por el mismo error.
- **Siguiente paso:** decidir si esos cuatro huecos abren tarea propia (son de operación, cerca de T126/T127/T140) y mirar por qué la retención de T178 no bajó `leaders.duckdb`, que pasó de 987 MB anoche a 1 339 MB.


## 2026-11-19 · sesión «Sala enfocada en el mapa del sistema» · un área a la vez
- **Hecho:** a pedido del usuario, al pulsar un área del mapa isométrico (p. ej. «2. ANÁLISIS») esa sala pasa al centro y ocupa todo el espacio del mapa, ampliada; las demás salas, las pistas, el área común y los avatares se ocultan. Se vuelve al mapa entero con «← Ruta completa» (en la miga de pan o en el botón dentro del mapa). Pulsar un puesto mantiene la sala enfocada y abre su detalle; el panel de detalle no tapa la sala (la sala se centra en el espacio libre).
- **Archivos:** 2/eim/web/src/obs_iso.ts (ocusHtml, legendBar; isoHtml delega cuando hay etapa elegida), 2/eim/web/src/obs_iso.css (.iso-focus, .iso-back).
- **Pruebas:** revisión de tipos (	sc --strict) en la sesión; ruff, pruebas que leen la web y 
pm run build en el equipo del usuario.
- **Abierto:** nada. **Siguiente paso:** ninguno obligatorio.

## 2026-11-19 · sesión «Nombres en la sala enfocada» · cada analista con su nombre
- **Hecho:** a pedido del usuario, en la sala ampliada cada puesto lleva debajo una etiqueta con su nombre (color = estado) y la etiqueta es un botón que abre la información de esa pieza en el panel de detalle (la seleccionada se resalta). Los puestos se reorganizan en filas horizontales de pantalla, alternadas, con 196 px entre puestos y 108 px entre filas, para que ningún nombre pise a otro; la sala toma la proporción más compacta donde caben todos. Nombres de más de 24 letras se recortan con «…» y el completo va en el título.
- **Archivos:** 2/eim/web/src/obs_iso_focus.ts (nuevo: ocusLayout, 
ameTags), 2/eim/web/src/obs_iso.ts (ocusHtml los usa), 2/eim/web/src/obs_iso.css (.iso-tag).
- **Pruebas:** en la sesión, render en Chrome sin cabeza de Análisis con 31 puestos y de Datos con 3: 0 etiquetas solapadas; 	sc --strict sin errores. En el equipo: ruff, pruebas que leen la web y 
pm run build.
- **Abierto:** con muchas piezas (Análisis) el texto se ve pequeño en pantallas angostas; el nombre completo sale al pasar el cursor. **Siguiente paso:** ninguno obligatorio.

## 2026-11-19 · sesión «Zoom y arrastre del mapa del sistema»
- **Hecho:** a pedido del usuario, la rueda del mouse acerca o aleja el mapa hacia el puntero (hasta 8×) y el clic sostenido lo arrastra en cualquier dirección, con o sin zoom, en el mapa completo y en la sala ampliada. Se hace cambiando el iewBox (el dibujo sigue nítido). El encuadre se conserva entre los repintados del sondeo de 5 s; al cambiar de vista vuelve al encuadre de esa vista. Soltar tras arrastrar no abre salas ni puestos. Botón «⟲ Encuadre» (visible solo con zoom o desplazamiento) y doble clic en el fondo devuelven al encuadre inicial; una pista en la esquina recuerda los gestos.
- **Archivos:** 2/eim/web/src/obs_iso_pan.ts (nuevo, IsoPan), 2/eim/web/src/obs_view.ts (lo monta y lo repone tras cada redibujo), 2/eim/web/src/obs_iso.css.
- **Pruebas:** en la sesión, Chrome sin cabeza sobre el mapa completo y la sala Análisis: zoom con rueda, arrastre, clic tras arrastre descartado, clic normal con y sin zoom abre la pieza, «Encuadre» restaura el viewBox. En el equipo: ruff, pruebas que leen la web y 
pm run build.
- **Abierto:** sobre el mapa la rueda ya no desplaza la página (hace zoom); fuera del mapa sí. **Siguiente paso:** ninguno obligatorio.
## 2026-11-19 · sesión «Rendimiento: mapa del sistema y río fluidos»
- **Hecho:** a pedido del usuario (página pesada, el mapa del sistema «muy lageado»). Causas medidas en Chrome sin cabeza con el mapa real (90 piezas, 7 salas): (1) cada vuelta de rueda o movimiento del arrastre reescribía el `viewBox` y redibujaba las ~1.900 figuras del mapa; (2) las animaciones CSS y SMIL repintaban el SVG entero 60 veces por segundo; las flechas `<animateMotion>` eran lo más caro y animar `opacity`/`transform` obligaba a Chrome a recalcular las capas de toda la página en cada cuadro; (3) el río (planetas, anillos y esfera) iba con relojes propios a 30 y 60 cuadros/s.
  Arreglos: **zoom y arrastre en la GPU** (`obs_iso_pan.ts`: durante el gesto se mueve y escala `.iso-stage` con `transform`, un cuadro por refresco, y al soltar o 140 ms después de la rueda se fija el `viewBox`; mismo encuadre final que antes). **Mapa en tres capas** con el mismo encuadre (`obs_iso.ts`: piso con el trazo quieto de las líneas · lo que corre por ellas · salas), cada una en su capa de composición. **Flechas sin SMIL** (`obs_iso_arrows.ts`: cada línea se muestrea una vez y se reescribe la forma de la flecha). **Reloj compartido** (`motion.ts`): congela las animaciones CSS de cada pista y las avanza a mano a 24 cuadros/s, todas en el mismo cuadro; nada avanza fuera de pantalla, con la página desplazándose ni durante el zoom o el arrastre. Las salas solo se redibujan cuando cambia un parpadeo (≈1 vez/s). Parpadeos con `fill-/stroke-opacity`; el halo del puesto que falla parpadea a dos tiempos y los que funcionan quedan quietos; la esfera decorativa de una sala, quieta. El río (órbita, anillos y esfera) va con el mismo reloj. Se quitó el cambio de clase `iso-paused` en la raíz (recalculaba el estilo de miles de figuras al entrar o salir de pantalla) y el selector universal del cursor al arrastrar. `main.ts`: la franja «En vivo» no toca el DOM si no cambió y la bitácora de 200 filas solo se reconstruye con su pestaña abierta.
- **Archivos:** `v2/eim/web/src/{motion.ts (nuevo), obs_iso_arrows.ts (nuevo), obs_iso_pan.ts, obs_iso.ts, obs_iso.css, obs_view.ts, river_orbit.ts, river_sphere.ts, main.ts, style.css}`.
- **Pruebas:** `tsc --strict` sin errores; banco de pruebas en Chrome sin cabeza con el mapa (antes/después, mismo dato sintético con la forma del real): trabajo del hilo principal en reposo con río + mapa a la vista 991 → 430 ms por segundo y cuadros 23 → 57 por segundo; desplazando la página 1.865 → 44 ms/s; arrastre del mapa 3.300 → 730 ms/s con 60 cuadros/s estables (antes ~30). La vista durante el gesto coincide con la fijada al soltar (diferencia media < 1/255) y el encuadre final es el mismo que antes; capturas idénticas del mapa en reposo; sala ampliada, «Encuadre», clics y títulos de las líneas funcionan. Python sin cambios. En el equipo: `npm run build`.
- **Abierto:** durante el gesto el dibujo se ve algo borroso al acercar (es una imagen escalada) y queda nítido al soltar. El río sigue moviendo planetas con `transform` (recalcula capas 24 veces por segundo); si aún se nota, el siguiente paso es pasar sus planetas a canvas. **Siguiente paso:** que el usuario lo pruebe en su equipo.

## 2026-11-19 17:10 UTC · claude-web · Mapa del sistema: «1. Datos» como microecosistema
- **Hecho:** la sala Datos deja la rejilla y ubica cada puesto según cómo sale la información: ventanillas
  (fuentes externas, junto al ventanal), monitoreo continuo (junto a la pared de pantallas, ecualizador),
  archivo (almacén de velas), fotografía del mercado (puesto principal, tapete y tablero) y obra (video
  planeado, cinta y conos). En el piso, flujos internos del catálogo y salidas laterales por el borde más
  cercano; en la sala ampliada, nombres de zona y a qué salas va cada salida. Las animaciones de la sala
  avanzan a saltos en los instantes del reloj de #321 (quant 800 ms), sin repintar cada cuadro.
- **Archivos:** `v2/eim/web/src/obs_iso_eco.ts` (nuevo), `obs_iso.ts`, `obs_iso_focus.ts` (nombre que se abre
  hacia el lado libre), `obs_iso.css`.
- **Pruebas:** `tsc --noEmit` sin errores nuevos; capturas en Chrome sin cabeza del mapa completo y de la sala
  ampliada con la foto del catálogo (15 piezas de Datos, 3 planeadas).
- **Abierto:** las otras seis salas siguen en rejilla.
- **Siguiente paso:** definir el microecosistema de «2. Análisis»; en el equipo, `npm run build` para verlo.


## 2026-11-19 · sesión «Mapa del sistema en pestaña propia»
- **Hecho:** a pedido del usuario, para evitar lag y ver mejor el mapa, el mapa del sistema sale de la mesa y se abre con la pestaña «🗺 Mapa del sistema» de la barra superior, a la derecha de «Modo: Análisis». Abierta, la mesa (río, bróker simulado y pestañas inferiores) se oculta; al pulsar «← Volver a la mesa» se oculta el mapa. Lo oculto deja de sondear y de animar solo (IntersectionObserver ya existente), así que no corren a la vez. La vista elegida se recuerda; «ver la validación en el bróker simulado» vuelve a la mesa. El mapa (zoom, arrastre, salas, detalle, plegado, sondeo de 5 s) no cambió.
- **Archivos:** 2/eim/web/src/views.ts (nuevo), 2/eim/web/index.html, 2/eim/web/src/main.ts, 2/eim/web/src/style.css. Sin cambios en obs_*.
- **Pruebas:** tipos de iews.ts revisados en la sesión; en el equipo: ruff, pruebas que leen la web y 
pm run build.
- **Abierto:** ninguno. **Siguiente paso:** ninguno obligatorio.

## 2026-11-19 18:20 UTC · claude-web · Mapa del sistema: las 7 salas como microecosistemas · líneas quietas
- **Hecho:** un solo motor (`obs_iso_eco.ts`) con la misma gramática de zonas en todas las salas: fondo =
  entradas, pared izquierda = vigilancia/soporte, centro = trabajo, lateral = archivo/registro, frente derecho =
  consolida y sale (puesto principal, tablero, salida gruesa), frente izquierdo = obra. Cada sala declara sus
  zonas en `obs_iso_eco_specs.ts` (Datos, Análisis, Proyección, Plan, Riesgo, Ejecución, Validación); lo nuevo cae
  en su zona por defecto y lo planeado en obra. **Líneas del piso quietas** (entre salas y dentro de cada sala):
  sin trazos que corren, sin parpadeo y sin flechas viajeras; el sentido lo dan flechas pequeñas fijas
  (`arrowsAlong`). Se quitó la capa `iso-fx` y `obs_iso_arrows.ts` (y su pista de 24 cuadros/s). **Sin solapes:**
  las salas se separan solas con su franja de paredes (`separate`); tarjetas de etapa, etiquetas de líneas y
  avatares buscan sitio libre de salas y de otras etiquetas; en la sala ampliada las placas de zona eligen la
  primera posición libre y las de salida se agrupan por destino.
- **Archivos:** `v2/eim/web/src/obs_iso_eco.ts`, `obs_iso_eco_specs.ts` (nuevo), `obs_iso_floor.ts` (nuevo: piso
  común, separación y choques), `obs_iso.ts`, `obs_iso_geo.ts`, `obs_iso.css`, `obs_view.ts`; borrado `obs_iso_arrows.ts`.
- **Pruebas:** `tsc --noEmit` sin errores nuevos; detector de solapes en Chrome sin cabeza (cajas de nombres,
  placas, tarjetas, etiquetas y figuras) → 0 en el mapa completo y 0 en cada una de las 7 salas ampliadas, con
  todas las placas de zona presentes; capturas revisadas.
- **Abierto:** en salas con pocos puestos (Plan) la sala ampliada queda holgada.
- **Siguiente paso:** en el equipo, `npm run build` y revisar con el catálogo vivo; afinar zonas si aparecen piezas nuevas.

## 2026-11-19 20:10 UTC · claude-web · Mapa del sistema sin lag: objetos como imágenes
- **Causa:** cada objeto dibujado (personas, monitores, muebles, plantas, avatares) se colocaba con `<use>` de un
  `<symbol>`; el navegador clona por dentro todas sus figuras: ~254 objetos = **42.420 figuras ocultas** que se
  recorrían al pintar, al rasterizar, al pasar el puntero y al redibujar.
- **Hecho:** `obs_iso_img.ts` (nuevo) convierte cada símbolo una sola vez en un SVG independiente (URL `blob:`) y
  se coloca con `<image>`: se rasteriza una vez por tamaño y para el puntero es un rectángulo. Mismo vector (nítido
  con zoom); si no hay documento o algo falla vuelve a `<use>`. Los muebles ya no tapan clics (`.iso-art`); durante
  el zoom o el arrastre el dibujo no hace prueba de impacto (`.iso-moving`). Aspecto idéntico (capturas comparadas).
- **Archivos:** `obs_iso_img.ts` (nuevo), `obs_iso.ts`, `obs_iso_props.ts`, `obs_iso_avatar.ts`, `obs_iso_pan.ts`, `obs_iso.css`.
- **Pruebas:** banco en Chrome sin cabeza con el catálogo real (90 piezas): redibujo 220 → 33 ms; reposo
  87 → 18 ms/s; pasar el puntero 322 → 41 ms/s; arrastre 364 → 120 ms/s; zoom 508 → ~200 ms/s (35 → 47 cuadros/s);
  sala ampliada 89 → 28 ms. Clics en puestos y salas funcionan; `tsc --noEmit` sin errores nuevos.
- **Siguiente paso:** en el equipo, `npm run build` y revisar con el catálogo vivo.

## 2026-11-19 · T171 cerrada: panel «Cantera» (escalafón por agente, honesto con la muestra)
- **Hecho:** pestaña «Cantera» (tras Escuadrón; pilar: validación y retroalimentación). La vista de entrada es la **panorámica por agente**: cada agente con sus prospectos, etapa y desde cuándo (con el motivo de cada criterio), rentabilidad neta acumulada, saldo, drawdown, n, acierto, costo, comparación con sus gemelos al azar, con comprar y mantener (en R, largo/corto), con el hermano simple y con el `agente_{id}` genérico, régimen, R neto con d̃ bruto y encogido hacia su tema, volatilidad y drawdown frente a su tope como señal temprana y **días hasta veredicto** (MinTRL de T161 con α = 0,05/m, z = 3,09). La cabecera dice el modo SIMULADO, que **la contabilidad es aparte** de los cuatro perfiles y de T144, las promesas falsas que espera el azar según el pre-registro (0,0068; P(≥ 1) = 0,67 %) y la cobertura. Filtro y agrupación por banda de horizonte. Orden por agente y etapa, nunca por rendimiento; con n < 30, cifra atenuada y «muestra insuficiente». La ficha (clic en la fila) da teoría, regla, variables, parámetros citados, obras con su postura y la curva simulada con las operaciones.
- **Archivos:** `v2/eim/nursery/panel.py` (nuevo, puro), `v2/eim/nursery/desk.py` (calcula el panel y guarda el último libro), `v2/eim/api/nursery.py` (`panel` en `GET /v2/nursery` y `GET /v2/nursery/prospect/{id}`), `v2/eim/web/src/cantera_{api,fmt,ui,card}.ts` + `cantera.css`, `v2/eim/web/index.html`, `v2/eim/web/src/main.ts`, `v2/tests/nursery/test_panel_t171.py`, `PLAN/notas/T171_panel_cantera.md`.
- **Pruebas:** gate completo en la portátil por `aplicar_t171.ps1` (ruff + pytest) y `npm run build` (tsc estricto + vite). Render comprobado en Chrome con el código compilado y un libro sintético (42 filas en 12 agentes, 32 atenuadas, filtro y agrupación por banda, ficha con curva y operaciones).
- **Abierto:** en la portátil la cantera está apagada (`EIM_NURSERY=0`, sin `paper_cantera.duckdb`), así que allí la pestaña solo dice que está apagada; con datos reales se ve en el equipo donde corre (`juanpablo-cpu`) al traer `main` y reiniciar. BACKLOG: curva diaria a precio de mercado en la ficha; postura de las obras que no están en el expediente del agente.
- **Siguiente paso:** T172 (informe mensual) tras la primera revisión del escalafón (2026-12-17).

## 2026-11-19 21:00 UTC · claude-web · T172 informe mensual de la cantera (◐)
- **Hecho:** `python -m eim.nursery report` (nuevo `v2/eim/nursery/__main__.py` y paquete `v2/eim/nursery/report/`: `source`, `rows`, `measures`, `feedback`, `haircut`, `render`, `run`). Lee el libro de la cantera sin la API (vivo en solo lectura o la copia diaria más reciente), reconstruye el escalafón con `ladder.evaluate` y escribe `v2/reports/nursery/cantera_<fecha>.{md,json}` + `latest.json`. Biblioteca: hechos prospecto × obra con tres veredictos en `data/library/digital/nursery_facts.jsonl` (solo adición), `GET /v2/library/digital/learning/nursery`, campo `nursery` en la ficha de cada obra y sección «Cantera» en el panel. Auditoría T159: §5 lee `latest.json` (`--cantera`). Tarea `v2/scripts/cantera_informe_mensual.ps1` (diaria, `--si-toca`). Skill `eim-auditoria` con las fechas de las revisiones.
- **Archivos:** los de arriba + `v2/eim/data/library_digital.py`, `v2/eim/api/library_digital.py`, `v2/eim/web/src/library_digital_{api,ui}.ts`, `v2/eim/analytics/audit/{sources,build,render,__main__}.py`, pruebas `v2/tests/nursery/test_report.py`, `v2/tests/analytics/test_audit.py`, `v2/tests/library/digital/test_api_digital.py`.
- **Pruebas:** en la sesión web (sin duckdb, fastapi ni arch instalables): `ruff check eim tests` limpio; `test_report.py` 5/7 (la del cierre pasa con StepM sustituido; la de duckdb no corre aquí), `test_audit.py` 15/15; tipos de la Biblioteca sin errores nuevos. **Falta el gate completo en un equipo** (por la cola).
- **Abierto:** aceptación con datos reales: primera revisión 2026-12-17 03:25 UTC, informe el 18; cierre de fase 2027-05-18. BACKLOG T172 (1)–(5).
- **Siguiente paso:** en `juanpablo-cpu`, `git pull`, gate por la cola y `v2\scripts\cantera_informe_mensual.ps1 -Instalar`; reiniciar la API cuando convenga para ver los hechos en la Biblioteca (no interfiere con T31: solo lectura).

## 2026-11-19 21:30 UTC · claude-web · Condicionantes por equipo en la hoja de ruta y el Vigía
- **Hecho:** a pedido del usuario, `PLAN/CONDICIONANTES.md` lista lo que de las tareas en curso solo puede hacerse desde `juanpablo-cpu` (T31, T116, T135, T143, T172, T178). `build_roadmap.py` lo lleva a `status.js` (`where`) y `roadmap.html` lo muestra: etiqueta «🖥 juanpablo-cpu» en cada tarea, contador y lista «Condicionantes: se hacen desde juanpablo-cpu» en la sección del Vigía; el botón «Abrir el Vigía» apunta a la versión vigente. Rama de T172 rehecha sobre `main` (conflictos de STATUS, BACKLOG y status.js resueltos).
- **Pruebas:** `roadmap.html` en Chrome sin cabeza con el `status.js` nuevo: sección del Vigía con los 7 condicionantes y etiquetas en las tareas (captura revisada).
- **Siguiente paso:** al cumplir un condicionante, borrar su fila y correr `python PLAN/build_roadmap.py`.

## 2026-11-19 21:45 UTC · claude-web · Hoja de ruta y Vigía compartidos en vivo entre equipos
- **Hecho:** a pedido del usuario, `v2/scripts/sincronizar_main.ps1` (el que corre el icono de la bandeja cada 5 min) publica en `v2/data/roadmap_live/` la hoja de ruta que llega de GitHub (`roadmap.html`, `status.js`, `CONDICIONANTES.md`): los dos colaboradores ven la misma, como mucho 5 min después de fusionar. La sección «Vigía» de la hoja de ruta queda como el Vigía compartido (en curso, decisiones y condicionantes por equipo). PR #326 cerrado (lo reemplazó #328, ya fusionado).
- **Pruebas:** revisión del script (solo copia archivos ya versionados; no regenera ni ensucia `main`); `build_roadmap.py` sin cambios en el plan.
- **Decisión del usuario:** se retira el Vigía de claude.ai; el Vigía de tareas EIM es la sección «Vigía» de la hoja de ruta (quitado el botón que abría el artefacto).
- **Siguiente paso:** en cada equipo, el icono de la bandeja recoge esto solo al traer `main`.

## 2026-11-19 21:50 UTC · claude-web · Hoja de ruta: publicación que se repara sola
- **Hecho:** `sincronizar_main.ps1` publica la hoja de ruta también cuando `main` ya está al día, copiando solo lo que difiere de `PLAN/` (hash). Antes solo copiaba en la vuelta que traía el cambio, y esa vuelta corre la versión vieja del script: la carpeta viva se habría quedado atrás hasta el siguiente cambio de `PLAN/`. `CLAUDE.md` (paso 4) dice que la hoja de ruta es compartida y que lo de una rama se ve al fusionar.
- **Pruebas:** revisión del script (Windows; no ejecutable en la sesión web).
- **Siguiente paso:** fusionar; en ≤ 5 min cada equipo muestra la hoja de ruta de `main` (con #328 y #329).

## 2026-11-19 21:55 UTC · claude-web · Vigía de la hoja de ruta con avance, requisitos y equipo
- **Hecho:** a pedido del usuario, la sección «Vigía» muestra por cada tarea en curso su avance (calculado en vivo por fechas, o el texto de avance), hasta cuándo y qué hito, «Qué necesita», requisitos (PC encendido, API en marcha, tu decisión ◆…), desde qué equipo y sus condicionantes. Fuente: tabla «Seguimiento de las tareas en curso» de `PLAN/CONDICIONANTES.md` → `status.js` (`track`). Las 12 tareas en curso tienen su fila.
- **Visto:** el usuario veía T172 como «Lista» porque su carpeta viva no se republicó tras #328/#329 (lo corrige este mismo PR en `sincronizar_main.ps1`).
- **Pruebas:** `roadmap.html` en Chrome sin cabeza con el `status.js` nuevo (captura revisada).
- **Siguiente paso:** al cambiar el estado de una tarea en curso, actualizar su fila de «Seguimiento» y correr `python PLAN/build_roadmap.py`.

## 2026-11-19 22:05 UTC · claude-web · El Vigía de tareas, a un clic desde la bandeja y la hoja de ruta
- **Hecho:** opción «Vigía de tareas (en curso)» en el icono de la bandeja (`v2/scripts/icono_bandeja.ps1`, abre `roadmap.html#vigia`) y botón «Vigía de tareas ↓» en la cabecera de la hoja de ruta; abierta con `#vigia`, la página baja a la sección al primer dibujo. Va con `main`, así que el otro colaborador lo tiene al traer cambios (la opción nueva de la bandeja aparece al reabrir el icono).
- **Pruebas:** Chrome sin cabeza: botón en la cabecera (captura) y, con `#vigia`, la sección queda arriba de la ventana (posición medida en el DOM).
- **Abierto:** el usuario borra a mano los dos Vigía de claude.ai (la sesión no puede borrarlos).


## 2026-11-19 · sesión «Mapa del sistema: sin avatares y líneas entre áreas legibles»
- **Hecho:** a pedido del usuario, (1) se quitan del mapa los dos avatares SV y JP (se borra obs_iso_avatar.ts); (2) en el mapa con todas las áreas ya no se ven los flujos internos ni las salidas de cada sala: solo aparecen al ampliar un área; (3) las líneas entre áreas tienen prioridad: grosor según cuántas conexiones lleva cada una (la ruta principal suma un punto), flechas de sentido más anchas que el trazo con borde blanco y punta al entrar al área de destino; su recorrido (nuevo obs_iso_route.ts) sale y entra por los bordes abiertos del frente y busca, en ángulo recto, el pasillo más corto que no pase por salas ni por la franja que tapan sus paredes, sin montarse sobre otra línea (las importantes eligen primero); si no hubiera pasillo libre, la línea se dibuja encima de las salas. Tarjetas de área, etiquetas de entrega y el área común ya no se ponen encima de las líneas. La leyenda explica el grosor.
- **Archivos:** 2/eim/web/src/obs_iso.ts, obs_iso_route.ts (nuevo), obs_iso_geo.ts, obs_iso_eco.ts, obs_iso_floor.ts, obs_iso.css; borrado obs_iso_avatar.ts.
- **Pruebas:** en la sesión, tipos revisados con tsc y el mapa renderizado con datos de ejemplo (captura: ninguna línea oculta, ninguna sin pasillo libre); en el equipo: ruff, pruebas que leen la web y `npm run build`.
- **Abierto:** ninguno. **Siguiente paso:** ninguno obligatorio.

## 2026-11-19 18:55 UTC · claude-code · El apagón sucio de las 13:25: tres secuelas y el servicio de vuelta
- **Hecho:** la API no arrancaba. Un corte sucio a las 13:25 UTC dejó tres daños independientes, no uno.
  (1) `state_simulado.json` quedó en 9372 bytes NUL: NTFS confirmó el tamaño pero no volcó los datos, y
  `state.load` reventaba en cada arranque (21–22 reinicios en bucle). `save()` ahora hace `fsync` antes del
  `replace` —el patrón «tmp + replace» NO es seguro ante un corte sin él— y `load()` aparta el estado ilegible
  en vez de morir, con una alerta CRÍTICA para que el arranque con el libro plano no pase en silencio.
  (2) Seis parquet truncados («No magic bytes found at end of file»); uno mataba el proceso de forma nativa
  (`0xC0000409`), que esquiva a `faulthandler`, por eso no había traza. Apartados con prefijo `corrupto-`,
  que los saca del patrón de lectura `part-*.parquet`.
  (3) El índice de `obs.duckdb` quedó inconsistente y su `FatalException` invalida la conexión para siempre:
  sin reabrirla, todas las pasadas siguientes fallaban igual y el observatorio no volvía hasta reiniciar la API.
  `ObsStore.reconnect()` la reabre y el indexador se recupera solo tras un error fatal.
- **Archivos:** `v2/eim/operation/state.py`, `v2/eim/operation/supervisor.py`, `v2/eim/observability/store.py`,
  `v2/eim/observability/indexer.py`, `v2/tests/observability/test_indexer.py`, `PLAN/BACKLOG.md`.
  Commit `d921647` en `origin/main` (reordenado sobre las 7 commits de interfaz que había en el remoto).
- **Pruebas:** gate verde por la cola (ruff + pytest completo). Prueba de regresión nueva: una conexión que
  lanza `duckdb.FatalException` se reabre sola y la pasada siguiente indexa, con los 11 eventos intactos.
  Verificado en caliente tras el reinicio: estado cargado sin cuarentena nueva (patrimonio 9809,69 y
  `recon_ok: true`), 11 ciclos sin uno solo fallido, 5 de 5 componentes vivos, observatorio de 500 a 200 con el
  atraso del índice de 18,6 h a 2 s, y el mapa del sistema dibujando las 7 salas con «último evento hace 14 s».
- **Abierto:** el aviso «spool de 868 MB (alerta a 500)» está encendido de forma permanente y no es avería
  (7 días de retención × ~124 MB/día > el umbral de 500 MB), y `GET /v2/snapshot` tarda ~16 s fijos, lo que hace
  que la mesa enseñe «Sin conexión con la API» durante la carga aunque el servicio esté sano. Ambos en BACKLOG.
- **En curso:** nada.
- **Siguiente paso:** ninguno obligatorio. No se abrió ninguna Txx: fue un incidente, no una tarea del plan.

## 2026-11-20 03:05 UTC · claude-code · Condicionantes de `juanpablo-cpu`: T172 instalada, T178 desplegada

- **Hecho:** se atacaron los tres condicionantes marcados «ya» en `PLAN/CONDICIONANTES.md`.
  (1) **T172.** `main` ya estaba al día (`f66dbc2`); gate verde por la cola
  (`20261120-022351-gate-t172-85b3`: 3 967 pasadas, 8 omitidas, 1 361 s, 0 pausas) y tarea diaria del
  informe de la cantera registrada (01:30 UTC = 20:30 local; primera pasada el 2026-11-21).
  La primera pasada a mano destapó un fallo que habría dejado el informe del 18-dic en nada:
  `paper_cantera.duckdb` **no entraba en la copia diaria** (`backup.create` solo recorría las cuatro
  bases fijas de `DBS`; tampoco `paper_t143.duckdb`), y con el servicio en marcha Windows no deja
  abrirlo ni en solo lectura, así que `eim.nursery report` sale con código 2. Arreglado en una rama
  aparte: los libros de las mesas aparte viajan en caliente (los que la API presta por `extra_dbs`)
  y en frío (por su nombre en `data/`, `DESKS_GLOB`), con el manifiesto listándolos detrás de las fijas.
  (2) **T178.** No hacía falta reiniciar nada: el servicio de líderes ya corre el código de #314 desde
  el 2026-11-19 ~13:30 UTC y la poda en frío corrió 30 min después. Primera medida con las copias
  diarias de las 00:00 UTC: **1 664,8 MB (19-nov) → 944,8 MB (20-nov), −720 MB**; como las copias se
  hacen con `COPY FROM DATABASE`, eso son datos y no fragmentación. En la vuelta de las 02:10 UTC del
  20-nov: 12 454 reconciliaciones borradas (2 días resumidos), 1 245 fotos borradas y 3 403
  conservadas, 2 039 recodificadas, 6,6 MB ahorrados, 17 líderes.
  (3) **T116** no se tocó: pide parar los servicios y eso corta el bróker simulado de T31 y T143.
- **Entregable 3 de T178, medido** (copia `eim_20261120-000041`): hoy **ningún líder `approved`** y
  solo 1 en `watch`, con 29 ejecuciones y 0 cotizaciones del seguidor (0,0 % de `leader_fills`); sus
  fotos son el 1,2 % y sus reconciliaciones el 5,7 %, que ya recortan los entregables 1 y 2. El detalle
  que cubre la ◆ no cuesta nada hoy. A futuro sí: el líder más activo deja 316 085 ejecuciones/día
  (~0,97 cotizaciones por ejecución, ~152 B/fila de media por reparto) ≈ 95 MB/día si se aprobara,
  frente a 0,3–7 MB/día de uno normal.
- **Archivos:** `v2/eim/data/backup.py`, `v2/eim/data/backup_dbs.py`, `v2/eim/data/backup_restore.py`,
  `v2/tests/data/test_backup_full.py`, `PLAN/STATUS.md`, `PLAN/CONDICIONANTES.md`.
  Rama `claude/t172-copia-cantera`, **PR #333** (sin fusionar: es de noche).
- **Pruebas:** gate verde por la cola en `main` (arriba). En la rama, `ruff` limpio y
  `pytest tests/data/test_backup{,_full,_service}.py -q`: 31 pasadas; gate completo por la cola
  (`20261120-023924-gate-pr333-a831`).
- **Abierto:** mientras #333 no se fusione y la API no se reinicie, la tarea diaria del informe de la
  cantera anotará `FALLO` en `data/operation/logs/cantera_informe.log` (no escribe nada ni toca la
  cantera). Ningún líder está `approved`, así que la ◆ del entregable 3 de T178 no aprieta.
- **En curso:** semana de medición de T178 hasta el 2026-11-27 (comparar las copias diarias).
- **◆ de T116, resuelta por el usuario esa misma noche:** (a) Ollama generando **no** es condición
  de verde —sus corridas quedan como medición aparte en `PLAN/notas/T116_gate.md`; los 11 casos que
  fallaron el 31-oct pasan aislados en 63 s con los servicios en marcha, así que son plazos de reloj
  con el equipo al límite y no lógica—; (b) las 3 corridas con el equipo descargado **se hacen el
  2026-11-28**, no ahora: parar los servicios corta el bróker simulado de T31 (cierra el 27-nov) y de
  T143, reinicia el servicio de líderes en mitad de la semana de medición de T178 y deja sin medir
  una hora a T187, T188, T189 y a la cantera. El 28-nov esas tres ya han cerrado y T194 y T182 se
  encienden solos a las 00:00 UTC sin reiniciar. Al pararlos, quitar antes la tarea del vigilante.
- **Siguiente paso:** fusionar #333 con el gate verde y comprobar que la copia siguiente trae
  `paper_cantera.duckdb` y `paper_t143.duckdb` en su manifiesto.

## 2026-11-20 11:05 UTC · claude-code · T80: el carril HFT tiene señal pero no paga el peaje

- **Hecho:** T80 completa (☑) con **veredicto NO SUPERA**. Variables puras en `v2/eim/hft/features/`
  (microprecio, OFI multinivel 1–5 reutilizando `_ofi_step` de T23, desequilibrio de profundidad,
  spread relativo, flujo agresor, intensidad de llegadas, RV/bipotencia con parte de salto, VPIN por
  cubos de volumen) más la **línea base del agente `microstructure` v1** como listón, con prueba de
  ausencia de look-ahead por construcción (se cambia todo lo posterior a una fila y ninguna variable
  anterior se mueve). Marco de evaluación en `v2/eim/hft/evaluation/`: Δmid con la reacción medida de
  T77, dirección neta de costos, triple barrera, llenado de cola pesimista (H5 de T77), walk-forward
  por días UTC contiguos con purga por la etiqueta y embargo de un día, IC de Spearman por día con IC
  95 % por bloques de día, Brier/pinball frente a la caminata aleatoria (C7 de T27) y **Holm sobre los
  68 intentos** declarados. Pre-registro congelado ANTES de medir
  (`v2/eim/hft/prereg/hft_ceiling_v1.json`, SHA-256 fijado en el código: editarlo hace fallar la
  carga) y registro de intentos `v2/eim/hft/attempts_t80.json`.
- **Panel:** `v2/eim/data/collectors/hft_panel.py` es el único I/O (caché Parquet por hora en
  `data/hft_panel/v1/`, ~0,2 MB/hora, derivado y reconstruible). Hizo falta un libro nuevo,
  `book_fast.py`, porque `LocalBook.top()` ordenaba todo el libro en cada evento: top-N en tiempo
  constante por listas de precios ordenadas, con test de igualdad nivel a nivel contra `LocalBook`;
  una hora pasó de minutos a ~15 s. 386 horas reconstruidas en 1 h 36 min por la cola (1 389 105 filas).
- **Resultado (una sola corrida, 92 s):** 18 días UTC (2026-11-02 → 11-19), 1 330 396 cubos
  utilizables, 12 días de prueba. **Sí hay señal**: `depth_imb`, `tilt_bps`, `ridge_all` y la línea
  base v1 pasan Holm con IC ≈ 0,14 a 1 s y ≈ 0,06 a 30 s; `spread_bps` aparece a 60 s. **Sí hay
  movimiento que pague** a 30–60 s (C1: 5–11 % de ventanas taker, 28–41 % maker). Pero el edge bruto
  por operación es de **0,05–0,16 pb** (0,1–1,0 pb en el decil de predicción más fuerte) contra **4 pb**
  del ida y vuelta maker-maker, el costo se lleva el 45–72 % del movimiento en las ventanas que pagan,
  y las pocas filas cuya predicción supera el umbral (4–707 de 1,33 M) dan IC 95 % cruzando el 0: **C3
  no se cumple en ningún horizonte ni estilo**. Lectura corta: la microestructura predice la dirección
  mejor que el azar, pero el tamaño del movimiento a esos horizontes no cubre la comisión VIP 0.
- **Archivos:** `v2/eim/hft/` (`features/`, `evaluation/`, `ceiling.py`, `ceiling_gate.py`,
  `ceiling_report.py`, `ceiling_run.py`, `edge_oos.py`, `prereg/`),
  `v2/eim/data/collectors/hft_panel.py`, `v2/eim/data/collectors/book_fast.py`, `v2/tests/hft/`,
  `v2/tests/data/test_book_fast.py`, `v2/tests/data/test_hft_panel.py`,
  `v2/reports/hft_ceiling.{md,json}`, `v2/docs/ALMACENAMIENTO.md`, `v2/docs/ARQUITECTURA.md`,
  `PLAN/STATUS.md`, `PLAN/BACKLOG.md`. Rama `claude/t80-techo`.
- **Pruebas:** `ruff check eim tests` limpio; suite completa por la cola (IDLE, un trabajo a la vez).
- **◆ Abierto, decisión del usuario:** con NO SUPERA, T80 pide elegir entre (a) archivar el carril HFT
  con el resultado honesto, como se hizo en T28, y dejar T81–T85 sin abrir; (b) redirigir y repetir la
  prueba con otra ventana: horizontes más largos (5–30 min, donde el peaje de 4 pb pesa mucho menos),
  otro símbolo, o la comisión de un nivel VIP con rebate de maker, que es lo único que cambia el
  cociente costo/bruto sin tocar la señal. No se ha fusionado nada.
- **Siguiente paso:** la decisión ◆; el marco y el panel quedan listos para repetir la prueba con otros
  costos u horizontes sin reescribir nada (basta una versión nueva del pre-registro).

## 2026-11-20 11:45 UTC · claude-code · La ◆ de T80, delegada: el carril HFT se archiva

- **Hecho:** el usuario delegó la decisión («toma tú la mejor decisión») y queda tomada y escrita en
  `PLAN/notas/T80_decision.md`: **se archiva el carril de alta frecuencia**, como se hizo con T28.
  T79 (simulador), T81 (modelos), T82 (estrategias), T84 (torneo y puerta `hft_v1`), T85
  (microestructura v2 en vivo) y T86 (integración) quedan **cerradas sin hacer** (☑ con la razón en
  su fila). T83 se queda hecha: su motor de veto es genérico y no cuelga de este carril.
- **Lo que decidió, que no es el veredicto sino su detalle:** (1) `depth_imb`, la señal más sólida
  (IC 0,0618 a 30 s y 0,0438 a 60 s, Holm < 0,02, el mejor acierto balanceado, 0,524), hace **cero
  operaciones en los tres estilos**: su predicción calibrada no alcanza los 4 pb del ida y vuelta más
  barato **ni una vez en 1,33 M de cubos** — es magnitud, no muestra, así que más días no la mueven;
  (2) donde sí hay potencia el neto es **negativo**: `ofi_top_30` a 30 s hace 151/254/384 operaciones
  y pierde −26,06/−13,90/−8,71 pb; (3) el único neto positivo llamativo (`spread_bps` a 30 s taker,
  +13,8 pb) son **18 operaciones en 5 de 12 días con acierto balanceado 0,5017**: dos episodios
  afortunados, y elegirla tras ver la tabla es la pesca que el marco de T80 existe para impedir.
- **Redirecciones descartadas con razón:** 5–30 min ya no es alta frecuencia (es el horizonte de los
  agentes que existen, y ahí va el hallazgo útil); VIP con rebate exige volumen y dinero real, contra
  la ◆ D de T145; otro símbolo exige capturar de cero y el alcance es BTC.
- **Consecuencia en el plan:** el disparador **BACKLOG T145 (4)** («A en 2027-10, con un año de libro
  L2 propio, valorar abrir T80») queda **contestado y retirado**: la restricción que manda no es la
  muestra. Reabrirlo pediría una condición distinta (otra estructura de comisiones, o un horizonte
  donde 4 pb sean marginales), no más días.
- **Lo que sobrevive, al BACKLOG y en el terreno del análisis:** `depth_imb` y `tilt_bps` **baten a la
  línea base del agente `microstructure` v1 en los cuatro horizontes**, con Holm, y la línea base
  pierde significancia pasados los 5 s (0,0116 a 30 s) mientras ellas la mantienen. Es una mejora
  medible del agente que ya existe, que es donde T145 D puso al sistema. El marco, el panel y
  `book_fast.py` se quedan: hacen barata cualquier remedición.
- **Archivos:** `PLAN/notas/T80_decision.md` (nuevo), `PLAN/STATUS.md` (7 filas), `PLAN/BACKLOG.md`,
  `PLAN/ESTADO_PROYECTO.md`, `PLAN/status.js`. Rama `claude/t80-techo`, **PR #334** (sin fusionar).
- **Pendiente de la mano del usuario:** la captura de T78 sigue corriendo y **ninguna tarea abierta la
  consume ya**, a ≈ 1 099 MB/día (≈ 33 GB a 30 días). Recomendado bajar la retención de 45 a 30 días
  (lo que BACKLOG T78 (8) dejó anotado «tras T80»); pide editar el servicio y reiniciar la captura, así
  que no se hizo aquí. **Pararla del todo no se recomienda:** es el único libro L2 propio y su costo
  marginal ya está pagado. `data/hft_panel/` (≈ 80 MB) se puede borrar cuando se quiera.
- **Siguiente paso:** fusionar #334 (gate verde, 4 021 pruebas) cuando el usuario lo autorice.

## 2026-11-20 · claude-code · T87 ☑: auditoría multiactivo, medición y ◆ aprobada (fase 17 sigue)

- **Hecho:** T87 completa salvo la ◆ del usuario. Tres entregables de auditoría y dos bancos nuevos,
  **sin tocar una línea de `eim/`** (es lo que la ficha exige).
  (1) **Matriz de reutilización** `PLAN/notas/T87_matriz.md`: una fila por módulo (núcleo, agentes,
  datos, costos/margen/simulación, ejecución, API, interfaz, Observatorio) con clase
  **R/A/C**, el acoplamiento con archivo y línea, el cambio mínimo y su riesgo para BTC/ETH; más el
  inventario exacto de literales de cripto y la cobertura de datos por clase (§7) y la lista de
  aceptación de 8 puntos (§9).
  (2) **Costo por agente** `v2/scripts/agents_cost.py` → `v2/reports/t87_agents_cost.md` (+ `.json`):
  20 agentes sobre snapshots reales de BTCUSDT en 1 h / 4 h / 1 d, 7 repeticiones tras calentamiento,
  con extrapolación a 1 000 y 10 000 instrumentos con 1 y 4 procesos.
  (3) **Portabilidad** `v2/scripts/agents_portability.py` → `v2/reports/t87_portabilidad.md`: los 11
  agentes de `candles` sobre oro (XAUUSDT), S&P 500 y Nasdaq diarios —series reales del almacén por
  T183, sin red— con BTCUSDT diario como referencia.
  (4) **◆** `PLAN/notas/T87_decisiones.md`, replanteada: tras T145 (D, solo análisis) y T163
  (ninguna hipótesis de Sharpe sobre un solo activo cripto es comprobable), multiactivo ya no es un
  buscador de ventajas sino **el único instrumento de potencia estadística** del sistema, y eso
  cambia cuatro de las cinco decisiones. Incluye la opción de **no seguir** con la fase 17, escrita.
- **Corregido de la nota de octubre:** los agentes son **20**, no 17; los de solo `candles`, **11**,
  no 10; los archivos con literales de cripto son **117** (269 apariciones, 240 líneas), no «unos
  80», más 33 en `web/src`, y solo **4** son acoplamientos de arquitectura. `eim/observability/`
  tiene **cero**. El ciclo cuesta **≈ 1,9 s**, no los 4,5 s que midió T72 con 13 agentes.
- **Hallazgos que cambian el diseño de T90–T93:**
  (a) **El embudo no se puede definir por `requires`**: los agentes «portables por dato» son el
  100 % del costo, porque el más caro —`plan`, **73 %** del ciclo— solo pide velas. Se define por
  costo medido: 13 agentes ≤ 20 ms suman 18,7 ms (1,0 %); 10 000 instrumentos en **0,05 h** frente a
  **5,35 h** con el ciclo completo.
  (b) **`run_agents` en hilos no acelera nada**: 1 986 ms en paralelo frente a 1 927 ms en serie
  (4 123 frente a 1 931 en 4 h). Son agentes ligados a CPU y el GIL los serializa: el escáner
  paraleliza **por procesos sobre instrumentos**, no por agentes dentro de un instrumento.
  (c) **`build_snapshot` no admite 1 d**: `_neighbor_candles` (`eim/data/snapshot.py:146`) levanta
  `ValueError: '1d' is not in list`. Bloqueo duro para toda clase que solo opere en diario, y no
  estaba anotado; el banco tuvo que armar el snapshot de 1 d a mano para poder medir.
  (d) **El riesgo no es el fallo, es el acierto silencioso.** Ninguno de los 11 agentes falló sobre
  oro, S&P 500 ni Nasdaq (cero excepciones, cero `no_data`), pero `vwap` publica `status="ok"` con
  sesgo −0,13 y confianza 0,60 en el S&P 500 **con una de sus cuatro anclas muerta y sin que la
  cifra se mueva**: con velas de 1 d el ancla del día UTC tiene una sola vela (σ = 0,
  `position = "SIN_DATOS"`); el agente la excluye del voto y penaliza con `len(votes)/len(PERIODS)`
  = 0,75 (`agents/vwap/agent.py:87`), pero `max_confidence = 0.6` (`params.py:49`) recorta antes,
  así que publica lo mismo que con las cuatro vivas, y `status` solo degrada por avisos de
  `partial`. (Corregido durante la sesión: que las anclas `weekly` y `quincenal` devolvieran el
  mismo número **no** es un defecto de la clase, es coincidencia de calendario —el ancla semanal es
  el lunes y la quincenal los días 1/16, y el 2026-11-16 fue lunes—; pasa ≈ 2 de cada 7 quincenas y
  también en cripto.) Y
  `bars_per_year = 8766` (`backtest/params.py:40`) **infla el Sharpe de una serie diaria de acciones
  ×5,9** (√(8766/252)). De ahí el punto 4 de la lista de aceptación: un agente sin el dato que
  declara necesitar no corre; sale `no_data` con motivo, nunca un número silencioso.
  (e) `technical` degrada en las cuatro series, **BTCUSDT incluido**, por falta de marcos vecinos y
  de `taker_buy_v`: en cripto es transitorio, en acciones e índices es **permanente**.
- **Archivos:** nuevos `PLAN/notas/T87_matriz.md`, `PLAN/notas/T87_decisiones.md`,
  `v2/scripts/agents_cost.py`, `v2/scripts/agents_portability.py`,
  `v2/reports/t87_agents_cost.md`, `v2/reports/t87_agents_cost.json`,
  `v2/reports/t87_portabilidad.md`; tocados `PLAN/STATUS.md` (T87 ☐→◐), `PLAN/BACKLOG.md`,
  `PLAN/BITACORA.md`, `PLAN/ESTADO_PROYECTO.md`, `PLAN/roadmap.html`.
- **Pruebas:** gate **verde** desde `v2/`. `ruff check eim tests` limpio; `pytest -q` por la cola en
  IDLE (`20261120-114713-gate-t87-ba3e`: 1 431 s, **1 pausa** que `--retry-paused 1` reintentó sola,
  rc=0; `--min-ram-mb 2500`, con los servicios en marcha). La rama no cambia ningún `.py` de `eim/`
  ni de `tests/` respecto de `main`, así que esa corrida es la misma que la de `main`. Los dos bancos corrieron por
  `eim.operation.priority run batch`. Ninguno pide red: la portabilidad lee `data/intermarket/` y el
  costo mide `context` **sin analizador LLM** a propósito.
- **Abierto:** 5 puntos en `BACKLOG.md` (el `vwap` que duplica anclas, la familia de flujo ausente de
  forma permanente, `bars_per_year` por calendario, el `Literal["BTCUSDT"]` de
  `nursery/prereg.py:125` que T95 tiene que abrir, y si `v2/scripts/` entra en el gate).
  Las condiciones de uso de Yahoo (`yfinance`, de donde salen S&P 500 y Nasdaq) **siguen sin
  verificar en la fuente**: es T88, y si no pasan, el orden de clases de la ◆ cambia.
- **◆ RESUELTA EL MISMO DÍA — el usuario aprobó las cinco** («Sí, apruebo», las recomendaciones de
  la nota, no las alternativas), así que **T87 pasa a ☑, la fase 17 sigue** (descartada la salida de
  cerrarla) y **T89–T100 quedan desbloqueadas**. Queda fijado: (1) investigación global con
  **ejecución solo simulada**, sin intermediarios ni cuentas nuevas (T103 a BACKLOG hasta que una
  clase demuestre valor medido); (2) horizontes **1 h–1 d con `1d` de primera clase**, lo que obliga
  a T90 a arreglar `build_snapshot` y a sacar `1d` de `STORE_ONLY_TF_MS`; (3) **solo datos públicos
  y gratuitos** con licencia verificada en la fuente, sin suscripciones hasta que una clase
  demuestre valor; (4) **orden nuevo** por potencia ganada por unidad de trabajo, no el de octubre:
  cripto completo de Binance → índices en diario (S&P 500, Nasdaq, oro) → acciones y ETF líquidos en
  diario → FX mayores → futuros tradicionales → renta fija, derivados y opciones **solo viabilidad**;
  (5) la **lista de aceptación de 8 puntos** (`T87_matriz.md` §9) como requisito vinculante para que
  una clase entre y molde de T97–T100. Anotado en las filas de T88–T97 de `STATUS.md` lo que cada
  una hereda de esta ◆.
- **Condición viva de la aprobación:** las condiciones de uso de **Yahoo** (`yfinance`) siguen sin
  verificar; es el encargo concreto que la ◆ le deja a **T88**. Si no pasan, el 2.º puesto del orden
  de clases pierde sus datos gratuitos y hay que revisarlo.
- **En curso:** nada de código.
- **Siguiente paso:** **T89**, registro universal de instrumentos y calendarios — es quien sustituye
  a `SYMBOLS`/`FOCUS` de `data/timeframes.py` (61 importadores) y quien da el calendario de sesiones
  del que dependen `find_gaps`, el ancla de `vwap` y la anualización. Antes, fusionar el PR #336
  (gate verde), que está abierto sin fusionar a propósito.

## 2026-11-20 · claude-code (nube) · T66 ◐: lectura visual de video construida; falta la muestra ◆
- **Hecho:** fotogramas candidatos (escenas por dHash + rejilla, muestreo mínimo, sin casi idénticos, tope de T62), lectura en tres capas (OCR, visión clásica en numpy, modelo visual opcional con caja o cita por elemento), validación determinista (acuerdo OCR/visión o rango real del activo; indicadores recalculados con `eim.indicators`), contrato `VisualObservation`, tabla solo-añadir `video_observations` (`data/video/visual.duckdb`, base propia para no chocar con el servicio de T64), CLI `python -m eim.video.visual` e informe con umbrales fijados antes de medir.
- **Archivos:** nuevos `v2/eim/core/video.py`, `v2/eim/video/visual/` (11 módulos, ≤ 300 líneas), `v2/eim/data/video/frames.py`, `v2/eim/data/video/observations.py`, `v2/tests/video/visual/` (4 archivos), `v2/tests/fixtures/video/labels/README.md`, `v2/reports/video_visual_eval.md`; tocados `PLAN/CONTRATOS.md`, `v2/docs/ALMACENAMIENTO.md`, `v2/docs/SEGURIDAD.md`, `PLAN/STATUS.md` (T66 ☐→◐), `PLAN/CONDICIONANTES.md`, `PLAN/BACKLOG.md`, `PLAN/status.js`.
- **Pruebas:** en la nube de Claude no había `ruff`, `duckdb` ni `fastapi` (sin red para instalarlos): pasaron 25 de las 26 pruebas nuevas (la de `frames.py` con OpenCV 5 y un `duckdb` simulado solo para importar); la de la tabla se salta sin `duckdb` y no corrió. Revisión manual de imports, f-strings y líneas ≤ 100. **El gate completo queda por correr en un equipo** (`python -m ruff check eim tests && python -m pytest -q`); ningún archivo existente de `eim/` cambió, solo se añadieron.
- **Abierto:** BACKLOG T66 (1)–(6). **◆:** ≥ 40 fotogramas reales etiquetados a mano, solo de material permitido (propio, aportado o con permiso escrito); `eval` en `juanpablo-cpu` con RapidOCR; el usuario decide si la lectura visual es fiel y qué tipos pasan a T67.
- **Siguiente paso:** correr el gate en un equipo; etiquetar la muestra (formato en el README de las etiquetas) y medir.
## 2026-11-20 11:55 UTC · claude-code · La retención de la captura: medida, se queda en 45 días

- **Hecho:** el usuario delegó también esta decisión. Antes de decidir se midió, que es lo que pedía
  el propio `BACKLOG` T78 (8) («bajar a 30 **si hace falta**», vigilando `free_gb`): el resumen de QC
  da **435,5 GB libres** y una proyección de **51,8 GB a 45 días** (12 %), con 21,8 GB ocupados. El
  «81 GB libres» que motivaba la nota ya no es el equipo que hay, así que **no se toca nada y no se
  reinicia la captura**. La recomendación que esta misma sesión había dado dos mensajes antes (bajar a
  30) era anterior a medir y queda corregida en los tres sitios donde estaba escrita.
- **Por qué no es neutral dejarlo:** reiniciar la captura es lo que ha costado ventanas enteras en
  este proyecto (T147, T148; de ahí que los reinicios se declaren con `--maintenance`). Gastar ese
  riesgo para liberar disco que no falta es un mal cambio. Y los 45 días son el único libro L2 propio,
  que es justo lo que querría el único consumidor que queda (`depth_imb` y `tilt_bps` en el agente
  `microstructure`, en el BACKLOG). Se revisa si `free_gb` baja de ~100 GB.
- **Observado de paso, anotado sin abrir tarea:** la ventana viva de 72 h está al **86,1 %** (62 de 72
  horas completas), lejos del 99,2 % con que T78 cerró; la mejor ventana auditada (148 h al 99,32 %,
  2026-11-11 → 11-17) sigue siendo la del expediente y no cambia. Horas incompletas: 11-17T22, el
  bloque 11-18T07→T12 (seis seguidas), 11-19T13 y hoy 11-20T06 y T07. `usage incidents` da el ciclo
  lento de hoy a las 08:00 UTC **con el equipo en reposo** (top de CPU System, explorer, svchost; sin
  carga ajena), así que no es presión de trabajos pesados sino del lado de la captura o del exchange.
  `gaps_by_cause`: 46 silencio, 53 desconexión, 0 sin detectar, 2 reinicios.
- **Lo que sí fue carga, para que conste:** los dos `reinicio_salida` de hoy llevan al lado procesos
  fuera de la cola — un `pytest -q` suelto a las 02:59 UTC, que con toda probabilidad fue de esta
  sesión durante el desarrollo de T80, y un `priority run batch` del worktree
  `t87-multiactivo-auditoria` a las 11:32. El primero es exactamente lo que `~/.claude/CLAUDE.md`
  manda pasar por la cola; el resto de esta sesión (panel, techo y gate) sí fue por ella.
- **Archivos:** `PLAN/BACKLOG.md`, `PLAN/ESTADO_PROYECTO.md`, `PLAN/notas/T80_decision.md`.
  Rama `claude/t80-retencion` (solo documentos, ni una línea de código).
- **Siguiente paso:** nada pendiente de T80. Limpiado: el worktree `t80-techo` se borró y su
  rama, entera en `main` por el PR #334, también (local y `origin`). Esta rama se rehizo sobre
  `main` tras los PR #336 (T87) y #337 (T66), que tocaban la misma cabecera y la misma bitácora.

## 2026-11-20 · sesión web «La Cantera en la barra superior, con la cara del bróker simulado»
- **Hecho:** a pedido del usuario. (1) **Validado T170:** está cerrada (☑) y la cantera opera hacia adelante desde el alta 2026-11-17 03:25:17 UTC, pero solo en `juanpablo-cpu` (`EIM_NURSERY=1` es variable de usuario allí); en la portátil sigue en 0 a propósito, para no tener dos canteras con relojes distintos para el mismo pre-registro. El texto «se enciende en T170» de `GET /v2/nursery` con la cantera apagada era viejo: ahora dice que no corre en este equipo y dónde corre. (2) **La pestaña «Cantera» sale de las pestañas inferiores** y pasa a la barra superior, junto a «Mapa del sistema» (`views.ts` maneja las dos vistas: con una abierta la mesa se oculta). (3) **Se presenta como el bróker simulado:** balance de operaciones ganadas frente a perdidas (mismas piezas y clases que `paper_balance.ts`, con barras por agente, acierto frente al necesario, ventanas Todo/30 d/7 d/24 h) y «Capital por agente» (suma de las cuentas de sus prospectos, % frente a su capital inicial) en SVG propio, **sin el gráfico de TradingView**; debajo, el escalafón de T171 sin cambios. Sin botón «Actualizar»: la cantera opera sola en el servicio y la vista se refresca sola cada 30 s mientras está a la vista. (4) **La web habla con la API por el mismo origen** (`vite.config.ts` reenvía `/v2`, HTTP y WebSocket, al puerto 8000): el navegador integrado de Claude bloqueaba las peticiones de la página al puerto 8000 (`ERR_BLOCKED_BY_CLIENT`) y toda la mesa salía «SIN CONEXIÓN».
- **Archivos:** `v2/eim/nursery/balance.py` (nuevo, puro), `v2/eim/nursery/desk.py` (`summary["balance"]`), `v2/eim/api/nursery.py` (texto con la cantera apagada); web: `index.html`, `vite.config.ts` (nuevo), `src/views.ts`, `src/main.ts`, `src/api.ts`, `src/more_api.ts`, `src/cantera_ui.ts`, `src/cantera_api.ts`, `src/cantera_balance.ts` y `src/cantera_curve.ts` (nuevos), `src/cantera.css`; `PLAN/CONDICIONANTES.md`.
- **Pruebas:** `tests/nursery/test_balance_cantera.py` (balance como el del bróker, suma por agente igual al libro, texto sin «se enciende en T170»). En la sesión: tipos con tsc estricto y render con un libro sintético (captura). En el equipo: ruff, pruebas de la cantera y de la API, pruebas que leen la web y `npm run build`.
- **Abierto:** en `juanpablo-cpu`, traer `main` y reiniciar la API para ver el balance con los datos reales (condicionante T171). **Siguiente paso:** ninguno obligatorio en la portátil (no se reinicia la API: es solo interfaz y el texto nuevo entra en el próximo reinicio).

## 2026-11-20 · claude-code (nube) · T66: arreglos tras el gate en la portátil
- **Contexto:** el PR #337 se fusionó (squash) antes de estos arreglos, así que `main` quedó con dos pruebas en rojo; este PR las corrige.
- **Gate en la portátil (2026-11-20, 10:45 hora local, copia aparte en `%TEMP%`, sin tocar main ni los servicios):** `ruff` limpio; pytest completo sobre `ab87093` con **3 fallos**: (1) mi prueba de la tabla daba por aceptado un titular (fallo de la prueba, no del código; corregida); (2) `tests/observability/test_catalog.py` exigía que `video.scenes` (T66) siguiera pendiente → el catálogo lo marca ya como construido; (3) `test_emit.py::test_cycle_overhead…` (117,8 ms > 50 ms), una medición de tiempo que falló con el equipo cargado y no tiene relación con T66. Sobre `7c51944`: `ruff` limpio y las pruebas de T66, el catálogo y `test_emit` en verde (52 pasan, 1 saltada: la de `frames.py` porque la portátil no tiene `cv2`).

## 2026-11-20 · sesión web «Espejo en vivo de la cantera en la portátil»
- **Hecho:** a pedido del usuario («una copia en vivo de la cantera en mi laptop aunque se ejecute en `juanpablo-cpu`»). Nuevo `v2/eim/nursery/mirror.py`: el equipo que corre la cantera (`EIM_NURSERY=1`) publica la foto de la pestaña (balance, capital por agente, escalafón y latido; sin curvas por cuenta ni eventos) en la rama `cantera/espejo` del repo privado de la experiencia compartida, tras cada cálculo nuevo, como mucho cada 15 min y al menos cada hora (commit raíz + `push --force`: solo queda la última foto, nada crece). Los demás equipos la traen cada 5 min y la API la sirve en `GET /v2/nursery` con `mirror` (equipo y hora); la pestaña muestra «espejo en vivo de juanpablo-cpu · foto hh:mm (hace N min)». Solo lectura: no hay segunda cantera ni otro reloj para el pre-registro. La ficha del prospecto sigue abriéndose solo en el equipo que la corre. `EIM_NURSERY_MIRROR=0` lo apaga (`EIM_NURSERY_MIRROR_URL`, `EIM_NURSERY_MIRROR_S`, en `docs/OPERACION.md`). De paso, `cantera_api.ts` ya no toma una página HTML por datos (pasaba con la interfaz sin reiniciar tras `vite.config.ts`).
- **Archivos:** `v2/eim/nursery/mirror.py` (nuevo), `v2/eim/api/nursery.py`, `v2/eim/api/main.py`, `v2/eim/api/config.py`, `v2/docs/OPERACION.md`, `v2/eim/web/src/cantera_ui.ts`, `src/cantera_api.ts`, `PLAN/CONDICIONANTES.md`.
- **Pruebas:** `tests/nursery/test_mirror.py` (ida y vuelta por un repo git local, una sola foto en el remoto, fallos anotados sin romper, papel según dónde corre, API en modo espejo). En la sesión: las de git pasan; tipos con tsc y render de la cabecera del espejo.
- **Abierto:** en `juanpablo-cpu`, traer `main` y reiniciar la API (condicionante T171); su cuenta de git necesita escribir en `Santivego/eim-shared-data`. **Siguiente paso:** comprobar en la portátil que llega la primera foto.
## 2026-11-20 13:40 UTC · claude-code · T88: 246 perpetuos TradFi en Binance, ninguno con un año de histórico

- **Hecho:** T88 completa, salvo la ◆. Auditoría en la fuente de **12 repositorios** y **23 proveedores**
  de datos, más la cobertura real de Binance y las cuentas de papel de los intermediarios, en el formato de
  T04/T33: alertas primero, tabla de veredictos con modo **A usar / B proceso aislado / C referencia /
  D descartar**, y lo no verificado declarado como tal en tres secciones. Clones superficiales y aislados en
  `C:	88clones` (fuera del proyecto, desechables): **no se instaló ni se ejecutó nada de terceros, no se
  abrió ninguna cuenta, no se pidió ninguna clave y no se sorteó ninguna verificación anti-bot.** Cuatro
  grupos en paralelo (un subagente por grupo, como preveía la tarea) y verificación propia de todas las
  afirmaciones de peso antes de darlas por buenas.
- **Lo que más cambia el plan — Binance tiene 246 perpetuos TradFi vivos, no cinco.** `exchangeInfo` trae un
  tipo de contrato propio, `TRADIFI_PERPETUAL`, que `eim/data/` no conoce: 209 acciones y ETF de EE. UU., 15
  de Hong Kong, 8 de materias primas, 8 de Corea, 3 pre-OPV, 2 de China y 1 de FX, con **39 250 M USDT/24 h**,
  casi tanto como los 567 perpetuos de cripto. Corrige el supuesto de T87 §4. **Pero ninguno llega a un año
  de histórico** (alta entre 2025-12-11 y hoy; mediana **134 días**; solo 52 pasan de 180), así que se pueden
  **observar** en T93 y no **validar** en T95/T97/T101 sin recalcular la potencia. Y **sus comisiones no se
  pudieron verificar** (la página de parámetros se renderiza por JavaScript y da «No Data»): sin esa cifra,
  T92 no modela el costo de la clase y no hay veredicto de rentabilidad posible. No se asumió la tabla de
  cripto.
- **El contrato no cierra aunque su subyacente sí.** `/fapi/v1/tradingSchedule` publica seis calendarios
  (`EQUITY`, `COMMODITY`, `FX`, `HK_EQUITY`, `KR_EQUITY`, `CN_EQUITY`) con sesiones `REGULAR`/`PRE_MARKET`/
  `AFTER_MARKET`/`OVERNIGHT`/`NO_TRADING`, pero son las del **subyacente**: en 400 velas de 1 h hay **cero
  huecos y cero velas vacías**, también durante las ~48 h de cierre semanal. Medido sobre 1 500 velas y 9
  cierres: recorrido medio del 0,7–2,6 % con el mercado cerrado, liquidez al **6–28 %** de la de mercado
  abierto (BTCUSDT conserva el 42 % en la misma ventana, que es el efecto fin de semana puro) y salto en la
  primera hora tras reabrir con **p90 de 1,63 % en `CLUSDT`**. Esto **invierte** el punto 4 de T87 §2: no hay
  huecos que confundir con falta de dato (`find_gaps` sigue siendo correcto aquí), lo que hay es precio
  formándose sin subyacente. T89 necesita **dos calendarios por instrumento**. El precio sale de un índice de
  proveedores privados (`dxfeed`, `kaiko`, `pyth_pro`, `massive` con un *fair market value*, y el propio
  `binance_future` al 0,8 %), ninguno auditable desde EIM.
- **Repos:** entran `exchange_calendars` (Apache-2.0) como **autoridad de calendarios** —es la única que
  distingue **por excepción** «fuera de horizonte» de «no es sesión», que es justo lo que el almacén
  necesita—, `pandas_market_calendars` (MIT + NOTICE Apache-2.0) como complemento, y `PyPortfolioOpt` (MIT,
  cero aciertos en los diez patrones de riesgo) para T96. `Riskfolio-Lib` es BSD-3 **pero arrastra `vectorbt`
  (Commons Clause) como dependencia obligatoria** → venv aparte. NautilusTrader queda en lectura: su rueda
  cp312 existe en 1.231.0 pero la v2 exige ≥3.13, copiar su código contagiaría LGPL, y **no tiene clase de
  renta fija**. **OpenBB descartado** (250 paquetes en el lock, `eval()` en producción que escribe módulos
  Python en disco, y tres licencias en tres años: MIT → AGPL-3.0 → Apache-2.0 solo desde 5.0.0). QuickFIX y
  QuestDB descartados, como ya apuntaba T87 §5.
- **Proveedores:** las únicas de nivel 2 limpio y gratis son las oficiales —**BCE, Frankfurter, FRED/ALFRED y
  US Treasury**—, y las comprobé respondiendo **sin clave** (EUR/USD 1,1789 del 1999-01-04 por dos vías
  independientes; curva par de 14 plazos actualizada hoy). **`yfinance` descartado**: es dependencia de
  producción de EIM hoy, funciona (v1.6.0 devuelve `^GSPC` y `^IXIC`), pero **no tiene licencia de datos** y
  los Términos de Yahoo prohíben la recolección automatizada y crear archivos con su contenido. Renta
  variable no tiene fuente limpia gratis: EODHD es el **único** proveedor que autoriza por escrito guardar
  los datos. **No existe** fuente gratuita de futuros continuos con *roll* documentado → T99 sin histórico
  utilizable. FMP prohíbe descargar y obliga a borrar la caché; Nasdaq Data Link ya no es gratuita; Polygon
  es ahora Massive; Stooq exige navegador (verificado).
- **Dos alertas antiguas cerradas:** la **3 de T04** —OpenBB **no** es un typosquat: es el mismo repositorio
  trasladado (id 323048702, creado 2020-12-20, 75 595 estrellas conservadas), fusión OpenBB + BrightQuery—, y
  la **10 de T33** —los términos de Binance Vision ya no son borrador: «Version 1.0, Last Updated: August 26,
  2026», **CC BY-NC-SA 4.0**, que permite el *backtesting* histórico personal por escrito y **prohíbe la
  ejecución en real y la distribución de señales**; dos condiciones duras quedan escritas para T103 y para
  cualquier derivado que se publique.
- **Archivos:** `PLAN/notas/T88_auditoria.md` (nuevo, 804 líneas), `PLAN/notas/T88_decisiones.md` (nuevo, la
  ◆), `PLAN/STATUS.md` (fila T88), `PLAN/BACKLOG.md` (4 entradas).
- **Pruebas:** gate verde por la cola (IDLE, un trabajo a la vez): `ruff check eim tests` sin avisos y 4 021 pruebas pasadas, 7 omitidas, rc=0 en 1 301 s (`v2/data/jobs/out/20261120-133610-t88-pytest-531f.log`). Nota: la cola corre el `python` del PATH, no el del venv; hay que pasarle el intérprete absoluto.
  T88 no toca código: no hay cambio que pueda romperla.
- **◆ RESUELTA el 2026-11-20: el usuario APROBÓ la lista** (pregunta 1), así que T88 queda ☑ y los apartados 1
  y 2 de `T88_decisiones.md` son la lista de dependencias de T89–T100, con los descartes del 3 en firme
  (§7 de la nota).
- **Abierto / en curso:** las preguntas 2, 3 y 4 de la ◆ siguen sin respuesta y no bloquean T89. Mientras: no
  se contrata ningún proveedor de pago (T97 sin proveedor de acciones), `yfinance` sigue en producción sin
  licencia de datos, y los 246 perpetuos TradFi se observan en T93 sin veredicto de rentabilidad. Dos deudas
  del código al BACKLOG: sustituir `yfinance` por `SPYUSDT`/`QQQUSDT` de Binance en el visor, y corregir las
  menciones a Polygon y Nasdaq Data Link.
- **Siguiente paso:** T89 (registro de instrumentos), que ya tiene su dependencia aprobada; necesita dos
  calendarios por instrumento y conocer el tipo `TRADIFI_PERPETUAL`.

## 2026-11-20 17:50 UTC · claude-code · T89: el instrumento pasa a ser un dato, no una constante
- **Hecho:** registro universal de instrumentos y calendarios, la primera pieza de la fase 17 tras la ◆ de
  T87. Modelo `Instrument` (pydantic `frozen`, `schema_version` 1.0.0) con `id` estable
  (`crypto.binance.usdm.BTCUSDT`, `index.yahoo.^GSPC`), clase, estructura de mercado, reglas del contrato,
  **dos calendarios** (contrato y subyacente), `tradable_level` (niveles de T88) y `data_capabilities`.
  Catálogo en DuckDB (`data/instruments.duckdb`) con historia fechada e idempotencia. Calendarios con
  `exchange_calendars` 4.13.3 (lo aprobado en T88, extra `calendars`), `24/7` con regla propia.
- **Lo que decide de verdad:** `classify_absence` distingue **«cerrado» de «sin datos»**, que es lo que
  `find_gaps` (T90) necesitaba y hoy no tenía; y las capacidades declaradas son la base de la regla de T91
  (un agente sin su dato no corre). Los índices de Yahoo entran como **nivel 1** y **sin volumen declarado**
  —el de `^GSPC` es suma de componentes—, así que `vwap` y la familia de flujo de `technical` quedan fuera
  de esa clase **por contrato**, no por suerte: es el «acierto silencioso» de T87 §9 cerrado en el dato.
  Los 247 perpetuos TradFi entran como nivel 1 (T88: comisiones sin verificar y haría falta firmar
  `POST /fapi/v1/stock/contract`).
- **Catálogo real, no de ejemplo:** 965 fichas. 956 de `exchangeInfo` (701 cripto nivel 2, 239 acciones,
  8 materias primas, 3 índices y 1 FX TradFi de nivel 1, 4 trimestrales; 819 activos, 138 en liquidación,
  1 pendiente — el sesgo de supervivencia a la vista), los 2 índices de Yahoo y 7 pares mayores de FX del
  BCE vía Frankfurter. Correr `discover` dos veces no cambia nada ni duplica historia.
- **Compatibilidad:** `SYMBOLS` y `FOCUS` de `data/timeframes.py` se **derivan** del registro sin cambiar de
  valor (`("BTCUSDT","ETHUSDT")`, `("BTCUSDT",)`), así que ni la API ni los servicios cambian de
  comportamiento y **no hace falta reiniciar nada**. La capa curada (`registry.curate`) evita que el
  descubrimiento borre lo que la fuente no puede saber (el subyacente CME del oro, el alias `SP500`).
- **Dos cosas que la realidad corrigió:** Binance lista un símbolo con caracteres chinos (`币安人生USDT`), así
  que el `id` admite letras de cualquier alfabeto (no puntos: el id tiene que partirse por el último sin
  ambigüedad); y construir un calendario de bolsa cuesta ~1,5 s, así que se cachea por años enteros —barrer
  365 ventanas pasó de 6,5 s a 0,28 s, que es lo que `find_gaps` va a hacer miles de veces.
- **Archivos:** nuevos `v2/eim/instruments/{__init__,models,calendars,calendar_specs,registry,discovery,__main__}.py`
  y `v2/eim/data/instruments_store.py`; tests `v2/tests/instruments/` (4 archivos) y
  `v2/tests/data/test_instruments_store.py`; fixtures reales en `v2/tests/fixtures/instruments/`
  (`exchangeInfo` recortado a 10 símbolos con un caso de cada cosa, y las 30 divisas de Frankfurter).
  Tocados: `v2/eim/data/timeframes.py` (9 líneas), `v2/pyproject.toml` (extra `calendars`),
  `PLAN/CONTRATOS.md` (ampliación de la fase 17), `v2/docs/NUEVO_AGENTE.md` (§2 bis: un instrumento se
  registra, no se codifica).
- **Pruebas:** 111 pruebas nuevas (esquema, migración de los símbolos de hoy, calendario con festivo, media
  jornada, cambio de hora y fin de semana, descubrimiento con respuestas simuladas sin red, idempotencia de
  altas y bajas). Gate completo por la cola en IDLE. Los calendarios de bolsa se omiten si falta el extra
  `calendars`; `24/7` se prueba siempre.
- **Abierto:** la línea de órdenes de la cola corre el `python` del PATH, no el del venv (hay que pasarle el
  intérprete absoluto; ya anotado en T88). `exchange_calendars` quedó instalado en este equipo, no en la
  portátil: allí los calendarios de bolsa se omiten hasta correr `pip install -e .[calendars]`.
- **Siguiente paso:** T90 (contratos de datos multifuente, almacén y calidad), que es quien usa
  `expected_bars`/`classify_absence` en `find_gaps`, arregla `build_snapshot` para `1d` y saca `1d` de
  `STORE_ONLY_TF_MS`.

## 2026-11-20 · sesión Plan de automatización del cerebro (T197–T205)
- **Hecho:** a pedido del usuario se inventariaron los procesos manuales (guiones `aplicar_*.cmd`, reinicios parciales, activaciones por equipo, comprobaciones tras encender, gate en trozos, cierres por fecha, mantenimiento de la hoja de ruta, diagnósticos sueltos) y se abrió la fase 32 con T197–T204; a pedido del usuario, T205 (orquestador y vigía de la automatización) va primero y todas se registran en él.
- **Archivos:** `PLAN/T197.md`–`PLAN/T205.md`, filas en `STATUS.md`, fase 32 en `00_MASTER.md`, `status.js`/`roadmap.html`.
- **Pruebas:** solo plan; sin código.
- **Abierto:** todas ☐. Lo que reinicie servicios nace apagado hasta el cierre de T31 (2026-11-28).
- **Siguiente paso:** empezar por T205 y luego T197 + T200 (despliegue y autochequeo), luego T198.

## 2026-11-20 · sesión Incidente «la app está caída» → T206
- **Hecho:** el usuario avisó de que la app estaba caída. Dos fallos a la vez en `juanpablo-cpu`: (1) Vite
  (5173) no existía — arrancó a las 18:37 UTC y murió sin dejar nada en `web.err.log` (0 bytes); se relanzó
  con `servicio_continuo.ps1 -ConWeb`. (2) La API respondía, pero `GET /v2/snapshot` llevaba colgado desde
  las 19:11 UTC (3 h 30 min) por el candado **global** de `HistoryLoader.ensure()`; se reinició matando el
  uvicorn (el vigilante lo relanzó solo) y volvió a responder. Como la web solo abre el WebSocket en vivo
  **después** del snapshot (`web/src/main.ts:177`, `:188`), la mesa se quedaba en «SIN CONEXIÓN» con precio
  `—` mientras `/v2/health` daba todos los componentes VIVO. Verificado en el navegador: EN VIVO con precio.
- **Archivos:** `PLAN/T206.md` (nueva, fase 21), fila en `STATUS.md`, fase 21 ampliada en `00_MASTER.md`,
  `status.js`/`roadmap.html`. Sin tocar código del producto.
- **Pruebas:** ninguna (incidente y plan). Medido en vivo: snapshot 24 s en frío y hasta 64 s con varias
  pestañas; la mesa llega a EN VIVO a los 60–70 s; WS de la API sano (54 mensajes en 20 s).
- **Abierto:** T206 ☐. La API llegó a 3,6 GB a los 7 min y los líderes a 2,0 GB (2,7 GB libres de 16,
  CPU 82 %); el vigilante relanzó la API 3 veces el 2026-11-20 (código 4294967295); `vigilante.err.log` con
  139 246 líneas iguales (7,5 MB) y sin rotación. En la carpeta principal quedan 6 archivos con cambios sin
  confirmar que impiden que `sincronizar_main.ps1` avance `main` (lleva desde las 20:34 UTC sin actualizar).
- **Siguiente paso:** T206, empezando por abrir el WebSocket en paralelo al snapshot (arregla el síntoma) y
  luego el candado por serie y la medición de `build_snapshot`.

## 2026-11-21 02:24 UTC · claude-code · T62: la postura de YouTube se reabre y cambia (◆ del usuario)
- **Hecho:** el usuario preguntó si servían cinco repositorios (yt-dlp, Pinchflat, TubeArchivist,
  MeTube, ytdl-sub) para la descarga periódica de la fase 14. Al revisarlos apareció que la ◆ de T62 ya
  estaba decidida el 2026-11-07 («se cumplen los Términos»: ni `yt-dlp` ni `youtube-transcript-api`), y
  con ella **T65 y T67–T69 no podían correr sobre canales ajenos**, porque `captions.download` de la API
  oficial solo baja subtítulos de videos propios. El usuario reabrió la decisión y **aceptó los puntos 3
  y 4** de la propuesta original: fines académicos, no comercial, sin redistribución.
- **Lo que queda escrito sin adornos:** los Términos de YouTube no tienen excepción académica ni por uso
  no comercial, así que es un **incumplimiento contractual asumido**, no una excepción legal; la
  exposición real es bloqueo de IP y cancelación de la clave de la Data API. Lo que sostiene la intención
  son los controles: nada audiovisual a git, audio a carpeta temporal con borrado verificado en el test,
  `yt-dlp` en proceso aislado (`YTDLP_NO_PLUGINS`, `--ignore-config`, versión fijada, sin `-U`), solo
  audio. **Límites que no se cruzan:** sin cookies ni cuenta, sin proxies rotativos ni evasión de bloqueos
  o puertas de edad, ritmo bajo en cola nocturna, solo los canales de la lista de T64, y frenar con
  alerta si YouTube bloquea.
- **De los cinco repositorios, uno:** `yt-dlp`, que ya estaba auditado en T62 (Unlicense, `2026.10.26`).
  Los otros cuatro son envoltorios suyos que **guardan biblioteca permanente** (lo más explícitamente
  prohibido, III.E.1.a) y añaden servicio web con Docker en un equipo de 4 núcleos que sostiene la
  captura HFT; su programación periódica ya la dan T64, T70 y el director de recursos de T126.
- **Archivos:** `v2/docs/SEGURIDAD.md` (§ «Videos de YouTube» reescrita, postura anterior conservada por
  trazabilidad), `PLAN/STATUS.md` (◆ de T62), `PLAN/T65.md` (aviso de postura al inicio; el archivo era
  del 19-oct y contradecía lo vigente), `PLAN/BACKLOG.md` (3 puntos abiertos).
- **Pruebas:** ninguna; solo documentos y plan, sin tocar código. El gate no cambia.
- **Abierto (BACKLOG):** procedimiento de actualización de `yt-dlp` (fijar versión choca con los
  extractores que YouTube rompe); medir con `captions.list` cuántos videos de la lista tienen subtítulos
  publicados, que decide cuánto cae en el camino de audio (0,38 h/h frente a 0,20 h/h); registrar el
  motivo de omisión por canal, porque un canal que bloquea sesga la muestra de T69.
- **En curso:** nada. Confirmado en `main` de la carpeta principal por decisión delegada del usuario
  («toma la mejor decisión»): son seis archivos de documentos, sin código, y dejarlos sucios aquí choca
  con `sincronizar_main.ps1`, que hace `pull` cada 5 min sobre esta misma carpeta. Antes de confirmar
  hubo que **ponerse al día y re-añadir** (origin/main iba 4 commits delante con T197–T206, que tocan
  `BITACORA.md`, `STATUS.md` y `status.js`): nada se fusionó.
- **Siguiente paso:** T65 (☐) ya puede implementarse con la postura vigente; antes, los tres puntos del
  BACKLOG, sobre todo el procedimiento de actualización de `yt-dlp`.

## 2026-11-21 · sesión T206 criterio 1 — el vivo deja de esperar al histórico
- **Hecho (◆ del usuario, «WS en paralelo»):** `load()` (`eim/web/src/main.ts`) abría el WebSocket
  **después** de `await fetchSnapshot(...)`, así que mientras el snapshot tardaba —14 s de trabajo
  real, 30–93 s en la API viva bajo carga— la barra decía «Sin conexión» con el precio en `—`
  aunque la API estuviera sana. Ahora el socket se abre antes del `await`. Además: el fallo del
  histórico tiene su propio aviso (`#banner-hist`, ámbar) y ya no escribe en el `#banner` que pinta
  `paintLive`; `paintLive` distingue «Conectando…» (aún no se ha intentado el enlace) de «Sin
  conexión» (se intentó y no hay), para no enseñar un corte falso al cargar; y el precio del
  snapshot no pisa un tick en vivo que haya llegado antes (`lastClose === null`).
- **Archivos:** `v2/eim/web/src/main.ts`, `v2/eim/web/index.html`, `v2/eim/web/src/style.css`,
  `v2/tests/architecture/test_t206_vivo_no_espera_historico.py`, `PLAN/STATUS.md` (T206 ☐→◐),
  `status.js`/`roadmap.html`.
- **Pruebas:** 6 nuevas (guardián de regresión sobre la fuente: el orden de `openStream` y del
  `await`, los dos avisos separados, un solo socket por carga) en verde por la cola;
  `tsc --noEmit` limpio; `ruff` limpio; gate completo por la cola (`gate-t206-ws-paralelo`).
  **Verificado en el navegador** contra la API viva, con un Vite temporal en 5174 (receta de
  «Verificar la web de un worktree»): **EN VIVO con precio a los 1 221 ms** con los dos
  `/v2/snapshot` todavía en vuelo; con `/v2/snapshot` colgado a propósito, a los 13 s seguía EN VIVO
  con precio y sin aviso falso; con el snapshot fallando, EN VIVO + solo el aviso del histórico;
  tres cambios de marco → 3 sockets abiertos, 2 cerrados, 1 vivo (sin huérfanos ni duplicados).
- **Abierto:** esto quita el síntoma, no el costo: `/v2/snapshot` sigue en ~14 s de trabajo real
  (el reparto medido está en la entrada siguiente y lo que falta, en `PLAN/BACKLOG.md`).
- **Siguiente paso:** los criterios que quedan de T206 (medir `build_snapshot` por tramos en el
  registro, memoria de la API, `/v2/health` que note una ruta colgada y rotación de
  `vigilante.err.log`).

## 2026-11-21 · T206 — dónde se va el tiempo del snapshot (y la poda que se probó y se descartó)
- **Hecho:** se midió el reparto de `build_snapshot` (BTCUSDT 1h, n=500, con la API en marcha) para
  no optimizar a ciegas. `read_micro` se lleva **13 400–14 100 ms de ~14 500**; todo lo demás son
  milisegundos (`read_liq_flow` 845 ms, `_neighbor_candles` 76, `read_calendar` 61,
  `read_liquidations` 59, `read_candles` 51, las cuatro `read_series` 24–29, `read_intermarket` 27,
  `read_headlines` 21, `BoardStore.at` 5, `ArbStore.at` 4). Dentro de `read_micro`:
  `_read_trade_bars` 5 806 ms (árbol HFT, que **ya** poda por día), `_read_tops` 5 650 ms trayendo
  **1 603 379 filas** a Python, `combine` 2 229 ms, `_last_top_levels` 459 ms, `_read_gaps` 166 ms.
- **Lo que se probó y NO se queda:** podar el árbol viejo `micro/` por los días UTC de la ventana
  (`_glob` devolvía `date=*/hour=*/part-*.parquet`, o sea los 30 días guardados, para responder por
  21). Implementado con 5 pruebas y gate verde, **no aceleraba**: 14 137 ms podando frente a 14 115
  y 13 358 ms sin podar, porque DuckDB ya salta los grupos de filas por las estadísticas de `t` del
  parquet. ◆ del usuario (2026-11-21): **cerrar el PR #345** en vez de tocar una ruta caliente por
  una mejora que no se mide, con T31 congelado. La rama `claude/t206-micro-poda` queda publicada.
- **Dos lecturas que estaban mal y conviene no repetir:** (1) `read_micro` **no** devuelve 2 barras
  sino 462 — el «2» era un `len()` sobre la tupla `(bars, book)`; la ventana está bien calculada.
  (2) La progresión «24 → 64 → 93 s» del snapshot en la API viva **no** era acumulación de
  archivos: el mismo snapshot dio 93 s y, un rato después, 30,7 s el mismo día. El multiplicador
  sobre los ~14 s de trabajo real es la carga del equipo (4 núcleos, CPU al 80 %).
- **Archivos:** solo plan (`PLAN/BACKLOG.md`, `PLAN/BITACORA.md`, `PLAN/STATUS.md`); el código de
  la poda no entra. Medición completa en las notas de la sesión.
- **Pruebas:** ninguna nueva (documentación). Las 5 de la poda quedaron en la rama cerrada.
- **Abierto:** los cuatro puntos de `PLAN/BACKLOG.md` (agregar los tops en DuckDB o cachear las
  horas cerradas, `liq_flow.py` sin podar, y que las sumas ya no son deterministas entre corridas).
- **Siguiente paso:** cuando se retome, decidir ◆ entre las dos vías antes de escribir código.
## 2026-11-21 · sesión Órdenes que no se activaron en la caída → T207
- **Hecho:** el usuario vio órdenes perfiladas antes de la caída de BTC de 59k a 56k que no se activaron.
  No era un fallo: la vela de 1 h del 21-nov 03:00 UTC abrió en 58 574,6 y cayó a 56 333,0 sin rebotar, y
  las siete ideas vivas del tramo eran cortos **límite por encima** del mercado (57 044, 57 292, 58 615,
  56 876…), esperando un repunte que no llegó; se cancelaron como `OBJETIVO_SIN_LLENAR` (acertaron la
  dirección sin entrar) y solo se llenó `sugerencia_3@15m`, con la entrada 250 USDT más abajo. Al medir
  el alcance apareció lo de fondo: de las últimas 300 ideas, 117 límite y **91 sin llenar**, todas de las
  seis estrategias que nacen límite en `eim/paper/strategies.py` (no de la conversión de T143/T189). Tasa
  de llenado histórica en 1 h entre **0,8 % y 2,4 %**; `escenario_retroceso@1h` lleva 0 de 323 y nunca ha
  operado. Dos agujeros: el `mean_r` del panel se calcula solo sobre las llenadas, y `live_market_ideas`
  (`eim/paper/asym/maker_live.py:40`) solo toma ideas `kind == "market"`, así que estas seis quedan fuera
  de la comparación de T189.
- **Archivos:** `PLAN/T207.md` (nueva, fase 30), fila en `STATUS.md`, fase 30 ampliada en `00_MASTER.md`,
  `status.js`/`roadmap.html`. Sin tocar código del producto.
- **Pruebas:** ninguna (diagnóstico y plan). Todo medido contra la API viva de `juanpablo-cpu`
  (`GET /v2/paper`, `GET /v2/paper/ideas`, `GET /v2/paper/asymmetry`) el 2026-11-21 ≈ 04:15 UTC.
- **Abierto:** T207 ☐. T189 sigue EN CURSO con primera mirada el 2026-12-17 (+0,045 R/op en 15m, +0,020
  en 1h, +0,012 en 4h, a favor del límite, contando la no ejecución como 0 R).
- **Siguiente paso:** T207, empezando por publicar el valor esperado por idea generada junto al de las
  llenadas; no tocar reglas vivas antes del cierre de T31 (2026-11-28).
## 2026-11-23 · sesión «El proyecto está detenido» → interfaz relanzada y T209
- **Hecho:** los servicios corrían (API, bróker simulado, captura HFT, líderes; `GET /v2/health` todo vivo).
  Lo caído era la **interfaz**: Vite (5173) murió el 22-nov después de las 16:47 UTC sin dejar error y
  nadie lo relanza; se relanzó con `servicio_continuo.ps1 -ConWeb` y se comprobó en el navegador (mesa
  cargada, precio en vivo, sin errores en consola). Lo parado de verdad era la **corrida de operación**:
  desde el 19-oct, 70 decisiones con plan, 7 aprobadas y **59 vetadas por «datos: N agentes degradados»**
  (`literature` en 58). Causa: `literature` sale `degraded` en 1h siempre desde T53 (`murphy_weekly_rule`
  pide 673 velas, el ciclo carga 500) y `vwap` del día ~21 a fin de mes (VWAP mensual parcial), y
  `max_degraded_agents = 1`. Sin esas dos, 33 de los 59 pasaban el filtro de datos y 20 no tenían otro veto.
  La API se colgó y el vigilante la reinició 3 veces el 22-nov (12:14, 16:14, 16:29 UTC, latido parado
  ~15 min); al abrir la mesa pasó de 2,3 a 5,3 GB y dejó 0,75 GB libres (T206).
- **Archivos:** `PLAN/T209.md` (nueva, fase 7), fila en `STATUS.md`, fase 7 en `00_MASTER.md`, §3 de
  `ESTADO_PROYECTO.md`, dos líneas en `BACKLOG.md` (Vite sin vigilante; memoria al abrir la mesa, T206),
  `status.js`/`roadmap.html`. Sin tocar código del producto. T208 ya estaba tomado por la rama local
  `claude/t208-forja-5m` (sin publicar), por eso es T209.
- **Pruebas:** ninguna (diagnóstico y plan). Medido contra la API viva de `juanpablo-cpu` y
  `v2/data/operation/logs/op-*.jsonl` el 2026-11-23 ≈ 02:00 UTC.
- **Abierto:** T209 ☐ con ◆ pendiente (A semántica en los agentes, recomendada; B más velas; C subir el
  límite, descartada). El libro de los cuatro perfiles no abre nada desde el 22-nov 12:15 UTC por sus filtros
  normales (costo, estrategias en pausa, observación, freno de drawdown); no se vio fallo, pero conviene
  mirarlo si sigue así el lunes.
- **Siguiente paso:** con la ◆, implementar T209 en una rama y desplegar tras el encendido del 2026-11-28.
## 2026-11-23 · sesión T209 implementada (opción A)
- **Hecho:** ◆ del usuario: opción A. `literature` deja de poner `degraded` cuando una ficha no cabe
  en las velas cargadas (la lista en el aviso «fuera de alcance» y en `metrics["rules_out_of_window"]`;
  sin ninguna regla que quepa, `no_data`) y `vwap` cuando un período es parcial (aviso y
  `metrics["partial_periods"]`; el período parcial sigue votando con su peso). Sesgo y confianza de
  los dos no cambian. Versiones `literature` 0.1.1 y `vwap` 1.0.1, también en el catálogo del
  observatorio; `docs/RUNBOOK.md` §7 explica qué es `degraded`.
- **Recuento retro** (`PLAN/notas/T209_vetos_datos.md`): por decisión 70 / 59 vetadas por datos / 33
  pasarían / 20 sin otro veto; **por plan** 34 distintos / 26 vetados por datos en su primera
  decisión / 12 pasarían / 5 sin otro veto. Lo que sigue vetado es `liquidations` + `microstructure`
  (25) y `calendar` + `liquidations` (1): datos que fallan de verdad.
- **Archivos:** `v2/eim/agents/literature/agent.py`, `v2/eim/agents/vwap/agent.py`,
  `v2/eim/observability/catalog/components_agents.py`, `v2/docs/RUNBOOK.md`,
  `v2/tests/agents/test_window_t209.py` (nueva), `v2/tests/agents/vwap/test_vwap.py`,
  `v2/tests/agents/literature/test_rules.py`, `PLAN/T209.md`, `PLAN/notas/T209_vetos_datos.md`,
  `STATUS.md`, `ESTADO_PROYECTO.md`, `status.js`.
- **Pruebas:** `test_window_t209.py` (33 fechas de octubre de 2026 con 500 velas re-fechadas: los dos
  `ok`, el mensual parcial desde el día 22, la regla de datos sin veto; dos degradaciones reales
  siguen vetando), las de los dos agentes, riesgo, catálogo y ejecutor: 117 en verde. Gate completo
  por la cola (`gate-t209`).
- **Abierto:** desplegar tras el encendido del 2026-11-28 y verificar en vivo (`GET /v2/operation`,
  `vetoed`). Efecto en la síntesis: `vwap` pesa 1, así que del día ~21 a fin de mes votará entero
  en vez de a la mitad o fuera, también para el libro de los cuatro perfiles.
- **Siguiente paso:** fusionar el PR con el sí del usuario después del 2026-11-28 00:00 UTC; la API
  toma el código nuevo al reiniciarse (lo hace `sincronizar_main.ps1` cuando avanza `main`).

## 2026-11-21 · sesión Perfil adicional en la cantera → T208 (la forja)

- **Hecho:** el usuario pidió un perfil adicional para la cantera: BTC en velas de 5 m, intradía (nada
  abierto de un día para otro), **sesión americana**, compras o ventas, con **miles de estrategias
  distintas** armadas con todos los indicadores posibles agrupados en familias por lo que miden,
  variando periodo, dirección, un filtro opcional y la salida; cuenta de 10 000 $ sin interés
  compuesto, riesgo del 1 %, 1:10 de tope, entrada en la vela siguiente a la señal y costos reales.
  Se construyó entero y se midió. **Decisión de arquitectura:** familia propia `forja_5m_v1`
  **aparte de la cantera**, porque meter miles de recetas buscadas en la historia dentro de
  `prereg_cantera_v1` (42 prospectos, techo 50, parámetros canónicos elegidos sin mirar rendimiento)
  haría saltar su `m` de 50 a miles y sus veredictos dejarían de significar nada; lo que sobreviva
  se propone con ◆ para una plaza de reserva y opera **hacia adelante desde cero**.
- **La rejilla, congelada antes de medir:** 70 disparadores en 7 familias (tendencia, ruptura,
  reversión, momento, flujo de agresores, volatilidad y hora de la sesión) × 3 direcciones × 9
  filtros × 10 salidas = **18 900 recetas**, que son el `m` de Romano-Wolf/Holm/e-BH y el `attempts`
  del Sharpe deflactado. Pre-registro `v2/eim/validation/prereg/prereg_forja_5m_v1.json`
  (huella `573b4e4602d5f084`) commiteado en `5ac96ed`, **anterior a toda cifra**; reserva
  2026-05-04 → 2026-11-03 intacta.
- **Resultado: 0 supervivientes de 18 900** (238 s por la cola, **18 562 364 operaciones**, 827
  sesiones dentro de muestra). La mejor de la rejilla (`ema_20_100|corto|apertura|vwap_objetivo`,
  n = 229, +0,168 R) da **t = 0,82**, p de Romano-Wolf **1,000** y **DSR 0,000**, con el máximo nulo
  esperado en **z = 4,01** (t remuestreado 3,74). **PBO 0,47** frente al 0,20 pre-registrado.
- **El hallazgo que sí vale: la barrera de costos.** La familia gana **+0,069 R brutos** por
  operación y pierde **−0,322 R netos**, porque cada operación paga **0,391 R** de comisión y
  deslizamiento: con riesgo del 1 % y stops de pocas décimas de por ciento el nocional ronda **8
  veces la cuenta** (el tope de 1:10 muerde). **12 992 de 16 176 recetas son positivas en bruto y
  solo 126 en neto.** En 5 m no hace falta una idea «un poco buena», hace falta una que gane ≥ 0,4 R
  brutos por operación. El control de entradas al azar da ≈ −costo (−0,23 a −0,49 R según la
  salida), así que el motor es sano.
- **Archivos:** `PLAN/T208.md` (nueva, fase 33), `PLAN/notas/T208_forja_5m.md` (diseño), fila en
  `STATUS.md`, fase 33 en `00_MASTER.md`, línea en `BACKLOG.md`; código `v2/eim/forge/`
  (`session`, `anchored`, `features`, `space`, `engine`, `examine`, `fstats`, `report`, `prereg`,
  `__main__`), pruebas `v2/tests/forge/`, informe `v2/reports/forge/forja_5m_20261121-0744.{md,json}`.
  Datos: 403 994 velas de 5 m agregadas del 1 m del banco de T131 en `v2/backups/t208_forja/`
  (2023-01-01 → 2026-11-04, **0 huecos**); no se tocó nada del vivo ni de la cantera.
- **Pruebas:** 46 nuevas en `v2/tests/forge/` — la sesión americana con horario de verano, festivos
  de NYSE y medias sesiones; **causalidad por truncado** de las 70+ variables (si se corta la serie
  en `i`, todas valen lo mismo en `i`); el **motor vectorizado idéntico a un bucle lento** operación
  por operación en las 10 salidas; y las normas (nocional ≤ 1:10, riesgo de precio ≤ 1 R, nada
  abierto entre sesiones, sin interés compuesto). Gate completo por la cola.
- **Abierto:** T208 ◐ esperando la lectura del usuario. No hay nada que ascender a la cantera. Lo
  que mueve la barrera de costos (entradas límite a 2 pb, riesgo menor, otras sesiones y marcos)
  está en `BACKLOG.md` T208 y sería `forja_5m_v2`, con `m` y reloj nuevos.
- **En curso:** sin cambios en T31, T143, T172, T194, T196, T206 ni T207; la forja no toca el libro
  oficial, ni la cantera, ni `params_fingerprint`.
- **Siguiente paso:** que el usuario decida si se abre `forja_5m_v2` con entradas límite (tomando el
  supuesto de llenado de lo que ya miden T189 y T207, no inventado) o si la línea de 5 m se cierra
  aquí con lo aprendido.
## 2026-11-23 — El patrón de apertura, medido y puesto a medirse solo (T211)
- **Hecho:** el usuario describió el «patrón de apertura» (lo que hacen los 3 primeros minutos de una apertura se deshace en los 3 siguientes) y pidió evaluarlo aprovechando la apertura de Europa. Se midió con velas reales, no con memoria: 1 522 562 velas de 1 m de BTCUSDT (2024-01-01 → 2026-11-23 08:01 UTC, 100 % de cobertura, descargadas a un parquet aparte sin tocar el almacén vivo) y 6 plazas con horarios en hora local. **No está**: reversión 49,4 % (p = 0,77), corr(A,B) = −0,02, bruto ±0,3 bps; 4 527 operaciones con tope de 4 h dan −8,7 a −9,5 bps de media, estable en 2024/2025/2026 y **idéntico en 2 000 minutos al azar**. En el control de los 1440 minutos del día las aperturas quedan por debajo de la media de reversión. La apertura de Europa de hoy (08:00 UTC) continuó, no revirtió. Lo que sí hay: salto de volatilidad en el minuto de apertura, y que el canal de apertura **no rebota, se rompe** (las 24 variantes de reversión dan bruto negativo; la ruptura, bruto positivo en las 5 plazas, +1,55 a +4,14 bps, bajo el coste de 6,3). Con órdenes límite en el extremo del canal el llenado es del 98,5-98,8 %, y meter el nivel hacia dentro empeora llenado y resultado. Las 2 coberturas simétricas a 60x que pidió el usuario dan **−5,40 % del margen todos los días por identidad** (gana el 0 % de las veces) y dejar correr la perdedora liquida una pata en el 19-45 % de los días. El ejemplo limpio que señaló (NY, 17-nov: A −80 USD, B +450 USD, +69,4 bps) es el percentil 98,8 de 755 días, con 18 continuaciones ≥ 50 bps frente a 21 reversiones: la simetría que explica una media de cero. Como el usuario pidió dejarlo operando y evaluando, se abrió T211 con los criterios **congelados antes** de acumular muestra.
- **Archivos:** `PLAN/notas/patron_apertura_sesion_2026-11-23.md` (medición completa), `PLAN/T211.md`, fila en `STATUS.md`, 2 líneas en `BACKLOG.md`, nota en el expediente de `levels` de la cantera (medido y rechazado, no inscrito), `v2/eim/validation/prereg/prereg_apertura_v1.json`, `v2/eim/analytics/apertura.py`, `apertura_report.py`, `v2/scripts/apertura_informe_mensual.ps1` y 4 scripts de medición en `v2/scripts/` (`descargar_1m_btc.py`, `patron_apertura_sesion.py`, `patron_apertura_canales.py`, `patron_apertura_coberturas.py`).
- **Pruebas:** `tests/analytics/test_t211_apertura.py` (14: horario de verano, fin de semana fuera, huecos en NaN, tramo A plano descartado, empate objetivo/stop = stop, día ambiguo, potencia, veredicto, pre-registro inviolable, registro idempotente) y las 162 de `tests/nursery` con el expediente modificado. Gate completo en la cola del equipo.
- **Abierto:** T211 ◐ — la muestra que decide empieza el 2026-11-24 00:00 UTC, primera revisión el 2026-12-24 y veredicto no antes del 2027-11-24. Queda ◆ del usuario: registrar la tarea diaria del informe, y decidir si algún día se inscribe en la cantera (exigiría admitir 1 m en el contrato de prospectos y un prereg de cantera con reloj nuevo, que reinicia la familia).
- **Siguiente paso:** dejar correr el seguimiento; no inscribir nada en la cantera mientras la medición hacia delante no pase su propia puerta.
## 2026-11-23 · fase de retroalimentación — el cambio de tendencia en la utilidad de los cuatro perfiles
- **Hecho:** el usuario pidió entrar en retroalimentación e identificar a qué se debe el cambio de
  tendencia en la utilidad de los cuatro perfiles. Tercera auditoría (`python -m eim.analytics.audit`,
  n = 643, E[R] −0,076 [−0,124, −0,028], bruto +0,049, costo 0,126, acierto 77,8 % frente a un
  equilibrio del 83,9 %, PnL −2 585) y diagnóstico aparte sobre el libro oficial de T144 y las curvas
  del panel. **Respuesta corta: no hay un cambio de tendencia, hay dos y se cancelan** —del 11-17 al
  11-20 el libro ganó +655,4 USDT y del 11-21 al 11-22 devolvió −625,9— y la causa no es ventaja sino
  **cuántas operaciones tocan el tope completo**: 7 en 154 operaciones en el tramo bueno frente a 19 en
  67 en el malo. Un tope cuesta −64,6 USDT de media y una ganancia deja +11,5 (**1 tope = 5,6
  ganancias**), con la escalera en acierto 86,7 % y equilibrio 88,5 %.
- **Tres cifras con su Δ frente a la auditoría del 2026-11-16:** E[R] −0,110 → **−0,076** (+0,034);
  acierto 72,4 % → **77,8 %** (+5,3 pts); PnL −2 552 → **−2 585** (−33). El giro de W47 **no es
  medible**: ΔE[R] W46 → W47 = +0,0485 ± 0,0845 (t = 1,12) y la diferencia mínima detectable entre dos
  semanas de ~230 operaciones es 0,121 R/op; detectar lo observado pide 1 388 operaciones por lado
  (≈ 12 semanas).
- **Hallazgos:** (1) los cuatro perfiles son **una apuesta con cuatro tamaños** —587 de 643 operaciones
  son cortos (91 %), por el veto «contra la tendencia del marco mayor»—, así que no son cuatro muestras
  independientes; (2) descartado que sea despliegue (`cost_params` idéntico en las 643), costo (plano
  en 0,11–0,14 R) o pérdidas aparcadas (solo moderado tiene abierto, −38,8 USDT flotante); (3) la
  rotación del aprendiz explica ~30 % del ΔE[R] (mezcla +0,0147 frente a misma estrategia +0,0338; por
  régimen, mezcla −0,0149 frente a +0,0634), el resto es el camino del BTC —días con |variación| ≥ 2 %
  dejan −222,4 USDT de media frente a −49,7 los demás—; (4) **conservador no tiene tendencia**: 7
  operaciones, todas anteriores al 11-02, plano en −136,8 con 5 568 rechazos «en observación»; (5) la
  pendiente de la curva del panel coincide con el libro oficial, pero el **nivel** no (total −2 584,7
  oficial frente a −5 057,1 en las fichas; agresivo −17,0 % frente a −34,5 %): T195 arregló `balance`,
  no las fichas por perfil.
- **Archivos:** `PLAN/notas/T210_utilidad_perfiles.md` (diagnóstico completo), `PLAN/T210.md`,
  `PLAN/STATUS.md`, `PLAN/BACKLOG.md`, `.claude/skills/eim-auditoria/SKILL.md` §1.
  Informe de la auditoría en `v2/reports/audit/audit_2026-11-23.{md,json}` (no versionado).
- **Pruebas:** ninguna (diagnóstico y plan; no se tocó `eim/` ni `tests/`). Todo medido contra la API
  viva de `juanpablo-cpu` el 2026-11-23 ≈ 08:39 UTC (`python -m eim.analytics.audit`,
  `GET /v2/paper/ledger.csv?scope=perfil`, `GET /v2/paper`, `GET /v2/paper/live`).
- **Abierto:** **T210 ◐** (publicar la utilidad por perfil con su potencia y su descomposición). ◆ del
  usuario en BACKLOG bajo T159: qué se hace con conservador antes del cierre de T31, y si el informe
  final se publica con una sola contabilidad en las fichas.
- **En curso:** T31 cierra el 2026-11-27 y el **2026-11-28 00:00 UTC** se encienden solos
  `risk_includes_costs` (tamaño ×0,8522) y el freno gradual (T194), más «lo vivo manda» (T182): el
  próximo cambio de pendiente ya está programado y cualquier lectura que cruce esa fecha mezcla dos
  reglas.
- **Siguiente paso:** T210 criterio 1 (dmd junto a cada E[R] de perfil o semana) antes del informe de
  cierre de T31, para que ese informe no lea como tendencia lo que es camino.

## 2026-11-23 · retroalimentación (2) — por qué el análisis no asimiló el giro al alza
- **Hecho:** el usuario observó que, tras operar bien la tendencia bajista, el análisis no asimiló el
  cambio cuando el precio empezó a subir, y que eso pudo costar la tendencia alcista de las ganancias.
  **Es cierto y queda medido.** Lo que fija el lado es una sola puerta con tres relojes
  (`ProfileParams.htf`: 15m → 1h EMA21/55, 1h → 4h EMA21/55, 4h → 4h EMA50/200) y el veto
  `contra_tendencia` de `eim/paper/vetoes.py:60`.
- **Tres cifras:** con el mínimo de 1 h en **55 127 (11-21 06:00 UTC)** y el cierre del 11-23 14:00 en
  **63 833 (+15,8 %)**, la puerta de 15m giró a alcista el **11-22 17:00 (35 h tarde, precio ya
  +11,1 %)** y las de 1h y 4h **siguen bajistas desde el 10-23 y el 10-24 (758 y 718 h)**; las aperturas
  posteriores al mínimo son **49, 45 de ellas cortas, −731,7 USDT**, de las que **33 (todas cortas,
  −586,6)** están en los dos marcos cuya puerta no ha girado. El acumulado oficial pasó de −2 584,7
  (08:39) a **−2 856,3** (15:00) mientras el precio subía: eso es la «pérdida de la tendencia alcista».
- **Hallazgos:** (1) el retraso **también convierte el acierto en pérdida**: los primeros largos
  permitidos entraron +14 a +16 % sobre el mínimo y dos de agresivo (`ind_bb_ruptura@15m`,
  `ind_macd@15m`) cerraron en el stop 15 min después, −1,31 R cada uno; (2) **acelerar la puerta no es
  gratis**: en 95 días de velas de 1 h del disco, la puerta rápida cambia **39 veces** (mediana 34 h) y
  no distingue dirección (retorno a 24 h: −0,338 % alcista frente a −0,158 % bajista), mientras las
  lentas sí (+0,455 % la de 1h y +0,234 % la de 4h) — descriptivo, ventanas solapadas, sin contraste ni
  Holm; (3) el universo oficial **no es solo BTC**: 38 operaciones de ETHUSDT (+255,1 USDT) del 10-21 al
  10-28, antes del foco T122, así que parte de lo verde de W43 no era BTC.
- **Archivos:** `PLAN/notas/T212_asimilar_el_giro.md`, `PLAN/T212.md`, `PLAN/STATUS.md`,
  `PLAN/BACKLOG.md`, `.claude/skills/eim-auditoria/SKILL.md` §1.
- **Pruebas:** ninguna (diagnóstico y plan; no se tocó `eim/` ni `tests/`). Medido sobre
  `data/candles/symbol=BTCUSDT/timeframe={1h,4h}` con `eim.paper.trend.HtfTrend` y
  `GET /v2/paper/ledger.csv?scope=perfil` el 2026-11-23 ≈ 15:00 UTC.
- **Abierto:** **T212 ◐** (publicar el estado y el retraso de cada puerta, y el costo de lo que veta).
  ◆ en BACKLOG bajo T159: si tras cerrar T31 se pre-registra en sombra una puerta alternativa (reabre
  T139 P1) y si el informe de cierre declara que el libro es direccionalmente una sola apuesta.
- **En curso:** T31 cierra el 2026-11-27 con las dos puertas lentas aún bajistas; el 2026-11-28 00:00
  UTC T194 recorta tamaño, lo que reduce la pérdida pero no corrige la dirección.
- **Siguiente paso:** T212 criterio 1 (estado, giro y retraso de cada puerta en la API y el panel), que
  es lo que hace falta para que esto se vea sin reconstruirlo a mano.

## 2026-11-23 · T212 criterio 1 — la puerta del marco mayor deja de ser invisible
- **Hecho:** la puerta que fija el lado del libro (`ProfileParams.htf` + veto `contra_tendencia`) ya
  publica su estado. Módulo nuevo `eim/paper/gates.py` (función pura, sin red ni disco): por marco de
  decisión da la **dirección vigente**, el **instante del giro**, las **horas en ese estado**, el
  **extremo de 7 d que la contradice** (mínimo si es bajista, máximo si es alcista), cuánto recorrido
  lleva **en contra** y un **aviso de desacuerdo** cuando pasa de 24 h y 2 % (umbrales en el código,
  `DISAGREE_H` y `DISAGREE_PCT`). Sale en `GET /v2/paper` como `htf_gates`, con `enforced_by` (los
  cuatro perfiles, que tienen `require_htf`) y los umbrales, y se pinta en una franja nueva del panel
  bajo la barra de «en vivo» (`eim/web/src/paper_gates.ts`, `pp-gates`).
- **Verificado con datos reales** (velas del disco de BTCUSDT, 2026-11-23 ≈ 16:30 UTC) y **mirado en el
  navegador** (Vite temporal en 5174 con `VITE_API_URL=` para ir por el proxy): «15m ▲ alcista desde
  hace 23 h (giró el 2026-11-22 12:00 COT) · precio −4,0 % frente al máximo de 7 d (65.500)», «1h ▼
  bajista desde hace 31 d 16 h · precio +14,0 % frente al mínimo de 7 d (55.127) ⚠ lleva 14,0 % en
  contra (umbral 2 % y 24 h)» y lo mismo en 4h (30 d 0 h). Con la API vieja (sin el campo) la franja
  queda vacía y se colapsa (`:empty`), así que el panel actual no cambia hasta el próximo reinicio.
- **Lo que NO se tocó:** `ProfileParams.htf`, `vetoes.py`, el libro, los pesos y `params_fingerprint`
  siguen igual. Esto es análisis (T145 D) y no reabre T139 P1: no abre, no cierra y no cambia el lado.
- **Archivos:** `eim/paper/gates.py` (nuevo), `eim/paper/desk.py` (`_gates` + `htf_gates` en el
  payload), `eim/web/src/paper_gates.ts` (nuevo), `paper_types.ts`, `paper_template.ts`,
  `paper_view.ts`, `paper.css`, `tests/paper/test_t212_gates.py` (nuevo), `tests/api/test_paper_api.py`.
- **Pruebas:** `ruff check eim tests` limpio y **18 pasadas, 0 fallos** en
  `tests/api/test_paper_api.py` + `tests/paper/test_t212_gates.py` por la cola (trabajo
  `20261123-165948-t212-api-a7f9`); `tsc --noEmit` limpio. El gate completo va por la cola en 5 trozos.
- **Abierto:** de T212 quedan el **criterio 2** (el recuento de rechazos separado por marco y el costo
  de lo que veta, en el informe diario) y que la **auditoría** lea el aviso de desacuerdo; los
  criterios 3 (panel y API) y 4 (la nota y la skill) están hechos.
- **Siguiente paso:** criterio 2, y revisar la franja en el panel real tras el próximo reinicio de la
  API (hoy no se reinicia: T31 cierra el 2026-11-27).

## 2026-11-23 · T212 criterio 2 — el veto «contra la tendencia» deja de ser silencioso
- **Hecho:** `gates.blocked()` (función pura, `eim/paper/gates.py`) recorre los eventos de los cuatro
  perfiles y cuenta los rechazos del código `contra_tendencia` **por marco y por lado** en la misma
  ventana de 7 d, con ideas distintas, cuántos fueron en vivo y el reparto por perfil. Cada puerta de
  `htf_gates` lo lleva dentro (`blocked`), el panel lo dice en su línea y **la auditoría** saca una
  oportunidad informativa (`levers.gate_opps`, id `puerta_tarde_<marco>`, vía `cerrada (T139 P1)`)
  cuando una puerta lleva ≥ 24 h y ≥ 2 % en contra del tramo reciente; `sources.gates()` la lee de la
  API y `build` la guarda en el JSON del informe (`gates`).
- **Medido con los datos reales de hoy** (2 000 últimos rechazos del diario, ≈ 17:00 UTC): de ellos
  **181 son del veto de la puerta**, y se reparten así — **1h: 56 ideas dejadas fuera (100 rechazos,
  los 100 largos)**, **4h: 11 ideas (29 rechazos, los 29 largos)** y 15m: 35 ideas (52 rechazos, 37
  largos y 15 cortos). Es decir, **los dos marcos cuya puerta sigue bajista solo están bloqueando
  compras**, con el precio +14 % sobre el mínimo de la ventana.
- **Verificado en el navegador** (Vite temporal en 5174, datos reales): «1h ▼ bajista desde hace
  31 d 18 h · precio +14,0 % frente al mínimo de 7 d (55.127) · dejó fuera 56 ideas en 168 h (100
  rechazos: 100 largos, 0 cortos) ⚠ lleva 14,0 % en contra (umbral 2 % y 24 h)», una puerta por línea.
- **Lo que NO se tocó:** la puerta, el veto, el libro, los pesos y `params_fingerprint` siguen igual.
  La auditoría informa y no propone: cambiar la puerta reabre T139 P1 y es ◆ del usuario.
- **Archivos:** `eim/paper/gates.py`, `eim/paper/desk.py`, `eim/web/src/{paper_gates.ts,paper_types.ts,paper.css}`,
  `eim/analytics/audit/{sources,build,levers}.py` y `__main__.py`, `tests/paper/test_t212_gates.py`,
  `tests/analytics/test_audit.py`, `tests/api/test_paper_api.py`.
- **Siguiente paso:** mirar la franja en el panel real tras el próximo reinicio de la API (hoy no se
  reinicia: T31 cierra el 2026-11-27) y, con ella delante, decidir las ◆ de BACKLOG.

## 2026-11-24 — La primera corrida real del patrón de apertura destapa un fallo del registro

- **Hecho:** la tarea diaria corrió sola por primera vez (2026-11-24 02:10:02 UTC, resultado 0) y
  escribió `reports/apertura/apertura_20261124.md` con las 2 aperturas que ya habían abierto a esa
  hora: Tokio 00:00 UTC y Hong Kong 01:30 UTC, las dos **continuaron** en vez de revertir (contra-A
  −12,87 y −14,76 bps netos). Con n = 2 no se lee nada, y el pre-registro ya lo dice.
- **Fallo encontrado al comprobarlo, no en teoría:** a las 02:10 UTC esas dos aperturas todavía no
  han cerrado su ventana de 4 h, así que se guardaban con `canal_rebote` y `canal_ruptura` en
  `null`; y como el registro es append-only e idempotente por `(zona, t)`, la medición completa de
  la corrida siguiente se descartaba por «ya vista». Comprobado en el almacén real a las 07:41 UTC:
  esas mismas aperturas dan `canal_ruptura` **+7,29 y +14,60 bps**, cifras que se iban a perder. Y
  no era cosa de un día: con la tarea a hora fija, Tokio y Hong Kong quedaban fuera de la variante
  candidata **todos los días**, dejándola con 3 plazas de las 5 que el pre-registro declara.
- **Arreglado:** `apertura.ventana_cerrada()` y `medir()` solo guardan las aperturas cuya ventana
  cabe entera en la rejilla, y devuelven cuántas se aplazan; el informe y `latest.json` dicen
  cuántas. Además, dos cifras que engañaban: el titular decía «0 aperturas en la ventana» teniendo
  2 medidas (hablaba de 0 operaciones de la candidata) y la potencia decía que «harían falta 0,0
  aperturas», calculada con la sd de dos datos; ahora no se estima por debajo de 30.
- **Pruebas:** `tests/analytics/test_t211_apertura.py`, 18 (3 nuevas: aplazar y medir entera
  después, titular con aperturas medidas, potencia con muestra minúscula).
- **Archivos:** `eim/analytics/apertura.py`, `eim/analytics/apertura_report.py`,
  `tests/analytics/test_t211_apertura.py`, `PLAN/T211.md`, `PLAN/BACKLOG.md`.
- **Abierto:** las 2 filas prematuras del registro vivo se borran tras fusionar, para que se midan
  enteras en la corrida siguiente (el almacén de 1 m aún cubre esos días).
- **Siguiente paso:** corrida del 2026-11-25 a las 02:10 UTC; primera revisión mensual 2026-12-24.
## 2026-11-24 · T212 cerrada — la franja de puertas, verificada en el panel real
- **Hecho:** se cierra T212 (☑). Lo único que le faltaba era mirar la franja en el panel con datos
  reales, y hoy se pudo: la API se reinició **sola** a las 15:12 UTC (reinicio nº 21, por falta de
  memoria; no se forzó nada) y arrancó ya con el código fusionado, así que `htf_gates` salió a la
  primera.
- **Verificado a las 15:47 UTC en `http://127.0.0.1:5173`** (servidor de desarrollo del checkout
  principal, datos en vivo): «PUERTA DEL MARCO MAYOR · QUÉ LADO DEJA OPERAR — **15m** ▼ bajista desde
  hace 6 h 12 min (giró el 2026-11-24 04:00 COT) · precio +9,6 % frente al mínimo de 7 d (55.127) ·
  dejó fuera 66 ideas en 168 h (95 rechazos: 68 largos, 27 cortos; 94 en vivo); **1h** ▼ bajista desde
  hace 27 d 7 h · 86 ideas (148 rechazos, los 148 largos) ⚠ lleva 9,6 % en contra (umbral 2 % y 24 h);
  **4h** ▼ bajista desde hace 30 d 23 h · 29 ideas (75 rechazos, los 75 largos) ⚠ 9,6 % en contra», con
  su pie nombrando a los cuatro perfiles y el recordatorio de que es análisis.
- **La puerta rápida volvió a girar en el día:** a las 06:36 UTC llevaba 38 h alcista y a las 15:47
  llevaba 6 h bajista, después de que el BTC cayera de 63 833 a ~59 850. Compró arriba y vendió abajo,
  que es justo lo que midió el diagnóstico (39 giros en 95 días, sin capacidad de distinguir dirección).
- **Corrección a una cifra del día:** las horas de la puerta de 1h que se dieron por la mañana (775 h)
  se habían calculado con las 500 velas de `/v2/snapshot`, un calentamiento más corto que el del
  almacén; las buenas son las de la API, **655 h** entonces y 27 d 7 h ahora.
- **Por qué tardó en pintarse (no era el código):** la API tiene un solo trabajador y la mesa le
  dispara una docena de llamadas pesadas al cargar (`/v2/snapshot` n=1500, `/v2/forecast`), así que
  `/v2/paper` espera en la cola. Medido con la mesa cargando: `/v2/health`, que son 3 ms, tardó 20 s,
  luego 7,4 s y luego 1,3 s. Antes de eso, al arrancar en frío con el equipo asfixiado, la vista tardó
  16 min en contestar la primera vez. Queda anotado en BACKLOG para **T206** (PR #358).
- **El día en el equipo:** 6 paradas de latido, 3 reinicios ayer y el nº 21 hoy, con el equipo en
  **233 MB libres de 16 GB** (chrome.exe 8,3 GB comprometidos, NVIDIA Overlay 3,3 GB). El usuario
  cerró esos programas y quedaron 4,2 GB; la API levantó enseguida. La captura HFT está al 94,44 % de
  su ventana de 72 h con una racha de 15 h.
- **Pruebas:** ninguna nueva; el cambio es de documentación (`PLAN/STATUS.md`, `PLAN/BITACORA.md`,
  `PLAN/roadmap.html`) y no toca nada ejecutable. El gate quedó verde ayer con el criterio 2
  (4 193 pasadas, 9 omitidas, 0 fallos).
- **Abierto:** las ◆ de BACKLOG siguen esperando al usuario — qué se hace con conservador, con qué
  contabilidad se cierra T31, el corte del 2026-11-28 y si se pre-registra en sombra una puerta
  alternativa (eso reabre T139 P1).
- **Siguiente paso:** el cierre de T31 el 2026-11-27 (informe final, `risk_includes_costs`, freno
  gradual y comparación con la variante t143 bajo la contabilidad de T144).

## 2026-11-25 · T56 apéndice — las dos fichas que faltaban de una lista pegada en el chat

- **Hecho:** el usuario pegó una lista de diez repositorios «de estrategias de inversión» y preguntó si
  había algo aprovechable. Ocho ya tenían ficha de T56 (Freqtrade, Hummingbot ×3, vectorbt, backtrader,
  backtesting.py, bt) y las cuatro recomendaciones del texto —detector de régimen, reversión a la media
  en lateral, filtro de rotura y evaluación neta— ya están hechas y dieron negativo (`agents/regime`,
  `ind_bb_reversion`/`ind_rsi`, T212, y el aparato de T131/T161). Se auditaron y fichó los dos que
  faltaban, que no son bots sino material de estudio.
- **El hallazgo que sí importa:** `stefan-jansen/machine-learning-for-trading`, que `PLAN/T25.md` cita
  como material, **se reescribió**: hoy es el paquete `ml4t` 3.0.0 (3.ª edición, MIT) con 436 archivos
  `tests/test_*.py` y commit de hace tres días. Trae con pruebas la **CPCV** (el único punto de T161 que
  sigue en BACKLOG), DSR y contraste múltiple sobre el mismo `arch` que adoptó T161, el acantilado de
  costos de su capítulo 18, y un capítulo sobre **19 perpetuos de Binance Futures** (pertinente para
  T93–T96). Sigue en modo C: exige Python 3.14 exacto y arrastra torch, pymc, dowhy y crewai.
  `je-suis-tm/quant-trading`, en cambio, no aporta nada: 13 scripts sin una sola prueba ni costos,
  último commit de 2024-04-14, e importa `fix_yahoo_finance` (abandonado) en cinco de ellos.
- **Archivos:** `v2/eim/bots/registry/{quant-trading,machine-learning-for-trading}.json` (fichas nuevas,
  52 en el catálogo), apéndice 9 de `PLAN/notas/T56_auditoria.md` con el método y la evidencia, y una
  línea en `PLAN/BACKLOG.md` que apunta al oráculo MIT de la CPCV.
- **Método:** `gh api` para el SHA y la fecha (en T56 la API no respondía), clon `--depth 1` de
  quant-trading (20 MB) y clon parcial con filtro de blobs de ml4trading, que pesa 1,3 GB y no cabe en
  este equipo con los servicios en marcha. Los 483 notebooks no se auditaron y la ficha lo declara. No
  se instaló ni se ejecutó nada de terceros, y no se portó código.
- **Pruebas:** ruff limpio y `tests/bots/test_registry_cards.py` + `test_contract.py` en verde (173
  pasadas) con la cola en prioridad batch; el gate completo se lanzó por la cola de trabajos.
- **Abierto:** la CPCV sigue en BACKLOG (T161 (3)); nada de este apéndice la implementa.
- **Siguiente paso:** el cierre de T31 el 2026-11-27, sin cambios por esto.

## 2026-11-25 · T90 — contratos de datos multifuente, almacén y calidad

- **Hecho:** proveedores partidos por capacidades con ficha de fuente (cobertura 1/2/3, licencia, retraso, límites, atribución) tal como la dejó la ◆ de T88; almacén por instrumento (`InstrumentData`) con las series nuevas `corporate_actions`, `adj_factor`, `quotes`, `fundamentals` y `curve`, crudo en disco y ajustado al leer (point-in-time); `1d` y `1w` de primera clase para el almacén y el snapshot sin tocar lo que expone la API; velas de sesión; `find_gaps` que distingue cerrado de roto según el calendario e informe de calidad por serie cuyas marcas viajan en `sources/coverage`; sincronización genérica con tasa, reintentos, reanudación y presupuesto.
- **Archivos:** `v2/eim/data/{adjust,quality,quality_io,series,session_bars,sync_generic,instrument_snapshot}.py` (nuevos), `v2/eim/data/providers/meta.py` (nuevo), `v2/eim/data/providers/{base,binance,fred,multi_asset}.py`, `v2/eim/data/{timeframes,store,snapshot,sync}.py`; pruebas `v2/tests/data/test_t90_{pure,store,sync}.py` + `t90_helpers.py` y fixtures `v2/tests/fixtures/t90/`; `v2/tests/validation/test_t139_run.py`; `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** 34 nuevas sin red; huella antes/después sobre el almacén real: 6 snapshots de BTC/ETH (15m/1h/4h, 1800 velas) idénticos antes y después; gate completo por la cola: pytest: 4 215 pasadas, 30 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai sobre la copia local (sin acceso directo al repositorio desde la sesión); la entrega la aplicó `aplicar_t90.cmd` en una copia aparte (`git worktree`) partiendo de `origin/main`, con comprobación de que los archivos base no habían cambiado. No reinicia nada: la corrida de T31 sigue intacta.
- **Abierto:** BACKLOG T90 (mensual sin aprobar, vecinos del snapshot de instrumento con la regla nominal de cierre, vacíos de `_sync/` sin caducidad, costo de la calidad en series de 1 min sin medir, y que el escáner use `build_instrument_snapshot`).
- **Siguiente paso:** T91 (capacidades declaradas de los agentes: con `DataCapability` y el informe de calidad ya hay de dónde sacar «no corre sin el dato») y T92; T93 arranca cuando las dos estén.

## 2026-11-25 · T91 — capacidades declaradas, elegibilidad y supuestos de tiempo de los agentes

- **Hecho:** ficha de capacidades de los 20 agentes (datos, sin tocar el `Protocol`); elegibilidad contra los datos reales del snapshot con el motivo escrito y `run_eligible` como puerta de los instrumentos nuevos; supuestos de tiempo y volumen de `vwap`, `seasonality` y `technical` parametrizados con el valor de siempre por defecto y adaptados por instrumento (un perpetuo 24/7 con volumen real recibe los mismos agentes); velas por año y por día de mercado desde el calendario; contratos `requires` de los cuatro hermanos pendientes.
- **Archivos:** `v2/eim/agents/{capabilities,eligibility,adapt}.py` y `v2/eim/instruments/timebase.py` (nuevos); `v2/eim/agents/vwap/{params,compute,agent}.py`, `v2/eim/agents/seasonality/{params,compute,agent}.py`, `v2/eim/agents/technical/{params,agent}.py`; `v2/scripts/agents_eligibility.py` → `v2/reports/t91_portabilidad.md`; pruebas `v2/tests/agents/{test_capabilities,test_eligibility,test_t91_sessions,_t91_series}.py` y `v2/tests/instruments/test_timebase.py`; `v2/docs/NUEVO_AGENTE.md` y la skill `eim-new-agent`; `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (cobertura 100 % de capacidades, motivos, identidad en BTC/ETH/XAU, sesiones con huecos y sin volumen o con ticks); huella sobre el almacén real: 120 reportes de agentes sobre BTC/ETH (15m/1h/4h, mismos snapshots) idénticos antes y después; por run_eligible, 15–17 agentes elegibles por par y todos dan el mismo reporte; portabilidad de T87 repetida: portabilidad T87 repetida en 4 series (60 celdas no cripto): 23 elegibles, 4 degradadas con aviso, 33 no elegibles con motivo, 0 sin datos con motivo, 0 excepciones; gate completo por la cola: pytest: 4263 pasadas, 31 omitidas, 0 fallos.
- **Hallazgo:** `structure` (razón de volumen F-008) y `plan` levantan NaN sin volumen; quedan no elegibles con motivo donde no hay volumen (BACKLOG T91 (1)).
- **Cómo se hizo:** desde claude.ai sobre la copia local y el repositorio público; la entrega la aplicó `aplicar_t91.cmd` en una copia aparte (`git worktree`) desde `origin/main`, con comprobación de que los archivos base no habían cambiado y huella de los reportes de BTC/ETH antes y después. No reinicia nada: la corrida de T31 sigue intacta.
- **Abierto:** BACKLOG T91 (8 puntos).
- **Siguiente paso:** T92 (costos y margen por clase; `bars_per_year` ya sale del calendario) y, con T91 y T92, T93 (el escáner corre por `run_eligible`).

## 2026-11-25 · T92 — costos, margen y simulación por clase de activo

- **Hecho:** modelo de costos y márgenes por clase en `eim/backtest/costs/` (perpetuo envuelto sin cambios, acciones/ETF, FX, futuros y trimestrales de Binance; versionados, con huella y con la fuente o «supuesto» de cada parámetro); motor de backtest por instrumento con sesiones, splits, dividendos, empalmes, vencimiento, financiación de clase, cierre por margen y moneda de la cuenta (un perpetuo cede el paso entero al motor de siempre); `Sizer` por clase; `SimBroker` con fichas de instrumento y libro de papel por instrumento; informe con anualización por calendario y desglose de costos.
- **Archivos:** `v2/eim/backtest/costs/{__init__,base,perpetual,equity,fx,futures,sizing}.py`, `v2/eim/backtest/{class_engine,class_types,class_report}.py`, `v2/eim/risk/sizers.py`, `v2/eim/execution/sim_instrument.py`, `v2/eim/paper/instrument_book.py` (nuevos); `v2/eim/execution/sim_broker.py` (fichas opcionales; sin ficha, el código de siempre); `v2/scripts/t92_class_backtest.py`, `v2/reports/t92_costos_por_clase.{md,json}`; pruebas `v2/tests/{backtest,risk,execution,paper}/test_t92_*.py` y golden `v2/tests/fixtures/golden/t92_perp_backtest.json`; `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** golden de perpetuos generado con `main` antes de tocar nada (tres configuraciones con sl/tp/liq/time/end) e idéntico después; el despacho por instrumento de BTC da las mismas operaciones, curva y estadísticas que `run_backtest`; `PerpSizer` = `size_position`; `SimBroker` sin ficha con las cifras de antes calculadas a mano; papel de un perpetuo = `simulate`. Integridad por clase: sin anticipación, costos 0 = bruto, split 4×1 y dividendo, corto que paga préstamo y dividendo, roll de futuro, vencimiento, swap con el miércoles triple, mercado cerrado (espera y hueco), stop no ejecutado con el mercado cerrado, cierre por margen. Ruff limpio; pytest en la nube sin `duckdb`/`httpx`/`fastapi`: mismo conjunto de fallos de entorno antes y después (614), 3 319 → 3 384 pasadas.
- **Cómo se hizo:** desde claude.ai en una sesión en la nube sobre un clon de `main` (142dc8f); sin acceso al shell del equipo, así que el gate completo queda para la cola.
- **Gate en la laptop:** lanzado desde la sesión con `Trading Bot/gate_t92.cmd` (ruff + pytest por la cola) sobre `main` 804d7d9: ruff limpio; pytest 4 329 pasadas, 31 omitidas, 0 fallos (trabajo `20261126-023333-gate-548c`, 1 411 s, sin pausas). T92 → ☑.
- **Abierto:** BACKLOG T92 (6 puntos).
- **Siguiente paso:** T93 (escáner, con T91 y T92 ya dentro).

## 2026-11-26 · T215 — auditoría del lado: por qué casi todo es corto

- **Hecho.** Fase de auditoría y retroalimentación pedida por el usuario por «la gran cantidad de cortos y la poca cantidad de largos». Auditoría de T159 corrida (`reports/audit/audit_2026-11-26.md`): n = 726, E[R] −0,074 R [−0,118, −0,030], bruto +0,051, costo 0,125, acierto 78,1 % frente a 84,2 % de equilibrio, PnL −2 915 USDT; 7 d: n = 250, E[R] −0,040. Diagnóstico del lado medido sobre el libro oficial, la sombra y las velas del disco: **652 de 726 cortas (89,8 %)**, 15 días sin una larga (11-08 → 11-22), 19/236 en los últimos 7 días. Causa: la puerta de T212 — **1h bajista 821 h y 4h bajista 781 h, sin girar en 34 días**; la rápida giró tres veces en cuatro días (11-22, 11-24, 11-26) y sus 18 largos del 11-23 perdieron −302,4 USDT. **El sesgo no es la fuga de esta semana:** en la sombra sin veto el largo rinde −0,333 R (n = 420) frente a +0,156 del corto (n = 667), −0,490 ± 0,154 y −0,530 ± 0,204 agrupado por vela de apertura; la fuga es la fricción (bruto positivo, neto negativo).
- **Archivos.** `PLAN/notas/T215_sesgo_direccional.md` (nuevo), `PLAN/T215.md` (nuevo), `PLAN/STATUS.md` (fila T215 ◐), `PLAN/BACKLOG.md` (◆ de la puerta alternativa, bajo T159).
- **Pruebas.** Gate por la cola (`ruff` + `pytest`); nada de `eim/` cambió en esta sesión.
- **Abierto.** La ◆ del usuario sobre pre-registrar en sombra una puerta alternativa (reabre T139). Y `GET /v2/paper` llevó más de 8 min en «Calculando…» con `/v2/health` sin responder en 30 s, así que el recuento de rechazos por marco se citó del 11-24: es el atasco del único trabajador ya anotado para T206.
- **En curso.** T215 criterios 1–6 (publicar el sesgo y el signo de cada puerta en cada auditoría).
- **Siguiente paso.** Implementar T215 (palanca nueva en `eim/analytics/audit/levers.py`, encabezado del informe, línea en la skill y pruebas).

## 2026-11-26 (cont.) · T215 ☑ — el lado y el signo de las puertas, medidos solos

- **Hecho.** Implementados los seis criterios de T215 tras el «sí» del usuario. Nuevo módulo puro `v2/eim/analytics/audit/sides.py` (reparto por lado, contraste de los dos lados sobre la sombra agrupando por vela de apertura, signo de cada puerta) enganchado a `kpis.book_kpis` (`book.sides`), `build.build` (`sides.contrast`, `sides.gate_signs`), `levers.opportunities` (tres líneas informativas con vía `cerrada (T139 P1)`), los cambios entre auditorías (`sides.short_share`) y el informe (encabezado, líneas «LADO:» y «PUERTAS:» de consola, §6 del Markdown). La forma de una oportunidad se movió a `eim/analytics/audit/__init__.py` (`opp`) para que `levers` y `sides` la compartan sin ciclo y sin pasar de 300 líneas.
- **Hallazgo de método.** Promediar el retorno a 24 h de todas las velas de cada tramo **inventa signo** (la ventana de las últimas cae al otro lado del giro): 10 de 12 caminatas aleatorias puras aparentaban «distingue al revés». Se mide desde el giro, un dato por giro. Resultado en los 98 d del disco: ninguna puerta distingue dirección (15m +0,220 % ± 1,157 %, 40 giros; 1h +1,973 % ± 6,206 %, 3 giros; 4h 1 giro). Corrige §5 de T212 sin cambiar su conclusión y refuerza T139 P1.
- **Archivos.** `v2/eim/analytics/audit/{sides.py (nuevo), __init__.py, kpis.py, build.py, levers.py, render.py, sources.py, __main__.py}`, `v2/tests/analytics/{test_t215_sides.py (nuevo), test_audit.py}`, `PLAN/T215.md`, `PLAN/notas/T215_sesgo_direccional.md` (§6 nueva), `PLAN/STATUS.md`, `.claude/skills/eim-auditoria/SKILL.md`.
- **Pruebas.** `ruff` limpio; `pytest tests/analytics` 57 pasadas; gate completo por la cola (`gate-t213`). Verificado además contra el libro real con `--ledger` y las velas del disco.
- **Abierto.** La ◆ del usuario sobre pre-registrar en sombra una puerta alternativa (reabre T139). El recuento de rechazos por marco se sigue citando del 11-24 porque `GET /v2/paper` no se asienta (T206).
- **Siguiente paso.** Que la auditoría del lunes (`eim-auditoria-semanal`) lea ya las líneas nuevas; T93 sigue siendo el siguiente de la fase en curso.
- **Decidido por el usuario (2026-11-26).** La ◆ de pre-registrar en sombra una puerta alternativa queda **cerrada**: con 3 y 1 giro de las puertas lentas en 98 días no hay muestra con la que juzgarla, y abrirla gastaría un intento de Holm sin concluir en meses (T139 P1, límite 2027-05-06). Registrado en `PLAN/BACKLOG.md` y en §0 de la skill `eim-auditoria` para que ninguna auditoría la reproponga.
## 2026-11-26 · T206 — «el proyecto está caído»: la interfaz vigilada y la microestructura en caché

- **Por qué:** el usuario avisó de que el proyecto estaba caído. No lo estaba del todo: los cinco servicios de datos latían y el vigilante del conjunto decía «ok» en cada pasada, pero **Vite llevaba muerto desde las 16:27 UTC** (7 h), arrastrado por uno de los cuelgues de la API, y nadie la levanta porque T148 la dejó fuera a propósito. La API, además, en bucle: **6 reinicios ese día** (30 acumulados), todos por `latido detenido ~910 s`, con 4,6–7 GB privados y el equipo en ~300 MB libres de 16 GB (`NVIDIA Overlay` se llevaba 4,0 GB él solo).
- **Hecho en vivo:** interfaz relanzada con `servicio_continuo.ps1 -ConWeb` y comprobada en el navegador (EN VIVO con precio y el Río dibujando); API reiniciada a mano con permiso del usuario (RUNBOOK §16). Medido antes y después: `/v2/snapshot` n=500 no contestaba en 150 s; recién reiniciada, **232 s en frío y 113 s en caliente** (eran 40 s el 23-nov) y la memoria pasó de 1,2 a 3,4 GB con **dos** snapshots: el gasto va con ellos, no con el tiempo.
- **Hecho en código (rama `claude/t206-cache-micro`):** (1) `eim/data/micro_cache.py` + `micro_bars.py`: los agregados de las velas **ya cerradas** se guardan en `data/micro_cache/` y no se recalculan —la vía exacta de BACKLOG T206 (2), con dos OFI por vela (encadenado y sin pareja previa) y la firma de los huecos que la tocaban para recalcularla si alguno se anota tarde—; (2) `eim/operation/fleet_web.py`: el vigilante del conjunto mira el puerto 5173 y levanta la interfaz con `-ConWeb` tras 10 min, con cuenta de intentos propia; (3) `_pump` colapsa las líneas repetidas del registro del vigilante.
- **Archivos:** `v2/eim/data/micro.py`, `micro_bars.py`, `micro_cache.py`; `v2/eim/operation/fleet_web.py`, `fleet_watch.py`, `fleet_state.py`, `watchdog.py`; `v2/docs/{OPERACION,RUNBOOK,ALMACENAMIENTO}.md`; `PLAN/{T206,STATUS,BACKLOG}.md`.
- **Pruebas:** 3 archivos nuevos (`test_t206_micro_cache.py`, `test_t206_interfaz_vigilada.py`, `test_t206_registro_repetido.py`, 20 pruebas). Ruff limpio; `tests/data` (374), `tests/operation` (249), `tests/api` y `tests/architecture`, verdes en local. **Sobre datos reales** (24 velas de 1 h de BTCUSDT): 4,49 s → 0,49 s, **9,1×**, con **cero diferencias** en OFI, desequilibrio, velas completas y trades, y el mismo libro.
- **Gate (2026-11-26, 15:25→15:56 UTC): VERDE por la cola — 4 372 pasadas, 9 omitidas, 0 fallos** (1 856 s, 3 pausas, trabajo `20261126-152526-gate-t206-fddd`); ruff limpio. Costó cuatro intentos: las tres primeras vueltas acabaron en `reencolado_por_memoria` sin fallar una prueba, por presión **ajena** (el gate gasta 436 MB de pico), y la cola le subía lo que pedía en cada vuelta (1 000 → 1 792 MB). Entró tras **relanzar la evaluación de líderes** (2 562 → 530 MB; estaba con código anterior a la evaluación incremental, RUNBOOK §10) y tras cerrar el usuario la superposición de NVIDIA (4 GB). El defecto de la cola queda en BACKLOG de T149.
- **Abierto:** la medición de 500 velas sigue sin correr (se canceló para dejar paso al gate), con el equipo sin memoria libre. Falta el reparto de `build_snapshot` (velas, funding, `liq_flow`), rotar `vigilante.err.log` por tamaño y ver en vivo si la API deja de crecer; todo en `BACKLOG.md`.
- **Dos cosas que decidir el usuario:** meter la interfaz en el vigilante **revisa la decisión de T148** («solo los cinco servicios de datos»), y `NVIDIA Overlay` lleva 4 GB retenidos (programa suyo, no se cierra desde las sesiones).
- **Desplegado el 2026-11-26 a las 18:59 UTC** (PR #367 → `0336106`; lo trajo y reinició la API `sincronizar_main.ps1` en su pasada de los 5 min, sin tocar nada a mano). **Medido en vivo a las 19:30, con el equipo en uso: `/v2/snapshot` n=500 en 2,76 s y luego 1,72 s; n=1500 en 2,24 s; `/v2/health` 0,18 s** —seis horas antes, esa misma llamada eran 113 s en caliente y 232 s en frío—. La caché ocupa 366 KB para 3 729 velas de los tres marcos.
- **Dos cosas aprendidas al desplegar:** (1) **la primera lectura de una ventana grande no cabe dentro de la API**: tres llamadas seguidas de 500 velas dejaron sin latido al único trabajador y el vigilante la reinició (19:14, `latido detenido 909 s`), así que la caché se calienta desde fuera (`read_micro` contra la misma carpeta escribe los mismos archivos); (2) la memoria de la API sigue en 4,3 GB: el pico de lectura desaparece, pero lo que el proceso ya tomó no lo devuelve, y eso solo se juzga con un día de observación.
- **Siguiente paso:** mirar la memoria de la API mañana y, si no crece, cerrar los dos criterios que quedan (candado por serie y `/v2/health` que marque una ruta colgada).
## 2026-11-25 · T93 — escáner global (1/2): universo, embudo, cola y caché

- **Hecho:** escáner del universo completo de perpetuos USDⓈ-M de Binance, sin órdenes: etapas 1 y 2 con motivo y contador de cada exclusión (frescura contra el calendario del instrumento), etapa 3 vectorizada con NumPy sobre un panel cargado en una sola consulta (puntuación de interés con métricas de calidad, determinista), cola con prioridad, 2 procesos como mucho, caché por (instrumento, marco, hash de datos, versión), reintentos, tasa por proveedor, reanudación y cancelación limpia; dos ritmos (rápido: alertas de precio y diferencial; profundo: lista corta preparada para T94 sin correr agentes); servicio supervisado `python -m eim.scanner run|status` con latido y registro en `scanner.duckdb`; ficha `scanner.service` en el catálogo del Observatorio.
- **Archivos:** `v2/eim/scanner/{__init__,__main__,params,universe,panel,screen,backends,queue,jobs,rhythms,service,runner,budget}.py`, `v2/eim/data/{scanner_market,scanner_store}.py` (nuevos); `v2/eim/observability/catalog/components_flow.py` (una ficha); `v2/reports/scanner_budget.md`; pruebas `v2/tests/scanner/`; `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (filtros y motivos, calendario, determinismo e independencia del orden de la etapa 3, caché invalidada por datos y por versión, reintentos con espera, tasa, reanudación tras caída, cancelación limpia, procesos reales con `spawn`, mercado cerrado y cotización vieja, servicio de punta a punta sobre DuckDB, el escáner no importa ejecución, riesgo ni papel); presupuesto sobre el universo real: barrido de 958 instrumentos del catálogo (764 leídos, 564 puntuados, 25 a la lista corta) en 1.13 s = 1.48 ms/instrumento (presupuesto T87 20 ms: dentro); reproducible: sí; caché en caliente 100 %; 10 000 instrumentos ≈ 14.425 s; gate completo por la cola: pytest: 4392 pasadas, 32 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai sobre un clon de `main`; el código se probó en la nube sin `duckdb` (las partes de DuckDB las prueba el gate). La entrega la aplicó `aplicar_t93.cmd` en una copia aparte (`git worktree`) desde `origin/main`: comprobó la base, marcó T93 ◐, corrió las pruebas del escáner, descargó el catálogo (1 llamada) y las velas diarias de los perpetuos activos que faltaban (una llamada cada 1,5 s), midió el presupuesto, pasó el gate y fusionó. No reinicia nada: la corrida de T31 sigue intacta. Hicieron falta tres pasadas: `asof` es palabra reservada de DuckDB (la columna pasó a `asof_ms`) y el escáner tenía que declarar su papel de prioridad (`scanner` → `batch` en `ROLES`, T126); el relleno ya no gasta turno de tasa en los símbolos que están al día.
- **Abierto:** BACKLOG T93 (8 puntos).
- **Siguiente paso:** T94 (agentes sobre la lista corta por `run_eligible`, oportunidades trazables, API y panel); encender el servicio con `python -m eim.scanner run` cuando haga falta en continuo.

## 2026-11-26 · T94 — escáner global (2/2): agentes sobre el universo, oportunidades trazables, API y panel

- **Hecho:** activación selectiva sobre la lista corta (solo los agentes que `eligible(...)` aprueba; el resto con su motivo y sin llamarlos), síntesis y proyección existentes sin cambios, oportunidad candidata trazable (`eim/core/opportunity.py`: hash de las velas, dónde releerlas, versiones de código y de cada agente, tres puntuaciones separadas, estado fijo «candidata, no validada»), tablas `deep_results` y `opportunities` en `scanner.duckdb`, cola `deep_run`, vista publicada `data/scanner/view.json`, API de solo lectura `/v2/scanner/...`, pestaña «🔭 Escáner» en la barra superior, `python -m eim.scanner deep|verify` y la pasada de agentes tras cada barrido en `run`; eventos al Observatorio.
- **Archivos:** nuevos `v2/eim/core/opportunity.py`, `v2/eim/scanner/{deep,candidates,deep_service,deep_cli}.py`, `v2/eim/data/scanner_view.py`, `v2/eim/api/scanner.py`, `v2/eim/web/src/{scanner_api,scanner_render,scanner_ui}.ts`, `scanner.css`, pruebas `v2/tests/scanner/{test_deep,test_deep_service}.py` y `v2/tests/api/test_scanner_api.py`; cambiados `v2/eim/scanner/{jobs,runner,__main__}.py`, `v2/eim/data/scanner_store.py`, `v2/eim/api/main.py` (una línea), `v2/eim/web/{index.html,src/main.ts,src/views.ts}`, `v2/tests/scanner/test_no_orders.py`; `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA,UI_SPEC}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (elegibilidad respetada, reproducible desde el hash, otra vela u otra versión de agente cambian el id, sin candidata con síntesis neutral o sin elegibles, lado corto, diferencial sin medir declarado, la oportunidad no puede volverse orden, pasada de punta a punta sobre DuckDB con caché, CLI `deep`/`verify`, el bucle con agentes, API con filtros y sin métodos que cambien estado); pestaña verificada con captura y lectura del DOM renderizado; universo real: pasada de agentes sobre el barrido barrido-1795713098640-1: 25 instrumentos de la lista corta, 25 oportunidades candidatas (no validadas), 0 fallidos; agentes elegibles por instrumento 8–11; sin oportunidad: —; verificación: op-ff512c81180382659d72 (CFGUSDT, corto): hash de datos igual (a4d5b6413ca2556853be850244b3d19b); reproducida: sí (255 velas 1d de CFGUSDT releídas del almacén del universo); gate completo por la cola: pytest: 4408 pasadas, 32 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai, leyendo la copia de la laptop (sin clon: el acceso al repo desde la nube no se autorizó en esta sesión). El código nuevo se probó en la nube sin `duckdb` ni `fastapi` (las partes de DuckDB y de la API las prueba el gate); la pestaña se compiló con `tsc` y se renderizó en Chrome con una vista de prueba. La entrega la aplicó `aplicar_t94.cmd` en una copia aparte (`git worktree`) desde `origin/main`: comprobó la base, marcó T94 ◐, corrió ruff, las pruebas nuevas y la comprobación de tipos de la web, un barrido `--asof latest` y la pasada de agentes sobre el universo real (sin relleno nuevo: la última vela guardada), verificó una oportunidad, pasó el gate y fusionó. No reinicia nada: la corrida de T31 sigue intacta; la pestaña aparece al siguiente reinicio normal de la interfaz.
- **Abierto:** BACKLOG T94 (6 puntos).
- **Siguiente paso:** T95 (ranking global y control de multiplicidad con placebo, ◆); encender `python -m eim.scanner run` si se quiere el escáner en continuo.

## 2026-11-26 · T95 — ranking global y control de multiplicidad (placebo, Holm/FDR)

- **Hecho:** ranking comparable (`eim/scanner/rank.py`: ventaja neta del costo de su clase en σ de su horizonte y en R, incertidumbre, cuatro puntuaciones separadas y una sola prioridad con pesos iguales sin calibrar, calibración fuera de muestra), duplicados y correlación (`clusters.py`: un representante por apuesta con la exposición agregada), registro de intentos con maduración hacia adelante y corrección sobre la familia completa 841 + escáner (`multiplicity.py`, `eim/data/scanner_attempts.py`, tablas `attempts` y `attempt_obs` en `scanner.duckdb`), control placebo (`placebo.py`, `placebo_eval.py`, `scripts/scanner_placebo.py` → `reports/scanner_placebo.{md,json}` y `data/scanner/placebo.json`), el ranking en cada pasada de agentes (`rank_service.py`), en la vista, en la API y en la pestaña «🔭 Escáner», y `python -m eim.scanner calibrate`. Pre-registro `PLAN/notas/T95_preregistro.md`. `eim/nursery/prereg.py` abierto (el tipo ya no fija BTCUSDT).
- **Archivos:** nuevos `v2/eim/scanner/{rank,clusters,multiplicity,placebo,placebo_eval,rank_service}.py`, `v2/eim/data/scanner_attempts.py`, `v2/scripts/scanner_placebo.py`, `v2/tests/scanner/test_{rank,clusters,multiplicity,placebo,rank_service}.py`, `v2/tests/nursery/test_t95_prereg_symbol.py`, `PLAN/notas/T95_preregistro.md`, `v2/reports/scanner_placebo.{md,json}`; cambiados `v2/eim/scanner/{deep_service,deep_cli,__main__}.py`, `v2/eim/data/{scanner_store,scanner_market,scanner_view}.py`, `v2/eim/api/scanner.py`, `v2/eim/nursery/prereg.py`, `v2/eim/web/src/{scanner_api,scanner_render,scanner_ui}.ts`, `scanner.css`, `v2/tests/scanner/test_no_orders.py`, `v2/tests/api/test_scanner_api.py`; `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA,UI_SPEC}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (ver la fila de STATUS); placebo real: placebo T95 (30 permutadas + 10 gaussianas, universo de 564): umbral 0.669; reales por encima 0 de 25 (máx. 0.664); falsos esperados por pasada 0.07; FDR ≈ —; p global 0.1613 → NO supera el azar (gaussiana: p global 0.5455); pasada real con ranking: pasada de agentes sobre el barrido barrido-1795726470356-1: 25 instrumentos de la lista corta, 25 oportunidades candidatas (no validadas), 0 fallidos; agentes elegibles por instrumento 8–11; sin oportunidad: —; ranking T95: 25 comparables en 19 apuestas independientes; umbral del placebo 0.669 (vigente, 30 réplicas); sobre el umbral: 0; familia de hipótesis 1138 (841 previas de T49 + 297 del escáner), 297 observaciones nuevas, 0 maduras en total; gate completo: pytest: 4457 pasadas, 32 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la laptop (sin clon: el acceso al repo desde la nube no se autorizó en esta sesión). El código puro se probó en la nube con agentes reales sobre universos sintéticos (placebo de punta a punta con 4+2 réplicas: «no supera», como debe en paseos aleatorios); lo de DuckDB, con un doble en SQLite y en el gate. La pestaña se compiló con `tsc` y se renderizó en Chromium con una vista de prueba (captura y lectura del DOM). `aplicar_t95.cmd` aplicó la entrega en una copia aparte desde `origin/main`, pasó ruff, las pruebas y `tsc`, barrió el universo real con la última vela guardada, corrió el placebo (30 + 10 réplicas) y la pasada de agentes con el ranking, pasó el gate y fusionó. No reinicia nada: T31 intacta; la pestaña cambia al siguiente reinicio normal de la interfaz.
- **Abierto:** **◆ del usuario** (¿supera el azar?) y BACKLOG T95 (8 puntos). El registro hacia adelante solo crece si la pasada de agentes corre cada día (`python -m eim.scanner run`, que el vigilante aún no relanza: BACKLOG T93 (8)).
- **Siguiente paso:** la ◆ de T95; luego T96 (cartera) solo si el usuario decide seguir con la fase 17.

## 2026-11-26 · T95 — cierre: ◆ resuelta y escáner diario programado

- **◆ del usuario:** acepta el resultado del placebo (con el universo real de hoy el escáner **no supera el azar**: mejor candidata 0,664 frente al umbral 0,669, ninguna de 25 por encima, p global 0,16; gaussiana 0,55) y **pausa T96**. T95 queda ☑.
- **Hecho:** `v2/scripts/escaner_diario.ps1` (tarea de Windows «EIM - escaner diario (T95)», a diario 00:45 UTC = 19:45 Bogotá, solo en la laptop: catálogo y velas, barrido y pasada de agentes con ranking y registro de intentos; vigía propio con reintento y registro en `data/operation/logs/escaner_diario.log`; resuelve el punto (3) del BACKLOG de T95), `v2/scripts/revision_t96.ps1` (tarea única el 2026-12-29 09:00: calibra, repite el placebo y aplica la regla) con `v2/scripts/scanner_revision.py` y su prueba `v2/tests/scanner/test_scanner_revision.py`, y la regla `PLAN/notas/T96_revision.md` (fijada hoy, antes de ver datos hacia adelante). T96 queda ☐ «en pausa» en STATUS.
- **Pruebas:** pytest del escaner: verde (codigo 0).
- **Siguiente paso:** el 2026-12-29 leer `TRADINGBOT/_revision_t96.md` y decidir T96 con su veredicto (ARRANCAR / NO ARRANCAR / POSPONER).

## 2026-11-26 · T97 — en pausa hasta la revisión del 2026-12-29

- **Pedido:** «Ejecuta PLAN/T97.md». Prerrequisitos de STATUS (T90–T93) ☑, pero la tarea no puede arrancar tal como está escrita: **no hay proveedor de acciones aprobado** (◆2 de T88 sin responder; `yfinance` descartado, Stooq sin ingesta automatizada, Massive solo contraste), el ajuste por *splits*/dividendos no está documentado en ningún proveedor, los 246 perpetuos TradFi tienen ~134 días de histórico (sin veredicto por T88 ◆4) y T95 midió que hoy el escáner no supera el azar.
- **◆ del usuario:** de cuatro opciones (aparcar, versión gratis de observación, probar planes gratuitos de pago, archivar) eligió **aparcar T97 hasta el 2026-12-29**, junto a T96.
- **Hecho:** regla `PLAN/notas/T97_pausa.md`; nota de T97 en STATUS «**En pausa…» (la hoja de ruta la muestra ⏸ hasta el 29-dic); condicionante de T97 en `CONDICIONANTES.md`. Sin cambios de código; T31 y lo que corre no se tocan.
- **Pruebas:** pruebas del plan (`tests/plan`) tras regenerar la hoja de ruta.
- **Siguiente paso:** el 2026-12-29, con `TRADINGBOT/_revision_t96.md`: si dice «ARRANCAR T96», preguntar la ◆2 de T88 (proveedor de acciones) y arrancar T97; si no, sigue en pausa.

## 2026-11-26 · T100 — renta fija, derivados y opciones: viabilidad y modelos propios

- **Hecho:** entregables 1–4 de T100. Modelos puros con pruebas contra referencias publicadas (`eim/fixed_income/{bond,curve,carry}.py`, `eim/options/{black_scholes,implied_vol,chain}.py`), proveedor de la curva par del Tesoro (`eim/data/providers/treasury.py`, fuente aprobada en T88), agentes de prueba de curva y carry (`eim/fixed_income/proto.py`, sin registrar), sonda sobre datos reales con contraste de Svensson frente al BCE (`scripts/fixed_income_probe.py`) e informe de viabilidad por producto (`v2/reports/fixed_income_options_viability.md`).
- **Archivos:** nuevos `v2/eim/fixed_income/{__init__,bond,curve,carry,proto}.py`, `v2/eim/options/{__init__,black_scholes,implied_vol,chain}.py`, `v2/eim/data/providers/treasury.py`, `v2/scripts/fixed_income_probe.py`, `v2/tests/fixed_income/test_{bond,curve,carry,proto,probe_script}.py`, `v2/tests/options/test_{black_scholes,implied_vol,chain}.py`, `v2/tests/data/test_treasury_provider.py`, `v2/tests/fixtures/treasury/par_curve_2026_sample.csv`, `v2/reports/fixed_income_options_viability.md`, `v2/reports/fixed_income_probe.{md,json}`; cambiados `PLAN/{STATUS,CONTRATOS,BACKLOG,BITACORA,CONDICIONANTES}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (ver la fila de STATUS); sonda real: curva del 2026-11-25: 10a 4.85 %, 3m10a +51 pb, Svensson 1.46 pb; carry+roll 10a a 3 meses +24 pb netos (exceso/riesgo +0.05); BCE: coincide (0.0 pb); gate completo: pytest: 4530 pasadas, 36 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la laptop (sin clon: el acceso al repo desde la nube no se autorizó en esta sesión). Los modelos se probaron en la nube contra los valores de Hull, Fabozzi, Haug y Diebold–Li; la curva del Tesoro se leyó en su CSV oficial (las tres filas del fixture son reales). El portal del BCE no respondió desde la nube: el contraste lo hace la sonda en la laptop. `aplicar_t100.cmd` aplicó la entrega en una copia aparte desde `origin/main`, pasó ruff y las pruebas, corrió la sonda, pasó el gate y fusionó. No reinicia nada: T31 intacta.
- **Abierto:** **◆ del usuario** (entregable 5) y BACKLOG T100 (7 puntos).
- **Siguiente paso:** la ◆ de T100. Si eliges opciones cripto como información: verificar los términos de datos de Deribit/Binance opciones antes de cualquier colector.

## 2026-11-26 · T100 cierre — ◆ del usuario: opciones cripto como información; se abren T213 y T214

- **Hecho:** el usuario eligió la opción 1 del §5 de `v2/reports/fixed_income_options_viability.md`: opciones cripto (BTC/ETH) solo como información sobre la volatilidad, condicionado a sus términos de datos. T100 ☑. Nota `PLAN/notas/T100_decision.md`. Nuevas: **T213** (términos de Deribit/Binance opciones con ◆, y si se aprueban, ficha de fuente y colector de cadenas) y **T214** (agente de superficie de volatilidad con potencia a priori y pre-registro sobre A2 de T165), ambas en la fase 26. Seguimiento de T100 quitado de `CONDICIONANTES.md`.
- **Archivos:** nuevos `PLAN/T213.md`, `PLAN/T214.md`, `PLAN/notas/T100_decision.md`; cambiados `PLAN/{STATUS,CONDICIONANTES,00_MASTER,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** solo plan (`tests/plan`, catálogo); sin cambios de código.
- **Siguiente paso:** T213 (leer los términos de Deribit en la fuente y la ◆ de la fuente).

## 2026-11-26 · T102 — observabilidad y despliegue gradual multiactivo

- **Hecho:** T102 completa en modo ANÁLISIS. Salud multiactivo por clase y por fuente (`eim/scanner/health.py`) con avisos locales con transición (`health_alerts.py`), despliegue gradual con desactivación automática a sombra y promoción por criterios (`rollout.py`, protocolo en `docs/OPERACION.md` §8), recorrido de una candidata del dato a la decisión (`trace.py`, `trace_for_instrument`), eventos por lotes al Observatorio (`obs_batch.py`), revisión tras cada pasada y en la tarea diaria (`health_service.py`, `health_cli.py`: `python -m eim.scanner health|trace`), panel en la pestaña «Escáner» (`web/src/scanner_health.ts`), API `GET /v2/scanner/{health,trace/{id}}` y sombra en `/opportunities`, catálogo del Observatorio (`components_multiasset.py`) y copia diaria de lo multiactivo (`eim/data/backup_multiasset.py`).
- **Archivos:** nuevos `v2/eim/scanner/{health,health_alerts,rollout,trace,obs_batch,health_service,health_cli}.py`, `v2/eim/observability/catalog/components_multiasset.py`, `v2/eim/data/backup_multiasset.py`, `v2/eim/web/src/scanner_health.ts`, `v2/tests/scanner/{_t102,test_health,test_rollout,test_trace,test_obs_batch,test_health_service,test_t102_e2e}.py`, `v2/tests/api/test_scanner_health_api.py`, `v2/tests/data/test_backup_multiasset.py`, `v2/tests/observability/test_catalog_multiasset.py`; cambiados `v2/eim/observability/{events.py,catalog/components.py}`, `v2/eim/scanner/{deep_service,__main__}.py`, `v2/eim/data/{scanner_store,backup}.py`, `v2/eim/api/scanner.py`, `v2/tests/api/test_scanner_api.py` (la guarda de rutas públicas pasa de 4 a 6 lecturas), `v2/eim/web/src/{scanner_api.ts,scanner_ui.ts,scanner.css}`, `v2/scripts/escaner_diario.ps1`, `v2/docs/{OPERACION,RUNBOOK,ARQUITECTURA}.md`, `PLAN/{STATUS,CONTRATOS,BACKLOG,UI_SPEC,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** nuevas sin red (trazabilidad de punta a punta, «sin datos» honesto, desactivación y reactivación simuladas, tope y costo de eventos, copia con el escáner en marcha); en la nube pasaron las puras (34) y la interfaz compiló con `tsc` y se revisó renderizada con la vista real del 2026-11-26. Real en la laptop: ok; vista hace 1.52 h; Cripto ok (427, cobertura 61%, 20 candidatas); Acciones ok (127, cobertura 53%, 3 candidatas); Índices ok (1, cobertura 33%, 0 candidatas); Divisas ok (1, cobertura 100%, 0 candidatas); Materias primas ok (8, cobertura 100%, 1 candidatas); niveles commodity alerta, crypto alerta, equity alerta, fx alerta, index alerta; avisos activos 0; observatorio 31 eventos en 2.4 ms (dentro del umbral). Recorrido: recorrido de ZECUSDT (tr_3e3f8f4dec914ae5): 8 pasos, del dato (500 velas de binance-futures (escáner global, T93) (nivel 2); calidad 1.00; mercado abierto) a la decisión (candidata, no validada · nivel Alerta · visible). Gate completo: pytest: 4575 pasadas, 36 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la laptop (sin clon: el acceso al repo desde la nube no se autorizó). `aplicar_t102.cmd` aplicó la entrega en una copia aparte desde `origin/main`, pasó ruff, las pruebas del escáner, del observatorio, de las copias y de la API, `tsc`, la revisión sobre los datos reales y el gate, y fusionó. No reinicia nada ni toca T31.
- **Decisión de diseño:** desactivar una clase o un agente **no** apaga su cálculo (cambiaría la huella de agentes y rompería el pre-registro de T95 que decide la revisión del 2026-12-29); sus candidatas pasan a sombra.
- **Abierto:** BACKLOG T102 (7 puntos). Los umbrales de promoción los confirma T101.
- **Siguiente paso:** T213 (términos de datos de Deribit), o T101 cuando T97 arranque.

## 2026-11-27 · Cierre de T31 (corrida en papel, 4 semanas) y de T178 (retención de líderes)

- **Hecho:** T31 ☑. Hay informe del periodo 2026-10-30 23:35 → 2026-11-27 14:38 UTC y la nota `PLAN/notas/T31_cierre.md`, con la aceptación, el universo oficial (667 operaciones, −0,06 R [−0,10, −0,03], −2 257 USDT), el backtest, la calibración y los incidentes. El periodo completo lo añade la tarea programada `t31-informe-final` a las 23:40 UTC. T178 ☑: las copias diarias de `leaders.duckdb` pasan de 945 a 821 MB entre el 20 y el 27-nov, así que la base dejó de crecer. ◆3 del usuario: el detalle de aprobados y `watch` se queda entero, con alarma en BACKLOG.
- **Archivos:** `PLAN/notas/T31_cierre.md` (nuevo), `PLAN/notas/T178_retencion.md` (§ Cierre), `PLAN/{STATUS,BACKLOG,BITACORA}.md`, `status.js`.
- **Pruebas:** no hay cambios de código. Informe vía `POST /v2/operation/report` (3 min 28 s); filas contadas en sólo lectura sobre 4 copias.
- **Abierto:** las cifras del periodo completo (23:40 UTC). Capital real: no; lo decide el usuario por escrito.
- **Siguiente paso:** el 28-nov, comprobar que T194 y T182 se encendieron a las 00:00 UTC; T143 compara contra este cierre.
## 2026-11-27 · T197 (pesos por régimen) se sube como T221

- **Hecho:** la rama `claude/t197-pesos-regimen` solo existía en `juanpablo-cpu`, con el pre-registro y la medición del 2026-11-19, y nunca se registró en `STATUS.md`. Mientras tanto, `main` abrió otra T197 (despliegue automático, fase 32). Se pone al día con `main`, se renumera **T221** (fase 28) y se registra ◐. Los informes pasan a `reports/t221_pesos_regimen.*`. El banco conserva su nombre `data/t197_banco`.
- **Siguiente paso:** correr la medición por la cola y escribir el veredicto según el pre-registro.
## 2026-11-27 · T208 (la forja) se sube y se pone al día

- **Hecho:** la rama solo existía en `juanpablo-cpu` (4 commits sin subir y una nota sin guardar: los dos supuestos de ejecución, optimista al cierre y conservador en el nivel). Se guardó, se puso al día con `main` y se sube como PR. El número T208 seguía libre en `main`. La ficha pasa de «Fase 33» a la **fase 27 (cantera)**, porque la 33 es ahora la de integridad de la medición (PR #368).
- **Abierto:** T208 ◐ espera la lectura del usuario; ninguna receta sobrevive y no hay nada que ascender.

## 2026-11-27 · ◆ del usuario: T208 se cierra, T45 sigue aparcada, T66 espera el video

- **Hecho:** se sigue lo recomendado en cada caso. T208 ☑ como «medida, sin supervivientes»: `forja_5m_v2` queda en BACKLOG hasta que T189 mida el ahorro de la entrada límite. T45 sigue ◐ y aparcada hasta que haya claves de testnet. T66 sigue ◐: el usuario está descargando un video para la muestra de ≥ 40 fotogramas.
- **Siguiente paso:** con el video, sacar los fotogramas (`python -m eim.video.visual frames` y luego `label-template`) para que el usuario los etiquete.
## 2026-11-27 · Renumeración: T213 (lado del libro) pasa a T215

- **Hecho:** mientras el PR #366 esperaba, `main` usó T213 y T214 para las opciones cripto (T100). Esta rama se puso al día con `main` y su tarea pasa a **T215** (`PLAN/T215.md`, `PLAN/notas/T215_sesgo_direccional.md`, `tests/analytics/test_t215_sides.py`); solo se renumeró lo que añade la rama. El nombre del trabajo `gate-t213` de la cola se deja como está: es el que figura en `data/jobs`.
- **Siguiente paso:** fusionar #366; la fase 33 (#368) pasa a T216–T220.

## 2026-11-26 (cont.) · Fase 33 abierta — integridad de la medición (T216–T220)

- **Hecho.** Tras la retrospectiva que pidió el usuario («si nos pusiéramos retrospectivos y estructurales») y su «sí, las cinco», queda abierta la **fase 33 · Integridad de la medición** con cinco tareas ☐: **T216** prueba de nulidad obligatoria (el método de T212 §5 daba señal en 10 de 12 caminatas aleatorias puras), **T217** veredicto de verificación que no se pueda falsear (la cola devolvió 0 con el trabajo `fallido` rc=1 y `No module named pytest`), **T218** las cifras que cierran decisiones, re-derivables (las 12 decisiones de §0 de la skill no llevan el comando que las produjo), **T219** la composición del libro vigilada (89,8 % cortas, conservador plano desde el 11-01, panel y libro discrepando ≈ 2 500 USDT) y **T220** el contrapeso sustractivo (210 tareas y 199 líneas de BACKLOG; 4 de 10 oportunidades con vía `cerrada`). Ninguna implementada: esta sesión solo escribe el plan.
- **Archivos.** `PLAN/T216.md` … `PLAN/T220.md` (nuevos), `PLAN/STATUS.md` (cinco filas ☐ tras la de T215), `PLAN/BACKLOG.md` (la línea de la fase y qué absorbe T220), `PLAN/BITACORA.md`, `PLAN/roadmap.html` y `PLAN/status.js` regenerados.
- **Pruebas.** `ruff` limpio y gate completo por la cola con el intérprete explícito del venv (`gate-fase33`), comprobado por estado y rc y no por el código de salida, que es la lección de T217. Solo cambian `.md`: no se tocó `v2/eim/` ni `v2/tests/`.
- **Abierto.** Las cinco tareas, sin empezar. El gate de T215 (`gate-t213b`) seguía en la cola al escribir esto, así que el PR #366 no debe fusionarse todavía.
- **En curso.** Nada de la fase 33; la rama es `claude/fase33-integridad`, apilada sobre la de T215.
- **Siguiente paso.** Decidir con el usuario el orden: T217 es la más barata y la que protege todo lo demás; T216 es la que evita repetir el artefacto de T212 §5.
- **Renumerada el 2026-11-27:** esta fase se abrió como T214–T218; `main` había usado T213/T214 para las opciones cripto, así que pasa a **T216–T220** (T214→T216, T215→T217, T216→T218, T217→T219, T218→T220) y la T213 del lado del libro a T215.
## 2026-11-27 · T213 — términos de datos de Deribit y colector de cadenas de opciones

- **Hecho:** T213 completa en modo ANÁLISIS. (1) Términos leídos en la fuente (`PLAN/notas/T213_terminos.md`): Deribit FZE permite el uso personal de sus datos de mercado y derivados (cl. 2.10), no exige atribución y no habla de guardar en local; la cl. 27.1(i) sobre recolección automatizada queda ambigua para la API pública documentada; Binance opciones no se pudo leer. (2) **◆ del usuario: aprobada a nivel 1, solo uso personal**, con confirmación escrita a Deribit en paralelo (si dice que no, se retiran este colector y el del DVOL). (3) Ficha `DERIBIT` (cubre también el DVOL), proveedor `option_book_summary`, colector `eim/data/options_chain.py` + `options_parse.py`, tarea `scripts/opciones_colector.ps1`, copia diaria y `restore` de `options/`. (4) Volumen medido en la portátil antes de programar: una toma de BTC = 35.2 kB (956 filas, 13 vencimientos, 0 descartadas); una toma de ETH = 27.9 kB (762 filas, 13 vencimientos, 0 descartadas) (medido 2026-11-27T16:07:18Z); presupuesto 1.0 MB/día → cada 1 h con BTC: 0.84 MB/día, 308.2 MB/año; copias diarias a un año ≤ 4314.84 MB. Programada: cada 1 h, monedas BTC, tarea «EIM - colector de opciones de Deribit (T213)» en la portátil (minuto 1 de las horas UTC múltiplo de la cadencia, siempre las 00:00 UTC). (5) Histórico: T214 acumula hacia adelante.
- **Archivos:** nuevos `v2/eim/data/{options_chain,options_parse}.py`, `v2/scripts/opciones_colector.ps1`, `v2/tests/data/{options_helpers,test_options_chain,test_options_fixture,test_backup_options}.py`, `v2/tests/fixtures/options/deribit_btc_book_summary.json` (recorte real), `PLAN/notas/T213_terminos.md`; cambiados `v2/eim/data/providers/{deribit,meta}.py`, `v2/eim/data/{backup,backup_restore}.py`, `v2/docs/{OPERACION,ALMACENAMIENTO}.md`, `PLAN/{STATUS,CONTRATOS,BACKLOG,CONDICIONANTES,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** sin red; en la nube pasaron las 21 de opciones con un sustituto de `httpx` (sin `duckdb` allí); en la portátil, el recorte real (78 filas reales de BTC de 956 opciones vivas (vencimientos 2026-11-29T08:00:00Z, 2026-12-18T08:00:00Z)) y el gate completo: pytest: 4594 pasadas, 36 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la portátil (sin shell en el equipo). `aplicar_t213.cmd` grabó el recorte real, midió el volumen, aplicó la entrega en una copia aparte desde `origin/main`, pasó ruff, las pruebas, el análisis de los `.ps1` y el gate, fusionó en `main`, trajo `main` a la carpeta principal e instaló la tarea. No reinicia nada ni toca T31.
- **Decisión de diseño:** una cara vacía del libro no es una fila incompleta (es un dato: nadie compra o vende); la calidad pasa los precios de BTC a USD con el subyacente de cada fila y usa Black-76, y guarda al lado la σ ATM de la marca de Deribit para que un error de unidades se vea.
- **Abierto:** BACKLOG T213 (7 puntos), sobre todo la respuesta de Deribit.
- **Siguiente paso:** T214 (agente de superficie de volatilidad, con pre-registro: cuántos días de tomas necesita y qué potencia tiene).

## 2026-11-27 · T214 — superficie de volatilidad: potencia, pre-registro y agente informante

- **Hecho:** entregables 1–4 de T214 en modo ANÁLISIS; queda la ◆ (entregable 5). (1) Rasgos puros de la superficie (`eim/options/surface.py` 1.0.0) con calidad propia en el dinero; (2) potencia a priori (`eim/options/surface_power.py`): con Holm en la familia ampliada (1 141) y la s de T165, 1 615–7 808 días puntuados → evaluación en 2032–2048, más allá del tope 2029-11-27; (3) pre-registro `PLAN/notas/T214_preregistro.md` en un commit propio anterior al código, con revisión de potencia a los 250 días válidos (no antes del 2027-08-05) que fija la fecha o cierra SIN POTENCIA sin gastar intentos; (4) agente `vol_surface` 0.1.0, informante, sesgo 0, no direccional, nunca `degraded`; `option_chain` en el snapshot; fuera del escáner para no tocar sus huellas.
- **Archivos:** nuevos `v2/eim/core/options.py`, `v2/eim/data/options_read.py`, `v2/eim/options/{surface,surface_power,realized}.py`, `v2/eim/agents/vol_surface/{__init__,agent,params}.py`, `v2/eim/nursery/dossiers/vol_surface.json` (excluido de la cantera: no direccional), `v2/scripts/t214_superficie.py`, `v2/reports/t214_superficie.{md,json}`, `v2/tests/options/{surface_helpers,test_surface,test_surface_power}.py`, `v2/tests/agents/vol_surface/test_vol_surface.py`, `v2/tests/data/test_options_read.py`, `v2/tests/scanner/test_t214_out_of_scanner.py`, `PLAN/notas/T214_preregistro.md`; cambiados `v2/eim/core/{market,__init__}.py`, `v2/eim/data/snapshot.py`, `v2/eim/agents/{registry,capabilities,eligibility}.py`, `v2/eim/synthesis/params.py`, `v2/eim/observability/hooks.py`, `v2/eim/observability/catalog/{components_flow,components_agents}.py`, `v2/eim/scanner/{jobs,deep}.py`, `v2/eim/options/__init__.py`, `v2/tests/agents/{test_capabilities,test_runner}.py`, `PLAN/{STATUS,CONTRATOS,BACKLOG,CONDICIONANTES,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** en la nube, 33 de las 35 nuevas (superficie, potencia, agente y lectura; sin red, con la toma real de la portátil y el recorte de T213; las 2 del escáner necesitan el registro completo); en la portátil, huellas del escáner antes/después iguales y el gate completo: pytest: 4631 pasadas, 36 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la portátil (sin shell en el equipo). `aplicar_t214.cmd` aplicó la entrega en una copia aparte desde `origin/main`, comprobó que las huellas de agentes y capacidades del escáner no cambian, hizo un commit solo con el pre-registro y otro con el resto, pasó ruff, las pruebas y el gate, fusionó en `main` y trajo `main` a la carpeta principal. No reinicia nada ni toca T31.
- **Decisión de diseño:** la calidad de la toma se mide en el dinero (marca contra precio medio), no con el estado por vencimiento de T213, que marca degradado ante una mariposa de un tick en las alas; el agente sigue a `intermarket` (nunca `degraded`) para que el motor de riesgo y la corrida de T31 no lo cuenten.
- **Abierto:** BACKLOG T214 (6 puntos), sobre todo el código y la programación de la revisión de potencia.
- **En curso:** T214 ◐ hasta la ◆.
- **Siguiente paso:** ◆ del usuario: ¿`vol_surface` queda como contexto (recomendado) o entra como insumo de volatilidad si la evaluación pre-registrada pasa?

## 2026-11-27 · T214 cierre — ◆ del usuario: `vol_surface` queda como contexto

- **Hecho:** el usuario eligió la opción 1 (la recomendada): el agente `vol_surface` queda como contexto en la interfaz, informante en sombra; solo pasaría a insumo de volatilidad si la evaluación pre-registrada lo aprueba, con otra ◆. Nota `PLAN/notas/T214_decision.md`; T214 ◐ → ☑; fila de T214 quitada de CONDICIONANTES.
- **Archivos:** `PLAN/notas/T214_decision.md` (nuevo), `PLAN/{STATUS,CONDICIONANTES,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** las del plan y del catálogo (`cerrar_t214.cmd`); sin cambios de código.
- **Abierto:** BACKLOG T214, sobre todo (1): el código de la revisión de potencia antes del 2027-08-05 y dejarla programada.
- **Siguiente paso:** el colector de T213 sigue tomando cada hora en la portátil; la revisión de potencia decide si algún día hay evaluación.

## 2026-11-28 · PR #381 (cierre de T31 y T178) puesto al día con `main`

- **Hecho:** la rama `claude/t31-t178-cierre` trae `main` (T209, #349). Solo chocaba `PLAN/status.js`, que es generado: se tomó el de `main` y se regeneró con `build_roadmap.py` (220 tareas, 176 hechas; hoja de ruta viva publicada). Las cifras del periodo completo (§6 de `PLAN/notas/T31_cierre.md`) ya las escribió la tarea `t31-informe-final` a las 23:41 UTC: 685 operaciones, −0,06 R [−0,09, −0,02], −2 031,81 USDT, la misma conclusión que el corte de las 14:38.
- **Archivos:** `PLAN/status.js`, `PLAN/BITACORA.md` (fusión con `main`; los finales de línea eran LF en las dos ramas, sin líneas duplicadas).
- **Pruebas:** `tests/plan` y el gate completo por la cola (ver el PR).
- **Abierto:** fusionar el PR es ◆ del usuario (de noche no se fusiona sin permiso). Sin comprobar en vivo: el encendido de T194/T182/T196 a las 00:00 UTC del 28-nov y que la corrida de operación vuelva a decidir con T209.
- **Siguiente paso:** con el visto bueno, fusionar #381; luego comprobar el encendido.

## 2026-11-28 · T31: cierre completado (potencia y estado) y fusión del PR #381

- **Hecho:** §7 de `PLAN/notas/T31_cierre.md`, la potencia que pedía BACKLOG T161 (1): con `eim/validation/power.py::mde` sobre el universo oficial del periodo completo (n = 685, σ = 0,46 R; α = 5 % bilateral, potencia 80 %), las 4 semanas detectan ±0,05 R (≈ 0,07 R si los perfiles fueran copias); T161 esperaba ≥ 0,18 R con σ ≈ 1,15 R. `ESTADO_PROYECTO.md` al día (cabecera, calendario y fila de T31). Comprobado en vivo a las 01:18 UTC del 28-nov: servicio operando en SIMULADO, reconciliación sin incidencias, kill-switch apagado, sin alertas activas y `live_first` encendido (T182). T194 va por fecha: ninguna `EIM_PAPER_PHASE2_FROM` la mueve y la API arrancó el 27-nov a las 19:25 UTC con la de por defecto.
- **Archivos:** `PLAN/notas/T31_cierre.md`, `PLAN/{ESTADO_PROYECTO,BACKLOG,BITACORA}.md`.
- **Pruebas:** `tests/plan`; sin cambios de código.
- **Abierto:** todavía no se vio una decisión dimensionada con el costo tras las 00:00 UTC. Las ◆ posteriores al cierre: variante t143 (T143/T175/T179), diagnóstico al bróker (T151 (2)), conos nuevos en paralelo (T162/T165).
- **Siguiente paso:** la ◆ de la variante t143 con la comparación emparejada de T175.

## 2026-11-28 · T31 y T178: lo que le faltaba al cierre del PR #381

- **Hecho:** el PR #381 cerró T31 y T178, pero dejó sus filas en `PLAN/CONDICIONANTES.md`, y el archivo pide borrarlas al cerrar la tarea. Quitadas las 4 filas (2 de T31 y 2 de T178), y corregidas en `PLAN/ESTADO_PROYECTO.md` las 3 líneas que daban T178 como pendiente. Fuera del repo, quitada la regla de T178 del Vigía (`~/.claude/eim-vigia/estado_tareas.py`, copia previa en el scratchpad de la sesión). Probado en seco con salida a un directorio aparte: 26 filas, sin T178, sin tocar `estado.json` ni `previo.json`.
- **Comprobación de la medida:** copias diarias de `leaders.duckdb` del 25 al 28-nov: 811 → 819 → 820 → 809 MB, plana.
- **Archivos:** `PLAN/{CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** sin cambios de código; el gate del #381 cubre lo mismo.
- **Abierto:** (1) con la regla de T178 salió la alarma de tamaño de la base de líderes (`extra="lideres_db"`, que solo cuelga de reglas). El archivo vivo pesa 1 358 MB con ~810 MB de datos: es espacio libre que devuelve el compactado al arrancar el servicio de líderes. (2) La regla de T31 sigue en el Vigía, aunque T31 está ☑.
- **Siguiente paso:** fusionar este PR (con permiso del usuario).

## 2026-11-28 · T196: encendido del libro central en `juanpablo-cpu` y cierre

- **Hecho:** a las 01:56 UTC la portátil ya había despertado sola (exportación `20261128T000405Z-api`, 00:04 UTC), pero en `juanpablo-cpu` el libro central seguía apagado: `GET /v2/share/status` → `enabled: false` y sin `data/share_config.json` (solo la copia apartada del 30-oct); el `activar_libro_central.ps1` que pedía la bitácora del 19-nov no se había corrido. Con permiso del usuario: `activar_libro_central.ps1 -SinReiniciar` (inicio 2026-11-28T00:00, ya pasado → despierto) y, a las 02:00 UTC, reinicio solo de la API y del proceso de líderes, que sus vigilantes relanzaron (como `sincronizar_main.ps1`; sin trabajos de la cola en marcha y sin tocar la captura). API arriba a las 02:01.
- **Verificado en vivo:** `share/status` → `enabled: true`, `dormant: false`, `error` vacío. Importada la foto de la portátil (API: `paper_ledger` 948 nuevas / 5 383 ya estaban / 1 338 en conflicto, `reports` 9 118 nuevas; líderes: 360 703 `leader_fills` nuevas; sin rechazos) y exportada la de este equipo (`20261128T020546Z-api`, rama `machine/juanpablo-cpu`, 02:06 UTC). `GET /v2/paper/accounting?machines=all` → `by_machine`: 751 locales + 75 de la portátil en el universo oficial; `machines=local` → 751 (el cierre de T31 no cambia). API sana, «operando», 21 agentes.
- **Archivos:** `PLAN/{STATUS,CONDICIONANTES,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/status.js`; en el equipo, `v2/data/share_config.json` (no se versiona). Fuera del repo, quitada la regla de T196 del Vigía (`~/.claude/eim-vigia/estado_tareas.py`).
- **Pruebas:** sin cambios de código (el gate de T196 se corrió el 2026-11-19); no se corrió gate para este cierre en papel (RAM justa y dos gates en cola).
- **Abierto:** (1) en la portátil, confirmar que `GET /v2/share/status` lista `juanpablo-cpu|paper.duckdb` → `20261128T020546Z-api`; (2) los conflictos del primer intercambio (BACKLOG). RAM justa en el equipo (643 MB libres tras el reinicio, con dos gates y la copia externa en cola).
- **Siguiente paso:** fusionar este PR (con permiso del usuario).
## 2026-11-28 · T143 cierre — la corrida aparte frente a T31; ◆ delegada: no se adopta

- **Hecho:** comparación de los libros fijos de T31 y de la variante `t143` con la contabilidad oficial de T144, en la misma ventana (abiertas desde 2026-11-10 04:17 UTC, cerradas antes de 2026-11-28 00:00 UTC). t143 −0,082 R por operación (n = 385, −1 647 USDT) frente a −0,033 R de T31 (n = 522, −974 USDT). En las 288 comunes, −0,015 ± 0,011 R (la misma resta que la auditoría de T175). Maker ahorra la comisión (10 → 7 pb, +0,022 R con la misma salida), pero seis convertidas de 1 h salieron por el SL inicial en t143 y por stop dinámico en T31 (−7,2 R). El usuario delegó la ◆ con el criterio de la rentabilidad: **no se adopta**; la mesa principal no cambia por esto y la variante sigue solo como medición. T143 ◐ → ☑; filas de T143 quitadas de CONDICIONANTES; regla del Vigía a `quieta` hasta fusionar.
- **Archivos:** `v2/eim/paper/run_compare.py`, `v2/scripts/t143_cierre.py`, `v2/tests/paper/test_run_compare.py` (nuevos), `v2/reports/t143_cierre.{md,json}`, `PLAN/{T143,STATUS,BACKLOG,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** 10 nuevas; gate completo por la cola.
- **Abierto:** BACKLOG T143 (5) la divergencia de salidas en las entradas convertidas, antes de que T189 adopte maker sola (2026-12-17); (6) la puerta de marcos decide con la sombra; (7) el ahorro maker previsto por el banco; (8) retirar 15 m por resultado, con pre-registro y ◆.
- **En curso:** la variante `t143` sigue encendida en la API, sin reinicio.
- **Siguiente paso:** fusionar el PR de cierre (con permiso del usuario) y aislar la causa de (5).

## 2026-11-28 · T222 abierta — pre-registro para retirar 15 m por resultado; espera ◆

- **Hecho:** ficha `PLAN/T222.md` (fase 24) desde BACKLOG T143 (8). Pre-registro congelado entre las marcas `T222-prereg`, con huella SHA-256 `511e9e3796ba064a9991a521814e908e87a36a5b8e0fb88ec86dc83f3401f7e3`. La hipótesis es un solo intento de intersección-unión: μ₁₅ < 0 y μ₁₅ − μ₁ₕ₊₄ₕ < 0 en el E[R] neto oficial de T144, sobre las abiertas desde el 2026-11-28 00:00 UTC, con la regla de unión de T196 y el error típico robusto por día de cierre (emparejado por día; el de T175 por perfil e idea no aplica, porque no hay libro sin 15 m). Holm en la familia ampliada (m ≥ 1 142, z_c = 4,087) y dos miradas fijas, el 2027-02-28 y el 2027-05-28, con futilidad vinculante en la 1.ª, signo estable en las dos mitades y condición de régimen vigente.
- **Potencia** (calculada con lo visto: libro exportado el 2026-11-28 01:32 UTC, **descartando todo lo abierto desde las 00:00** antes de leerlo). En T31 completo, 15 m da −0,094 R (n = 266), σ 0,516 y efecto de diseño por día 2,10, con 11,1 operaciones al día. En la 2.ª mirada detecta Δ ≈ −0,08 R al 80 %; si el efecto es solo el costo (≈ −0,05 R), la potencia es del 16 %. El 2026-11-10, con 64 operaciones, 15 m era el mejor marco: el motivo es selección.
- **Solapes revisados:** T212 (no toca la puerta), T189 (mide en la sombra; su adopción en 15 m es un cambio de régimen), la vía de costo (BACKLOG T143 (6): si cierra 15 m antes, queda sin objeto) y BACKLOG T143 (5) (la estudia T223, en otra sesión).
- **Archivos:** `PLAN/{T222,STATUS,00_MASTER,BACKLOG,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `PLAN/roadmap.html`.
- **Pruebas:** sin código; no hay gate que correr.
- **Abierto:** la ◆ de T222, es decir, si se gasta el intento. Con «sí», la herramienta (`eim/analytics/tf_retire.py`, el script y pruebas sintéticas) debe estar escrita antes del 2027-02-28 sin leer el tramo de prueba.
- **En curso:** nada se mide todavía. Los datos se acumulan solos en el libro.
- **Siguiente paso:** la ◆ del usuario. Esta rama está apilada sobre el PR #386 (T143 cierre) y se fusiona después de él.

## 2026-11-28 · T223: la vela del llenado de una límite en la escalera (BACKLOG T143 (5))

- **Hecho:** causa de los seis pares de T143 que entraron al mismo precio y minuto y salieron por SL inicial en t143 (−7,2 R) y por SLD en T31. La escalera no miraba la vela del llenado de una límite (regla 4 de `docs/PPP.md`), mientras que a mercado esa vela se resuelve con 1 min y el SL sube en sus primeros minutos. Reproducido al céntimo con las velas guardadas (27-nov: T31 SLD +0,135 R a las 15:02, t143 SL −1,112 R a las 15:45). Arreglo: `ladder_fine.fill_bar` recorre la vela del llenado con 1 min desde el minuto siguiente al llenado; sin velas finas, la regla de siempre. Descartados la cantidad (×0,85) y el diario de cada mesa.
- **Medido:** re-simulación de las 907 operaciones que cuentan en la ventana de T143 (907/907 idénticas con el código de `main`); con T223, a cartera fija, t143 −0,082 → −0,068 R y sus convertidas +0,018 R sobre T31; las límite nativas de T31 +0,058 → +0,027 R (la protección se arma antes). El veredicto de T143 no cambia.
- **Archivos:** `v2/eim/paper/{ladder,ladder_fine,excursion}.py`, `v2/tests/paper/{test_ladder_fill_bar,test_t142_real_cases}.py`, `v2/tests/fixtures/paper/t223_fill_bar.json`, `v2/docs/PPP.md` (§4 y §15), `PLAN/{T223,T189,STATUS,BACKLOG,BITACORA}.md`, `PLAN/status.js`, `PLAN/roadmap.html`.
- **Pruebas:** las nuevas y las de escalera, protección, T142, salidas y variantes; gate completo por la cola (ver el PR).
- **Abierto:** BACKLOG T223: la sombra y el banco de salidas mantienen la regla de la vela entera; la reserva de deslizamiento de la límite; `params_fingerprint` depende de `PYTHONHASHSEED`.
- **Siguiente paso:** ◆ del usuario: fusionar antes del 2026-12-17 (primera mirada de T189); entra al reiniciar la API.

## 2026-11-28 · T222 — ◆ «Sí, gastarlo» y la herramienta de las miradas

- **Hecho:** el usuario resolvió la ◆ de T222 («Sí, gastarlo»): se gasta un intento de Holm (familia ampliada ≥ 1 142) para decidir si 15 m sale de la mesa principal por resultado. El bloque congelado de `PLAN/T222.md` §3 conserva su huella `511e9e37…f7e3`. La herramienta se escribió el mismo día, antes de cualquier mirada y sin leer el tramo de prueba: `eim/analytics/tf_retire.py` (regla de §3.2–§3.5; interpretaciones declaradas en el docstring: días UTC de cierre, día central fuera con D impar, tramo vigente desde la apertura), `eim/analytics/tf_retire_report.py` (descriptivo: perfil, bruto, USDT, bootstrap con semilla 222, solo este equipo, rechazos por cupo con 15 m abierta) y `scripts/t222_marco_15m.py` (no calcula antes de cada fecha ni reescribe un veredicto).
- **Archivos:** `PLAN/{T222,STATUS,BACKLOG,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, los cuatro de código y pruebas de arriba.
- **Pruebas:** 13 nuevas en `tests/analytics/test_tf_retire.py`, todas sintéticas: la huella, el umbral, el bloqueo por fecha, el universo, el ET calculado a mano, PASA, futilidad, EN CURSO, régimen, mitades, cupo, el bootstrap y que el script no mira antes ni reescribe. Gate completo: `gate-t222` (este código) y `gate-t223`, que juntos cubren el PR de integración #390 (#386 + #387 + #389).
- **Abierto:** nada de T222 hasta la 1.ª mirada.
- **En curso:** los datos del tramo se acumulan solos en el libro; nadie los mira.
- **Siguiente paso:** el 2027-02-28, desde `v2/`: `python scripts/t222_marco_15m.py --look 1 --family <m del día> --api http://127.0.0.1:8000 --regime <cambios de §3.6 en ms>`.

## 2026-11-28 · Vigía al día tras fusionar el #390

- **Hecho:** la sección «Vigía» de la hoja de ruta tenía 5 tareas en curso sin seguimiento (T206, T209, T210, T211, T221) y 2 con la fecha ya pasada (T116, T194). Se añaden las cinco filas con lo que falta según su fila de STATUS, y se corrigen las dos: T116 ya solo espera tu permiso para parar los servicios, y T194 tiene la fase 2 encendida y la fase 3 en las miradas de T187. El condicionante de T116 pasa a «ya». Las 15 tareas en curso tienen seguimiento. Las reglas del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`, fuera del repo) se pusieron igual: salen T31 y T143 y entran T66, T172, T206, T210, T211, T221 y T222.
- **Archivos:** `PLAN/{CONDICIONANTES,BITACORA}.md`, `status.js`.
- **Pruebas:** `python PLAN/build_roadmap.py` (15 en curso, 0 sin seguimiento); prueba en seco del script del Vigía.
- **Abierto:** nada.
- **Siguiente paso:** fusionar este PR para que la sincronización no devuelva la hoja de ruta a la versión anterior.

## 2026-11-28 · T194 — fase 2 verificada en vivo y tarea cerrada

- **Hecho:** T194 ☑. La fase 2 se encendió sola a las 00:00 UTC. El libro (`GET /v2/paper/trades`, leído a las 11:59 UTC) tiene 7 decisiones posteriores (00:00, 04:00 y 08:00 UTC; moderado, agresivo y ppp, 4h). En todas, qty × distancia al SL / riesgo = 0,937–0,960, igual hasta el cuarto decimal a d / (d + 0,0016 · precio); antes, 831 de 831 en 1,000. El freno mide desde el capital al encenderse: moderado (−9,5 % del máximo histórico) y agresivo (−30,4 %) siguen con su riesgo por unidad de peso de siempre, sin ×0,5 ni ×0,25 y sin detenerse. Sin `EIM_PAPER_PHASE2_FROM` en el proceso, el usuario ni la máquina. Se quita el seguimiento de T194 de `CONDICIONANTES.md`; la fase 3 queda cubierta por el de T187.
- **Archivos:** `PLAN/{T194,STATUS,CONDICIONANTES,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`, `PLAN/roadmap.html`.
- **Pruebas:** solo cambia el plan; `python PLAN/build_roadmap.py` y el gate por la cola (ver el PR).
- **Abierto:** no se ha visto el recorte ×0,5 en acción (ningún perfil ha caído un 5 % desde el encendido) ni una decisión de conservador; lo cubren las pruebas. Las tareas programadas de T194 no están en este equipo (BACKLOG).
- **En curso:** nada de T194. La API se reinició a las 11:59 UTC al traer #390, y la fase 2 sigue porque depende de la hora.
- **Siguiente paso:** fusionar este PR (◆ del usuario).

## 2026-11-28 · T226 — qué llena el pool no paginado de `juanpablo-cpu`

- **Hecho:** T226 abierta (◐) y diagnosticada a pedido de la sesión de T216. El pool no paginado estaba en 4 143 MB con 9 días encendido (normal 200–500 MB). Lo llena el servicio `ICEsoundService` (`ICEsoundService64.exe`, ICEpower 1.0.0.35 de 2018, que vino con el Realtek HD Audio 6.0.1.8531): tiene **2,30 millones de identificadores abiertos** y abre **2,865 por segundo** (61 muestras de 10 s, ninguna baja; 2,88/s de media desde el arranque) sin cerrar ninguno. Cada identificador retiene ~770 B en `KSoh` (`ks.sys`) y en `PcCr`, `KsoO` y `PcIc` (`portcls.sys`), las cuatro con ~2,298 millones de asignaciones vivas, más el objeto de archivo. Los controladores son de Microsoft y no fallan. NVIDIA (`NVRM` 52 MB) y la red (24 MB) quedan descartados. Medido sin descargar nada: `NtQuerySystemInformation(SystemPoolTagInformation)`, que es la consulta de `poolmon`. `Get-Counter` en inglés no funciona en este Windows en español; WMI sí. En `data/usage`, la memoria privada del servicio sube igual en los dos arranques (11,5 → 1 592 MB del 5 al 18 de noviembre; 119 → 1 473 MB desde el 20).
- **Código:** `usage_win.kernel_pools()` (`K32GetPerformanceInfo`) y `Sampler` guardan `machine.pool_nonpaged_mb`, `pool_paged_mb` y `handles` en cada muestra de `data/usage`. Va fuera de `memory()` porque cuesta ~27 ms y la cola lo consulta a menudo. `v2/scripts/pool_etiquetas.py` repite la lectura y busca el controlador de una etiqueta.
- **Archivos:** `PLAN/{T226,STATUS,00_MASTER,CONDICIONANTES,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T226_pool_no_paginado.md`, `PLAN/status.js`, `v2/eim/operation/{usage,usage_win}.py`, `v2/tests/operation/test_usage.py`, `v2/scripts/pool_etiquetas.py`.
- **Pruebas:** `ruff` limpio. `tests/operation/test_usage.py` (11) y `tests/continuity` pasan. Gate completo por la cola (`gate-t226`, 19:52–20:17 UTC, código ya fusionado con `main` @ 91d2780): `ruff` limpio, **4 812 pasan, 13 saltadas, 0 fallos** en 1 501 s, sin pausas, estado `hecho` y rc 0. La suite recolecta 4 823 pruebas. El «6 589 pasan» de `gate-t216` cuenta dos corridas, porque su registro trae la suite dos veces tras una pausa.
- **Abierto:** la ◆ del usuario sobre el servicio. Recomendado: desactivarlo como administrador (`Stop-Service ICEsoundService; Set-Service ICEsoundService -StartupType Disabled`). El alivio sin cambiar nada es `Restart-Service ICEsoundService`. Después, verificar el pool 24 h (nota §7). Reiniciar el equipo solo si no baja de ~1 GB. Los nuevos campos de `usage` no se escriben hasta que su servicio se reinicie. La alerta por pool o por identificadores de un proceso queda en BACKLOG.
- **Numeración:** T224 y T225 ya las había abierto la rama de T216 (worktree `t225-simulador`, sin subir), así que esta es T226.
- **Siguiente paso:** tu ◆ y fusionar este PR.

## 2026-11-28 · T226 — ◆ «Desactivarlo» aplicada: `ICEsoundService` parado y desactivado

- **Hecho:** el usuario eligió desactivar el servicio. A las 19:45:07 UTC `ICEsoundService` quedó parado (0,3 s) y con inicio `Disabled`. Lo hizo un PowerShell elevado con `Start-Process -Verb RunAs`, cuyo aviso UAC aceptó el usuario; no se tocó nada más. Efecto en 10 s: los identificadores del equipo bajaron de 2 463 194 a 157 711; `KSoh`, `PcCr`, `KsoO` y `PcIc`, de 2,30 millones de asignaciones vivas a ~850; `File`, de 888 a 10 MB; el pool etiquetado, de 2 124 a 444 MB; y el contador del pool no paginado, de 4 129 a ~1 970 MB. La RAM libre y la memoria comprometida no sirven como medida: la API se reinició sola entre las 19:44:12 y las 19:44:44 UTC, por la sincronización de `main` tras el #394. Por cuenta, el servicio liberó ≈ 3,6 GB de memoria comprometida (≈ 2,1 GB de pool y 1,48 GB privados).
- **Lo que queda:** ~1,5 GB de pool sin etiqueta (1 970 frente a 444 MB). Lo más probable es fragmentación: páginas del montón del núcleo con algún bloque vivo, que el pool reutiliza pero no devuelve. Si sigue ahí, solo lo libera reiniciar el equipo (ventana de la nota §6.3, ◆ del usuario). Antes había un hueco parecido: 2,0 GB, de 4 129 frente a 2 124.
- **Archivos:** `PLAN/{T226,STATUS,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T226_pool_no_paginado.md` §9, `PLAN/status.js`. El Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`, fuera del repo) pasa T226 a ventana de 24 h.
- **Pruebas:** no cambia el código; el gate es el de la entrada anterior.
- **Confirmado por el usuario:** el sonido sigue funcionando sin el servicio.
- **Abierto:** verificar el 2026-11-29 desde las 19:45 UTC (nota §7) y si el ~1,5 GB que queda baja solo o hace falta reiniciar el equipo.
- **Siguiente paso:** la verificación de las 24 h y fusionar este PR.
## 2026-11-28 · T216 — Prueba de nulidad obligatoria

- **Hecho:** las tres nulidades en código (`v2/eim/analytics/nulls/`: ruido con la volatilidad de la serie, permutación —por bloques cuando un bloque no son observaciones independientes— y placebo temporal), con tolerancia binomial (pasa quien cabe en el percentil 99 de su nivel y sus repeticiones). El registro de 8 medidas (`registry.py`), cada una con nombre, módulo, función, nulidad, nivel, mínimo detectable, qué decide y un caso que llama a la función real. Una medida que no pasa se registra igual, con la tarea que la arregla. `python -m eim.analytics.nulls` → `reports/nulls/nulidad_2026-11-28.{json,md}` (versionada). La auditoría sella cada cifra: columna «Nulidad (T216)», líneas junto a calibración, lados y puertas, §7 y `NULIDAD:` en consola; «caducada» si el código de la medida cambió desde su corrida. **Pasan** el signo de la puerta (1,0 % de 400), el contraste agrupado (2,5 %), el bruto con Holm (1,8 %), la emparejada (5,5 %) y el sesgo con muestra efectiva (3,5 %). **No pasan** el ECE del vigía (34,8 % con un pronóstico perfecto y muestra efectiva 30) y el «mejoran» del Brier skill (7,6 % de 1 000 sin información) → T224; y el simulador de `canal_ruptura` de T211 (98 de 100 sin costo) → T225. Ese último es el hallazgo: sobre ruido puro con velas de 1 m hechas de su propio camino gana **+1,21 pb/op (t 5,71)**, y con mechas al azar +0,10 (t 0,43). Probablemente no mira el minuto de la ruptura, y el bruto positivo de la línea base que hizo candidata a `canal_ruptura` (+1,55 a +4,14 pb) es compatible con ser ese artefacto. De paso, un `TypeError` de `calibration_opps` con acierto direccional `None`.
- **Archivos:** `v2/eim/analytics/nulls/{__init__,cases,cases_calib,registry,__main__}.py`, `v2/eim/analytics/audit/{nullity,build,render,__main__,levers}.py`, `v2/tests/analytics/test_t216_nulls.py`, `v2/reports/nulls/nulidad_2026-11-28.{json,md}`, `v2/docs/{MEDIDAS,ARQUITECTURA}.md`, `CLAUDE.md` (la regla), `.claude/skills/eim-auditoria/SKILL.md` (§0, séptima trampa en §1, §4), `PLAN/{T224,T225,STATUS,00_MASTER,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T216_nulidad.md`.
- **Pruebas:** 19 nuevas (≈ 15 s; incluidas las dos medidas sesgadas a propósito: el método de T212 §5 y el contraste por idea, 21 %), más las de auditoría, T215 y T211, verdes con `priority run batch`. Gate completo por la cola (`gate-t216`): **4 809 pasan, 13 saltadas, 0 fallos** (94 min y 6 pausas, tras dos reencolados por memoria; la cifra de 6 589 que se apuntó primero sumaba el intento cortado al 35 %, que comparte el mismo registro).
- **Abierto:** T224 y T225 (fase 33). Equipo con 0,7 GB libres de 16 y la cola parada: `gate-t222` fallido tras 2,9 h y 5 pausas, y `gate-t223` esperando margen. Las mediciones se hicieron en tandas cortas de un proceso.
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR; después T225, que es el más grave (una candidata de pre-registro sostenida por un simulador que gana sin señal), o T224.

## 2026-11-28 · T225 — El simulador de canal gana sin señal; T211 cerrada

- **Hecho:** T225 ☑ y T211 ☑ (◆ del usuario: «Sí, ciérrala»). El sesgo de `canal_op` sobre ruido era llenar **al nivel exacto** las órdenes de tipo stop (entrada por ruptura y stop): con el camino fino de cada apertura sintética, ese llenado gana +1,40 / +0,74 / +0,37 pb con 10 / 40 / 160 saltos por minuto (cae como 1/√saltos), la verdad da 0 y el minuto de la ruptura pesa +0,03 a +0,14. Simulador honesto `apertura_sim.ruptura_op` (deslizamiento declarado, huecos a la apertura, minuto de la ruptura en `orden` o `peor`): con `ciego` y 0 pb es exactamente `canal_op`; sobre ruido con su deslizamiento, −0,35 a +0,02 pb; su caso del registro `t225_ruptura_honesta` pasa (0/100; `canal_op`, 98/100). Línea base 2024–2026 rehecha sobre las mismas 1 522 562 velas, bajadas otra vez a 1 petición/s: `canal_op` reproduce el pre-registro; con 1 pb de deslizamiento, Tokio, Londres y CME quedan en 0. Placebo temporal a ±1–12 h: el bruto positivo sale **a cualquier hora** (47–54 de ~80 horas pasan sin costo) y con 1 pb pasan 1–3, lo que daría el ruido. Solo Nueva York se separa (+2,46 pb con 1 pb, t 2,2), frente a ≈ 7,9 pb de costo real. Tarea programada de T211 desactivada.
- **Archivos:** `v2/eim/analytics/{apertura_sim,apertura_base}.py`, `v2/eim/analytics/nulls/{cases_apertura,registry}.py`, `v2/tests/analytics/test_t225_simulador.py` (13), `v2/tests/analytics/test_t216_nulls.py` (cuenta del registro), `v2/reports/apertura/linea_base_t225_2026-11-28.{md,json}`, `v2/reports/nulls/nulidad_2026-11-28.{md,json}`, `v2/docs/MEDIDAS.md`, skill `eim-auditoria` §1, `PLAN/notas/T225_simulador.md`, `PLAN/{STATUS,T211,CONDICIONANTES,BACKLOG,ESTADO_PROYECTO}.md`. Datos (no versionados): `v2/data/apertura/linea_base/btcusdt_1m_2024-01-01_2026-11-23.parquet`.
- **Pruebas:** las 13 nuevas y las de T216 y T211 verdes con `priority run batch`; registro por `--solo`. Gate completo por la cola (`gate-t225`, 24 min sin pausas): **4 823 pasan, 13 saltadas, 0 fallos**.
- **Abierto:** el deslizamiento real de una ruptura de 1 m (BACKLOG, sin tarea). Al fusionar, quitar la regla de T211 del Vigía (`~/.claude/eim-vigia/estado_tareas.py`).
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de T225; luego T224 (umbrales de calibración con su muestra).

## 2026-11-28 · T224 — Los umbrales de calibración, con su muestra

- **Hecho:** T224 ☑. `eim/forecast/calib_null.py` (puro, vectorizado): `ece_null`, cuantiles del ECE de un pronóstico perfecto con las mismas probabilidades y la misma muestra (resultados remuestreados desde las propias probabilidades, con el solape de un horizonte por suma móvil de una caminata latente; semilla fija), y `skill_ci`, IC 95 % del Brier skill por bloques móviles de un horizonte con t de k−1 gl. `summarize` publica `ece_null` y `brier_skill_ci`; `verdict` dice «mejoran» solo si el IC excluye el 0 y «calibración imperfecta» solo sobre el p95. Vigía versión `2026-11-28` (`VERSIONS`): vigilar > p95, alerta > p99; cada revisión guarda `params_version`. Caso límite arreglado: con todas las probabilidades en un tramo el ECE es 0 por construcción y el redondeo (1e-14) alertaba; tolerancia 1e-9. Registro: `calib_ece` 11/400 (2,8 %), `calib_brier_skill` 2/1000 (0,2 %), las dos `passes=True`.
- **Archivos:** `v2/eim/forecast/{calib_null,calibration,calib_watch}.py`, `v2/eim/api/calib_watch.py`, `v2/eim/analytics/nulls/{registry,cases_calib}.py`, `v2/tests/forecast/{test_t224_calib_null,test_calib_watch}.py`, `v2/tests/api/test_calib_watch.py`, `v2/reports/nulls/nulidad_2026-11-28.{md,json}`, `v2/docs/MEDIDAS.md`, skill `eim-auditoria` §1, `PLAN/notas/T224_calibracion.md`, `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** 107 de pronóstico, vigía, auditoría y registro con `priority run batch`; registro por la cola (`t224-nulidades`, 90 s). Gate completo por la cola (`gate-t224`, 24 min sin pausas): **4 831 pasan, 13 saltadas, 0 fallos**.
- **Abierto:** pinball skill con 0,02 fijo, suelo del vigía −0,05 fijo y pronósticos con huecos (BACKLOG). Al fusionar, la API carga la versión nueva del vigía al reiniciarse.
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de T224.

## 2026-11-29 · T65 — Transcripción con marcas de tiempo (◐)
- **Hecho:** la cadena de T65 completa en código: subtítulos humanos → automáticos → ASR local de T63, quedándose con el primero cuya calidad medida pase (si ninguno pasa, el mejor queda `degraded` y T67 lo excluye). Fuente de subtítulos tras `TranscriptSource` (`youtube-transcript-api`, o un `.vtt`/`.srt` aportado), audio tras `AudioSource` (archivo del usuario leído en su sitio o `yt-dlp` aislado), troceado en tramos de 5 min que hacen de checkpoint. `yt-dlp`/`ffmpeg` corren con lista blanca de variables (ninguna `EIM_*` ni nada con KEY/SECRET/TOKEN), `HOME`/`APPDATA` en la carpeta temporal, `YTDLP_NO_PLUGINS`, versión fijada comprobada, argumentos prohibidos rechazados, tiempo y tamaño acotados; la carpeta temporal se borra bien o mal. Bloqueo o puerta de YouTube ⇒ `SourceBlocked`: la cola frena, devuelve el video a `pendiente` y avisa. Calidad medida con umbrales fijados antes (`t65-v1`): ASR por confianza ponderada, dudosos, alucinaciones, bucles, cobertura y WER si hay referencia; subtítulos por vacíos, repeticiones y desfase (el «rodar» del VTT automático se pliega antes de medir). Búsqueda BM25 propia con enlace `youtu.be/<id>?t=<s>`. `Segment` de T63 gana `confidence`/`no_speech` (faster-whisper).
- **Video real:** el archivo aportado por el usuario («Viene un PUMP en Bitcoin a 67.000 $», 26 min 16 s, sin subtítulos) por la cola con `small`: 351 segmentos, `ok`, confianza media 0,84, 0 % dudosos y alucinaciones, cobertura 99,9 %, audio borrado, 743 s de cómputo (×0,47). Tiempos comprobados en 0:02:30, 0:16:42 y 0:25:20 recortando 12 s del archivo y transcribiéndolos aparte: 100 %, 95 % y 100 % de lo oído está guardado en ese segundo, frente a 6 %, 5 % y 0 % a +60 s.
- **Visto en la corrida:** (1) el entorno de motores tiene DuckDB 2.0 y el principal 1.5.6: las bases que creaba (transcripciones y `localai.duckdb`) no las abría el principal. Arreglado con `eim.data.duck.connect_compat` (formato v1.5) y las dos bases, creadas hoy por esta corrida, convertidas sin perder filas. (2) La confianza de faster-whisper va por ventana de 30 s, no por frase. (3) ×0,47 frente al ×0,3 que estima la cola: BACKLOG T65 (7)–(9).
- **Revisión de código (medio):** 7 hallazgos, todos arreglados con prueba: video `en_curso` huérfano tras un corte, cambio de pesos o de tamaño de tramo al reanudar, «blocked» genérico que frenaba la cola, bloqueo contado como intento, cómputo acumulado de una corrida reanudada, tramos cortos reales tirados como transición; y además id de corrida repetido en el mismo milisegundo.
- **Archivos:** `v2/eim/data/video/{transcribe,transcribe_queue,transcripts,isolated}.py`, `v2/eim/video/transcript/{params,subtitles,normalize,quality,search,cli}.py`, `v2/eim/core/video.py` (`TranscriptSegment`), `v2/eim/localai/{results,health}.py`, `v2/eim/localai/backends/whisper.py`, `v2/eim/data/duck.py`, `v2/eim/video/__main__.py`, `v2/eim/observability/catalog/components_planned.py`, `v2/tests/video/transcript/` (43 pruebas) y `v2/tests/fixtures/video/transcript/`, `v2/docs/{OPERACION,SEGURIDAD}.md`, `PLAN/{CONTRATOS,STATUS,BACKLOG,ESTADO_PROYECTO}.md`.
- **Pruebas:** primer gate por la cola (`gate-t65`, 24 min): 2 fallos de convención (variables sin documentar, clave falsa que parecía real), arreglados; segundo gate por la cola (`gate-t65b`, 24 min sin pausas): **4 868 pasan, 13 saltadas, 0 fallos**.
- **Abierto:** los videos de la aceptación con subtítulos humanos y solo automáticos (catálogo de T64 con HTTP 400; instalar `youtube-transcript-api` y `yt-dlp` 2026.10.26 en el entorno de motores); enganche nocturno; WER con muestra real (BACKLOG T65).
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de T65; después arreglar el HTTP 400 del catálogo de T64 y correr los dos videos de YouTube para cerrar T65.
## 2026-11-29 · T209 cierre — verificada en vivo; el veto de 4h, diagnosticado (T228)

- **Hecho:** T209 ☑. La opción A estaba en la API desde el 2026-11-27 19:24:49 UTC: el usuario fusionó el #349 a las 19:21 y `sincronizar_main.ps1` relanzó la API (4 h 35 min antes del encendido del 28-nov que pedía esperar el freno; el corte oficial de T31, 14:38 UTC, no lo incluye; el «periodo completo» de `T31_cierre.md` §6 sí). En vivo: el primer informe `ok` de `literature` y `vwap` en 1h es el de las 20:00 UTC del 27-nov; hoy, día 29, los dos salen `ok` con sus avisos de ventana, y la regla de datos (`check_data` con `risk_v2` sobre los informes vivos, sin llamar a `GET /v2/risk`, que registra la decisión) pasa en 1h con 0 degradados. Las 7 decisiones con plan desde el despliegue son de 4h: 1 aprobada y ejecutada (29-nov 04:01 UTC, la primera desde el 10-nov) y 6 vetadas por `liquidations` + `microstructure`; ninguna cita a `literature` ni a `vwap`. La alerta `agentes_degradados` no los nombra desde el 27-nov 17:00 UTC. No ha salido plan de 1h desde el 25-nov. El cambio se anota en el informe semanal como distorsión conocida de `juanpablo-cpu` (2026-10-19 09:39 → 2026-11-27 19:24 UTC).
- **Diagnóstico de 4h (pedido del usuario), T228 ☐ con ◆:** en 4h `microstructure` sale 61 % de velas incompletas y `liquidations` 0,38–0,83 de cobertura; degradados los dos en 57 y 56 de los 57 cierres de la semana (en 1h, 0 y 7, nunca a la vez). Causas: (1) las reconexiones del recolector de liquidaciones cuentan como huecos del flujo; el arreglo de T150 (`EIM_MICRO_IGNORE_LIQ_GAPS=1`) tocaba encenderlo al cerrar T31 y no está puesto (con él, 34 %); (2) huecos reales viejos del recolector de T23 (22-oct → 2-nov, 14 % de las velas) dentro de la ventana de 83 días; (3) la medida cuenta velas, no tiempo: ≈ 0,5 % del tiempo en huecos HFT marca el 24–26 % de las velas de 4h (8 % en 1h), y la cobertura de `liquidations` son las últimas 24 velas (4 días en 4h), que 2–4 reconexiones de segundos al día bastan para tumbar. Fallos reales que deben seguir viéndose: cortes de red del equipo (`getaddrinfo failed` en las tres bolsas: 20, 28 y 29-nov, de 1 a 25 min) y los tramos `secuencia`/`sin_libro`. Opciones en `PLAN/T228.md`: A (interruptor + completitud en tiempo y ventana fija, recomendada), B (solo el interruptor), C (umbrales por marco, descartada). Medido leyendo solo la tabla de huecos y la caché de agregados.
- **Archivos:** `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py` (ya no suponen una sola distorsión; dos pruebas nuevas de T209), `PLAN/notas/T209_vetos_datos.md` («Verificación en vivo» y «Lo que queda: 4h»), `PLAN/T228.md` y `PLAN/notas/T228_veto_4h.md` (nuevos), `PLAN/{T209,STATUS,CONDICIONANTES,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`. Fuera del repo: la regla de T209 del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`) pide ya la fusión.
- **Pruebas:** las de distorsiones y el informe (25) y las del plan con `priority run batch`; gate completo por la cola (`gate-t209-cierre`, 24 min, sin pausas, un solo intento): **4 833 pasan, 13 saltadas, 0 fallos**; ruff limpio.
- **Abierto:** la ◆ de T228; mientras, cada plan de 4h se veta salvo en un cierre con `liquidations` en `ok`. En `main` hay un cambio sin confirmar en `PLAN/BACKLOG.md` (la entrada de T226 del 29-nov) y por eso `sincronizar_main.ps1` no actualiza `main` («no se actualiza para no pisarlos», 09:09 UTC): al fusionar este PR, la API no lo tomará hasta resolverlo.
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de cierre (◆ del usuario). El informe `semana_2026-W48.md` lo escribe el supervisor en el primer ciclo después del lunes 30-nov 00:00 UTC; la nota sale en él solo si la API ya corre este código. Si se fusiona después, `POST /v2/operation/report` con `start` y `end` de la semana escribe un informe del periodo con la nota (no reescribe el semanal).

## 2026-11-29 · T221 — Pesos por régimen: no se adoptan

- **Hecho:** T221 ☑ con veredicto **NO SE ADOPTA**. El código ya estaba en `main` (PR #380). Se corrió la medición pre-registrada por la cola (`t221-pesos-regimen`, IDLE, 2 procesos, `--min-ram-mb 1200`; panel en 2 645 s) sobre `v2/data/t197_banco`, copia idéntica de `1h` + `funding` de `v2/backups/t131_banco`. 8 292 instantes de 2023-01 a 2026-11. `regime` etiqueta el 100 %: 84 % rango, 14 % alta volatilidad y 2,3 % tendencia, sin las 200 muestras que pide §4. La escalera movió 5 de 40 celdas, todas en alta volatilidad (`ema`, `price_action`, `structure` y `vwap` a 0,5; `levels` a 1,5). Primero la potencia: MDE 0,0034 ≤ 0,01, así que la prueba se miró. Fuera de muestra, ΔIC −0,0020 (IC95 [−0,0047, +0,0006]) frente a la puerta +0,01; en descubrimiento solo llegó a +0,0047. Las descriptivas: ΔE[R] +0,042 y ΔSharpe +0,43, con las dos variantes perdiendo (−0,29 y −0,25 R por operación). `regime_weights` sigue `{}`, sin ◆. La regla T216 pedía nulidad para el MDE y para el IC que deciden: entra `t221_pesos_regimen` (ruido, 2,5 %): 5 de 100, pasa. Una sonda de 200 series sin señal muestra que con 24 bloques el bootstrap subestima su error típico ≈ 9 % (IC al 7 % en vez del 5 %). Eso no cambia el veredicto: el MDE real ≈ 0,0038. Antes de la corrida hubo una sonda de solo tiempo y memoria (0,52 s por instante, 200 MB), sin ninguna cifra del banco.
- **Archivos:** `v2/reports/t221_pesos_regimen.{md,json}`, `v2/eim/analytics/nulls/{cases_regime,registry}.py`, `v2/reports/nulls/nulidad_2026-11-29.{md,json}`, `v2/docs/MEDIDAS.md`, skill `eim-auditoria` §1, `PLAN/notas/T221_veredicto.md`, `PLAN/{STATUS,BACKLOG,CONDICIONANTES,ESTADO_PROYECTO}.md`. Datos (no versionados): `v2/data/t197_banco/` con el panel en `cache/agent_panel/BTCUSDT_1h_s4.parquet`.
- **Pruebas:** registro de nulidad por la cola (`t221-nulidad`, `--solo t221_pesos_regimen`: 5/100, pasa) y sonda del error típico (`t221-sonda-se`, 200 series, 555 s). Gate completo por la cola (`gate-t221`, `--retry-paused 1`, 33 min sin pausas, sobre `main` @ `1fe48e2` + esta rama): **4 834 pasan, 13 saltadas, 0 fallos**; ruff limpio.
- **Abierto:** BACKLOG T221: (1) `regime` casi nunca etiqueta tendencia; (2) `elliott` da sesgo 0 siempre en el histórico; (3) el IC de la síntesis a 4 velas es negativo, sin nulidad. Al fusionar, quitar la regla de T221 del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`).
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de T221 con el sí del usuario (de noche no se fusiona).

## 2026-11-30 · T226 ☑ — el pool no paginado queda por debajo de 1 GB

- **Hecho:** verificación de T226 (nota §10). `ICEsoundService` sigue activo desde el 29-nov (◆ del usuario, BACKLOG T226 de ese día) con un reinicio diario a las 04:00 hora local, así que se verificó que la fuga quede acotada: en 3 766 muestras de `data/usage` desde el 29-nov 04:59 UTC el pool no paginado nunca pasó de 633 MB; a las 14:19 UTC daba 510 MB, con 357 etiquetados, y las cuatro etiquetas de audio con ~55 250 asignaciones vivas, tantas como identificadores tiene el servicio (55 359, 5,4 h desde el reinicio). El reinicio nocturno funciona (09:00:20 UTC: 245 848 → 103 575 identificadores). El hueco de fragmentación (~1,5 GB el 28-nov) se fue con los reinicios del equipo del 29-nov (04:55 UTC, pedido por el usuario; 19:11 UTC, tras un apagón a las 17:35): la ventana de reinicio no hizo falta. El criterio de 100 000 identificadores por proceso ya no aplica con el servicio activo; queda escrito en la ficha.
- **Archivos:** `PLAN/{T226,STATUS,CONDICIONANTES,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `PLAN/notas/T226_pool_no_paginado.md` §10, `PLAN/status.js`. Fuera del repo: la regla de T226 sale del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`).
- **Pruebas:** solo cambian documentos. `ruff` limpio; gate completo por la cola (`gate-t226-cierre`): **4 871 pasan, 13 saltadas, 0 fallos**, en 2 036 s con una pausa de 130 s (RAM libre 731 MB), estado `hecho` y rc 0, sobre `main` @ `83c4fb1`.
- **Abierto:** BACKLOG T226: el driver sin ICEsound (arreglo de fondo), la alerta del pool, un `find.exe` que la noche del 30-nov subió el pool paginado a 3,1 GB (02:33–08:26 UTC, origen desconocido) y el apagón del 29-nov 17:35 UTC sin revisar.
- **En curso:** nada.
- **Siguiente paso:** fusionar el PR de cierre con el sí del usuario.
## 2026-11-30 · T228 — en 4h la completitud de los datos se mide en tiempo, no en velas

- **Hecho:** ◆ del usuario: opción A. `microstructure` y `liquidations` miden el **tiempo** reciente sin datos o en hueco en una ventana fija igual en todos los marcos (7 días y 24 h), con los mismos umbrales (30 % y 80 %): un segundo de reconexión ya no marca la vela de 4h entera. Los tramos llegan en `MarketSnapshot.data_gaps` (aditivo): los de `micro._read_gaps` y, por bolsa de liquidaciones, del fallo a la siguiente marca de vida (o silencios de marcas > 90 s). Sin tramos, la regla de antes. `microstructure` degradado sigue partiendo por la mitad su confianza (declarado: sigue al estado nuevo). Distorsión conocida en el informe semanal desde el despliegue de T209, sin cerrar hasta verificar.
- **Archivos:** nuevos `v2/eim/agents/data_time.py`, `v2/eim/data/data_gaps.py`, `v2/scripts/t228_recuento.py`, `v2/scripts/t228_interruptor.ps1`, `v2/tests/agents/test_t228_gap_time.py`, `v2/tests/agents/test_t228_risk.py`, `v2/tests/data/test_t228_data_gaps.py`; cambiados `v2/eim/core/market.py`, `v2/eim/data/snapshot.py`, `v2/eim/agents/microstructure/{agent,params}.py`, `v2/eim/agents/liquidations/{flow,params}.py`, `v2/eim/operation/distortions.py`, `v2/eim/observability/catalog/components_agents.py`, `v2/tests/operation/test_distortions.py`, `v2/docs/{OPERACION,RUNBOOK}.md`, `PLAN/{T228,STATUS,CONTRATOS,BACKLOG,CONDICIONANTES,BITACORA}.md`, `PLAN/notas/T228_veto_4h.md`, `status.js`, `roadmap.html`.
- **Pruebas:** en la nube, las de los agentes, la medida y el riesgo (sin red; las de lectura de parquet necesitan DuckDB); en la portátil, ruff, las de T228 y vecinas y el gate completo: pytest: 4868 pasadas, 37 omitidas, 0 fallos.
- **Cómo se hizo:** desde claude.ai leyendo la copia de la portátil (sin shell en el equipo). `aplicar_t228.cmd` aplicó la entrega en una copia aparte desde `origin/main`, pasó ruff, las pruebas y el gate, fusionó en `main` y trajo `main` a la carpeta principal. No reinicia nada en la portátil. Al fusionar, el icono de la bandeja de `juanpablo-cpu` trae el código; la API de allí solo lo usa tras reiniciarse (BACKLOG T209: con los servicios de la tarea al encender, `sincronizar_main` no la reinicia), y eso lo hace `t228_interruptor.ps1`.
- **Abierto:** BACKLOG T228 (la cantera sigue con `incomplete_fraction`; versiones de los agentes sin subir).
- **En curso:** T228 ◐ hasta encender el interruptor en `juanpablo-cpu`, el recuento retro y la verificación en vivo.
- **Siguiente paso:** en `juanpablo-cpu`, `v2\scripts\t228_interruptor.ps1` y, tras el siguiente cierre de 4h, `-SoloComprobar`; con los dos `_t228_*.txt`, anotar el recuento en la nota §8, poner `t1` a la distorsión y cerrar T228.
## 2026-11-29 · T229 — El catálogo de video no descubre nada: la clave que llega a Google no es la clave
- **Pedido:** la sesión de T65 (PR #398) necesita dos videos reales del catálogo de T64 y lo encontró parado: latido `caido`, las 4 consultas `channels` en `HTTP 400 badRequest`.
- **Hecho:** diagnóstico con evidencia, sin mostrar la clave. `video_fetches` registra 1 704 fallos seguidos desde el **2026-11-11 18:09 UTC**, no desde el 29: lo último correcto es del 10-nov. La causa es que `load_key` prefiere la variable `EIM_YOUTUBE_API_KEY` al archivo `~/.eim/youtube_api_key.txt`, y en este equipo hay una **variable de usuario** con ese nombre que no es una clave. Tiene 24 caracteres, solo mayúsculas y guiones bajos, como un marcador; las claves de Google tienen 39 y empiezan por `AIza`. Una llamada real con ella da 400 y el motivo útil está en `details[0].reason = "API_KEY_INVALID"`; el código leía solo `errors[0].reason`, que dice `badRequest`. Con la clave del archivo y los mismos parámetros, 200: la petición está bien formada y la API no ha cambiado. Arreglo: la clave se elige por su forma (`find_key`, con aviso y origen en el latido y en la CLI, nunca la clave). El motivo de Google se lee completo, y una clave rechazada para la pasada en la primera llamada (`KeyRejected`). Tras la pasada horaria del servicio (16:59 UTC), una pasada real de `discover` sobre `v2/data/video.duckdb` de la carpeta principal: 4/4 canales `ok`, 149 ids nuevos y 9 versiones nuevas (ediciones de Coin Bureau), 0 filas repetidas, 12 unidades (84 de 2 000 en el día). Antes, dos pasadas sobre un catálogo nuevo en el worktree: 200 filas para 200 ids, y la segunda sin nuevos ni cambiados.
- **Archivos:** `v2/eim/data/video/discover.py`, `v2/eim/data/video/service.py`, `v2/eim/video/__main__.py`, `v2/tests/video/test_key.py` (nuevo, 4 pruebas sin red), `v2/tests/fixtures/video/api_key_invalid.json` (respuesta real grabada, sin clave) y su `README.md`, `v2/docs/OPERACION.md`, `PLAN/{T229,STATUS,BACKLOG,BITACORA}.md`.
- **Pruebas:** `tests/video` (42) con `priority run batch`; ruff limpio. Gate completo por la cola: el primero (`gate-t229`) murió al 31 % con el cuelgue del equipo de las 17:39 UTC y se relanzó tras el reinicio como `gate-t229b` (`--retry-paused 1`, `--min-ram-mb 2500`, 58 min, sin pausas, rc 0; en su log, contando desde el último `[  1%]`): **4 874 pasan, 13 saltadas, 0 fallos**.
- **Abierto:** (1) **la cola sigue sin pendientes:** `relevance.py` descarta como `sin_permiso` los canales con `permission: "ninguno"` (postura del 7-nov) y los 4 de `watchlist_v2` lo son. Con la postura del 20-nov se podrían transcribir, y aplicarla es una `watchlist_v3` (◆, BACKLOG T229). De los 149 nuevos, 33 entrarían si no fuera por eso. (2) La variable de usuario sigue puesta: con T229 ya no tapa el archivo, pero borrarla lo decide el usuario. (3) El servicio de video de `main` sigue `caido` hasta fusionar T229 y reiniciarlo. (4) El hueco del 11 al 29-nov en Bloomberg y CNBC (`backfill`).
- **En curso:** nada.
- **Siguiente paso:** ◆ del usuario: fusionar el PR, reiniciar el servicio de video (o quitar la variable) y decidir la `watchlist_v3`.

## 2026-11-30 · T230 — La cola de video aplica la postura del 20-nov (`watchlist_v3`); hueco del catálogo relleno
- **Pedido:** el usuario delegó las decisiones que dejó T229 («toma tú la mejor decisión»). Fusionar, reiniciar el servicio de video y borrar la variable siguen pidiendo su sí, aunque la decisión esté delegada.
- **Hecho:** (1) **hueco del catálogo vivo relleno** con el código de T229 y la lista `v2` (la del servicio vivo, para no meter `v3` antes de fusionar), a las 14:2x UTC, entre dos pasadas del servicio: `backfill --since 2026-11-10` de Bloomberg (+648) y CNBC (+490, 20 versiones), con 58 unidades (133/2000 en el día). Quedan 4 560 filas para 4 521 ids, 0 repetidas, y Bloomberg tiene videos los 21 días; a CNBC le faltan solo cuatro días de fin de semana. (2) **T230, ◆ delegada:** permiso `lista` y `watchlist_v3`, igual a v2 salvo ese permiso en los 4 canales; aplica la postura que el usuario ya decidió el 20-nov, sin ampliarla. Simulación sobre una copia del catálogo vivo: 37 pendientes (26 Bloomberg, 10 CNBC, 1 Coin Bureau) llenan las 4 h de cómputo del día y 555 quedan en `tope_diario`.
- **Visto de paso:** la pasada del servicio de las 14:14 UTC tardó unos 11 min y tuvo el catálogo bloqueado: CPU al 100 % por pruebas de otra sesión, y el servicio corre en prioridad baja (T126). Es lo previsto; un `discover` a mano debe esperar a que el latido se renueve.
- **Archivos:** `v2/eim/video/watchlist.py`, `v2/eim/video/versions/watchlist_v3.json` (nuevo), `v2/eim/data/video/pipeline.py` (docstring), `v2/tests/test_param_versions.py`, `v2/tests/video/{test_watchlist,test_relevance,test_sources}.py`, `v2/docs/SEGURIDAD.md`, `PLAN/{T230,STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`.
- **Pruebas:** `tests/video` y `tests/test_param_versions.py` con `priority run batch`; ruff limpio. Gate completo por la cola (`gate-t230`, `--retry-paused 1`, `--min-ram-mb 2500`, 27 min, sin pausas, un solo intento): **4 878 pasan, 13 saltadas, 0 fallos**.
- **Abierto:** BACKLOG T230: `transcribe-queue` no se programa sola; siguen pendientes la variable de usuario y el reinicio del servicio.
- **En curso:** nada.
- **Siguiente paso:** ◆ del usuario: fusionar el PR #400 (T229 + T230) y reiniciar el servicio de video; borrar la variable `EIM_YOUTUBE_API_KEY` de usuario. Hecho el mismo día: ver la entrada siguiente.

## 2026-11-30 · T229 y T230 — cierre: fusión, reinicio del servicio de video y verificación en vivo
- **Hecho:** con el «Sí, las tres» del usuario: (1) borrada la variable de usuario `EIM_YOUTUBE_API_KEY` (el marcador de 24 caracteres; en Machine no existía). (2) El usuario fusionó el #400 en GitHub a las 15:20:07 UTC, antes de que terminara el gate de T230. Puse al día la carpeta principal con `sincronizar_main.ps1 -SinReiniciar` (83c4fb1 → 4f6d6d0, 15:20:49), sin reiniciar la API, porque el cambio solo toca el servicio de video. (3) Paré el servicio viejo (PID 15336 y su lanzador 14996), que estaba entre dos pasadas, y lo relancé como `servicio_continuo.ps1` (15:21:13), sin la variable en su entorno. **Primera pasada (15:21:14):** `ok`, 4/4 canales, `watchlist` v3, `key_source` = archivo, sin aviso, **37 pendientes** (las mismas que en la simulación) y 166/2000 unidades en el día.
- **Archivos:** `PLAN/{STATUS,BITACORA,BACKLOG,ESTADO_PROYECTO,T230}.md`.
- **Pruebas:** gate `gate-t230` en verde: 4 878 pasan, 13 saltadas, 0 fallos (ver la entrada anterior).
- **Abierto:** BACKLOG T230 (1): `transcribe-queue` no se programa sola. Nada relanza el servicio de video si se cae: solo `servicio_continuo.ps1`, al encender el equipo.
- **En curso:** nada.
- **Siguiente paso:** fusionar este PR de cierre (◆ del usuario). La sesión de T65 ya puede tomar videos reales de la cola.

## 2026-11-30 · T218 — Las cifras que cierran decisiones, re-derivables

- **Hecho:** los seis criterios de T218. Inventario `v2/reports/cifras/inventario.json` con las 14 decisiones de §0 de la skill `eim-auditoria` y 19 cifras (4 re-derivables, 8 con coste, 4 vivas, 3 artefactos, 0 sin fuente), cada una con valor, unidad, fecha, commit (resuelto con el git de la portátil al aplicar), comando exacto, datos, equipo y nulidad; índice generado `PLAN/CIFRAS.md`. `python -m eim.analytics.figures check|render|verify|stale`. Columna «Cifra (T218)» en §0 de la skill; T212 §5 marcado como artefacto con su fecha y sus enlaces; regla en `CLAUDE.md` y `v2/docs/MEDIDAS.md`; aviso de antigüedad (> 92 días) en `eim.continuity check`.
- **Primera verificación (portátil):** 4 coinciden · 3 no citables · 8 registro coincide · 3 condición se mantiene · 1 recalculada (las re-derivables: `t215_signo_puerta_15m` coinciden, `t215_signo_puerta_1h` coinciden, `t215_giros_1h` coinciden, `t215_giros_4h` coinciden); sin desvíos. Ventana de T215 §6: horas de inicio que reproducen las 8 cifras: 2026-08-20T12:00:00+00:00.
- **Archivos:** nuevos `v2/eim/analytics/figures/{__init__,__main__,inventory,recipes,render,verify}.py`, `v2/eim/continuity/figures_state.py`, `v2/reports/cifras/{inventario.json,verificacion_<fecha>.{json,md},ventana_t215_2026-11-30.txt}`, `v2/tests/analytics/test_t218_{figures,verify}.py`, `PLAN/CIFRAS.md`; cambiados `v2/eim/continuity/check.py`, `.claude/skills/eim-auditoria/SKILL.md`, `CLAUDE.md`, `v2/docs/MEDIDAS.md`, `PLAN/{STATUS,BACKLOG,BITACORA,ESTADO_PROYECTO}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** en la nube, las de T218 que no necesitan el registro completo de nulidades ni el índice (32 de 34); en la portátil, ruff, las de análisis, continuidad y plan, y el gate completo: pytest: 4908 pasadas, 37 omitidas, 1 fallo de tiempo ajeno a T218 (test_emit::test_cycle_overhead, 60,8 ms > 50 ms con el equipo cargado, como en T66), re-corrido aparte en verde (intento 1).
- **Cómo se hizo:** desde claude.ai leyendo la copia de la portátil (sin shell en el equipo). `aplicar_t218.cmd` aplicó la entrega en una copia aparte desde `origin/main`, resolvió los commits pendientes del inventario con git, generó `PLAN/CIFRAS.md`, corrió la primera verificación con los datos de la portátil, el diagnóstico de la ventana de T215 y el gate, fusionó en `main` y trajo `main` a la carpeta principal. No reinicia nada ni toca T31.
- **Primer intento (10:10–10:54):** gate verde (4 881 pasadas, 37 omitidas, 0 fallos), pero la verificación dio **desvío** en `t215_signo_puerta_15m` (+0,145 frente a +0,220) y `_1h` (+1,580 frente a +1,973) con la ventana supuesta (2026-08-20 00:00 UTC), y la fusión falló porque `main` había avanzado con T228 mientras corría el gate. El diagnóstico de la ventana encontró que **solo** el inicio 2026-08-20 12:00 UTC (1 de 61 horas probadas) reproduce a la vez las 8 cifras publicadas de T215 §6; el inventario fija esa ventana y `aplicar_t218b` rehízo la entrega sobre el `main` nuevo. La misma tabla muestra que mover el inicio unas horas lleva el signo de la puerta rápida de +0,07 a +0,38 y el de la de 1h de −1,36 a +3,43: otra prueba de que no distinguen dirección.
- **Decisiones de diseño:** «releer el informe de un banco» no cuenta como re-derivar (estado «con coste», resultado «registro coincide») y no reinicia el reloj del trimestre; las cifras vivas se juzgan por la condición que sostenía la decisión, no por su valor de entonces; la puerta se re-deriva tal como era al medirla (marco mayor y EMAs escritos en la receta), no con el `ExecParams.htf` de hoy.
- **Abierto:** BACKLOG T218 (6 puntos), sobre todo programar antes de febrero la re-derivación con coste en `juanpablo-cpu`.
- **Siguiente paso:** ninguno obligado; T217 (veredicto de verificación firmado) es la hermana de la fase 33.

## 2026-11-30 · T116 — tres gates verdes con el equipo descargado: tarea cerrada

- **Hecho:** T116 ☑. Con el permiso del usuario, los servicios de `juanpablo-cpu` estuvieron parados de 16:03 a 17:37 UTC, después de la decisión de 4 h de las 16:00. Antes se desactivó la tarea `EIM - vigilante del conjunto` (`Disable-ScheduledTask`), y se reactivó a las 17:40, tal como estaba. Tres gates seguidos por la cola (IDLE, `--retry-paused 1`, Python del venv, `--durations=10`), **los tres verdes**: 4 899, 4 933 y 4 933 pasan, 13 omitidas, 0 fallos, en 1 451, 1 376 y 1 421 s, sin pausas; `ruff` limpio. Con los servicios en marcha, el gate de hoy tarda 27–34 min, y ninguna prueba pasa de 60 s. Con las 6 verdes con los servicios del 2026-10-24 queda cumplido el entregable 6 (Ollama generando es medición aparte, ◆ 2026-11-20). Al volver, los cinco latidos estaban frescos a las 17:39 y el bróker procesó la vela de 17:30.
- **Incidencias:** (1) `detener_servicio.ps1 -Todo` dejó en pie la interfaz (Vite, por el `.bin\\..\` de su línea de órdenes) y el servicio de video (`eim.video run`), que se pararon a mano: BACKLOG T116 (2026-11-30). (2) El icono de la bandeja trajo a `main` el #406 a las 16:49, con el gate 1 en marcha (pruebas ya recogidas; corrió `beecfa0`). Para los gates 2 y 3 se paró el icono, y `main` se quedó en `53415f9`; al levantar los servicios, volvió. (3) La parada duró 1 h 34 min, no la hora prevista, porque delante había tres trabajos de otras sesiones (`gate-t227`, `t65-tiempos-yt`, `t228-recuento`), y con los servicios en marcha no había RAM para ellos. La sesión de T228 avisó de la parada y se le confirmó que era de T116.
- **Archivos:** `PLAN/notas/T116_gate.md` (sección del 2026-11-30, con la tabla de las tres corridas y las 10 más lentas), `PLAN/{STATUS,CONDICIONANTES,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`, `v2/docs/RETOMAR_COLABORADOR.md` §5 (tiempos de hoy), `PLAN/status.js`. Fuera del repo: regla de T116 del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`).
- **Pruebas:** los tres gates de arriba (`data/jobs/out/20261130-16040{8,11,14}-gate-t116-descargado-*.log`). La rama solo toca documentación: `ruff`, `tests/plan`, `tests/docs` y `tests/repo`, más `python PLAN/build_roadmap.py`.
- **Abierto:** BACKLOG T116 (2)–(4) y el arreglo de `detener_servicio.ps1 -Todo`. Al fusionar, quitar la regla de T116 del Vigía del móvil.
- **En curso:** nada.
- **Siguiente paso:** fusionar este PR (◆ del usuario). T201 (gate troceado y programado, «T116 sin intervención») ya no espera a T116.

## 2026-11-30 · T228 cierre — interruptor verificado, recuento retro y verificación en vivo
- **Pedido:** continuar T228 en `juanpablo-cpu`. El usuario dio su sí para encender `EIM_MICRO_IGNORE_LIQ_GAPS=1` y reiniciar la operación en papel, sin parar la captura HFT ni el recolector de liquidaciones.
- **Hecho:**
  - **El interruptor ya estaba encendido.** `main` estaba al día (`beecfa0`) y la variable de usuario ya valía `1`. Llega a los servicios desde el arranque del 29-nov 19:14 UTC: en 1h la micro bajó de 0,194 a 0,080 de velas incompletas, y en 4h de 0,605 a 0,343. Nadie lo anotó. La regla nueva entró en la API a las 15:44:29 UTC: `sincronizar_main` trajo el #402 y el vigilante relanzó la API.
  - **Pasos de `t228_interruptor.ps1` a mano.** Hora anotada: 15:57:50 UTC (1796054270507). Se puso la variable y se corrió `detener_servicio.ps1` (rc 2: dijo «sin permiso» para la API y los líderes, pero cayeron igual). Tras 15 s, `servicio_continuo.ps1 -ConWeb`. La API nueva arrancó a las 15:58:21 UTC.
  - **Estado antes y después** (`--ahora`): en 4h, `incomplete_fraction` pasa de 0,600 a 0,340, y los dos agentes salen `ok` con la regla «tiempo». La micro cuenta 0,17 % de 7 días sin datos y `liquidations` 0,933 de cobertura.
  - **Verificación en vivo, cierre de 4h de las 16:00:** `/v2/reports` da los mismos valores. La decisión de 4h de las 16:01:11 se vetó por «R:R 1.35 < 1.50» y por la operación abierta, sin ninguna razón de datos. Se leyó del registro de operación: a las 16:03 UTC la sesión de T116 paró todos los servicios, con el permiso del usuario, para sus gates descargados, y la API dejó de responder. No se relanzó nada. Con los servicios de vuelta (17:37 UTC), `/v2/risk/decisions` lo confirma, y el plan de 4h de las 20:01 se vetó solo por la operación abierta, con los dos agentes en `ok` y la regla «tiempo».
  - **Recuento retro de 30 días, por la cola (30 s):** pasan el filtro de datos 178 de 180 cierres de 4h (11 con la regla vieja) y 703 de 720 de 1h (575). Lo que sigue degradado son caídas reales de los recolectores (1–2, 3, 10 y 18-nov). Nota §8.
  - **Distorsión de T228 con `t1` = 15:44:29 UTC,** la hora del despliegue. El reinicio de las 15:58 no cambió ni el código ni el entorno.
- **Visto de paso (BACKLOG T228):**
  - La micro no ve las caídas de la captura que no dejan tramo: el reinicio del 29-nov de 04:35 a 05:00 y el cuelgue de las 17:39 a las 19:11.
  - `liquidations` no ve una caída del recolector mientras dura: su ventana termina en la última vela de flujo. En la caída de 22,8 h del 31-oct al 1-nov siguió `ok`.
  - Nada de esto cambia ningún estado en la semana medida. Las dos son candidatas a una tarea; no se abre por T220.
- **Archivos:**
  - En el repositorio: `v2/eim/operation/distortions.py`, `v2/tests/operation/test_distortions.py`, `v2/docs/OPERACION.md`, `PLAN/{T228,STATUS,CONDICIONANTES,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/notas/T228_veto_4h.md` (§7 corregido, §8 y §9), `PLAN/status.js` y `PLAN/roadmap.html`.
  - Fuera del repositorio: la regla de T228 del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`).
- **Pruebas:** ruff limpio y `tests/operation/test_distortions.py` 9 de 9. Gate completo por la cola, **verde al quinto intento** y ya sobre el árbol fusionado con `main` (`4b0ac84`): **5 000 pasadas, 13 omitidas, 0 fallos** (`20261201-144410-gate-t228-cierre-4-089a`, 5 259 s, 2 pausas y un reencolado por memoria). Repetido el 2026-12-08 tras traer `main` (`aac0e28`: T205, T231, T232), verde al primer intento: **4 957 pasadas, 13 omitidas, 0 fallos** (`20261208-205153-gate-t228-cierre-6-8dce`, 3 212 s, 4 pausas por memoria; la diferencia de recuento es la que anota BACKLOG T228 2026-12-01). Los dos primeros intentos fallaron en una prueba ajena a este cierre, distinta cada vez, que pasa sola:
  - `tests/data/test_duck_compact.py` (`compact` devolvió `None`; 3 de 3 en solitario).
  - `tests/continuity/test_check.py::test_offline_with_data_warns_but_never_says_up_to_date` (BLOQUEO en vez de AVISO; 12 de 12 en solitario).
  - Causa probable de la segunda: la cola congela el árbol del trabajo en cada pausa (3 y 6 pausas, con Chrome en 4 GB y 1,4 GB libres), y el `git` de `gitstate` tiene un límite de 60 s que sigue corriendo mientras está congelado.
  - Los intentos 3 y 4 (30-nov 22:52 y 1-dic 04:25) no fallaron ninguna prueba: murieron esperando margen (`rc=None`, 6 y 2 pausas) con el equipo por debajo de 1 GB libre. El desbloqueo fue relanzar el servicio de líderes (RUNBOOK §10, con permiso del usuario el 1-dic): retenía 2 151 MB frente al tope de 0,93 GB de `docs/OPERACION.md` §6, y al relanzarlo la RAM libre pasó de ~1 GB a 4 293 MB. En 50 min ya estaba de vuelta en 1 833 MB, así que el relanzamiento compra horas, no arregla el crecimiento.
- **Visto de paso (gate):** las pausas de la cola pueden hacer fallar pruebas con tiempo límite (BACKLOG T228).
- **Abierto:** BACKLOG T228 (los dos límites y la variable puesta sin registro).
- **En curso:** nada.
- **Siguiente paso:** ◆ del usuario: abrir o no una tarea para que los agentes de datos vean las caídas de la captura.
## 2026-12-03 · T205 — Orquestador y vigía de la automatización

- **Hecho:** registro único de 16 automatismos existentes y T197–T204 (planeados), con equipo, disparador, comprobación, reintentos y vuelta atrás (`orch_registry.py` → `data/operation/orchestrator.json`). Latido y resultado por el diario `runs.jsonl` (`mark`, `journal_run`; la retención de líderes ya anota su pasada) y por lo que lo existente ya dejaba (registros `bien`/`FALLO`, `sync_main.json`, JSONL de los vigías, archivo más nuevo del efecto). Juicio: no corrió, falló, sin efecto, colgado; lo dado de alta después de su hora no se exige. Respuesta solo con `EIM_ORCH_ACT=1` (reintento acotado, vuelta atrás, un pesado a la vez por la cola, dependencias, freno de T31); por defecto solo avisa. Mapa `operation.orchestrator` con semáforo por automatismo, `GET /v2/orchestrator`, el icono lanza la pasada cada 5 min y avisa de fallos y de que el orquestador deje de latir; foto compartida entre equipos (rama `orquestador/<equipo>`). Simulacro `drill`.
- **Archivos:** nuevos `v2/eim/operation/{orch_registry,orch_journal,orchestrator,orch_cli,orch_mirror}.py`, `v2/eim/api/orchestrator.py`, `v2/tests/operation/test_t205_orchestrator.py`; cambiados `v2/eim/api/main.py`, `v2/eim/data/leader_service.py` (diario de la retención), `v2/eim/nursery/mirror.py` (rama y archivo parametrizables), `v2/eim/observability/catalog/components_flow.py`, `v2/eim/web/src/obs_detail.ts`, `v2/scripts/icono_bandeja.ps1`, `v2/docs/OPERACION.md`, `PLAN/{T205,STATUS,BACKLOG,CONDICIONANTES,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** en la nube (sin DuckDB, httpx ni FastAPI, simulados solo para importar): las 16 de T205, `tests/docs` y `tests/nursery/test_mirror.py` (salvo la que necesita FastAPI de verdad, que tampoco pasa sin mis cambios); `flake8` sobre lo nuevo (sin `ruff` en la nube). **El gate completo no corrió**: falta en un equipo.
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub (sin shell en los equipos). No reinicia nada: el icono nuevo entra al reiniciarlo.
- **Abierto:** BACKLOG T205 (5 puntos).
- **En curso:** T205 ◐ hasta el gate y ver el simulacro en los dos equipos.
- **Siguiente paso:** en cada equipo, reiniciar el icono de la bandeja, `python -m eim.operation.orchestrator status` y `drill`; correr el gate por la cola y cerrar T205. Luego T197 (despliegue al fusionar) ya puede anotar en el diario.

## 2026-12-03 · T205 — cierre: simulacro en vivo, gate verde y dos ajustes por lo visto en los equipos

- **Hecho:** T205 ☑. Icono de la bandeja reiniciado en los dos equipos; los dos publican su estado (rama `orquestador/<equipo>`) y la portátil ve el de `juanpablo-cpu`. Simulacro (`drill`) visto en vivo en la portátil: aviso de Windows, línea «Orquestador: 5 con aviso» del menú del icono y escritorio rojo en el mapa; la pasada siguiente lo quitó. Ajustes por lo visto: (1) lo que deja su propio registro se exige aunque se acabe de dar de alta (el escáner de la portátil, parado desde el 2026-11-30, salía «sin efecto» en vez de «no corrió»); (2) fuera del registro el seguimiento de apertura (T211), desactivado desde el 28-nov, que el primer estado de `juanpablo-cpu` marcó como aviso; (3) ruff en limpio (`datetime.UTC`, orden de imports).
- **Avisos reales que ya da:** en la portátil, la copia externa diaria sin publicar desde el 2026-11-30 (la de hoy pausada en la cola por RAM) y el escáner diario sin correr desde el 2026-11-30.
- **Archivos:** `v2/eim/operation/{orchestrator,orch_registry,orch_cli,orch_journal}.py`, `v2/eim/data/leader_service.py`, `v2/tests/operation/test_t205_orchestrator.py`, `PLAN/{T205,STATUS,CONDICIONANTES,BACKLOG,BITACORA}.md`, `status.js`, `roadmap.html`. Fuera del repo, en la portátil: `aplicar_t205.cmd`, `aplicar_t205b.cmd`, `simulacro_t205.cmd` y sus `_t205*_resultado.txt` (se pueden borrar).
- **Pruebas:** portátil: ruff limpio y 243 pruebas que tocan T205 (catálogo, mapa, espejo, documentación, seguridad de la API, retención, plan, repo), 0 fallos; el gate completo no cupo en su RAM (la cola lo canceló dos veces por memoria, sin fallos hasta el 33 %). `juanpablo-cpu`: ruff limpio y gate completo por la cola (`gate-t205`, `--min-ram-mb 2500`, 1 736 s, sin pausas, rc 0) sobre `548caa1`; el último commit (`7f245cc`, quitar la fila de apertura) solo toca el registro y documentos, con las pruebas de T205 verdes en la nube.
- **Abierto:** BACKLOG T205. La copia externa y el escáner de la portátil necesitan atención (los avisa el orquestador).
- **En curso:** nada.
- **Siguiente paso:** T197 (despliegue automático al fusionar), que ya puede anotar en el diario del orquestador.

## 2026-12-03 · T231 y T232 abiertas — la biblioteca en el mapa y el ciclo de aprendizaje bibliográfico

- **Hecho:** a pedido del usuario, diagnóstico de por qué «Consulta a la biblioteca» (T55) y «Biblioteca de trading» (T52) dicen «Último evento: nunca». La consulta está apagada por diseño (`EIM_LIBRARY_LLM=1` + `ANTHROPIC_API_KEY`), su fila del catálogo no tiene `switch` y `POST /v2/library/ask` no emite eventos; la biblioteca es un almacén fijo que nunca emite y el agente `literature` trabaja con una copia en código de sus fichas (`CARD_META`). De fondo: los libros no nutren decisiones porque T54 y T155 no hallaron ventaja y porque el ciclo de aprendizaje es manual (nada de la biblioteca en `orch_registry`). El usuario fijó la idea base (que la bibliografía nutra análisis y proyección) y aprobó abrir las tareas.
- **Archivos:** nuevos `PLAN/T231.md` (mapa) y `PLAN/T232.md` (trazas automáticas, re-medición semanal pre-registrada con nulidad, aviso ◆, investigación mensual y estudio ◆ de la cantera); cambiados `PLAN/{STATUS,00_MASTER,BITACORA}.md`, `status.js`, `roadmap.html`.
- **Pruebas:** no aplica (solo plan); `python PLAN/build_roadmap.py --no-publish` sin errores.
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub; código leído del equipo del usuario.
- **Abierto:** encender la consulta con modelo de lenguaje sigue siendo ◆ del usuario (costo por pregunta; solo sirve a preguntas manuales).
- **En curso:** nada nuevo.
- **Siguiente paso:** T231 (bajo esfuerzo, solo observabilidad) y después T232, empezando por su pre-registro.

## 2026-12-03 · T231 — el mapa dice la verdad de la biblioteca (código hecho)

- **Hecho:** «Consulta a la biblioteca» tiene interruptor `library_llm` (encendida solo con `EIM_LIBRARY_LLM=1` y `ANTHROPIC_API_KEY`) y deja un evento por consulta sin texto; «Biblioteca de trading» se juzga como fuente fija con una sonda de solo lectura (fichas que cargan, archivos, fecha) y deja de salir «En espera»; la flecha hacia «Reglas de los libros» es de origen (copia en código), rotulada así y fuera de los desvíos «declarada y nunca vista».
- **Archivos:** nuevos `v2/eim/observability/store_probes.py`, `v2/tests/observability/test_t231_library_map.py`; cambiados `v2/eim/observability/{switches.py,catalog/model.py,catalog/__init__.py,catalog/components_flow.py,catalog/components_agents.py}`, `v2/eim/api/{obs,library}.py`, `v2/eim/web/src/{obs_types,obs_detail,obs_graph,obs_legend}.ts`, `v2/eim/web/src/obs.css`, `v2/tests/api/test_obs_api.py` (la pieza «callada» de su prueba ya no puede ser un almacén fijo), `PLAN/{STATUS,CONDICIONANTES,BITACORA}.md`, `status.js`.
- **Pruebas:** en la nube, sin DuckDB, FastAPI ni httpx (simulados solo para importar): 6 de las 7 nuevas pasan, más `test_t174_map` y `tests/docs`; la que levanta la API de verdad queda para el gate. Los fallos que salen en `test_catalog`, `tests/library` y `test_service_heartbeats` son los mismos sin mis cambios (dependencias ausentes). `tsc --noEmit` sin errores nuevos (solo falta `vite/client`, igual que antes). Sin `ruff` en la nube. **El gate completo no corrió.**
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub (sin shell en los equipos).
- **Abierto:** nada nuevo.
- **En curso:** T231 ◐ hasta el gate y verlo en vivo.
- **Siguiente paso:** en un equipo, traer `main`, gate por la cola, `npm run build`, reiniciar la API y mirar las dos piezas en el mapa; cerrar T231 y empezar T232 por su pre-registro.

## 2026-12-08 · Operación — el bróker simulado, 45 h parado por el corte del reinicio del 7-dic

- **Hecho:** al reiniciar la operación en papel para que tomara el cierre de T228 (#409), el registro de operación mostró que el ciclo del bróker fallaba desde el 2026-12-07 01:01 UTC con «No magic bytes found at end of file». El reinicio del equipo de esa noche (~00:50 UTC) fue un corte sucio y dejó 5 parquet de la ventana 00:46:49–00:47:20 UTC llenos de bytes nulos: `micro_hft/{bbo,depth,mark,trades}` y `micro/top` de `symbol=BTCUSDT/date=2026-12-07/hour=00`. Con el sí del usuario se apartaron como el 19-nov, renombrándolos a `corrupto-20261207-part-*.parquet` (los lectores solo leen `part-*.parquet`; no se borró nada). De los 736 parquet escritos entre las 00:30 y las 01:30 UTC, solo esos 5 estaban rotos. El primer ciclo después terminó bien (22:27:54 UTC, 1h y 4h analizadas) y `/v2/health` volvió a «operando».
- **El coste:** 528 ciclos fallidos entre el 7-dic 01:01 y el 8-dic 22:10 UTC; solo pasaron tres ráfagas (7-dic 14 h y 20 h, 8-dic 19 h), con 2 decisiones cada una. La alerta crítica «El ciclo de operación falla» estaba en el registro todo ese tiempo.
- **El reinicio:** tras el reinicio del equipo, la tarea «EIM - servicio continuo al encender» había lanzado los servicios en la sesión 0. Desde la sesión del usuario no se pueden parar: `sincronizar_main.ps1` trajo #409 y escribió «se aplican cuando arranque el servicio», y `detener_servicio.ps1` y `Stop-Process` dieron «Acceso denegado». Se paró con `detener_servicio.ps1` elevado (aviso de UAC aprobado por el usuario; solo API, líderes y sus vigilantes) y se arrancó con `servicio_continuo.ps1 -ConWeb` desde la sesión del usuario: API nueva a las 22:07:42 UTC, ya en la sesión 1, con `EIM_MICRO_IGNORE_LIQ_GAPS=1`. La captura HFT y las liquidaciones no se cortaron.
- **Archivos:** `PLAN/BITACORA.md`, `PLAN/BACKLOG.md`. En los datos, los 5 parquet renombrados.
- **Pruebas:** sin código. Comprobado en vivo: ciclo `ok`, `/v2/health` «operando», captura HFT y liquidaciones vivas.
- **Abierto:** lo que falta desde el apagón del 19-nov (BACKLOG) ya tiene un coste medido; nueva línea en BACKLOG.
- **En curso:** nada.
- **Siguiente paso:** decidir si la comprobación de integridad del almacén al arrancar pasa a tarea.

## 2026-12-09 · Operación — pestañas negras de PowerShell que se abrían solas

- **Hecho:** el usuario veía cada cierto tiempo una pestaña negra de Windows Terminal (`powershell.exe`) que tenía que cerrar. Causa: con Windows Terminal como consola predeterminada, las tareas programadas del EIM lanzaban `powershell.exe -WindowStyle Hidden`, y Terminal no lo oculta. Ahora todas se lanzan con `wscript.exe //B //Nologo eim_oculto.vbs /esperar "<script>.ps1"` (sin consola, PowerShell creado ya oculto); `/esperar` conserva duración, resultado, `IgnoreNew` y límite de tiempo en el Programador. Nuevo `ocultar_ventanas_tareas.ps1` reescribe las tareas ya registradas (solo la acción) y corrige rutas que apunten a la ubicación vieja de la carpeta (traslado al disco externo del 2026-12-08).
- **Archivos:** `v2/scripts/eim_oculto.vbs` (opción `/esperar`), nuevo `v2/scripts/ocultar_ventanas_tareas.ps1`; acción de la tarea en `instalar_inicio_automatico.ps1`, `instalar_copia_externa.ps1`, `dvol_colector.ps1`, `opciones_colector.ps1`, `escaner_diario.ps1`, `revision_t96.ps1`, `t135_ab_semanal.ps1`, `cantera_informe_mensual.ps1`, `apertura_informe_mensual.ps1`; `v2/docs/RUNBOOK.md` §21.
- **Pruebas:** `tests/repo` y `tests/docs` pasan; el análisis de los `.ps1` (`test_scripts_ps1.py`) se omite en la nube (sin PowerShell) y queda para el gate en un equipo.
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub; tareas y scripts leídos del equipo del usuario.
- **Abierto:** correr `ocultar_ventanas_tareas.ps1` una vez en cada equipo (laptop y juanpablo-cpu).
- **En curso:** nada.
- **Siguiente paso:** confirmar que no vuelven a salir pestañas y que el vigilante sigue latiendo.

## 2026-12-09 · T231 — gate, build y verificación en vivo (cerrada)

- **Hecho:** T231 cerrada (☑). Gate por la cola en la portátil: ruff verde; pytest con un solo fallo, `tests/paper/asym/test_phase2.py::test_adopted_maker_converts_only_later_ideas`, también al repetirlo solo. No era del código: la caché de pytest (`v2/tests/**/__pycache__`) guardaba la ruta de `C:` de antes del traslado al disco externo, así que `inspect.getsource` (que usa `rules_fingerprint`) buscaba el archivo donde ya no está. Borrada la caché, la repetición (`tests/paper/asym/test_phase2.py` y `tests/observability`) pasa: rc 0. `npm run build` sin errores. API reiniciada a las 16:54 UTC desde el venv de `D:`.
- **Comprobado en vivo** (lo que lee la interfaz): `library.query` con `off_reason` «Apagada a propósito… EIM_LIBRARY_LLM=1 y ANTHROPIC_API_KEY…», sin `idle` ni `no_data`; `library.cards` con `fixed` «Fuente fija: 138 fichas en 8 archivos, cargan bien», sin `idle` ni `no_data`; en `/v2/obs/graph` la flecha `library.cards → agent.literature` lleva `origin` y no sale en los desvíos. La captura del panel la sustituye esa lectura de la API: la sesión no podía ver la pantalla.
- **Traslado a `D:`:** el acceso EIM del escritorio y las tareas programadas visibles ya apuntaban a `D:\16.0 - TRADING BOT`; los servicios corren con el venv de `D:` (cada servicio sale dos veces en la lista de procesos porque el `python.exe` del venv de Windows lanza el del sistema: no son duplicados). La copia de `C:` ya no existe.
- **Archivos:** `PLAN/STATUS.md`, `PLAN/CONDICIONANTES.md`, `PLAN/BITACORA.md`, `PLAN/roadmap.html`, `PLAN/status.js`. Sin código.
- **Cómo se hizo:** desde claude.ai, con scripts en `D:\16.0 - TRADING BOT\Claude outputs` (`t231_completar`, `t231_cerrar`) que ejecutó el usuario; registros `t231_resultado.txt` y `t231_cierre.txt` en esa carpeta.
- **Abierto:** tras mover la carpeta del proyecto hay que borrar `v2/tests/**/__pycache__` antes del gate (la caché de pytest guarda rutas absolutas). En `juanpablo-cpu`, igual si algún día se mueve.
- **En curso:** nada.
- **Siguiente paso:** ninguno de T231; T232 (aprendizaje automático de la biblioteca) sigue en la hoja de ruta.

## 2026-12-09 · T232 — la biblioteca aprende sola (◐: construida; falta verla en vivo y la ◆ del punto 7)

- **Hecho:** pre-registro `PLAN/notas/T232_preregistro.md` en un commit propio (`0ec3a64`) antes de escribir código; anexos (`0acd48b`) antes de tocar datos reales: (1) el IC t de M2 **no pasaba su nulidad** (17/400 = 4,25 % con nivel 1,67 %, todos al alza por la asimetría de la escalera) → bootstrap-t (0/400); (2) la primera lectura con datos reales es descriptiva y no consume miradas. Tres tareas en la API (gancho `biblioteca` del bróker, en los dos equipos): trazas cada día 00:20 UTC (`trace.jsonl` solo adición e idempotente + una línea por pasada en `data/library/learning/trazas.jsonl`; falla si una operación que cuenta queda sin traza), re-medición cada lunes 02:00 (`reports/literature/aprende_<fecha>.{md,json}`, línea en la auditoría) e investigación el día 1 de cada mes en un hilo aparte (sin `--full`; hipótesis en `data/library/learning/investigacion_<fecha>.json`, nunca en `cards.json`). Miradas por tamaño de muestra con α = 0,05/3; ◆ en `data/library/learning/decisiones.jsonl` solo si IC excluye 0 **y** nulidad pasada; el gancho late en ámbar con una ◆ abierta. Nunca activa nada.
- **Lectura inicial con datos reales** (foto del libro central de `juanpablo-cpu`, `data/share_repo/view/juanpablo-cpu/20261209T002947Z-api/paper_ledger.parquet`): `v2/reports/literature/aprende_2026-12-09_inicial.md`. M1: 0 ideas desde T0; en todo el libro 312 respaldadas frente a 1 contradicha (no se forma el grupo de comparación: BACKLOG T232 (1)). M2: 108 operaciones de sombra vividas en 8 versiones; `lit_envolvente@1h` 38 (su mirada de 30 la hará la tarea), `lit_rsi_recruce@1h` 28 (≈ 3 días), el resto 2–15. M3: solo en la API (el almacén de pronósticos no viaja en la experiencia compartida). Ninguna ◆.
- **Punto 7 (◆ pendiente):** `PLAN/notas/T232_cantera_estudio.md`. Ninguna opción hace disparar más a las reglas. A (plazas de reserva) no la permite `cantera_v1`; B (`cantera_lit_v1` aparte, m = 9, umbral e ≥ 90: potencia 20 %/42 %/75 % con 100/150/250 op. para μ = 0,25 R); C (seguir con M2: 29 % con 120 op.). Recomendado C ahora y B como confirmación si una regla sale positiva.
- **Archivos:** `v2/eim/library/learn/{__init__,__main__,measures,report,loop}.py`, `v2/eim/data/library_learn.py`, `v2/eim/api/library_learn.py`, `v2/eim/api/main.py`, `v2/eim/analytics/nulls/{cases_biblioteca,registry}.py`, `v2/eim/analytics/audit/{__main__,build,render,sources}.py`, `v2/eim/operation/orch_registry.py` (filas `lib_trazas`, `lib_remedicion`, `lib_investigacion`), `v2/eim/observability/catalog/components_flow.py` (`library.learning`), `v2/eim/web/src/obs_iso_eco_specs.ts`, `v2/reports/nulls/nulidad_2026-12-09.*`, `v2/docs/MEDIDAS.md` (trampa 5), `PLAN/{STATUS,CONDICIONANTES,ESTADO_PROYECTO,BACKLOG}.md`.
- **Pruebas:** `tests/library/digital/test_t232_learn.py` (21: trazas idempotentes, pasada que falla sin traza, miradas una vez, ritmo, muestra insuficiente sin ◆, sin nulidad sin ◆, lectura inicial, nada posterior al momento, ideas por perfil, sombra de la familia, bootstrap-t, filas del orquestador y su juicio de «no corrió»/«fallo», gancho y ámbar, ruta, CSV, investigación sin tocar `cards.json`). Nulidades: 1,5 % · 0 % · 0 % (`python -m eim.analytics.nulls --solo t232_…`). Gate en la nube: ruff verde; pytest 4 903 pasan, 69 omitidas, 7 fallos: 1 era mío (`test_universe_single`: leía `retro` a mano → ahora `universe.is_retro`; repetido en verde) y los otros 6 fallan igual en `main` sin estos cambios (falta `pyarrow`, proxy de la nube, bloqueo de archivos de Linux). `npm run build` no se corrió (cambio de una línea en una lista de ids).
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub; el libro real se leyó de la experiencia compartida del disco del usuario (sin shell en el equipo).
- **Abierto:** reiniciar la API para que arranquen las tareas (CONDICIONANTES); la ◆ del punto 7; el gate por la cola en un equipo.
- **En curso:** T232 ◐.
- **Siguiente paso:** tras reiniciar, comprobar `GET /v2/library/digital/learning/loop`, el semáforo del orquestador y el primer `aprende_<fecha>.md` de la tarea (que hará la mirada de `lit_envolvente@1h`); con eso y la ◆, cerrar T232.

## 2026-12-09 · T232 — ◆ del punto 7: C

- **Hecho:** el usuario decide **C** (no llevar las reglas de los libros a la cantera; siguen en la sombra con M2). `cantera_v1` intacta. Disparador escrito para reabrir B: una ◆ positiva de M2 para alguna regla.
- **Archivos:** `PLAN/notas/T232_cantera_estudio.md` (sección «Decisión»), `PLAN/{STATUS,CONDICIONANTES,ESTADO_PROYECTO}.md`, `PLAN/status.js`.
- **Pruebas:** sin código.
- **Abierto:** reiniciar la API y comprobar las tres tareas (único requisito que queda para cerrar T232).
- **En curso:** T232 ◐.
- **Siguiente paso:** tras el reinicio, `GET /v2/library/digital/learning/loop` con las tres tareas en `ok`, semáforo del orquestador y primer `aprende_<fecha>.md` → T232 ☑.

## 2026-12-09 · T135 — cerrada sin adoptar M8 (el PASA no pasa su nulidad)

- **Hecho:** el usuario pidió «retomar T134» (cerrada el 2026-11-04); lo abierto de esa línea era T135, cuyo veredicto salió el 2026-12-07: **PASA** (ΔE[R] de `M8 q=0.95` frente a la escalera +0,0266 R, IC 95 % por días [+0,0002, +0,0554], 1 426 pares en 29 días). Con su ◆ («Sí, ciérrala») se cierra **sin adoptar M8**. Toda la mejora es costo (0,117 → 0,085 R; el bruto baja 0,006 R) y con M8 se sigue perdiendo (−0,070 R).
- **Nulidad de T216, que la cifra no tenía:** signo de cada día barajado (la nulidad exacta de un A/B emparejado, por días porque las ideas de un día se parecen). Sobre los pares reales, la regla congelada dice PASA a una M8 sin efecto el **10 %** de las veces (40 de 400; nivel 5 %): `t135_veredicto` registrada como **no pasa**, y el PASA no se cita. El IC por días excluyendo el 0 pasa algo estrecho (`t135_ic_dias`, 15 de 400 = 3,75 % frente a 2,5 %, admisibles 18), y la **p exacta por días es 0,036** a una cola. La base sintética, calibrada a la forma medida (20 % de ceros, curtosis 8,9, sd de las medias por día 0,080 frente a 0,043 si fueran independientes), da 22,8 % y 3,25 %.
- **Reproducido:** `scripts/t135_nulidad_real.py` rehace los pares desde la copia y da el veredicto hasta el último decimal. El corte del 7-dic (bróker sin ciclo desde las 01:01) quita como mucho la última hora de ideas.
- **Archivos:** `v2/eim/analytics/nulls/{cases_salidas,registry}.py`, `v2/scripts/t135_nulidad_real.py`, `v2/tests/analytics/test_t135_nulidad.py`, `v2/reports/t135_ab/{veredicto,semana_2026-12-07,nulidad_real}.*` (versionados a la fuerza, como los de T134), `v2/reports/nulls/nulidad_2026-12-09.*`, `v2/reports/cifras/inventario.json` (cifra `t135_delta_m8`, decisión `d_m8`), `PLAN/CIFRAS.md`, `.claude/skills/eim-auditoria/SKILL.md` (§0 e hito), `v2/docs/MEDIDAS.md` (trampa 6), `PLAN/{STATUS,ESTADO_PROYECTO,CONDICIONANTES}.md`, `PLAN/notas/T135_ab_m8.md`, `PLAN/status.js`.
- **Fuera del repo:** tarea de Windows «EIM - informe semanal A-B M8 (T135)» quitada (`t135_ab_semanal.ps1 -Quitar`), para que la copia `backups/t135_ab` quede como el 7-dic y la cifra siga re-derivable; regla de T135 quitada del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`).
- **Pruebas:** 6 nuevas en `test_t135_nulidad.py` (regla del caso = la congelada, el panel conserva M0/M8, un día cambia de signo entero, forma del panel, la p exacta ve un efecto claro y no el ruido, la regla registrada como fallida) más los dos casos en `test_t216_nulls.py`. **Gate completo verde** por la cola (`gate-t135`, worktree @ `15501a6`): `ruff` limpio, 4 988 pasadas, 13 omitidas, 0 fallos en 1 746 s, sin pausas. Después se rebasó sobre #417 (solo documentos del plan).
- **Abierto:** nada de T135. La copia `backups/t135_ab` (412 MB) se conserva: sostiene `t135_delta_m8`.
- **En curso:** T45, T65, T66, T172, T187, T188, T189, T206, T210, T222, T232.
- **Siguiente paso:** fusionar el PR de T135. La línea de salidas sigue en T188 (lado de la ganancia, 1.ª mirada el 2026-12-17).
## 2026-12-09 · Operación — ventanas de PowerShell que se abren y se cierran solas (segunda causa)

- **Hecho:** tras arreglar las tareas programadas (#415), seguían saliendo ventanas que aparecían y desaparecían. Causa: el icono lanza cada 5 min `pythonw -m eim.operation.orchestrator tick --publish`; `pythonw` no tiene consola, y cada `git` de la publicación del espejo (`nursery/mirror.py`, `orch_mirror.py`) abría su propia ventana de Terminal. Igual con los reintentos del orquestador, lanzados con `DETACHED_PROCESS`: sus nietos abrían ventana. Nuevo `eim/operation/nowindow.py` (`CREATE_NO_WINDOW` solo cuando el proceso no tiene consola) aplicado a todos los `subprocess` de `eim/`; el orquestador lanza con consola propia oculta, sin `DETACHED_PROCESS`.
- **Archivos:** nuevos `v2/eim/operation/nowindow.py`, `v2/tests/operation/test_nowindow.py`; `creationflags` en `continuity/gitstate.py`, `data/{backup,share_export,share_git}.py`, `data/video/isolated.py`, `literature/__main__.py`, `nursery/mirror.py`, `operation/{accept_check,orch_mirror,orchestrator,priority,watchdog}.py`, `paper/desk_audit.py`, `repro/code.py`; `v2/docs/RUNBOOK.md` §21.
- **Pruebas:** ruff limpio; `tests/operation` completo, continuidad, repro, literatura, auditoría de la mesa, `tests/repo` y `tests/docs` pasan. Fallan en la nube `test_ladder_final`, `test_report` (sin el módulo `arch`) y `test_hot_backup_while_db_open`, igual sin estos cambios. **El gate completo no corrió.**
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub.
- **Abierto:** el cambio llega solo con la sincronización de `main`; la pasada del orquestador lo toma en la siguiente vuelta (es un proceso nuevo cada 5 min). Los servicios ya en marcha (API, vigilantes) lo toman al reiniciarse, pero esos tienen consola oculta y no abrían ventanas.
- **En curso:** nada.
- **Siguiente paso:** confirmar con el usuario que no vuelven a salir ventanas.
## 2026-12-09 · T232 — verificada en vivo en la portátil

- **Hecho:** la sincronización de `main` (PR #416) reinició sola la API a las 18:04 UTC y el gancho corrió las tres tareas: trazas (1 156 operaciones que cuentan, 0 sin traza, 10 cierres en 24 h, base `5144f6fafe27`), re-medición `v2/reports/literature/aprende_2026-12-09.md` e investigación (165 obras: 8 con resumen, 157 solo metadatos; 0 hipótesis). Orquestador: `lib_trazas`, `lib_remedicion` y `lib_investigacion` en verde. **Primera mirada de M2** (`lit_envolvente@1h`, umbral 30): n 38, −0,179 R, IC bootstrap-t Bonferroni [−0,738; +0,635] → sin evidencia, sin ◆. M3 en la API: 34 pronósticos sin solape (3 activos), SIN EVIDENCIA (T1). M1: 3 respaldadas, 0 contradichas desde T0.
- **Nota:** el libro local de la portátil da 98 operaciones de sombra de la familia, frente a 108 en la foto exportada de `juanpablo-cpu`: cada API mide con su libro.
- **Archivos:** `PLAN/{STATUS,CONDICIONANTES,BITACORA}.md`, `PLAN/status.js`; script `D:\16.0 - TRADING BOT\Claude outputs\t232_cerrar.{cmd,ps1}` (fuera del repo).
- **Abierto:** gate por la cola en la portátil con ese script.
- **En curso:** T232 ◐.
- **Siguiente paso:** leer `t232_resultado.txt` y cerrar T232.

## 2026-12-09 · T232 — cerrada (☑)

- **Hecho:** gate por la cola en la portátil con `Claude outputs\t232_cerrar.cmd`: ruff verde; pytest rc 0 (trabajo `20261209-195612-gate-t232-9098`, 2 372 s, sin pausas, pico 495 MB); `npm run build` sin errores (solo el aviso de siempre de trozo > 500 kB); ciclo `enabled`, las tres tareas `ok`, 0 avisos abiertos; orquestador con `lib_*` en verde. API sin reiniciar. Corregido de paso: `latest_report` elegía la re-medición por nombre y daba la lectura `_inicial` como la última («_» ordena tras «.»); ahora por su instante (`at`), con prueba.
- **Archivos:** `v2/eim/data/library_learn.py`, `v2/tests/library/digital/test_t232_learn.py`, `PLAN/{STATUS,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** `tests/library/digital/test_t232_learn.py` (22) y las de auditoría y nulidad, en verde.
- **Abierto:** BACKLOG T232 (1)–(5); en `juanpablo-cpu` las tareas arrancan al sincronizar `main` (o al reiniciar su API).
- **En curso:** nada de T232.
- **Siguiente paso:** leer cada lunes la línea BIBLIOTECA de la auditoría; la 1.ª mirada de `lit_rsi_recruce@1h` llega en ≈ 10 días.

## 2026-12-09 · T197 — despliegue automático al fusionar (◐)

- **Hecho:** despliegue único tras cada avance de `main`, sin guiones: `sincronizar_main.ps1` llama a `python -m eim.operation.deploy run` con `main` igual a GitHub (también en las vueltas «al día», para recuperar lo que faltara). Compara `deployed` de `data/operation/deploy.json` con `HEAD`: `npm install` si cambió `package-lock.json`, `npm run build` si cambió `v2/eim/web/`, archivos `v2/deploy/<tarea>.json` nuevos (una vez por equipo; solo `python -m eim.…`, rutas dentro de `v2/`), reinicio de la API si cambió Python (antes lo hacía el propio guion) y `/v2/health` + comprobaciones declaradas. Con la API parada, las HTTP quedan pendientes y se repiten. Si falla: no avanza `deployed`, un reintento por commit y rojo hasta el arreglo; no retrocede `main`. Diario del orquestador (`despliegue` start/end), historial `data/operation/deploy/history.jsonl`, latido `operation.deploy`. Fila `despliegue` del registro activa (reintento = el propio `sincronizar_main.ps1`). Simulacro `python -m eim.operation.deploy drill` (despliegue real sobre carpeta temporal con la API sin responder → rojo «falló» en el orquestador y el icono; lo quita la pasada siguiente).
- **Guiones retirados:** `v2/deploy/T197.json` aparta en cada equipo `aplicar_*`, `reparar_*`, `continuar_*`, `corregir_*`, `reiniciar_*`, `simulacro_*.cmd` y `_t*_resultado.txt` sin versionar de la raíz a `v2/data/operation/deploy/retirados/<fecha>/` (no borra). En la portátil había `aplicar_t205.cmd` (simulacro + gate de la rama `t205-regla-alta` en una copia aparte), `aplicar_t205b.cmd` (ruff y pruebas de T205), `simulacro_t205.cmd` (`orchestrator drill`) y `_t205_resultado.txt`, `_t205b_resultado.txt`. CLAUDE.md y `v2/docs/OPERACION.md` dicen ya que no se dejan más.
- **Archivos:** `v2/eim/operation/deploy{,_manifest,_steps,_drill,_cli}.py`, `v2/deploy/{T197.json,README.md}`, `v2/scripts/sincronizar_main.ps1`, `v2/eim/operation/orch_registry.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/web/src/obs_iso_eco_specs.ts` (orquestador y despliegue en el Observatorio), `v2/tests/operation/test_t197_deploy.py`, `v2/tests/operation/test_t205_orchestrator.py`, `CLAUDE.md`, `v2/docs/OPERACION.md`, `PLAN/{T197,STATUS,CONDICIONANTES,BITACORA}.md`.
- **Pruebas:** 16 nuevas en `tests/operation/test_t197_deploy.py` (23 casos); gate completo en Linux (claude.ai, sin la cola): todo verde salvo 3 pruebas que fallan igual en `main` en este entorno (`arch` no instalado y el proxy de la nube); `npm run build` sin errores.
- **Cómo se hizo:** desde claude.ai con el repo clonado de GitHub; sin consola en los equipos.
- **Abierto:** reinicio completo (T198: hoy aviso), configuración por equipo (T199), autochequeo completo (T200).
- **En curso:** T197 ◐ hasta ver el primer despliegue solo en los dos equipos.
- **Siguiente paso:** leer `v2/data/operation/deploy.json` en la portátil y la fila «despliegue» de la foto de `juanpablo-cpu`; cerrar T197.

## 2026-12-09 · T197 — primer despliegue real en la portátil

- **Hecho:** PR #421 fusionado a las ≈ 21:25 UTC. Vuelta de las 21:27 (guion viejo aún en memoria): trajo `90c3df2→e4d4d60` y reinició la API. Vuelta de las 21:32 (guion nuevo), primera del despliegue: partió del último avance del registro de sincronización, `npm run build` bien, `T197.json` apartó `aplicar_t205.cmd`, `aplicar_t205b.cmd`, `simulacro_t205.cmd`, `_t205_resultado.txt` y `_t205b_resultado.txt` a `v2/data/operation/deploy/retirados/20261209/`, API reiniciada, `/v2/health` y `/v2/orchestrator` HTTP 200, foto del orquestador fresca; 7 pasos, 160 s, `deploy.json` en «ok». Simulacro: despliegue «error» → orquestador rojo «falló», sumado a su foto. Raíz del repo limpia.
- **Ajuste:** `/v2/health` se comprobaba dos veces (la de oficio tras reiniciar y la de `T197.json`); ahora las comprobaciones no se repiten. Este cambio es además la segunda prueba: debe desplegarse solo, ya con estado previo.
- **`juanpablo-cpu`:** su última foto (20:59 UTC) lleva `sync_main` en rojo «falló» desde ≈ 20:54 UTC y la fila `despliegue` aún «planeado»: no trae `main`. Condicionante abierto en `PLAN/CONDICIONANTES.md`.
- **Archivos:** `v2/eim/operation/deploy.py`, `v2/tests/operation/test_t197_deploy.py`, `PLAN/{STATUS,CONDICIONANTES,BITACORA}.md`, `PLAN/status.js`.
- **En curso:** T197 ◐.
- **Siguiente paso:** ver este ajuste desplegado solo en la portátil; resolver la sincronización de `juanpablo-cpu` y cerrar T197 al ver allí `deploy.json` en verde.

## 2026-12-09 · Operación — `priority run batch` vuelve a mostrar la salida (rojo en `main` desde #419)

- **Hecho:** al fusionar T135 (8eb9411) salió en rojo `tests/operation/test_priority.py`, que ya fallaba en `main`. Causa: `nowindow.has_console()` usaba `GetConsoleWindow()`, que da 0 también con una consola sin ventana (sesiones de Claude, trabajos de la cola); `priority run` lanzaba entonces al hijo con `CREATE_NO_WINDOW` y sin darle salida, y lo que imprimía se perdía (corría y devolvía su código). Ahora se pregunta por `GetConsoleCP()` y, sin consola de verdad (`pythonw`), el hijo recibe la salida del padre; ese segundo caso ya se perdía antes del #419.
- **Archivos:** `v2/eim/operation/{nowindow,priority}.py`, `v2/tests/operation/{test_nowindow,test_priority}.py`, `v2/docs/RUNBOOK.md` §21, `PLAN/BACKLOG.md`.
- **Pruebas:** 4 pruebas en rojo sin el arreglo y en verde con él. Desde `pythonw` siguen sin abrirse ventanas (medido en hijo y nieto). Gate completo verde por la cola en `8bfc607`: 5 020 pasan, 13 omitidas, 0 fallos (cuarto intento: la cola reencoló tres por memoria).
- **Corrección:** la nota de BACKLOG decía que `watchdog.spawn_with_tail` tenía el mismo fallo; medido, no lo tiene (usa tubería).
- **Abierto:** (1) **sin copia externa desde el 2026-12-05**: el token de `gh` de `juanpablo-cpu` no es válido (401 en las copias del 7, 8 y 9 de diciembre); hay que repetir `gh auth login`. (2) El servicio de líderes se cuelga (15 reinicios por latido detenido el 2026-12-09); la copia del 2026-12-10 01:30 UTC falló por eso (`leaders.duckdb` ausente, salida 2).
- **En curso:** nada.
- **Siguiente paso:** fusionar `claude/priority-salida` (con el sí del usuario; reinicia la API en los dos equipos).

## 2026-12-10 · claude-code · La API en bucle de reinicios: índice de `obs.duckdb` dañado

- **Hecho:** la API moría sin traza 15–100 s después de cada arranque (72 reinicios en el día, 66 por este aborto; sin ciclos entre las 14:43 y las 21:30 UTC). Los abortos del Visor de eventos caen todos en `_duckdb.pyd`, mismo desplazamiento. Reproducido sobre una copia: muere en el `COMMIT` del indexador al hacer `INSERT OR REPLACE` en `decisions`; el FATAL de las 13:59 UTC («Failed to delete all rows from index. Only deleted 0 out of 209 rows») era el mismo daño. Los 9 197 parquet estaban bien. De dónde viene el daño no está probado: lo más probable, los cierres forzados del 9-dic con WAL pendiente.
  (1) **Datos:** base rehecha con índices nuevos y las 10 tablas con hash idéntico al original; puesta en marcha a las 21:25 UTC. La dañada queda en `data/obs/obs.duckdb.corrupto-20261210`.
  (2) **Código:** `PassGuard` anota en disco cada pasada a medias; tras un FATAL o tres pasadas seguidas sin terminar, el arranque rehace la base en un subproceso antes de abrirla. Con la base dañada de hoy: tres muertes y al cuarto arranque, reparada en 49 s.
- **Archivos:** `v2/eim/observability/{repair (nuevo),indexer}.py`, `v2/eim/api/obs.py`, `v2/tests/observability/test_repair.py` (nuevo), `v2/docs/RUNBOOK.md` §22, `PLAN/BACKLOG.md`.
- **Pruebas:** 11 nuevas en `test_repair.py`; ruff limpio. Gate por la cola (`20261210-214427-gate-obs-indice-6db4`): 5 002 pasadas, 37 omitidas y **1 roja ajena a esta rama**, `test_priority.py::test_run_deja_la_orden_y_sus_hijos_por_debajo_de_los_servicios`: cae igual en `main` (8eb9411) y está en BACKLOG desde el 9-dic. En vivo con la base rehecha (código aún sin la protección): 69 ciclos seguidos sin fallos y ningún reinicio entre las 21:30 y las 22:52 UTC.
- **Abierto:** BACKLOG 2026-12-10 (1)–(5).
- **En curso:** la rama `claude/obs-indice-danado`, con PR abierto y sin fusionar.
- **Siguiente paso:** fusionarla (el despliegue automático reinicia la API).

## 2026-12-10 · claude-code · Eventos repetidos en cada arranque y experiencia compartida parada

- **Hecho:** (1) **Eventos.** `params_fingerprint` firma el volcado JSON del perfil, y `families` es un `frozenset`: su orden cambia con la semilla de hash de cada proceso. Cada arranque de la API daba otra huella a los cuatro perfiles, otro `event_id` a cada decisión del bróker simulado y, con él, una copia entera del libro (53 000 líneas, 56 MB; 0 `event_id` en común entre los pid 26476 y 25968 sobre 52 496 decisiones iguales). De los 1 388 165 eventos de la base, 931 711 (67 %) son de `paper.broker`. Ahora `families` se vuelca ordenado; al arrancar el emisor le pregunta a la base qué tiene ya (≈ 2,5 s) y no emite lo anterior a la retención de 30 días (la mitad de lo que reescribía). Si la base no responde, emite como antes.
  (2) **Compartir.** Apartado el `shallow.lock` huérfano del 8-dic: la descarga de `juanpablo-cpu` pasó de la foto del 8-dic a la del 10-dic. `GitTransport` quita solo los candados internos de git de más de 15 min.
- **De paso:** la misma huella inestable hacía que las fotos auditables (T118) dieran por distinta la versión de los perfiles en cada arranque.
- **Transición:** la huella nueva es otra, así que el primer arranque con este código reemite una vez los últimos 30 días (≈ 30 000 eventos); del segundo en adelante, nada. Las copias ya guardadas no se borran: caducan por la purga de 30 días y el spool por la de 7.
- **Archivos:** `v2/eim/paper/{params,authority_obs}.py`, `v2/eim/observability/store.py`, `v2/eim/api/main.py`, `v2/eim/data/share_git.py`, `v2/tests/observability/test_authority_e2e.py`, `v2/tests/share/test_git.py`, `v2/docs/RUNBOOK.md` §23, `PLAN/BACKLOG.md`.
- **Pruebas:** 10 casos nuevos (5 de eventos, 5 de candados); sin el arreglo fallan el de la huella y los cuatro de candados viejos. Ruff limpio. Gate por la cola (`20261210-234350-gate-eventos-4203`): 5 012 pasadas, 37 omitidas y **1 roja ajena a esta rama**, `test_priority.py::test_run_deja_la_orden_y_sus_hijos_por_debajo_de_los_servicios` (la misma de la entrada anterior). En vivo: la API importó a las 23:53 UTC la foto de hoy de `juanpablo-cpu` y exportó la suya a las 00:15.
- **Abierto:** BACKLOG 2026-12-10 (2), (3) y (5).
- **En curso:** la rama `claude/eventos-duplicados`.
- **Siguiente paso:** fusionarla y mirar, tras el segundo arranque con ella, que el spool deja de crecer por arranque.

## 2026-12-10 · T201 — gate por trozos y nocturno (◐)

- **Hecho:** `python -m eim.operation.jobs gate` encola `ruff` y las pruebas en 5 trozos, repite una vez el que falle tras una pausa o pierda su ejecutor y da un veredicto (verde 0, rojo 1, incompleto 3) en `data/jobs/gate/<corrida>.json`. Nunca es verde un trozo sin recuento de pruebas ni una corrida en la que el código cambió. El orquestador lanza él mismo las filas con `launched` a su hora (`orch_schedule.py`): `gate_nocturno`, de 04:00 a 10:00 UTC y solo en `juanpablo-cpu` (la portátil está apagada de 00:00 a 13:00 UTC). Lo planeado ya no avisa «no corrió» el día que se estrena. T116 no necesitaba nada: se cerró a mano el 30-nov.
- **Archivos:** `v2/eim/operation/{jobs_gate,orch_schedule}.py` (nuevos), `v2/eim/operation/{jobs,jobs_proc,orch_cli,orch_registry,orchestrator,deploy_drill,usage_jobs}.py`, `v2/tests/operation/{test_t201_gate (nuevo),test_t205_orchestrator}.py`, `CLAUDE.md`, `v2/docs/OPERACION.md`, `PLAN/{T201,STATUS,CONDICIONANTES,ESTADO_PROYECTO,BACKLOG,BITACORA}.md`.
- **Pruebas:** 26 nuevas en `test_t201_gate.py`. Gate con el propio comando (`20261210-232322`, sobre 659c474 más estos cambios): **rojo**, 5 028 pasan, 37 omitidas y 1 falla, `test_priority::test_run_deja_la_orden_y_sus_hijos_por_debajo_de_los_servicios`, la misma que ya falla en `main`. Esa prueba pasa por la cola en `claude/priority-salida`. Simulacro en vivo: mapa en rojo y quitado por la pasada siguiente. Cancelación en vivo: «incompleto», código 3.
- **Abierto:** BACKLOG T201 (2026-12-10). `juanpablo-cpu` vuelve a traer `main` (`sync_main` y `despliegue` en verde en su foto): el condicionante de T197 parece cumplido.
- **En curso:** la rama `claude/t201-gate-programado`, con PR abierto y sin fusionar. `main` avanzó a 9c55e25 después del gate; ya está en la rama.
- **Siguiente paso:** fusionar `claude/priority-salida` y después T201; ver la primera corrida nocturna en `juanpablo-cpu` y cerrar.

## 2026-12-11 02:18 UTC · laptop-i6pf9ovp-fce8d9 · Las 5 posiciones fantasma de T142 que quedaban en la portátil

- **Hecho:** reconciliadas con `recalculo`, con permiso del usuario, las 5 operaciones congeladas desde el 2026-11-05 16:33 UTC. Son el fallo de T142: un escalón guardado a las 16:30 sin las velas de 1 min de su vela, cuando la operación ya había cerrado entre las 16:17 y las 16:22. El arreglo del 6-nov evita casos nuevos, pero no libera los anteriores, y la reconciliación de aquel día se hizo solo en `juanpablo-cpu`: `paper_protection` no viaja entre equipos (`NOT_SHARED` en `v2/eim/data/share_spec.py`).

  | Perfil | Operación (`BTCUSDT:15m:…`) | Cierre (SLD, 2026-11-05) |
  |---|---|---|
  | Moderado | `1793892600000:base_retroceso` | 76 197,9 |
  | Moderado | `1793893500000:base_tendencia` | 76 733,4 |
  | Moderado | `1793895300000:ind_bb_reversion` | 76 573,4 |
  | Agresivo | `1793895300000:contra_sintesis` | 76 545,5 |
  | Agresivo | `1793895300000:ind_bb_reversion` | 76 545,5 |

- **Efecto (SIMULADO):** el flotante de esas posiciones, limitado a su margen, restaba 3 884,88 USDT en el panel. Moderado pasa de −28,16 % a −3,88 % (capital realizado −556,38 → −388,47 USDT) y Agresivo de −29,57 % a −12,98 % (−1 331,28 → −1 297,51). Conservador y PPP, igual. El resultado oficial (T144) no cambia: 1 195 operaciones y −3 954,42 USDT. En la vista de Moderado los rechazos por `cupo` bajan de 21 a 2. Entre las 00:28 y las 02:13 UTC el libro fijo sumó 37 filas, todas `retro`; 26 cerraron el 21 y 22 de octubre, antes de la congelación, y no se ha comprobado de dónde viene cada una.
- **Archivos:** solo esta entrada. Copia previa de `paper.duckdb` en `v2/backups/pre-reconciliacion_20261211/` (SHA-256 `30bff2609ce67e40…`, verificada al abrirla): sale de la copia diaria de las 00:01 UTC, interrumpida después, y contiene los datos de antes de reconciliar.
- **Pruebas:** no hay cambio de código. Comprobado por la API a las 02:13 UTC: las 5 «cerrada» en el diario, ninguna posición inconsistente en el panel y ninguna congelada nueva.
- **Abierto:** (1) quedan 4 congeladas con el motivo «la operación guardada no aparece al recalcular»: `escenario_rango` del 3-dic en Moderado, Agresivo y PPP, y `agente_price_action` del 27-nov en Moderado. No ocupan posición ni capital, pero mantienen sus avisos críticos. Las 3 primeras vienen de que la puesta al día (T182) sustituyó por `backtest` un contexto `vivo` importado; su arreglo no las libera, hay que reconciliarlas. (2) `v2/eim/operation/distortions.py` no recoge la distorsión de este equipo (2026-11-05 16:33 → 2026-12-11 02:04 UTC), que afecta a sus informes semanales. (3) La copia diaria del 11-dic se interrumpió tres veces por reinicios de la API.
- **En curso:** las ramas `claude/vivo-no-se-pisa` (el arreglo de la puesta al día) y `claude/bitacora-reconciliacion` (esta entrada), y una sesión que investiga la copia diaria.
- **Siguiente paso:** fusionar `claude/vivo-no-se-pisa` y, con permiso del usuario, reconciliar las 4 que quedan.

## 2026-12-11 · laptop-i6pf9ovp-fce8d9 · La copia diaria dejaba la API sin latido y no terminaba

- **Causa (medida):**
  (1) **El vigilante mata la API por la copia.** El latido se escribe al acabar cada ciclo y la copia de `reports.duckdb` retenía el ciclo durante todo el volcado. Tres veces el 11-dic (UTC): a las 00:34:01 (907 s sin latido), a las 02:56:35 (915 s; vigilada en vivo, con 12 KB escritos de esa base) y a las 03:46:34 (908 s; iba por 1 074 MB). La cuarta copia sí terminó, a las 04:19:53: 4 017 MB en 1 785 s, con el ciclo retenido 706 s. Los otros reinicios por latido (9-dic 02:44 y 03:03; 10-dic 14:12) no se le atribuyen.
  (2) **Cada reinicio tira la copia en curso.** El hilo muere con el proceso, el `.partial` no se reaprovecha y la copia siguiente no empieza hasta acabar el primer ciclo (175–709 s). Los despliegues de #424 y #426 pararon la API con la copia recién empezada; el de #425, antes de empezar.
  (3) **Las bases llevan 2 GB de repetidos.** `share_conflicts` apuntaba otra vez todos los conflictos en cada importación: 280 134 filas para 8 267 conflictos (88 % de `paper.duckdb`) y 217 305 para 6 581 (78 % de `reports.duckdb`), en 35 importaciones desde el 28-nov.
  (4) **Dos copias a la vez.** La diaria y la previa a la importación comparten 1 GB de memoria y 2 hilos de DuckDB y vuelcan a D:. A las 02:52 UTC, con las dos en `reports.duckdb`, el temporal ocupaba 427 MB.
  (5) **El 8 y el 9-dic** no hubo ninguna copia por otra razón: se quedaban con la conexión cerrada del observatorio tras su `reconnect`.
- **Sin demostrar:** qué frenó exactamente `/v2/paper` entre las 01:43 y las 01:52 (las dos copias solo coincidieron desde las 01:46:38). La copia no es lo único que alarga los ciclos: los hubo de más de 400 s sin nada retenido.
- **Hecho:** la instantánea de `reports.duckdb` se fija en un momento y el volcado va con el ciclo en marcha; una sola copia en caliente a la vez; cada conflicto se apunta una vez por versión de la fila, y la importación quita antes los repetidos; las copias usan siempre la conexión viva del observatorio; una base que falla queda ausente con motivo, sin tirar la copia.
- **Al desplegar (los dos equipos):** la primera importación borra de `share_conflicts` las filas repetidas (≈ 97 %, iguales en todo salvo `import_id`; cuántos hubo en cada importación sigue en `import_log`).
- **Archivos:** `v2/eim/data/{backup,backup_dbs,backup_restore,share_auto,share_merge}.py`, `v2/eim/api/obs.py`, `v2/tests/data/test_backup_hold.py` y `v2/tests/share/test_conflicts_once.py` (nuevos), `v2/docs/{OPERACION,RUNBOOK}.md`, `PLAN/{BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** 10 nuevas; con el código anterior fallan. Primer gate por la cola (`20261211-023845`, sobre f942b48): **rojo**, 5 052 pasan, 37 omitidas y 1 falla, de esta rama: el inventario de arquitectura tomaba `self.close()` de la copia por el cierre de un arbitraje. Corregido en el código, sin tocar la lista permitida. Segundo gate (`20261211-051954`, sobre 75a55ff): **verde**, 5 053 pasan y 37 omitidas. No se ha medido el efecto a tamaño real: la prueba leía de D: y se paró para no cargar la API. A 1/5 de tamaño, en el SSD, la copia baja de 7,2 a 0,9 s (19 s con dos a la vez).
- **Abierto:** BACKLOG «Copia diaria (2026-12-11)» (1)–(5); el primero, ◆C de T141, es decisión del usuario.
- **En curso:** la rama `claude/copia-diaria`.
- **Siguiente paso:** fusionarla y comprobar al día siguiente que la copia está completa, con `held_s` de pocos segundos. Sin fusionar, el riesgo vuelve con la copia siguiente, desde las 00:00 UTC del 12-dic.
## 2026-12-10 · claude-code · La puesta al día ya no pisa lo vivido en el otro equipo

- **Hecho:** la puesta al día (T182) decide al empezar qué velas faltan y guardaba con `INSERT OR REPLACE`; si a mitad del lote la experiencia compartida importaba esas mismas velas decididas en vivo en el otro equipo, el lote las sustituía por las suyas (`backtest`). Al dejar de ser vividas, sus operaciones salían de los libros y la protección las congelaba como «inconsistente». Ahora `PaperStore.save` lo impide en la propia sentencia (`ON CONFLICT … DO UPDATE … WHERE`): un `backtest` no sustituye nunca a un `vivo` de la misma clave. Los demás reemplazos siguen igual (versión nueva de un contexto, `vivo` sobre `backtest`). `save` devuelve si guardó y el contador del lote ya no suma lo descartado.
- **Alcance del daño:** en la copia `eim_20261210-141226`, 234 contextos, todos BTCUSDT 15m, pisados en cinco mañanas seguidas (30-nov a 4-dic, 08–09 h locales: al encender la portátil coinciden los dos procesos).
- **Archivos:** `v2/eim/data/paper_store.py`, `v2/eim/paper/generate.py`, `v2/tests/paper/test_catchup_race.py` (nuevo), `PLAN/BACKLOG.md`.
- **Pruebas:** 7 casos nuevos: el lote con una importación real a mitad (en serie y repartido) y qué reemplaza a qué. Sin el arreglo fallan los dos del lote y los dos de `backtest` sobre `vivo`. Ruff limpio. Gate por la cola (`20261211-020126`): **verde**, 5 050 pasan, 0 fallan y 37 omitidas. La corrida anterior solo tuvo en rojo `test_priority::test_run_deja_la_orden_y_sus_hijos_por_debajo_de_los_servicios`, ajena y ya corregida en `main`.
- **Abierto:** BACKLOG 2026-12-10, «Puesta al día que pisaba contextos vividos» (1)–(3): al importar sigue ganando lo local aunque sea `backtest`, y las 234 filas no se reparan solas. Las dos cosas mueven los libros: ◆ del usuario.
- **En curso:** la rama `claude/vivo-no-se-pisa`, lista para PR.
- **Siguiente paso:** abrir el PR con permiso del usuario; al fusionarse, el despliegue automático reinicia la API.

## 2026-12-11 · laptop-i6pf9ovp-fce8d9 · T202: cierres por fecha que escriben su informe solos

- **Hecho:** una pasada diaria que lanza el orquestador y que, por cada cierre cuya fecha llegó, escribe un informe que no se rehace, lo enseña en la Biblioteca y late en el mapa. Programados T178, T31 y T135 (ya cerrados a mano: informe tardío), las tres miradas de T187–T189 y el aviso de las dos de T222. Si hay una ◆, el informe la plantea y queda abierta hasta `closings decidir`.
- **Decisión de diseño:** los informes leen lo ya medido, no recalculan. T31 recalculado hoy en la portátil da 739/891 operaciones; el cierre se firmó con 685/719. Por eso el de T31 solo sale en `juanpablo-cpu`, donde está el informe fijado.
- **Archivos:** `v2/eim/operation/{closings,closings_build,closings_cli}.py`, `v2/eim/api/library_closings.py` y `v2/tests/operation/test_t202_{closings,closing_reports}.py` (nuevos); `v2/eim/operation/orch_registry.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/eim/api/main.py`, `v2/eim/web/src/{library_digital_ui,library_digital_api,obs_iso_eco_specs}.ts`, `v2/eim/web/src/library_digital.css`, `v2/tests/operation/test_t205_orchestrator.py`, `v2/docs/OPERACION.md`, `PLAN/{T202,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`.
- **Pruebas:** Gate por la cola (`20261211-143329`): **verde**, 5 088 pasan, 0 fallan y 37 omitidas. Pasada con los datos de la portátil, escribiendo fuera del proyecto: T178 y T135 salen y las miradas de T187–T189 quedan programadas. Pantalla de la Biblioteca comprobada en el navegador con una mirada inventada. Simulacro en vivo: orquestador en «error» y sala 7 del mapa en rojo; la pasada siguiente lo quitó.
- **Después, al traer `main`:** el PR #430 midió la nulidad de la medida de T187–T189 (no pasa) y el vigía pasó a solo avisar. El informe de cada mirada pregunta ahora por **toda** regla que pase sin adoptarse, no solo por T188, y avisa de que `EIM_ASYM_ADOPT=1` las adopta todas a la vez.
- **Abierto:** BACKLOG T202 (2)–(4). El (2) da una falsa alarma en `juanpablo-cpu` desde el lunes 2026-12-14.
- **Gate con `main` dentro** (`20261211-183117`, sobre `2b9d333`): **verde**, 5 107 pasan, 0 fallan y 37 omitidas.
- **En curso:** la rama `claude/t202-cierres-fecha`, en PR.
- **Siguiente paso:** fusionar y comprobar en los dos equipos `python -m eim.operation.closings status`; con los tres informes escritos, T202 pasa a ☑.
## 2026-12-11 · laptop-i6pf9ovp-fce8d9 · T187–T189 — la medida que decide no pasa su nulidad: el vigía solo avisa

- **Hecho:** `day_block_ci` (`eim/paper/asym/verdict.py`), con la que el vigía `paper.asymmetry` da PASA y adopta reglas solo, ya está en el registro de T216 (`t187_veredicto`) y **no pasa su nulidad**. Se juzga como se usa: las funciones reales, las tres miradas sobre pares que se acumulan, los tamaños de la ventana y el primer veredicto como definitivo. Sin efecto, T189 a 1 h da PASA el **7,8 %** de las veces (78 de 1 000; admisibles, 37) frente al 2,5 % prometido; T187c y T189 a 15 m, el 3,9 y el 3,8 % (no pasan, por poco); T187b, el 2,9 % (pasa); T189 a 4 h, nunca (su ahorro, 0,019 R, no llega a los 0,04 R que pide). Alguna de las cinco automáticas: 15 % (admisible 12,5 %). Con operaciones e ideas reales de antes del 19-nov, lo mismo: 7,6 / 5,5 / 4,0 / 1,1 / 0 %. Causa: el IC remuestrea días sueltos y los días se parecen, y unas pocas velas al mes lo deciden.
- **Decisión (◆ delegada por el usuario):** el vigía **solo avisa**. `EIM_ASYM_ADOPT` pasa a `0` por defecto; mide y da veredicto igual, y `por_decidir` dice qué espera al usuario. Además, la adopción ya no se fecha hacia atrás si se enciende después del veredicto.
- **No se tocó:** el pre-registro, sus reglas, umbrales y fechas. De la ventana medida solo se leyeron conteos.
- **Archivos:** `v2/eim/analytics/nulls/{cases_asym,registry}.py`, `v2/eim/api/{config,asym_watch,main}.py`, `v2/eim/paper/asym/adoption.py`, `v2/eim/observability/catalog/components_flow.py`, `v2/tests/analytics/test_t187_nulidad.py`, `v2/tests/api/test_asym_watch.py`, `v2/tests/paper/asym/test_adoption.py`, `v2/scripts/t187_nulidad_real.py`, `v2/reports/nulls/nulidad_2026-12-11.{json,md}`, `v2/reports/t187_nulidad/nulidad_real.json`, `v2/docs/{MEDIDAS,OPERACION}.md`, `PLAN/notas/T187_nulidad.md` (nueva), `PLAN/{T187,T194,CONDICIONANTES,STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** 12 nuevas. Gate por la cola (`20261211-161430`, sobre 6cb3654 con estos cambios): **verde**, 5 073 pasan, 0 fallan y 37 omitidas (92 min, 7 pausas por memoria).
- **Abierto:** BACKLOG 2026-12-11 (T187–T189) (1)–(5); el (1), que el informe de T202 pregunte por lo que PASE sin adoptarse.
- **En curso:** la rama `claude/t187-nulidad`; el usuario autorizó fusionarla en `main` con el gate verde.
- **Siguiente paso:** comprobar en los dos equipos, **antes del 2026-12-17 00:00 UTC (16-dic, 19:00 en Colombia)**, que `GET /v2/paper/asymmetry` dice `adopt_enabled: false`. En `juanpablo-cpu` no se ha mirado si `EIM_ASYM_ADOPT` está puesta a `1`: si lo está, seguiría adoptando solo.

## 2026-12-11 · juanpablo-cpu · T201 — cerrada (☑): la primera noche del gate corrió sola y salió verde

- **Hecho:** comprobada en `juanpablo-cpu` la primera corrida nocturna del gate. La lanzó el orquestador «a su hora»: en `data/operation/orchestrator/runs.jsonl`, `gate_nocturno` marca `launch` a las 04:04:34, `start` a las 04:04:35 y `end` a las 04:41:37 UTC. Es la corrida `20261211-040435`, sobre `d7c7cad` (`main` tras el #427), que ya incluye el #426 (`e004a56`, arreglo de `priority run batch`). El árbol estaba limpio y el código no cambió durante la corrida. Veredicto **verde**: `ruff` y los 5 trozos en verde, sin reintentos ni pausas. La fila «Gate nocturno por trozos» del orquestador está en verde y el despliegue del equipo, en `status: "ok"`. Antes, `continuity check` dio «CON AVISOS», sin nada que bloquease. El criterio de T116 queda sin objeto: se cerró a mano el 2026-11-30.
- **Archivos:** `PLAN/{T201,STATUS,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md` y `PLAN/status.js`. Se borraron las dos filas de T201 en CONDICIONANTES. No se tocó código.
- **Pruebas:** vale como gate el veredicto nocturno (`data/jobs/gate/20261211-040435.json`): **5 067 pasan, 0 fallan y 13 omitidas**, en 2 222 s (37 min). No se lanzó nada a mano.
- **Abierto:** BACKLOG T201 (2026-12-10) (1)–(2). El (2) sigue en T217.
- **En curso:** la rama `claude/t201-cierre` (solo `PLAN/`), en un PR sin fusionar.
- **Siguiente paso:** fusionar el PR. El gate de cada día en este equipo es ya la fila «Gate nocturno por trozos» de la foto del orquestador.

## 2026-12-11 · juanpablo-cpu · T205 — retirada la fila `ab_m8_semanal` del orquestador (BACKLOG T202 (2))

- **Hecho:** quitada de `orch_registry.py` la fila «Informe semanal del A/B de M8». Su tarea de los lunes se quitó el 2026-12-09, al cerrarse T135 sin adoptar M8. Con la fila activa, el orquestador habría dado «no corrió» en falso desde el lunes 2026-12-14 en el mapa y en la bandeja. Se retira con un comentario, como se hizo con el seguimiento de T211; marcarla `solo_avisa` no servía, porque ese estado se juzga igual. No hace falta paso en `v2/deploy/`: el icono lanza `orchestrator tick` como un proceso nuevo cada 5 min, y la foto (`orchestrator.json`, `state.json`) se rehace desde la tabla en cada pasada. La clave que queda en `seen.json` no se lee.
- **Archivos:** `v2/eim/operation/orch_registry.py`, `v2/tests/operation/test_t205_orchestrator.py` (deja de exigir el id y exige que no esté) y `PLAN/{BACKLOG,BITACORA}.md`.
- **Pruebas:** las 38 de `test_t205_orchestrator.py` y `test_t232_learn.py` pasan. Gate completo por la cola (`20261211-231916`, sobre `635f2d2`, con el `--data-dir` de los servicios): **verde**, 5 131 pasan, 0 fallan y 13 omitidas (35 min, 1 pausa por memoria). Una primera corrida (`20261211-230600`) salió «incompleta» porque se hizo un commit de `PLAN/` mientras corría.
- **Abierto:** BACKLOG T202 (2026-12-11) (3)–(4).
- **En curso:** la rama `claude/happy-torvalds-fe75fe`, en un PR sin fusionar.
- **Siguiente paso:** fusionar antes del lunes 2026-12-14 02:30 UTC. Después, la foto del orquestador de `juanpablo-cpu` ya no debe listar «Informe semanal del A/B de M8».

## 2026-12-11 · juanpablo-cpu · T197 — cerrada (☑): el despliegue automático corre solo en los dos equipos

- **Hecho:** comprobados los cuatro criterios de `PLAN/T197.md`. En `juanpablo-cpu`, `T197.json` se aplicó el 2026-12-09 a las 21:35 UTC (`data/operation/deploy/applied.json`, 7 pasos; la raíz ya estaba limpia) y `data/operation/deploy/history.jsonl` suma 14 despliegues seguidos en «ok». El último, `0f7cd55→cfa8bb9` (#433) a las 01:15 UTC del 12-dic, cambiaba Python: reinició la API solo y `/v2/health` responde 200. La portátil tiene su fila «despliegue» en verde en la foto del orquestador (`peers.json`, 22:15 UTC del 11-dic). Las dos fotos llevan `sync_main` en verde: el condicionante del 09-dic («`juanpablo-cpu` no sincroniza `main`») ya no aplicaba. Raíz sin `.cmd` en los dos.
- **Archivos:** `PLAN/{T197,STATUS,CONDICIONANTES,ESTADO_PROYECTO,BITACORA}.md` y `PLAN/status.js`. Se borraron las dos filas de T197 en CONDICIONANTES. No se tocó código.
- **Pruebas:** vale como gate el nocturno de T201 (`20261211-040435`, sobre `d7c7cad`, que contiene T197): **5 067 pasan, 0 fallan y 13 omitidas**. No se lanzó nada a mano.
- **Abierto:** visto de paso en la foto del orquestador de `juanpablo-cpu`, sin relación con T197: «Copia externa» (T125) en rojo con salida 2 y «Opciones» (T213) en aviso por no correr a su hora.
- **En curso:** la rama `claude/t197-cierre`, en un PR sin fusionar.
- **Siguiente paso:** fusionar el PR. T198, T199, T203 y T204 (fase 32) ya no esperan a T197.

## 2026-12-12 · juanpablo-cpu · T205/T125 — por qué la foto del orquestador marcaba `copia_externa` en rojo y `opciones` en aviso

- **Hecho:** (1) **`copia_externa` (T125), «falló · salida 2»:** cuatro de las últimas seis noches (7, 8, 9 y 11-dic UTC) la copia local y su verificación salieron bien, pero `gh release create` devolvió **401 Unauthorized** («Requires authentication»): la credencial de `gh` de este equipo no valía. Es del equipo, no del código. La noche del 12-dic (01:30 UTC) subió bien (`eim_20261211-000001`, 1 163 MB en 5 partes, salida 0) y `gh auth status` da hoy una sesión válida de `jupavego` (keyring): alguien volvió a iniciar sesión el 11-dic. La fila ya está en verde. La noche del 10-dic falló por otra cosa: copia local incompleta, porque el servicio de líderes no atendió el pedido de instantánea en 120 s (`leaders.duckdb` AUSENTE; `obs.duckdb` tardó 711 s en vez de ~130). Eso ya está abierto en BACKLOG «Copia diaria (2026-12-11)» (2). (2) **Fallo oculto de la misma copia, arreglado:** desde al menos el 2026-11-30, en todas las noches buenas, el *bundle* de las ramas solo locales fallaba («Unable to create '…/TRADINGBOT/backups/.continuity/…/ramas_solo_locales.bundle.lock'»). La línea salía «OK» y la corrida, con salida 0, así que nadie lo veía, y las ramas con commits sin subir (`claude/t228-completitud-tiempo`, `t228-cierre-v1`) no viajaban, aunque la línea «código» dijera «va como parche en la copia externa». La causa es que `--backup-dir` vale por defecto `backups`, relativo a `v2/`, mientras `git -C <raíz del clon>` resolvía esa ruta contra la raíz. `extras._git_state` pasa ahora la ruta absoluta. (3) **`opciones` (T213), «no corrió a su hora»:** T213 instaló su tarea («EIM - colector de opciones de Deribit (T213)») **solo en la portátil**: aquí no existe la tarea ni `data/options/` ni `opciones.log`, y T214 ya lo decía. Pero T205 dio de alta la fila con equipo `juanpablo-cpu`, así que aquí salía en aviso cada hora y la portátil, que sí lo corre, la juzgaba «de otro equipo» y no la vigilaba. La fila pasa a `laptop`. No hace falta paso en `v2/deploy/`: el icono rehace la foto desde la tabla en cada pasada.
- **Archivos:** `v2/eim/operation/orch_registry.py`, `v2/eim/continuity/extras.py`, `v2/tests/operation/test_t205_orchestrator.py` (la fila es gris en `juanpablo-cpu`, se exige en la portátil y queda verde con su toma), nuevo `v2/tests/continuity/test_extras_bundle.py` (*bundle* con carpeta relativa y `cwd` en `v2/`; sin el arreglo reproduce el error exacto de producción) y `PLAN/{BACKLOG,BITACORA}.md`.
- **Pruebas:** las de `test_extras_bundle.py`, `test_t205_orchestrator.py` y `test_publish.py`: 23 pasan. ruff limpio en lo tocado. Gate completo por la cola (`20261212-015734`, sobre `c6f096b`, con el `--data-dir` de los servicios): **verde**, 5 133 pasan, 0 fallan y 13 omitidas (33 min, 0 pausas).
- **Abierto:** BACKLOG «Copia externa y opciones en la foto (2026-12-12)» (1)–(3).
- **En curso:** la rama `claude/elated-rhodes-5f4457`, en un PR sin fusionar.
- **Siguiente paso:** fusionar. Después, en la foto de la portátil la fila «Colector de opciones de Deribit» debe salir en verde. Si sale «no corrió», la tarea ya no está instalada allí: reinstalarla desde su carpeta principal con `v2\scripts\opciones_colector.ps1 -Instalar -CadaHoras 1`. En `juanpablo-cpu`, la copia externa de la próxima noche debe decir «bundle de N rama(s) sin subir» en vez de «bundle fallido».

## 2026-12-14 · laptop-i6pf9ovp-fce8d9 · Incidente — la API en bucle de reinicios tras 2,5 días suspendido (latido al empezar el bucle)

- **Por qué:** el usuario avisó de que la API no respondía ni arrancaba. El equipo estuvo suspendido del 11-dic 19:21 al 14-dic 09:50 (hora local); a las 09:51 el vigilante lanzó la API y no llegó a operar.
- **Hecho:** (1) **Diagnóstico.** No era un fallo de código ni del disco: sin eventos `disk` 153 / `UASPStor` 129 desde el 10-dic. La API tardó 13 min en crear la app (11 y 7,8 en los dos intentos siguientes; el 11-dic tardaba 2–3), con D: al 100 % (cola 4–7, 0–2 % libre) y paginación fuerte (≈ 556 lecturas de página/s, la API con 74 MB de conjunto de trabajo): primero por la copia externa de las 09:56 (≈ 11,5 MB/s de los ≈ 10–25 que daba el disco) y el `git reset` del servicio de líderes, y después por lecturas sueltas de 4 KB. El vigilante cuenta los 900 s del latido **desde el lanzamiento**, y el supervisor solo latía **al terminar** un ciclo; el primer ciclo tras la suspensión dura 7–11 min con el disco así. Resultado: tres muertes por «latido detenido 902–910 s» (10:06, 10:22 y 10:37), las tres con la API ya escuchando y el primer ciclo a medias, que se perdía entero. La tercera muerte, además, hizo que el guarda del observatorio rehiciera `obs.duckdb` al arrancar («índice dañado: rehecha»; la anterior queda en `obs.duckdb.corrupto-20261214-102819`). (2) **Arreglo:** `Supervisor.run` late una vez al empezar el bucle, antes del primer ciclo (protegido como el latido de cada vuelta). El arranque deja de restar del plazo del primer ciclo y un ciclo colgado se sigue detectando a los 900 s. Corre dentro de la API: entró en el 4.º intento (10:37) sin reiniciar el vigilante. (3) **Verificado en vivo:** 4.º intento con latido de arranque a las 10:41:03 (`cycles=0`), primer ciclo a las 10:51:44 (≈ 10,7 min) y segundo a las 10:53:12 (`ok`, conciliación limpia, capital 10 433,47, drawdown 0); `/v2/health` 200 y la web por Vite, 200. Para ser exactos: ese 4.º intento arrancó más deprisa (3,7 min) y, sin el arreglo, su primer ciclo habría acabado a 863 s del lanzamiento, 37 s antes del corte; los intentos 1–3 no lo habrían logrado.
- **Archivos:** `v2/eim/operation/supervisor.py` (+4 líneas; el archivo ya tenía 310), `v2/tests/operation/test_heartbeat.py` (nuevo `test_heartbeat_is_written_before_the_first_cycle`; el de latido siempre denegado pasa de 9 a 12 intentos y de 3 a 4 avisos), `v2/tests/observability/test_instrument.py` (5 latidos del supervisor en vez de 3) y `PLAN/{BACKLOG,BITACORA}.md`.
- **Pruebas:** `test_heartbeat.py`, `test_cycle.py`, `test_task_watch.py`, `test_instrument.py` y `test_port_watch.py`: 56 pasan (89 s). ruff limpio en lo tocado. Control: el mismo escenario con el `Supervisor` anterior no ve latido al empezar el primer ciclo (`[None]`). **Gate completo no corrido** (con D: saturado lo habría empeorado): pendiente por la cola.
- **Abierto:** BACKLOG «API en bucle tras suspensión (2026-12-14)» (1)–(4).
- **En curso:** el cambio está **sin confirmar en `main` del checkout principal** de este equipo, así que `sincronizar_main.ps1` no actualizará este equipo hasta que se confirme en una rama y se fusione.
- **Siguiente paso:** rama + PR con este cambio y gate por la cola (`python -m eim.operation.jobs gate`). No hace falta paso en `v2/deploy/`: el arreglo entra en el siguiente arranque de la API de cada equipo. Esta noche, comprobar que la copia diaria de las 00:00 UTC sale completa y que la copia externa de las 20:30 (hora local) la sube.

## 2026-12-14 · laptop-i6pf9ovp-fce8d9 · Copias — una copia incompleta ya no bloquea la copia completa del día (BACKLOG «API en bucle tras suspensión» (1))

- **Por qué:** en el incidente de hoy, la copia externa del arranque (`continuity publish`) salió «PUBLICACIÓN INCOMPLETA» (salida 2): la API tenía abiertas `paper`, `reports` y `obs` y no respondía, así que la CLI copió en frío lo libre y dejó `backups/eim_20261214-145828` sin esas tres bases. `backup.due_today` daba por hecha la copia del día UTC con cualquier carpeta `eim_<día>*`, así que el servicio no habría hecho hoy la completa. La última completa es `eim_20261211-034823`.
- **Hecho:** (1) `due_today` solo cuenta como copia del día una `complete()` (sin bases ausentes en el manifiesto). (2) **El «no se repite ese día» era a propósito**, para que una incompleta no se repitiera en cada ciclo. Esa protección se mantiene de otra forma: tras una copia incompleta propia, el supervisor fija `_backup_retry_at = now + BACKUP_RETRY_MS` (1 h), igual que tras un fallo. La alerta «Copia de seguridad incompleta» sale una vez y se resuelve sola cuando llega la completa. (3) **Las incompletas se dejan tal cual**, sin borrarlas ni marcarlas. El manifiesto ya las distingue (`absent`), `list` ya las marca «(incompleta)» y la poda ya protege a la última completa. Renombrarlas rompería el análisis del nombre (`datastate.stamp_s`, `share_from_copy`), y pueden llevar datos que una completa posterior no tenga. `publish.py` no cambia: ya reutiliza solo una copia `complete()` de menos de 26 h. `docs/OPERACION.md` lo explica.
- **Archivos:** `v2/eim/data/backup.py` (sigue en 300 líneas), `v2/eim/operation/supervisor.py` (+1 línea de código y −1 al juntar `_publish_backup`: sigue en las 314 de `main`), `v2/tests/data/test_backup_service.py`, `v2/docs/OPERACION.md` y `PLAN/{BACKLOG,BITACORA}.md`.
- **Pruebas:** nueva `test_incomplete_copy_does_not_block_the_days_complete_copy`: una copia con `paper` retenida por otro proceso, sin red y en `tmp_path`, deja `due_today` en verdadero el mismo día UTC; la completa posterior lo pone en falso y la incompleta se conserva. `test_daily_backup_runs_beside_the_cycle_and_alerts_when_incomplete` ahora exige que, tras `BACKUP_RETRY_MS` y en el mismo día UTC, el servicio repita la copia, que salga completa y que se resuelva la alerta. **Con el código anterior las dos fallan** (`due_today` → `False`; `[False] == [False, True]`); con el arreglo pasan las 21 de `test_backup.py` y `test_backup_service.py`. ruff limpio en lo tocado. Gate por la cola: **verde**, 5 111 pasan, 0 fallan y 37 omitidas (`20261214-183002`, sobre `85e2dfb`, con el `--data-dir` de los servicios; 34 min, 0 pausas).
- **Abierto:** BACKLOG «API en bucle tras suspensión (2026-12-14)» (2)–(5). El (5) es nuevo: el coste en E/S del reintento horario si la causa persiste (~3,5 GB y ~29 min por intento sin líderes).
- **En curso:** la rama `claude/copia-incompleta-no-bloquea`, en un PR sin fusionar.
- **Siguiente paso:** fusionar con «Merge». No hace falta paso en `v2/deploy/`: el despliegue automático reinicia la API cuando cambia Python. Después, si todavía es el 14-dic UTC, el servicio debería hacer hoy la copia completa. Si no, comprobar que la de las 00:00 UTC del 15-dic sale completa (`python -m eim.data.backup list`).

## 2026-12-14 · laptop-i6pf9ovp-fce8d9 · T217 — un veredicto de verificación que no se pueda falsear

- **Hecho:** los seis criterios. (1) `submit` devuelve el rc del trabajo; si no terminó, 3 (130 cancelado, 2 encolado rechazado), y su última línea en stdout es el veredicto. El código de `submit` ya devolvía el rc desde T127: el 0 del 2026-11-26 no se reproduce en él y lo más probable es que se perdiera por el camino (una tubería `| tail` da el código de `tail`; en esta misma sesión pasó dos veces). Por eso lo que cuenta ahora es el veredicto. (2) `python`, `pytest` y `ruff` corren con los del `.venv` del proyecto —`EIM_PYTHON`, el de la carpeta o de las de encima, el del checkout principal si es un worktree, o el Python que encola si es de un venv— y, si no hay, el encolado se rechaza; el gate igual. (3) Cada trabajo deja `data/jobs/verdict/<id>.json` y cada gate `gate-<corrida>.json`, firmados con HMAC y una clave local (`data/jobs/verdict.key`): commit, rama, huella por contenido de `eim/`, `tests/`, `docs/` y `pyproject.toml` (la misma antes y después de confirmar; `PLAN/` fuera porque el cierre lo edita), equipo, orden, intérprete, rc, recuento de pytest, duración, pausas y motivo; verde, rojo o incompleto. (4) Un trabajo cuyo ejecutor muere queda `interrumpido` con su causa (qué ejecutor, o qué lo detuvo) y se repite con `jobs requeue <id>`; `list`, `requeue` y `verdict` lo marcan sin esperar a otro trabajo. (5) `build_roadmap.py` no deja pasar a ☑ una tarea que no lo está en `origin/main` sin el gate verde del código que se fusiona (falla con 1 y no escribe), `jobs verdict` lo comprueba y `continuity check` tiene un área «verificación» que avisa si el último gate es de otro código. Sin `--data-dir`, la cola es la del checkout principal también desde un worktree.
- **Hallazgo:** BACKLOG T147 (4) («la cola pierde la última línea de pytest») no era un `flush`: el `-q` de la orden más `addopts = "-q"` de `pyproject.toml` daban `-qq`, y con `-qq` pytest no imprime «N passed in Ms». Se quitó `addopts`; lo vigila una prueba.
- **Archivos:** nuevos `v2/eim/operation/{jobs_ident,jobs_verdict,jobs_end,jobs_close,jobs_cli}.py` y `v2/tests/operation/test_t217_{verdict,close}.py`; cambiados `v2/eim/operation/{jobs,jobs_gate,usage_jobs}.py`, `v2/eim/continuity/check.py`, `v2/pyproject.toml`, `v2/tests/operation/test_t201_gate.py` (fija `EIM_PYTHON` para no depender de un `.venv`), `PLAN/build_roadmap.py`, `CLAUDE.md` (protocolo y comandos), `v2/docs/OPERACION.md` (§2 `EIM_PYTHON` y la cola), `PLAN/{STATUS,BACKLOG,ESTADO_PROYECTO,BITACORA}.md`, `PLAN/status.js`.
- **Pruebas:** 34 nuevas, entre ellas el caso del 2026-11-26 por un proceso real (`python -S -m pytest` sin pytest: el proceso sale con 1, nunca 0, y el veredicto es «incompleto» con `No module named pytest`). Gate por la cola con la orden nueva, dos veces: el primero **ROJO** (`gate-20261214-204338`: 5144 pasan, 1 falla —faltaba documentar `EIM_PYTHON`—, 55 min, 5 pausas) y, arreglado, **VERDE** (`gate-20261214-214115`: 5145 pasan, 0 fallan, 37 omitidas, 44 min, 3 pausas por RAM). Ese veredicto es el que dejó marcar T217 ☑ a `build_roadmap.py`.
- **Abierto:** la cola sigue sin poder lanzarse con el Python del sistema (`jobs` → `watchdog` → `observability` → `pydantic`, de antes de T217): desde un worktree hay que lanzarla con el del `.venv` del principal, como dice `CLAUDE.md`. Los veredictos son de cada equipo: una tarea se cierra en el equipo donde corrió su gate.
- **En curso:** la rama `claude/t217-veredicto`, sin confirmar ni subir.
- **Siguiente paso:** confirmar, subir y abrir el PR; fusionar con «Merge». No hace falta paso en `v2/deploy/`: la cola es por invocación y toma el código nuevo en la siguiente. Tras fusionar, el gate nocturno de `juanpablo-cpu` deja ya su veredicto firmado.

## 2026-12-14 · laptop-i6pf9ovp-fce8d9 · T210 — la utilidad por perfil, con su potencia: camino, no ventaja

- **Hecho:** los cuatro criterios, sin tocar reglas, libro, pesos ni `params_fingerprint`. (1) **Potencia junto a la cifra.** Cada E[R] de perfil o de ventana sale con su **dmd** (80 % de potencia, 5 % bilateral) y su lectura, y cada ΔE[R] con la suya: informe semanal (sección «La utilidad, con su potencia (T210)», semana frente a la anterior, total y por perfil, con «harían falta ≈ N operaciones / k semanas») y auditoría (columna dmd en todas las tablas de §1, «últimos 7 días frente a los 7 anteriores», tabla por perfil, línea `SEMANA (T210)` en consola y dmd del cambio desde la auditoría anterior). **Corrección del diagnóstico:** la dmd de 0,121 R/op suponía operaciones independientes; las de un mismo día comparten el camino del BTC (ICC 0,091, ≈ 24 por día, efecto de diseño ≈ 3,1), así que la dmd se corrige por días y la de un ΔE[R] semanal es **≈ 0,24–0,27 R/op**. Un E[R] frente a 0 no se lee como un giro: una pérdida que su IC por días separa de 0 sale «frágil», no «ruido» (libro: −0,064 R/op, IC por días −0,118 … −0,010, dmd ±0,078). (2) **Partición** topes completos (`SL`) / el resto, con n y USDT, en el semanal, la auditoría y el panel: 207 topes = −12 564 USDT frente a +8 505 del resto (1 tope ≈ 6,6 ganancias). (3) **Una contabilidad declarada en el panel:** `balance_lens` declara que fichas y curva son la vista («Todo lo calculado», T195); la cuenta del perfil, la pestaña «Perfiles → Resultado» y la leyenda ponen al lado la **oficial** (PnL, rentabilidad y DD sobre la curva oficial, E[R] con dmd, partición) y la curva lleva la oficial discontinua. Verificado en el navegador con el libro real: agresivo −12,63 % en la vista frente a −25,90 % oficial (BTCUSDT). (4) **Correlación a la vista:** 89,6 % cortas; ρ̄ diaria +0,24 entre moderado, agresivo y ppp (51 días), ≈ 2,0 muestras independientes de 3 (agresivo–ppp −0,07: menos «una apuesta» de lo que decía el diagnóstico).
- **Nulidad (T216):** `t210_giro_semana` 3/400 (0,8 %) y `t210_er_cero` 13/400 (3,2 %), admisibles ≤ 31: pasan (`v2/reports/nulls/nulidad_2026-12-14.md`). Controles sin corregir por días: 18 % y 14 % de falsos positivos (MEDIDAS trampa 8). No entra cifra en el inventario (T218): T210 no sostiene ninguna decisión vinculante, solo cómo se leen las cifras.
- **Archivos:** nuevos `v2/eim/paper/{utility_read,utility_book}.py`, `v2/eim/operation/report_utility.py`, `v2/eim/analytics/audit/utility.py`, `v2/eim/analytics/nulls/cases_utility.py`, `v2/eim/web/src/paper_official.ts`, `v2/tests/paper/test_t210_utility.py`, `v2/tests/operation/test_t210_publish.py`, `v2/reports/nulls/nulidad_2026-12-14.{json,md}`; cambiados `v2/eim/paper/{accounting,balance_lens}.py`, `v2/eim/operation/{weekly,report}.py`, `v2/eim/analytics/audit/{kpis,build,render}.py`, `v2/eim/analytics/nulls/registry.py`, web `paper_{types,head,profiles,chart,eqleg,template,view}.ts` y `paper.css`; docs `.claude/skills/eim-auditoria/SKILL.md` (quinta trampa y paso 4), `v2/docs/MEDIDAS.md` (trampa 8), `PLAN/notas/T210_utilidad_perfiles.md` (corrección), `PLAN/CONTRATOS.md`, `PLAN/BACKLOG.md`, `PLAN/ESTADO_PROYECTO.md`.
- **Pruebas:** 21 nuevas (cifras del diagnóstico: dmd 0,1205 y 1 388 por lado; potencia 80 % en la dmd por simulación; semántica de las lecturas; ICC y efecto de diseño; partición, lado, correlación y curva; guardia «ningún E[R] ni ΔE[R] por perfil sin su dmd» sobre el JSON y el Markdown del semanal —libro real W43–W46— y de la auditoría, con su control negativo). `tests/paper tests/operation tests/analytics`: 1 600 pasan, 1 omitida (7 min 21 s). ruff limpio y `tsc --noEmit` limpio. **Gate por la cola verde** (`gate-20261214-232106`, huella `101583c59fe72d3c`): 5 168 pasan, 0 fallan, 37 omitidas, 50 min con 7 pausas por la captura HFT; el trozo 1 salió rojo una vez por `test_obs_api.py::test_queries_over_100k_events_stay_within_the_threshold` (indexar 100 000 eventos tardó 104 s > 60, con la API viva a 111 s por instantánea) y pasó al repetirlo.
- **Abierto:** BACKLOG «T210 (2026-12-14)» (1) el IC 95 % de siempre supone independencia (≈ 1,7× estrecho), (2) BLOQUEO falso de `continuity check` tras deduplicar `share_conflicts` (visto al empezar esta sesión), (3) la correlación diaria matiza el «una apuesta», (4) la API viva tardó 111 s en `/v2/snapshot`. Sigue la ◆ de con qué cifra se cierran los periodos (BACKLOG T210 2026-11-23 (2)).
- **En curso:** la rama `claude/t210-potencia`, sin confirmar ni subir; T210 ☑ en `PLAN/STATUS.md` y hoja de ruta refrescada.
- **Siguiente paso:** confirmar, subir y abrir el PR; fusionar con «Merge». No hace falta `v2/deploy/T210.json`: el despliegue automático reconstruye la web y reinicia la API al cambiar `v2/eim/`. Tras desplegar, el próximo informe semanal y la próxima auditoría salen ya con la dmd.

## 2026-12-14 · laptop-i6pf9ovp-fce8d9 · Diagnóstico — `/v2/snapshot` lento en la API viva (BACKLOG «T210 (2026-12-14)» (4))
- **Hecho (solo medidas, nada cambiado en el vivo):** la lentitud no viene del disco ni de leer datos. Viene de **trabajo de CPU en Python dentro del proceso de la API, que se queda con el GIL** durante ventanas concretas: (a) los primeros 3–20 min tras cada arranque de la API y (b) cada hora en punto y cada cierre de 4 h. Fuera de esas ventanas, el snapshot tarda 2–4 s.
- **El mismo `build_snapshot` fuera de la API** (proceso aparte, solo lectura, `micro_cache.save` anulado): 13,2 s en frío (`_last_top_levels` 4,7 s y `read_liq_flow` 4,5 s abriendo partes en D:) y **1,5 s en caliente**. Pasarlo a JSON cuesta < 0,5 s y la caché micro (T206) acierta entera. **Con 1 hilo de CPU en Python al lado: 28,9 / 30,8 s; con 2: 54,6 / 40,6 s** (efecto convoy: cada llamada que suelta el GIL —DuckDB, `glob`, abrir archivos— espera ~5 ms para recuperarlo).
- **API viva (UTC):** 47,5 s a las 00:33 (10 min tras el arranque de las 00:22:54); 2,2 s a las 00:45:39 y 12,2 s a las 00:45:56 (vista del bróker rehaciéndose tras el cierre de 15 m, `/v2/paper` 14,8 s); serie cada ~44 s desde las 01:05: 22 medidas de 01:05 a 01:20, de 2,2 a 5,4 s (mediana 3,4 s), salvo **23,2 s a las 01:15:57**, justo tras el cierre de 15 m de las 01:15. `/v2/health` 0,01–0,16 s (el bucle y el pool de hilos no estaban agotados). Las de 111 s (≈ 23:05) y 166 s (≈ 00:29) caen en el ciclo de la hora en punto (23:05: ciclo de 250–280 s) y en la tormenta tras el arranque de las 00:22.
- **Quién se queda con el GIL (spool del observatorio, `data/obs/spool/api.*.jsonl`):**
  - **Tras cada arranque, la primera pasada de ganchos** (`paper.hooks`, hilo a prioridad `LOWEST`) encadena todo lo que toca: validación (`validation.gate`) **102–293 s**, bots (`bots.scoring`) 8–295 s, calibración 11–70 s, dirección 6–27 s y libro hasta 339 s (16:09). Pasadas de 131–1 140 s. Validación y bots se recalculan «al pasar cada cierre de 4 h» **o si `last_run is None`**, y `last_run` solo vive en memoria: cada reinicio los repite. El 14-dic hubo 8 arranques de la API (15:02, 15:17, 15:29, 15:40, 18:25, 19:18, 22:39 y 00:22; casi todos despliegues), y la verificación del panel se hace justo después de desplegar, que es el peor momento.
  - **Cada hora:** `operation.cycle` de 68–308 s entre las hh:01 y las hh:05, más `api.hub` (agentes al cerrar vela) de 15–16 s por canal (01:00).
  - **Cada 4 h** (16:00, 20:00, 00:00): validación otra vez (150–153 s).
  - **Cada 15 m:** la vista del bróker se rehace porque cambia su sello (contextos nuevos y vela de 15 m del camino); en la serie se ve como un único pico de 23,2 s justo después del cierre. No se midió cuánto tarda en rehacerse: `paper.duckdb` está abierta por la API.
- **Descartado:** disco USB: 0 eventos `disk` 153 / `UASPStor` 129 desde el 11-dic 01 h (78 + 1 ese día). Bloqueos DuckDB: el snapshot lee Parquet con conexiones en memoria y no abre `*.duckdb`. Reinicios del vigilante del 14-dic: 3 `reinicio_latido` (14:51–15:37, incidente de la mañana, ya explicado) y 4 `reinicio_salida` con código 15 (18:21, 19:15, 22:33 y 00:20: despliegues). La cola y el gate solo coinciden de forma puntual (el pytest del gate en los ciclos de 19 h a 22 h). Que la vista del bróker se rehaga cada minuto: no ocurre, el sello cambia cada 15 m.
- **Limitaciones:** no se pudo nombrar desde Windows el hilo caliente (Python 3.12 no pone nombre al hilo del SO; haría falta `py-spy dump`, que no está instalado). No se midió el coste de rehacer la vista del bróker. No se probó si la prioridad `LOWEST` de los hilos de ganchos y de la vista (que sujetan el GIL) agrava el bloqueo cuando la máquina va cargada (inversión de prioridad); es plausible, pero sin medir.
- **Corrige la versión fusionada en el PR #440:** esa versión decía que la vista del bróker se rehacía cada minuto porque su sello incluía la vela de 1 m. Es falso: el camino es de 15 m (`ExecParams.path_tf = "15m"`) y el sello solo cambia con contextos nuevos, con la vela de 15 m o con el funding. El arreglo que proponía (frenar ese recálculo por minuto) no tiene sobre qué actuar y no se aplicó.
- **Archivos:** solo `PLAN/BITACORA.md` y `PLAN/BACKLOG.md`. Los guiones de medida están en el scratchpad de la sesión (`time_snapshot.py`, `convoy.py`).
- **Abierto / siguiente paso:** BACKLOG «API lenta por trabajo de CPU dentro del proceso (2026-12-14)». La opción (1) es la más barata, pero el usuario tiene que decidir si un despliegue que cambia estrategias o criterios debe seguir recalculando al arrancar.
