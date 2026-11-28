# Arquitectura de EIM v2

Estado a 2026-10-14 (T32). Especificación vinculante: `F0`–`F6` (`F0/MSI-META-001.md` es la constitución).
Contratos de datos: `PLAN/CONTRATOS.md`. Avance por tarea: `PLAN/STATUS.md`.

## Flujo
```
Binance (REST/WS)  ──► data/ (proveedores + almacén parquet/DuckDB)
                          │  build_snapshot()
                          ▼
                    MarketSnapshot ──► agents/* (puros) ──► AgentReport ×14
                                                      │
                     forecast/ (3 escenarios + bandas)│   synthesis/ (tesis)
                                                      ▼
                                   agents/plan ──► plan de operación
                                                      │
                                   risk/ (puerta única T114 + veto determinista, tamaño, kill-switch)
                                                      │  TradeProposal → RiskDecision sellada (HMAC, 60 s)
                                   execution/gateway (única puerta) ──► Broker
                                                      │      SimBroker (SIMULADO) | testnet
                                   execution/reconcile (libro vs exchange)
                                                      │
                                   operation/ (ciclo continuo, alertas, informes, copias)
                                                      │
                     api/ (FastAPI + WS, solo local) ◄┴► web/ (Vite + TS + Lightweight Charts)
```

