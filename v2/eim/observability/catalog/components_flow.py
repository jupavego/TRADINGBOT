"""Catálogo: el flujo central (datos → proyección → síntesis → riesgo → ejecución).

Construido leyendo `eim/data`, `eim/forecast`, `eim/synthesis`, `eim/risk`, `eim/execution` y
`eim/operation` (tareas indicadas en cada fila; estado real en `PLAN/STATUS.md`).
"""

from __future__ import annotations

from eim.observability.catalog.components_agents import AGENTS
from eim.observability.catalog.model import Component, c

_VOTERS = ("structure", "ema", "vwap", "price_action", "elliott", "seasonality", "liquidations",
           "levels", "derivatives", "microstructure", "regime", "technical", "smart_money")
# T174 (desvío visto en T75): informan a la síntesis aunque no voten o voten con peso propio
_INFORMERS = ("arbitrage", "bots", "calendar", "context", "literature", "intermarket",  # +T183
              "vol_surface")  # +T214: llega a la síntesis y no vota (NON_DIRECTIONAL)

DATA: tuple[Component, ...] = (
    c("data.binance_rest", "data", "datos", "provider", "api", "T03", "Binance (consulta REST)",
      "Pide a Binance, sin claves, velas, funding e interés abierto. Es la fuente de precios del "
      "análisis; si falla, el análisis queda degradado.", cadence="cada ciclo (60 s)",
      cadence_s=60, produces=("candles", "funding", "open_interest")),
    c("data.live_ticks", "data", "datos", "provider", "api", "T09", "Precio en vivo",
      "Recibe por WebSocket el precio de Binance casi en tiempo real para mover el gráfico cada "
      "segundo. No alimenta a los agentes: ellos usan velas cerradas.", cadence="continuo",
      cadence_s=5, produces=("ticks",)),
    c("data.store", "data", "datos", "store", "api", "T03", "Almacén de velas",
      "Guarda las velas y el funding en el disco del equipo y detecta huecos. Recibe lo que "
      "pide Binance y lo entrega ordenado al snapshot.", cadence="cada vela cerrada (1 h)",
      # T126: emite al analizar cada vela de 1 h; con 60 s la alerta «sin latido» saltaba a
      # los :03 de cada hora y se resolvía a los :00 (23 veces el 2026-10-31)
      cadence_s=3600, consumes=(("data.binance_rest", "candles"), ("data.binance_rest", "funding")),
      produces=("candles", "funding")),
    c("data.liquidations", "data", "datos", "provider", "api", "T07", "Liquidaciones",
      "Descarga el archivo público de liquidaciones forzadas de Binance. Lo entrega al snapshot "
      "para que el agente de liquidaciones lo lea.", cadence="a demanda", produces=("liquidations",)),
    c("data.news", "data", "datos", "provider", "api", "T24", "Titulares de noticias",
      "Lee titulares por RSS. El texto es dato externo, nunca una instrucción; solo sirve de "
      "materia prima al agente de contexto.", cadence="a demanda", produces=("headlines",)),
    c("data.calendar", "data", "datos", "service", "api", "T36", "Calendario oficial",
      "Consulta Fed, BLS y BEA cada 6 horas y guarda las fechas de publicaciones. Si la fuente "
      "no da el consenso, queda vacío: no se inventa.", cadence="cada 6 h", cadence_s=21600,
      produces=("econ_events",)),
    c("data.micro_collector", "data", "datos", "service", "hft_collector", "T128",
      "Recolector de órdenes",
      "Desde T128 sale de la captura profunda: cada segundo guarda una foto de los 10 mejores "
      "niveles de su libro verificado y lee de ella las operaciones. Alimenta al agente de flujo "
      "de órdenes sin abrir otra conexión.", cadence="continuo", cadence_s=60,
      produces=("micro_bars",)),
    c("data.hft_collector", "data", "datos", "service", "hft_collector", "T78",
      "Captura profunda del libro",
      "Proceso aparte que guarda todos los cambios del libro, mejores precios, operaciones, precio "
      "de referencia y liquidaciones de BTC con la hora de Binance y la de llegada. Cada 5 min "
      "compara su libro con uno oficial y cada hora audita la calidad.", cadence="continuo",
      cadence_s=60, produces=("hft_events",)),
    c("data.liq_collector", "data", "datos", "service", "collector", "T07", "Recolector de liquidaciones",
      "Proceso aparte que escucha las liquidaciones forzadas en vivo de Binance, Bybit y OKX y las "
      "guarda por hora. Reemplaza al archivo histórico de Binance, retirado en 2024.",
      cadence="continuo", cadence_s=60, produces=("liq_flow",)),
    c("data.arb_market", "arbitrage", "datos", "service", "api", "T39", "Mercado para arbitraje",
      "Cada minuto (cada 10 s si opera en testnet) toma una fotografía de precios spot y futuros "
      "de Binance (solo lectura) para buscar diferencias que dejen ganancia neta.",
      cadence="cada 60 s (10 s con ejecución)", cadence_s=60,
      produces=("arb_market",)),
    c("leaders.service", "leaders", "datos", "service", "leaders", "T41", "Líderes de Hyperliquid",
      "Proceso aparte que sigue a los traders públicos mejor evaluados y escribe un tablero cada "
      "5 minutos. Solo lee datos públicos; sin claves.", cadence="cada 5 min", cadence_s=300,
      produces=("leader_board",)),
    c("data.intermarket", "data", "datos", "provider", "api", "T183", "Intermercado",
      "Descarga velas diarias reales del oro (Binance), del S&P 500 y el Nasdaq (Yahoo) y de la "
      "propia cripto, como mucho cada 6 h por activo. Las guarda para la fotografía del mercado.",
      cadence="cada 6 h", cadence_s=21600, switch="intermarket",
      produces=("intermarket_bars",)),
    # T214: sin `cadence_s` a propósito: las tomas solo existen en la portátil (◆ de T213); en
    # otro equipo no hay eventos y no es un fallo. Sus eventos salen con cada fotografía.
    c("data.options_chain", "data", "datos", "provider", "collector", "T213",
      "Cadenas de opciones (Deribit)",
      "Cada hora guarda en la portátil todas las opciones vivas de BTC de Deribit (precios, "
      "volatilidad implícita, interés abierto) con su calidad. Solo uso personal; no se operan.",
      cadence="cada hora (solo en la portátil)", produces=("option_chain",)),
    # T93: a demanda (sin `cadence_s`) a propósito: el escáner se enciende con
    # `python -m eim.scanner run`; apagado no es «sin latido». Muestrea sus eventos.
    c("scanner.service", "data", "analisis", "service", "scanner", "T93", "Escáner global",
      "Proceso aparte que filtra todos los perpetuos de Binance por datos, liquidez y calendario, "
      "los puntúa en una pasada barata y deja una lista corta para los analistas. Solo lee "
      "datos: no envía órdenes.", consumes=(("data.store", "candles"),),
      produces=("scanner_scores",)),
    c("data.snapshot", "data", "datos", "engine", "api", "T03", "Fotografía del mercado",
      "Reúne velas, funding, liquidaciones, noticias, calendario, flujo y líderes en un solo "
      "paquete con la fuente y la cobertura real de cada cifra. Es lo único que ven los agentes.",
      cadence="cada cierre de vela", cadence_s=3600,
      consumes=(("data.store", "candles"), ("data.store", "funding"),
                ("data.binance_rest", "open_interest"),
                ("data.liquidations", "liquidations"), ("data.news", "headlines"),
                ("data.calendar", "econ_events"), ("data.micro_collector", "micro_bars"),
                ("data.liq_collector", "liq_flow"),
                ("data.arb_market", "arb_market"), ("leaders.service", "leader_board"),
                ("data.intermarket", "intermarket_bars"),
                ("data.options_chain", "option_chain")),
      produces=("snapshot",)),
)

