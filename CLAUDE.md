# EIM — Agente de trading de futuros (BTC/ETH)

> Guías de equipo, sin repetirse: instalar → `ONBOARDING.md` (también flujo con ramas/PR y config de Claude) · cambiar de equipo → `v2/docs/MIGRACION_EQUIPO.md` (alternar sin disco externo: `v2/docs/CONTINUIDAD.md`) · volver tras una pausa → `v2/docs/RETOMAR_COLABORADOR.md`. Variables `EIM_*`: `v2/docs/OPERACION.md` §2.

Sistema de inteligencia estructural de mercado → agente multiagente de trading. Documentos F0–F6 = especificación vinculante (F0 `MSI-META-001.md` es la constitución; el código no puede contradecirla). **`v2/` = código NUEVO (aquí vive todo: `v2/eim/`, `v2/tests/`, `v2/pyproject.toml`); toda ruta `eim/`, `tests/`, `pyproject.toml` de `PLAN/` es relativa a `v2/`.** Lo previo (`F0`–`F7`, `repos/`) NO se mezcla con v2. `legacy/F7/` = código legado archivado en T32 (solo oráculo de regresión; no se edita; ver `legacy/README.md`). `repos/` = referencias; perfiles en `repos/repo_profiles_master.md` (grep por nombre, no leer entero).

## Protocolo de sesión (ahorra tokens)
0. Al empezar en un equipo (o si no sabes en qué estado está): desde `v2/`, `python -m eim.continuity check` y lee `PLAN/ESTADO_PROYECTO.md`. Con veredicto NO SINCRONIZADO, no sigas: resuélvelo o avisa (`v2/docs/CONTINUIDAD.md`). La memoria de Claude es de cada equipo: lo duradero va en `PLAN/ESTADO_PROYECTO.md`.
1. Tu tarea está en `PLAN/Txx.md`. Lee SOLO ese archivo y los archivos que él lista. No explores el repo en general.
2. Verifica prerrequisitos en `PLAN/STATUS.md`; si faltan, detente y avisa.
3. No amplíes el alcance. Lo que quede fuera → una línea en `PLAN/BACKLOG.md`.
4. Antes de terminar: corre el gate por la cola (`python -m eim.operation.jobs gate`, abajo) y mira su veredicto (`python -m eim.operation.jobs verdict`): **el gate verde es el veredicto firmado `v2/data/jobs/verdict/gate-*.json` con la huella del código que se va a fusionar (T217)**, no un código de salida ni una línea de consola. Cumple los criterios de aceptación y marca la tarea en `PLAN/STATUS.md` con 2–3 líneas (qué quedó y dónde). Al marcar el estado, cambia ☐→◐ al empezar y ◐→☑ al terminar, y luego corre `python PLAN/build_roadmap.py` para refrescar `PLAN/roadmap.html` (si la rama pasa a ☑ una tarea sin ese veredicto, se niega: código 1 y no escribe nada). Ese comando también publica la hoja de ruta en la carpeta viva `v2/data/roadmap_live/` del checkout principal, que es la que sirve el icono del escritorio (`http://127.0.0.1:8765/roadmap.html`): se actualiza en vivo desde cualquier worktree, sin servidores nuevos ni esperar a fusionar, siempre que la rama contenga `origin/main` (si está atrasada no publica: trae `main` y repítelo). Desde el 2026-11-19 la hoja de ruta es **compartida entre equipos**: el icono de la bandeja (`v2/scripts/sincronizar_main.ps1`, cada 5 min) la deja igual a `main` en todos, así que lo de una rama se ve en los dos equipos al fusionar. Qué se hace desde qué equipo: `PLAN/CONDICIONANTES.md`; el Vigía de tareas EIM es su sección «Vigía».
   **Nada de guiones `aplicar_*.cmd` en la raíz (T197):** lo que un cambio necesite en los equipos al llegar a `main` (pasos `python -m eim.…`, reinicio de la API, comprobaciones) se declara en `v2/deploy/<tarea>.json` y lo aplica solo el despliegue automático en cada equipo (`v2/deploy/README.md`; validar con `python -m eim.operation.deploy check`).
   Añade al final de `PLAN/BITACORA.md` una entrada de la sesión (hecho, archivos, pruebas, abierto, en curso, siguiente paso) y, si cambió algo de su contenido, actualiza `PLAN/ESTADO_PROYECTO.md`. Antes de dejar un equipo: `v2\scripts\copia_externa.ps1` (copia completa fuera del disco + experiencia).
5. Archivos legados grandes (`legacy/F7/eim_engine.py`, `legacy/F7/web/index.html`): Grep/offset, nunca lectura completa.
6. Contratos de datos: `PLAN/CONTRATOS.md`. Especificación de interfaz: `PLAN/UI_SPEC.md` (solo tareas de UI).