## Paquetes (`v2/eim/`)
| Paquete | Responsabilidad | Regla clave |
|---|---|---|
| `core` | Contratos pydantic: `MarketSnapshot`, `AgentReport`, velas, overlays; `TradeProposal`/`RiskDecision` (T114) | Fuente única de tipos |
| `data` | Proveedores (`providers/`: Binance, liquidaciones, multi-activo, noticias, contexto Claude, calendario oficial Fed/BLS/BEA + FRED), almacén (`store.py`, parquet + DuckDB), `snapshot.py`, `sync.py`, `calendar.py` (calendario point-in-time) + `calendar_sync.py`, `arb_market.py` (fotografía de arbitraje: spot + USDⓈ-M/USDC-M, `providers/binance_arb.py`; `arb_store.py` + `arb_sync.py`: escáner periódico y últimas fotografías, T39; `arb_history_sync.py` + `arb_history.py`: histórico spot/perpetuos/trimestrales/funding y capturas de libros para la simulación, T43), copy trading (T40: `providers/leaders.py` = Hyperliquid `/info` + WS oficiales; `leader_store.py`, `leader_watch.py` vigilante, `leader_discover.py`, `leader_report.py`; T41: `leader_service.py` = vigilante + cotizaciones `bbo`/`allMids` (`leader_quotes.py`, precio del seguidor) + `portfolio` + evaluación periódica (`leader_eval.py`) → tableros JSON (`leader_board.py`), tablas en `leader_score_store.py`), `collectors/` (T23: microestructura en `data/micro/` + vigilante T104; T78: captura HFT `hft_*.py` + `qc.py` en `data/micro_hft/`, con doble reloj, verificación REST del libro, QC por hora y conversor a eventos del simulador), **`backup.py`** | **Todo el I/O vive aquí** |
| `agents/<id>` | 17 analizadores: structure, ema, vwap, price_action, elliott, seasonality, liquidations, levels, derivatives, microstructure, regime, context, technical, calendar (riesgo de evento, `bias=0`), arbitrage (`bias=0`), smart_money (líderes aprobados, T41; fuera de la síntesis hasta T44), plan. Registro en `agents/registry.py` | Funciones puras sobre el snapshot (sin red/disco/estado) |
| `indicators` | Biblioteca de indicadores técnicos (numpy puro) | Sin I/O |
| `arbitrage` | Oportunidades netas dentro de Binance (T38): carry de funding, base/cash-and-carry, triangular (informativo), USDT-M vs USDC-M; selector; CLI `python -m eim.arbitrage.cli`. `sim/` (T43): reproduce el motor sobre el histórico y simula cada oportunidad (margen, funding, rebalanceo, liquidación, pata incompleta) → `reports/arbitrage_edge.md`; CLI `python -m eim.arbitrage.sim sync|run` | Puro sobre `ArbMarket`; sin desglose de costos no hay oportunidad; sin ejecución (T45) |
| `leaders` | Copy trading (T40): parseo de Hyperliquid, libro esperado por líder (huecos por `startPosition`, reconciliación), descubrimiento; CLI `python -m eim.leaders` | Puro; solo lectura de datos públicos, sin claves ni órdenes (copiar es T42) |
| `copytrading` | Evaluación de líderes (T41): viajes de plano a plano, métricas netas de comisiones y funding, cartera (`portfolio`), Sharpe deflactado e IC con Bonferroni, reglas duras, copiabilidad (precio del seguidor), seguimiento adelante y cohortes, tablero | Puro; lo histórico solo preselecciona, aprueba lo observado adelante |
| `forecast` | Motor de trayectorias (`base_engine`, `kronos_engine` opcional), escenarios, techo/piso, calibración | Siempre probabilístico: 3 escenarios + bandas; velas «simuladas» |
| `synthesis` | Agrega reportes en una tesis con desacuerdo | |
| `backtest` | VRM (migrado del legado) + simulador de perpetuos con costos, `edge.py` (puerta T27) | |
| `calibration` | optuna walk-forward anidado; versiones en `calibration/versions/` | Versiones inmutables |
| `validation` | Puerta de validación por `estrategia@marco@versión` del bróker simulado (T49): criterios inmutables en `validation/versions/`, huella de versión (`paper/versioning.py`), linaje y ventanas de ajuste (`lineage.json`), puerta pura `gate.py`, servicio que recalcula al cierre de cada vela de 4 h, informe `python -m eim.validation` | Solo operaciones sombra cerradas, fuera de muestra y netas; Holm sobre todos los intentos; «ninguna validada» es válido |
| `paper/exits` | Banco de salidas de la fase 22 (T131): interfaz pura `ExitPolicy` con los adaptadores M0 (escalera) y M1 (TP/BE+/tiempo), banco emparejado con tamaño fijo, métricas de §5.3, pliegues de 12 + 3 meses con purga y embargo, Romano-Wolf y PBO por CSCV, objetivo de selección y estrés de costos; pre-registro inmutable en `paper/exits/versions/`. Se corre con `scripts/t131_bench.py` sobre una COPIA | Las políticas son puras; la rejilla, los tramos y los criterios se fijan ANTES de calcular (huella fijada en `prereg.py`); el banco mide, T134 decide |
| `hft` | Carril HFT (fase 16): banco de latencia (T77) y cota de costos; T80: `features/` (microprecio, OFI multinivel 1–5, profundidad, spread, flujo agresor, intensidad, RV/bipotencia, VPIN, reloj de volumen; `baseline.py` = el agente `microstructure` v1 como listón), `evaluation/` (etiquetas con la reacción medida, triple barrera, llenado de cola pesimista, días contiguos con purga y embargo, IC/Brier/pinball/pb netos, ridge, pre-registro y registro de intentos), `ceiling.py` + `edge_oos.py` + `ceiling_gate.py` + `ceiling_report.py` y la corrida `python -m eim.hft.ceiling_run`. El panel que leen (único I/O) lo construye `data/collectors/hft_panel.py` | Todo puro menos el panel; criterios congelados con huella ANTES de medir; Holm sobre todos los intentos; el riesgo y la ejecución del carril viven en `risk/hft_*` y `execution/hft_*` (T83) |
| `risk` | Reglas de veto, tamaño, kill-switch global, sello HMAC; config en `risk/versions/`; puerta única y registro de fuentes `authority.py` (T114) | Determinista, poder de veto; REAL prohibido; ninguna fuente sin registrar ni LLM decide |
| `execution` | `Broker` (contrato), `SimBroker`, `BinanceTestnetBroker` (solo hosts testnet), `service.py` (SL/TP antes de la entrada), `reconcile.py`, `gateway.py` | Solo se entra por `OrderGateway`/`ArbGateway` con decisión verificada (sello + ruta registrada) |
| `operation` | Ciclo continuo, supervisor + vigilante, alertas, capital, informe semanal, copia diaria | Corre dentro del proceso de la API |
| `analytics` | Bitácora de trading (exports de Binance); auditoría periódica (`audit/`, T159); **nulidades** (`nulls/`, T216): ruido, permutación y placebo, el registro de medidas y su corrida (`python -m eim.analytics.nulls`) | Ninguna cifra sostiene una decisión sin su nulidad pasada (`docs/MEDIDAS.md`) |
| `api` | FastAPI: `main.py` (fábrica `create_app`), routers por dominio, **`security.py`** | Solo local; POST con `X-EIM-Confirm` |
| `web` | UI (Vite 6 + TypeScript + Lightweight Charts) | Muestra modo Análisis/Simulado/Testnet |
| `localai` | Motores de IA locales (T63): fachada `LocalAI` con LLM, visión, ASR, OCR y embeddings; backends Ollama/llama.cpp (HTTP solo en 127.0.0.1), faster-whisper, RapidOCR y Claude API (opcional, apagada); gestor de recursos (un modelo a la vez, RAM por etapa de T62, tope por llamada, cola con prioridad, presupuesto de cómputo), guardas (JSON validado, 1 reparación, contenido externo como dato) y registro `localai_calls`; motor simulado `fake.py` para los tests; CLI `python -m eim.localai check\|summary\|smoke` | I/O de motores solo aquí y en `data/`: los agentes siguen puros; el motor solo informa, nunca decide; sin descargas en ejecución |
| `observability` | Observatorio (T72): evento normalizado, `trace_for`, emisor a prueba de fallos (JSONL por proceso, sin escribir en la base), catálogo de componentes con textos llanos y umbrales; T73: `store`/`indexer`/`derive` (indexador único JSONL → `obs.duckdb`: eventos, runs, refs, decisiones; idempotente y con reanudación por offset), `bridge` (latidos, alertas y riesgo existentes como eventos, solo lectura) y API `/v2/obs/*` (`api/obs.py`, sin POST); T123: `queues` (registro de fronteras de la tubería con tope, política y contadores por proceso, servidos en `/v2/obs/queues`) | Observar no es operar; los agentes siguen puros (los instrumenta el corredor, T74) |