FLOW: tuple[Component, ...] = (
    c("forecast.engine", "forecast", "proyeccion", "engine", "api", "T17", "Escenarios probables",
      "Simula muchas trayectorias de precio y las resume en tres escenarios (alcista, neutral, "
      "bajista) con probabilidad y bandas. Nunca una línea única.", cadence="cada cierre de vela",
      cadence_s=3600, consumes=(("data.snapshot", "snapshot"),), produces=("forecast_set",)),
    c("synthesis.thesis", "synthesis", "analisis", "engine", "api", "T20", "Opinión conjunta",
      "Pondera la opinión de los analistas según su confianza y resta fuerza si discrepan. "
      "Entrega una tesis con su desacuerdo; calendario y arbitraje no votan.",
      cadence="cada cierre de vela", cadence_s=3600,
      consumes=tuple((f"agent.{a}", "agent_report") for a in (*_VOTERS, *_INFORMERS)),
      produces=("synthesis",)),
    c("risk.killswitch", "risk", "riesgo", "gate", "api", "T29", "Interruptor de emergencia",
      "Estado global que bloquea órdenes nuevas y pide cerrar lo abierto. Se activa a mano o por "
      "pérdida máxima; ningún otro componente puede saltárselo.", produces=("kill_switch_state",)),
    c("risk.authority", "risk", "riesgo", "gate", "api", "T114", "Puerta única de ejecución",
      "Lista de las fuentes que pueden proponer una operación y reglas comunes a toda decisión: "
      "fuente registrada, plan igual al propuesto y señal vigente. Un LLM o una fuente sin "
      "registrar nunca llegan a una orden.", cadence="cada propuesta",
      consumes=(("agent.plan", "plan"), ("arbitrage.engine", "arb_scan"),
                ("leaders.service", "leader_board")), produces=("proposal",)),
    c("risk.engine", "risk", "riesgo", "gate", "api", "T29", "Motor de riesgo",
      "Código fijo, sin opinión, que revisa cada plan: tamaño por riesgo, apalancamiento, "
      "calendario y pérdida diaria. Aprueba, ajusta o veta, y firma la decisión.",
      cadence="cada plan", consumes=(("agent.plan", "plan"), ("agent.calendar", "agent_report"),
                                      ("agent.context", "agent_report"),
                                      ("risk.killswitch", "kill_switch_state"),
                                      ("risk.authority", "proposal")),
      produces=("risk_decision",)),
    c("risk.journal", "risk", "riesgo", "store", "api", "T29", "Registro de decisiones",
      "Guarda cada decisión de riesgo con sus motivos y la versión de reglas usada, para poder "
      "reconstruir por qué se aprobó o vetó.", consumes=(("risk.engine", "risk_decision"),),
      produces=("risk_log",)),
    c("risk.arb_engine", "risk", "riesgo", "gate", "api", "T45", "Riesgo del arbitraje",
      "Revisa los planes de dos patas del arbitraje: tamaño, cuenta total y fallo de una pata. "
      "Mismo principio que el motor de riesgo: determinista y con veto.", cadence="cada ciclo",
      consumes=(("arbitrage.engine", "arb_scan"), ("risk.authority", "proposal")),
      produces=("risk_decision",), switch="arb_testnet"),
    c("arbitrage.engine", "arbitrage", "analisis", "engine", "api", "T38", "Motor de arbitraje",
      "Calcula oportunidades netas de costos (carry de funding, base, perpetuos relacionados) "
      "sobre la fotografía del mercado de arbitraje.", cadence="cada 60 s (10 s con ejecución)",
      cadence_s=60,
      consumes=(("data.arb_market", "arb_market"),), produces=("arb_scan",)),
    c("risk.hft_engine", "risk", "riesgo", "gate", "hft", "T83", "Riesgo del carril HFT",
      "Código fijo que revisa cada orden rápida antes de enviarla: inventario, pérdidas, ritmo de "
      "órdenes, libro al día y reloj. Aprueba o veta una a una y firma cada decisión.",
      cadence="por orden", consumes=(("data.hft_collector", "hft_events"),
                                     ("risk.killswitch", "kill_switch_state")),
      produces=("risk_decision",), switch="hft_live"),
    c("execution.hft", "execution", "ejecucion", "service", "hft", "T83", "Ejecución del carril HFT",
      "Envía solo órdenes aprobadas (sin cruzar el libro o solo para reducir), sigue los llenados "
      "por evento, cuadra con el exchange y lo cancela todo si falta el libro, el reloj o el latido.",
      cadence="por orden", consumes=(("risk.hft_engine", "risk_decision"),), produces=("fill",),
      switch="hft_live"),
    c("execution.gateway", "execution", "ejecucion", "gate", "api", "T30", "Puerta única de órdenes",
      "Solo deja pasar decisiones aprobadas y selladas por el riesgo, vigentes (60 s). Una orden "
      "fabricada, vetada o vieja se rechaza.", cadence="por orden",
      consumes=(("risk.engine", "risk_decision"),), produces=("order",)),
    c("execution.service", "execution", "ejecucion", "service", "api", "T30", "Servicio de ejecución",
      "Convierte la orden aprobada en salida de pérdida, objetivo y entrada, en ese orden, y "
      "lleva el libro interno de posiciones.", cadence="por orden",
      consumes=(("execution.gateway", "order"),), produces=("order",)),
    c("execution.sim_broker", "execution", "ejecucion", "service", "api", "T30", "Exchange simulado",
      "Exchange en memoria con la misma interfaz que la testnet. Modo Simulado: ninguna orden "
      "sale del equipo.", cadence="por orden", consumes=(("execution.service", "order"),),
      produces=("fill",)),
    c("execution.testnet_broker", "execution", "ejecucion", "service", "api", "T30",
      "Testnet de Binance", "Envía órdenes a la testnet de Binance, solo a hosts de prueba y con "
      "claves sin permiso de retiro. Construido; falta la corrida completa con claves.",
      cadence="por orden", consumes=(("execution.service", "order"),), produces=("fill",),
      switch="testnet"),
    c("execution.reconcile", "execution", "ejecucion", "service", "api", "T30", "Reconciliación",
      "Compara cada cierto tiempo el libro interno con el exchange y avisa si no coinciden.",
      cadence="cada ciclo", cadence_s=300,
      consumes=(("execution.sim_broker", "fill"), ("execution.testnet_broker", "fill")),
      produces=("alert",)),
    c("execution.sim_ledger", "execution", "ejecucion", "service", "api", "T15", "Libro simulado",
      "Reconstruye operaciones simuladas desde los planes guardados: entrada, salida, costos y "
      "resultado en R. Sirve para medir sin arriesgar dinero.",
      cadence="a demanda (al consultar)", consumes=(("agent.plan", "plan"),), produces=("sim_trade",)),
    c("arbitrage.executor", "arbitrage", "ejecucion", "service", "api", "T45", "Ejecutor de arbitraje",
      "Abre y cierra las dos patas del arbitraje en testnet, con tiempo límite y deshaciendo si "
      "una falla. Construido; falta la prueba extremo a extremo.", cadence="cada 60 s",
      cadence_s=60, consumes=(("risk.arb_engine", "risk_decision"),), produces=("fill",),
      switch="arb_testnet"),
    c("paper.broker", "paper", "ejecucion", "service", "api", "T47", "Bróker simulado",
      "Prueba decenas de estrategias en papel, en 15 m, 1 h y 4 h, y aprende de cada pérdida. "
      "Todo es Simulado: nunca envía órdenes. Cada perfil decide con su política registrada.",
      # Destino final del flujo: en cada vela cerrada arma su contexto con la opinión conjunta,
      # el plan y los tres escenarios (`paper/generate.py`). Desde que la mesa ya no tiene el
      # panel «Operaciones sugeridas intradía», todo lo que proyecta el sistema termina aquí.
      # T128: late en cada ciclo de 60 s; sus ganchos corren aparte (`paper.hooks`) y ya no
      # lo callan. 120 s × 3 = 360 s: holgura para el ciclo del cierre de 4 h
      cadence="cada 60 s", cadence_s=120,
      consumes=(("data.store", "candles"), ("synthesis.thesis", "synthesis"),
                ("agent.plan", "plan"), ("forecast.engine", "forecast_set"),
                ("risk.authority", "proposal")),
      produces=("paper_trade", "risk_decision")),
    c("paper.hooks", "paper", "validacion", "service", "api", "T128", "Ganchos del bróker",
      "Tras cada ciclo del bróker, y en segundo plano para no frenarlo: la validación al cierre "
      "de 4 h, el libro fijo cada hora, la puntuación de bots y el registro de oportunidades. "
      "Late con lo que tardó cada uno.", cadence="tras cada ciclo (latido cada ~4 min)",
      cadence_s=300, consumes=(("paper.broker", "paper_trade"),)),
    c("leaders.copy_sim", "leaders", "ejecucion", "service", "leaders", "T42", "Copia simulada",
      "Una cuenta virtual copia a un líder con los costos reales para ver cuánto del resultado "
      "era copiable. Solo Simulado.", cadence="continuo", cadence_s=300,
      consumes=(("leaders.service", "leader_board"),), produces=("copy_trade",)),
)