## Arquitectura (resumen)
Detalle y operación en `v2/docs/`: `ARQUITECTURA.md`, `OPERACION.md` (arranque, copias, versionado, dependencias), `RUNBOOK.md` (incidentes), `NUEVO_AGENTE.md`, `SEGURIDAD.md`, `CONTINUIDAD.md` (cambiar de equipo, copia externa, recuperación), `ALMACENAMIENTO.md` (dónde vive cada dato) y `MEDIDAS.md` (la nulidad de cada medida).
`eim/core` contratos (pydantic) · `data` proveedores+almacén DuckDB · `agents/<nombre>` analizadores puros · `forecast` · `synthesis` · `risk` · `execution` · `backtest` · `api` FastAPI+WS · `web` Vite+TS+Lightweight Charts.
Contrato central: `Agent.run(MarketSnapshot) -> AgentReport` (sesgo −1..+1, confianza 0..1, horizonte, evidencia, métricas, advertencias, overlays).

## Reglas de código
- Identificadores en inglés; docstrings, UI y documentos en español.
- Los agentes son funciones puras sobre el snapshot: sin red, sin disco, sin estado global. Todo I/O vive en `data/`.
- Archivos ≤ 300 líneas; un agente = un paquete con `agent.py`, `params.py`, tests.
- Tests sin red (fixtures en `tests/fixtures/`). Tests de regresión contra el legado al migrar.
- Nunca presentar datos asumidos como reales: toda cifra expone su `source` y su cobertura real.
- Toda cifra que sostenga una decisión pasa antes por datos sin señal: se declara en el registro de nulidades (`eim/analytics/nulls/registry.py`) y, sin nulidad pasada, sale «sin nulidad» y no decide ni cierra una tarea (T216, `v2/docs/MEDIDAS.md`).
- Toda cifra que sostenga una decisión vinculante entra en el inventario `v2/reports/cifras/inventario.json` al cerrar la tarea que la produce (valor, fecha, commit, comando exacto, datos, nulidad; `python -m eim.analytics.figures check` y `render` → `PLAN/CIFRAS.md`). Una cifra «sin fuente» o «artefacto» no se cita para cerrar nada ni para mantener una decisión cerrada: la decisión sigue por la ◆ del usuario (T218). Re-derivar: `python -m eim.analytics.figures verify`.
- La proyección de precio es SIEMPRE probabilística (3 escenarios con probabilidad + bandas); jamás una línea única sin incertidumbre. Las velas proyectadas se etiquetan "simuladas".
- Los LLM solo informan (`agents/context`). Riesgo y ejecución son código determinista con poder de veto.
- Toda vista de plan/operación muestra el modo: Análisis, Simulado o Testnet. Sin dinero real hasta superar la puerta de edge (T27) y semanas de paper trading (T31).
- Verificar gráficos inspeccionando datos renderizados o con screenshot, no solo "sin errores en consola".
- Código de terceros: revisar licencia y seguridad antes de copiar (ver T04). Solo claves de testnet sin permiso de retiro.

## Comandos
- Gate (desde `v2/`, con el Python del `.venv`): por la cola, en trozos y con un solo veredicto (T201), `python -m eim.operation.jobs gate` (0 verde, 1 rojo, 2 sin Python del proyecto, 3 incompleto). Desde un worktree es la misma orden, lanzada con `<principal>\v2\.venv\Scripts\python`: la cola y los veredictos son los del checkout principal. Deja su **veredicto firmado** en `data/jobs/verdict/gate-<corrida>.json` (T217), que es lo que cuenta; `python -m eim.operation.jobs verdict` dice si hay uno verde del código actual. Directo, sin cola: `python -m ruff check eim tests && python -m pytest -q` (no deja veredicto: no cierra tareas).
- Otros trabajos pesados con los servicios en marcha (importaciones, pruebas de modelos locales): por la cola, `python -m eim.operation.jobs submit --name <nombre> -- <orden>`. Va en IDLE, un trabajo a la vez, y se pausa si la captura HFT sufre (T127). `python`, `pytest` y `ruff` corren con los del `.venv` del proyecto o el encolado se rechaza; devuelve el rc del trabajo (3 si no terminó) y deja su veredicto en `data/jobs/verdict/<id>.json`; uno `interrumpido` se repite con `jobs requeue <id>` (T217). Para uno corto basta con anteponer `python -m eim.operation.priority run batch --` (T126). Consumo del equipo por día y su cruce con la captura HFT: `python -m eim.operation.usage summary --days 7` (T127). Ciclos lentos y reinicios, con quién cargaba el equipo: `python -m eim.operation.usage incidents --days 7` (T141).
- API dev (desde `v2/`): `python -m uvicorn eim.api.main:app --port 8000 --reload`
- Web dev: `cd v2/eim/web && npm run dev`
- Navegador integrado: usar `http://127.0.0.1:PUERTO` (con `localhost` falla).
- Operación en papel (desde `v2/`): `python -m eim.operation run --execution paper` · copias: `python -m eim.data.backup create|verify|restore|list` · continuidad: `python -m eim.continuity check|publish|offsite list|push|pull`.
- API solo local: nunca `--host 0.0.0.0`; todo POST nuevo exige la cabecera `X-EIM-Confirm` (lo comprueba `tests/api/test_security.py`).