Fuera del paquete: `v2/lab/` (experimentos archivados, p. ej. ESN de T28), `v2/reports/` (informes
de decisión versionados), `legacy/F7/` (código anterior, solo oráculo de regresión).

## Persistencia
- `data/candles/`, `data/funding/`: parquet particionado por símbolo (re-descargable).
- `data/reports.duckdb`: **una sola base** con `reports`, `risk_decisions`, `sim_trades`, `op_alerts`,
  `op_equity`, pronósticos. DuckDB admite **un solo proceso escritor**: la API la abre y todo lo demás
  (informes, copias) se pide a la API en marcha.
- `data/leaders.duckdb` (T40): líderes, ejecuciones, funding, apalancamiento, fotos de posiciones,
  reconciliaciones y huecos; T41: cartera (`portfolio`), precio del seguidor por ejecución y
  historial de veredictos. Base aparte porque el vigilante (`python -m eim.leaders run`) es su
  propio proceso escritor; la API y `build_snapshot` leen los tableros JSON de `data/leaders/`.
- `data/localai/localai.duckdb` (T63): registro de salud de los motores locales (`localai_calls`, solo añadir). Base aparte: la escriben los trabajos de motores, abriendo y cerrando por llamada.
- `data/kill_switch.json`: estado persistido del kill-switch.
- `data/operation/`: latido, estado del servicio (libro simulado), registros JSONL por día.
- `backups/`: copias (ver `docs/OPERACION.md`); fuera del disco, la copia externa de T125.
- Inventario completo (qué vive dónde, fuente oficial y cómo viaja): `docs/ALMACENAMIENTO.md`;
  continuidad entre equipos (`eim/continuity`): `docs/CONTINUIDAD.md`.