OPERATION: tuple[Component, ...] = (
    c("operation.cycle", "operation", "ejecucion", "service", "api", "T31", "Ciclo de operación",
      "Cada minuto sincroniza velas, analiza las nuevas y decide. Si algo falla, el ciclo sigue "
      "y lo deja anotado.", cadence="cada ciclo (60 s)", cadence_s=60,
      consumes=(("data.snapshot", "snapshot"),), produces=("cycle_result",)),
    c("operation.supervisor", "operation", "ejecucion", "service", "api", "T31", "Supervisor",
      "Repite el ciclo con espera creciente si algo falla y escribe un latido que prueba que el "
      "servicio sigue vivo.", cadence="cada ciclo (60 s)", cadence_s=60,
      consumes=(("operation.cycle", "cycle_result"),), produces=("heartbeat",)),
    c("operation.watchdog", "operation", "ejecucion", "service", "watchdog", "T31", "Vigilante",
      "Proceso aparte que relanza el servicio si cae o si su latido se detiene.",
      cadence="continuo", cadence_s=60, consumes=(("operation.supervisor", "heartbeat"),),
      produces=("alert",)),
    c("operation.alerts", "operation", "ejecucion", "service", "api", "T31", "Alertas",
      "Avisa al entrar en una condición (desconexión, divergencia, pérdida) y al salir; no "
      "repite el aviso. Notificación local de Windows y panel.", cadence="cada ciclo (60 s)",
      cadence_s=60, consumes=(("operation.cycle", "cycle_result"),
                              ("operation.watchdog", "alert"), ("execution.reconcile", "alert")),
      produces=("alert",)),
    c("operation.backup", "operation", "validacion", "service", "api", "T32", "Copia diaria",
      "Una vez al día copia la base de reportes, el interruptor y las versiones de parámetros, "
      "con huellas para verificarla. Nunca copia claves.", cadence="cada día", cadence_s=86400,
      produces=("backup",)),
    c("operation.report", "operation", "validacion", "service", "api", "T31", "Informe semanal",
      "Resume la semana: operaciones, vetos, alertas y capital. Lo genera la API con los datos "
      "guardados.", cadence="cada semana", cadence_s=604800,
      consumes=(("risk.journal", "risk_log"), ("execution.sim_ledger", "sim_trade")),
      produces=("report",)),
    c("operation.usage", "operation", "validacion", "service", "usage", "T127",
      "Registro de consumo",
      "Proceso aparte que cada 30 s anota cuánta CPU y memoria gasta cada parte del EIM, el "
      "resto del equipo y la cola de la captura HFT. Dice si una hora perdida de la captura "
      "coincidió con el equipo saturado, y avisa si la carga ajena empieza a ahogar a la API.",
      cadence="cada 30 s", cadence_s=60, produces=("usage_log", "alert")),
    c("operation.orchestrator", "operation", "validacion", "service", "tray", "T205",
      "Orquestador de lo automático",
      "Cada 5 min revisa en cada equipo que lo automático (copias, informes, colectores, vigías, "
      "encendidos por fecha) corrió a su hora, salió bien y dejó su efecto. Ámbar o rojo dice "
      "cuál falla; solo reintenta si se le permite y nunca decide por el usuario.",
      cadence="cada 5 min", cadence_s=300, consumes=(("operation.backup", "backup"),),
      produces=("orchestrator_state", "alert")),
    c("operation.deploy", "operation", "validacion", "service", "tray", "T197",
      "Despliegue automático",
      "Al avanzar main aplica en este equipo lo que trae el cambio: compila la web, aplica los "
      "archivos de v2/deploy, reinicia la API si cambió Python y comprueba que responde. "
      "Sustituye a los guiones aplicar_*.cmd; si falla, queda en rojo hasta el arreglo.",
      cadence="al avanzar main",
      produces=("deploy_result",)),
    c("operation.restart", "operation", "validacion", "service", "tray", "T198",
      "Reinicio escalonado",
      "Cuando un cambio toca el vigilante, los líderes, los recolectores o las dependencias, "
      "espera un momento tranquilo y los reinicia uno a uno, comprobando que cada uno vuelve. "
      "Ámbar: espera su momento. Rojo: algo no volvió y se restauró la versión anterior.",
      cadence="cuando lo pide el despliegue", consumes=(("operation.deploy", "deploy_result"),),
      produces=("restart_result",)),
    c("operation.config", "operation", "validacion", "service", "tray", "T199",
      "Configuración del equipo",
      "Aplica sola las variables y tareas de Windows que le tocan a este equipo, una vez y en "
      "orden, y comprueba que siguen como deben. Ámbar: algo se cambió a mano sin anotarlo. Rojo: "
      "una no se pudo aplicar o se deshizo porque un servicio no volvía con ella.",
      cadence="al avanzar main", consumes=(("operation.deploy", "deploy_result"),),
      produces=("config_result",)),
    c("operation.closings", "operation", "validacion", "service", "tray", "T202",
      "Cierres por fecha",
      "Cada día mira qué tareas tenían fecha de cierre y, si ya llegó, escribe su informe y lo deja "
      "en la Biblioteca. Ámbar: hay una decisión tuya pendiente (◆). Rojo: a un cierre le falta su "
      "dato. Solo lee: no decide ni activa nada.",
      cadence="cada día", cadence_s=86400,
      consumes=(("paper.asymmetry", "asymmetry"), ("operation.backup", "backup"),
                ("operation.report", "report")),
      produces=("closing_report",)),
    c("operation.roadmap", "operation", "validacion", "service", "tray", "T203",
      "Hoja de ruta que se mantiene sola",
      "Cada 5 min y al fusionar rehace la hoja de ruta desde STATUS.md y comprueba que coincide. "
      "Los condicionantes con comprobación se miran solos y, al cumplirse, salen del Vigía. "
      "Ámbar: va atrasado respecto a main. Rojo: falló o una comprobación está mal escrita.",
      cadence="cada 5 min", cadence_s=300, consumes=(("operation.deploy", "deploy_result"),),
      produces=("roadmap",)),
    c("api.hub", "api", "analisis", "service", "api", "T08", "Difusor de la API",
      "Al cerrar cada vela corre los agentes y difunde el resultado por WebSocket a la interfaz. "
      "La API solo escucha en este equipo.", cadence="cada cierre de vela", cadence_s=3600,
      consumes=(("data.live_ticks", "ticks"), ("data.snapshot", "snapshot")),
      produces=("stream",)),
    c("observability.indexer", "observability", "validacion", "service", "api", "T73",
      "Indexador del observatorio", "Un solo proceso, dentro de la API, que cada pocos segundos "
      "carga los eventos de todos los archivos en una base para consultarlos. Solo lectura.",
      cadence="cada 5 s (su estado: /v2/obs/health)", produces=("obs_index",)),
    c("observability.queues", "observability", "validacion", "service", "todos", "T123",
      "Colas entre etapas",
      "Cada proceso cuenta, en cada cola entre dos etapas, cuánto llegó a ocuparse, cuánto se "
      "descartó y por qué. Informa cuando algo cambia y, si no, cada 10 min. Nada se pierde en "
      "silencio.", cadence="al cambiar; si no, cada 10 min", cadence_s=600,
      produces=("queue_stats",)),
    c("web.dashboard", "web", "plan", "view", "web", "T10", "Panel de la interfaz",
      "Muestra al usuario el gráfico, los analistas, los escenarios y el plan, siempre con el "
      "modo (Análisis, Simulado o Testnet). Solo muestra; no opera.", cadence="en vivo",
      consumes=(("api.hub", "stream"), ("agent.plan", "plan"),
                ("forecast.engine", "forecast_set"))),
)