## API (prefijo `/v2`)
Lectura: `health`, `snapshot`, `agents`, `reports`, `synthesis`, `overlays`, `forecast`,
`calibration`, `trades`/`journal`/`replay`, `risk` (+`decisions`, `kill-switch`), `execution`,
`operation` (+`report`), `backup`, `more/*`, `paper/*`, `validation` (+`history`). WebSocket: `stream`.

Escritura (todas exigen la cabecera `X-EIM-Confirm: <acción>`; test `test_every_mutating_post_requires_confirm_header`):
| Ruta | Valor de la cabecera |
|---|---|
| `POST /v2/risk/kill-switch/activate` · `/deactivate` | `kill-switch` |
| `POST /v2/risk/execute` | `execute` |
| `POST /v2/execution/reconcile` · `/flatten` | `execution` |
| `POST /v2/operation/report` | `report` |
| `POST /v2/backup` | `backup` |
| `POST /v2/calibration/backfill` | `backfill` |

Excepción: `POST /v2/more/bitacora` (procesa un archivo y responde, sin efecto lateral). Todo cuerpo de petición > 41 MB → 413 (`BodyLimitMiddleware`).

## Autoridad de ejecución (T114)
Una sola puerta y un solo contrato para toda fuente. Ninguna fuente abre, modifica ni cierra una
posición: **propone** con `TradeProposal` (`eim/core/authority.py`) y solo una autoridad
determinista registrada **decide** con `RiskDecision`. El consenso de los agentes no anula un
límite; ningún LLM está en la ruta de una orden; ninguna señal contraria cierra lo que su regla de
salida exige mantener.

```
 fuentes (proponen)                          puerta única                   autoridades (deciden)
 ───────────────────                         ────────────                   ─────────────────────
 agents.plan      PlanRequest.as_proposal ─┐  eim/risk/authority.py   ┌──► risk.engine (risk_v2)
 copy.leaders     CopyRisk.check ──────────┤  1 ruta: fuente en       │    risk.engine (risk_copy_v1)
 arb.scanner      ArbPlan.as_proposal ─────┼─►  SOURCES, activa, no   ├──► risk.arb_engine
 paper.strategies Idea.as_proposal ────────┤    LLM, esa autoridad,   └──► paper.broker (policy.decide:
 ops.smoke        (humo / escenarios) ─────┘    su modo de salida            vetos, topes, tamaño)
 bots.squad       BotSignal.as_proposal ──✖  2 plan = propuesto                │
 agents.context   (LLM, solo informa)  ──✖   3 caducidad de la señal          │ RiskDecision
                                                                               ▼ (propuesta, sí/no,
            ejecutores: OrderGateway · ArbGateway · book._open  ◄── verify_route   cantidad, motivos,
            (vuelven a verificar sello y ruta: sin propuesta registrada no abren)   política y perfil)
                                                                               │
            Observatorio: un `risk_decision` por decisión con traza, fuente, versión,
            datos usados (`proposal`, `data`), autoridad y resultado (T76 lo relata)
```

**Reglas de la puerta** (`gate_checks`, antes que las de cada autoridad; fallar es un veto
registrado, no una excepción): `fuente` (registrada, activa, no LLM, decide en esa autoridad con
uno de sus modos de salida), `propuesta` (símbolo, lado, stop e instante del plan = los propuestos)
y `caducidad` (`expires_at`, que en las fuentes existentes nunca es más estricta que la regla de
vigencia de su política: no cambia ninguna decisión). La propuesta puede pedir una fracción máxima
de riesgo: se concede la menor entre la pedida y la de la política, nunca más. Al ejecutar,
`verify_route` repite la ruta: una decisión aprobada y sellada pero sin propuesta registrada no
abre nada.

**Fuentes registradas** (`authority.SOURCES`; se valida al importar y el proceso no arranca si un
LLM tiene ruta o una autoridad no existe):

| Fuente | Estado | Autoridad · política | Salida concedida | Dónde nace la propuesta |
|---|---|---|---|---|
| `agents.plan` (T13, T29–T31) | activa | `risk.engine` · `risk_v2` | `bracket` (SL/TP antes de la entrada) | `api/risk.py` RiskDesk |
| `paper.strategies` (T47–T112) | activa | `paper.broker` · `paper_policy_v1` + huella del perfil | `stop_only` (escalera) o `sl_tp_time` | `paper/policy.py` decide |
| `copy.leaders` (T42) | activa | `risk.engine` · `risk_copy_v1` + huella de `CopyParams` | `follow_leader` | `copytrading/copy_risk.py` |
| `arb.scanner` (T38/T39/T45) | activa | `risk.arb_engine` · `risk_arb_v1` | `arb_rules` | `execution/arb_runner.py` |
| `ops.smoke` (T30/T45) | activa | ambas | `bracket` / `arb_rules` | humo de testnet y escenarios en papel |
| `bots.squad` (T57–T59) | solo informa | — | — | postura al agente `bots` (peso 0) |
| `agents.context` (T24, LLM) | solo informa | — | — | solo puede añadir una pausa (veto) |
| `hft.micro` (T85), `video.intel` (T70) | planeadas | — | — | al construirse, deben registrarse aquí |

**Cierres** (`authority.EXIT_RULES`): cada modo admite solo los cierres de su regla (p. ej.
`stop_only` = SL, SLD, liquidación y salvaguarda, lo mismo que `paper/ladder_audit.ALLOWED_CLOSE`)
y las salvaguardas (kill-switch, reconciliación, cierre manual con `X-EIM-Confirm`). En la copia la
salida es seguir a SU líder: una señal de otro líder se ignora (`copy_engine.on_signal`).

**Prueba** (`tests/architecture/`): cada fuente activa recorre su ruta real con el registro intacto
(abre) y con la fuente borrada (no abre nada y el rechazo queda con su motivo); el inventario AST
de llamadas que abren, modifican o cierran posiciones debe ser exactamente la lista permitida;
ningún cliente de LLM es alcanzable desde la ruta de una orden ni se llama al recorrer las rutas; y
una señal contraria no cierra en ninguna fuente. Sombras que NO son posiciones: el libro de planes
(`execution/sim_ledger.py`, T15) y la sombra de ideas (`paper/engine.run_shadow`) simulan cada
propuesta para medirla, sin cuenta ni orden.

## Plataforma multiactivo (Fase 17)
Registro de instrumentos (T89) → fuentes por clase con ficha y licencia (T90) → escáner global en embudo (T93) → agentes elegibles sobre la lista corta (T94) → ranking con placebo y Holm/BH sobre la familia completa (T95) → **salud multiactivo y despliegue gradual** (T102: `eim/scanner/{health,health_alerts,rollout,trace,obs_batch,health_service}.py`). Todo en modo Análisis: ningún módulo de riesgo, ejecución ni papel importa el escáner (`tests/scanner/test_no_orders.py`). La salud dice por clase y por fuente qué se vigila y qué no; el despliegue lleva cada clase por alerta → simulación → papel con desactivación automática a sombra (el cálculo sigue para no romper el pre-registro de T95); los eventos van al Observatorio por lotes con una traza por instrumento. Protocolo: `OPERACION.md` §8.

## Modos
`Análisis` (sin ejecución) · `Simulado` (SimBroker, papel) · `Testnet` (`EIM_EXECUTION=testnet`).
`REAL` está prohibido por validación de la configuración de riesgo hasta superar la puerta de edge
(T27: **NO PASA**) y semanas de papel (T31).