VALIDATION: tuple[Component, ...] = (
    c("forecast.calibration", "forecast", "validacion", "engine", "api", "T19",
      "Calibración de escenarios", "Mide si las probabilidades y bandas de los escenarios fueron "
      "fiables frente a una caminata al azar. Un vigía la revisa solo cada 6 h, guarda el "
      "historial, avisa si se desvía y prueba en sombra las recalibraciones (T184).",
      cadence="cada 6 h (vigía) y a demanda", cadence_s=21600,
      consumes=(("forecast.engine", "forecast_set"),), produces=("calibration",)),
    c("paper.asymmetry", "paper", "validacion", "engine", "api", "T187", "Vigía de asimetría",
      "Cada hora compara cada operación viva con lo que habría dejado con las reglas de T187–T189 "
      "(pérdida acotada, una idea un riesgo, peso sin rasguños, corredor y entrada límite). Decide "
      "solo en tres fechas fijas y avisa de lo que pase: adoptarlo lo decide el usuario.",
      cadence="cada hora", cadence_s=3600,
      consumes=(("paper.broker", "paper_trade"),), produces=("asymmetry",)),
    c("validation.direction", "validation", "validacion", "engine", "api", "T191",
      "Acierto de la entrada", "Califica cada 6 h si cada informante y la opinión conjunta "
      "acertaron la dirección del precio después, con reglas fijadas antes de mirar; prueba en "
      "sombra entrar solo con quien acierta (T190–T193). Nunca cambia operaciones.",
      cadence="cada 6 h (vigía)", cadence_s=21600,
      consumes=(("synthesis.thesis", "synthesis"), ("data.store", "candles")),
      produces=("direction_board",)),
    c("backtest.engine", "validation", "validacion", "engine", "cli", "T25", "Simulador histórico",
      "Repite la estrategia sobre el pasado, vela a vela y sin ver el futuro, con costos de "
      "perpetuos, funding y liquidación.", consumes=(("data.store", "candles"),),
      produces=("backtest_result",)),
    c("calibration.optimizer", "validation", "validacion", "engine", "cli", "T26", "Calibrador",
      "Busca parámetros mejores solo con datos de entrenamiento y los prueba en la ventana "
      "siguiente. Cada versión publicada es inmutable.",
      consumes=(("backtest.engine", "backtest_result"),), produces=("params_version",)),
    c("validation.edge_gate", "validation", "validacion", "gate", "cli", "T27", "Puerta de ventaja",
      "Decide con criterios fijados antes de calcular si la estrategia supera al azar tras "
      "costos. Veredicto vigente: no pasa, por eso no hay dinero real.",
      consumes=(("backtest.engine", "backtest_result"),), produces=("edge_verdict",)),
    c("validation.gate", "validation", "validacion", "gate", "api", "T49", "Puerta por estrategia",
      "Pone a prueba cada estrategia del bróker simulado con criterios inmutables y le da un "
      "veredicto con motivo: validada, en observación o rechazada.",
      cadence="cada cierre de vela de 4 h (y a demanda)", cadence_s=4 * 3600,
      consumes=(("paper.broker", "paper_trade"),), produces=("validation_verdict",)),
    c("validation.setups_publisher", "validation", "validacion", "service", "api", "T50",
      "Registro de oportunidades", "Ya no hay panel de sugerencias intradía: las oportunidades "
      "de las estrategias validadas se proyectan como operaciones en el bróker simulado. Esta "
      "pieza solo deja constancia de ellas, con su evidencia, para el historial.",
      cadence="tras cada ciclo del bróker",
      consumes=(("validation.gate", "validation_verdict"), ("paper.broker", "paper_trade")),
      produces=("setup",)),
    c("validation.setups_followup", "validation", "validacion", "service", "api", "T51",
      "Seguimiento de oportunidades", "Resuelve cada oportunidad registrada con el motor del "
      "bróker simulado sobre las velas posteriores; compara la señal con el resultado y pone en "
      "revisión la versión que se degrada. Nunca ejecuta nada.",
      cadence="cada ciclo del bróker", cadence_s=60,
      consumes=(("validation.setups_publisher", "setup"),), produces=("followup",)),
    c("library.cards", "library", "validacion", "store", "cli", "T52", "Biblioteca de trading",
      "Fichas citadas de los libros del usuario, con búsqueda local. El texto es dato, nunca "
      "instrucción; hoy nadie decide con ellas. Es una fuente fija: se juzga por si sus fichas "
      "cargan, no por actividad.", cadence="fija (cambia al ingerir o revisar fichas)",
      produces=("library_card",)),
    c("library.query", "library", "validacion", "service", "api", "T55", "Consulta a la biblioteca",
      "Responde preguntas con fichas y pasajes citados usando un modelo de lenguaje que solo "
      "informa; apagada por defecto y sin fuente válida el punto se descarta.",
      consumes=(("library.cards", "library_card"),), produces=("answer",),
      switch="library_llm"),
    c("library.learning", "library", "validacion", "engine", "api", "T232",
      "La biblioteca aprende", "Cada día anota qué decía la literatura de cada operación cerrada; "
      "cada lunes vuelve a medir si eso ayuda, con reglas fijadas antes de mirar; cada mes relee "
      "la biblioteca digital. Solo mide: si algo cumple, te pide una decisión (◆).",
      cadence="cada día (trazas), lunes (re-medición), mensual (investigación)",
      cadence_s=86400,
      consumes=(("paper.broker", "paper_trade"), ("library.cards", "library_card")),
      produces=("library_learning",)),
    c("localai.engines", "localai", "analisis", "engine", "localai", "T63", "Motores de IA locales",
      "Una sola puerta a los modelos locales (texto, voz, OCR, imagen): un modelo a la vez, se "
      "aplaza si falta memoria y cada uso queda registrado con modelo y huella de pesos. Solo "
      "informa; hoy nadie lo usa todavía.", produces=("local_inference",)),
    c("operation.experience_sync", "operation", "validacion", "service", "api", "T61",
      "Experiencia compartida", "Une los historiales de varios equipos: cada máquina exporta lo suyo a una carpeta compartida e importa lo ajeno sin duplicar, con simulacro y copia previa. Nunca viajan claves.",
      cadence="a demanda (o cada hora si está automático)",
      consumes=(("validation.gate", "validation_verdict"), ("paper.broker", "paper_trade")),
      produces=("experience",), switch="share"),
)

CORE: tuple[Component, ...] = DATA + FLOW + OPERATION + VALIDATION
ALL_BUILT: tuple[Component, ...] = AGENTS + CORE
