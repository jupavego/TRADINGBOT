# Runbook de incidentes

Principio: **ante la duda, kill-switch primero y diagnóstico después.** El kill-switch es global,
se persiste en `data/kill_switch.json`, sobrevive a reinicios y **solo se desactiva a mano**.
Comandos desde `v2/`. `API=http://127.0.0.1:8000`. Todo POST lleva `X-EIM-Confirm`.

## 0. Tabla rápida
| Síntoma | Alerta / señal | Ir a |
|---|---|---|
| Hay que parar todo ya | — | §1 |
| Posición o SL que no cuadra con el exchange | `divergencia`, reconciliación `ok=false` | §2 |
| Sin datos de Binance / feed detenido | `desconexion`, ciclos fallidos, `servicio` | §3 |
| Kill-switch activado solo | `kill_switch` (crítica) | §4 |
| Base dañada o borrada | API no arranca, error DuckDB | §5 |
| El proceso muere o se cuelga | `proceso_reiniciado` en el registro | §6 |
| La API muere en bucle a los segundos de arrancar, sin traza | `proceso_reiniciado` con código `3221226505` | §22 |
| Agentes degradados / plan vetado | `agentes_degradados`, vetos en «Plan» | §7 |
| Copia diaria fallida | `copia_seguridad` | §8 |
| Tablero de líderes viejo / `smart_money` sin datos | «Tablero viejo» en «Líderes», aviso «Líderes: servicio reiniciado» | §10 |
| Copia simulada en pausa o con kill-switch | aviso «Copia … en pausa» / «kill-switch» | §11 |
| Arbitraje «DESCUBIERTA» o kill-switch por pata incompleta | pestaña «Arbitraje» → «Ejecución automática» | §12 |
| Bot del escuadrón en cuarentena, colgado o con versión nueva | «Escuadrón», alerta `bots.<bot>` | §13 |
| Protección del bróker simulado recuperada o en «estado inconsistente» | `proteccion` («Protección recuperada…», «…en estado inconsistente», «Diario de protección sin verificar») | §14 |
| Carril HFT bloqueado, «cancelar todo», kill-switch HFT o 418 | `execution.hft` en el Observatorio (`bloqueo`, `cancelar_todo`, `cierre`, `kill`) | §15 |
| La interfaz no carga, pero la operación sigue con latido | icono «EIM sin puerto», `puerto sin escuchar` en `proceso_reiniciado`, «la API NO escucha» en `continuity check` | §16 |
| Una esfera sin datos / degradada, un recolector apagado, la unidad de datos desconectada, un servicio que corre desde otra carpeta | etiqueta de la esfera, `en_pausa` / `reanudado` en `micro*/logs`, `AVISO: … corre desde` | §19 |
| «Reinicio completo y escalonado» en rojo, o «main se queda en …» al sincronizar | `operation.restart`, `python -m eim.operation.restart status` | §24 |
| «Configuración por equipo» en rojo o en ámbar, o una variable `EIM_*` que no es la esperada | `operation.config`, `python -m eim.operation.hostconf status` | §25 |
| Se abre sola una pestaña negra de PowerShell (Windows Terminal) cada cierto tiempo | ninguna: es una tarea programada visible | §21 |

Dónde mirar: pestaña «Operación» de la UI · `GET $API/v2/operation` · registro
`data/operation/logs/op-AAAA-MM-DD.jsonl` · tabla `op_alerts`.

## 1. Kill-switch (parada de emergencia)
```bash
curl -X POST -H "X-EIM-Confirm: kill-switch" "$API/v2/risk/kill-switch/activate?reason=manual"
curl "$API/v2/risk/kill-switch"
```
O botón «Kill-switch» en la pestaña Plan. Efecto: el motor de riesgo veta toda entrada nueva y la
reconciliación ordena el **cierre ordenado** de las posiciones abiertas (`close_requested`).
Comprueba: `GET $API/v2/execution` → sin posiciones y `kill_switch.active=true`.
Si la API no responde: detén el proceso (`Ctrl+C` en la terminal de `eim.operation run`; el
vigilante también se detiene) y, en testnet, cierra a mano en la web de la testnet.

**Reactivar** (solo tras entender la causa y con reconciliación limpia):
```bash
curl -X POST -H "X-EIM-Confirm: execution" "$API/v2/execution/reconcile"     # debe dar ok=true
curl -X POST -H "X-EIM-Confirm: kill-switch" "$API/v2/risk/kill-switch/deactivate?reason=<causa resuelta>"
```

## 2. Reconciliación (libro interno ≠ exchange)
La reconciliación corre en cada ciclo (servicio) o cada `EIM_RECON_S` s. Ya resuelve sola:
SL perdido → lo repone o cierra; órdenes huérfanas `eim-` → las cancela; posición desconocida sin SL
→ la cierra. Desvío ≥ 1 % (`kill_max_recon_drift`) → kill-switch.
1. Forzar una pasada y leer el informe: `curl -X POST -H "X-EIM-Confirm: execution" "$API/v2/execution/reconcile"`
   (`issues`, `actions`, `kill`).
2. Si persiste el desvío: kill-switch (§1) y cerrar el símbolo:
   `curl -X POST -H "X-EIM-Confirm: execution" "$API/v2/execution/flatten?symbol=BTCUSDT&reason=reconciliacion"`.
3. Contrastar con el exchange (testnet: web de la testnet; papel: `data/operation/state_simulado.json`).
4. Causas conocidas: entrada LIMIT parcialmente llena tras cerrar el SL; reinicio con libro de
   ejecución en memoria (testnet) → BACKLOG T30 (1)(2).
5. Reactivar solo con `ok=true`.

## 3. Caída de fuente de datos
- **REST de Binance caído / sin red:** el ciclo falla → reintento con espera exponencial; tras 3
  fallos seguidos, alerta `servicio`. Sin respuesta del exchange ≥ 5 min (`kill_max_disconnect_ms`)
  → kill-switch automático. Datos obsoletos → el motor de riesgo veta (no se opera a ciegas).
- **Qué hacer:** comprobar conectividad (`curl https://fapi.binance.com/fapi/v1/ping`), estado de
  Binance, proxy/VPN. No reactivar nada hasta que `GET $API/v2/health` y un ciclo completo vayan bien.
- **WebSocket del gráfico sin ticks** (`fstream` conecta pero no envía en algunas redes): usar
  `EIM_WS_URL=wss://stream.binance.com:9443/ws`. No afecta al servicio (usa REST).
- **Tras una caída larga:** solo se reproducen ≤ 7 días de precio y se analiza la última vela
  (BACKLOG T31 (5)); revisar el informe parcial: `python -m eim.operation report`.

## 4. Kill-switch activado automáticamente
Causas (ver `reason` en `GET $API/v2/risk/kill-switch` y eventos): drawdown ≥ 15 %, desconexión
≥ 5 min, desvío de reconciliación ≥ 1 %, o manual. Seguir §2/§3 según la causa. Un drawdown del
15 % en papel es motivo para **revisar la estrategia**, no para reactivar: anótalo en el informe.
Con `by: regla:estado_ilegible`, `data/kill_switch.json` no se podía leer al arrancar (corte a medio
escribir, disco que falla): se apartó como `kill_switch.corrupto-<fecha>` y se activó por seguridad,
porque no se sabía si estaba encendido. Mirar ese archivo y los eventos `disk` 153 / UASPStor 129 del
Visor de eventos; si no había motivo para tenerlo activo, desactivarlo a mano (§1).

**En papel (T233):** cada perfil tiene además límites de pérdida diaria y semanal (2 y 5 pérdidas
completas a su riesgo base). Son un veto duro de entradas, `limite_perdida` en los eventos
`rechazada`, hasta las 00:00 UTC o el lunes; nunca cierran posiciones ni tocan el kill-switch. El
instante de encendido de cada equipo está en `data/paper/loss_limits.json`. Para apagarlo en un
equipo: `"since_ms": null` y reiniciar la API.

## 5. Restaurar desde copia de seguridad
> Para traer el historial de **otro equipo** (no restaurar el propio): `python -m eim.data.share import` (OPERACION.md §3.1).

Una copia (T115) lleva las tres bases con historial —`reports.duckdb`, `paper.duckdb` (bróker
simulado y registro de sugerencias) y `leaders.duckdb` (capturas de líderes y copia simulada)—,
el observatorio (`obs/obs.duckdb`, derivado), el kill-switch y el estado del servicio.

```bash
# 1) detener TODO lo que abre las bases: el vigilante y la API (Ctrl+C en eim.operation run)
#    y el servicio de líderes (eim.leaders supervise + run; comando en OPERACION.md §6)
python -m eim.data.backup list
python -m eim.data.backup verify backups/eim_AAAAMMDD-HHMMSS
python -m eim.data.backup restore backups/eim_AAAAMMDD-HHMMSS --data-dir data
# 2) relanzar y comprobar
powershell -ExecutionPolicy Bypass -File scripts\servicio_continuo.ps1 -ConWeb
```
- `verify` lista cada base con sus tablas y filas, y las **ausentes** con su motivo. Salida 0 =
  íntegra y completa; 2 = íntegra pero incompleta (una base estaba en uso y su dueño no la
  entregó: se puede restaurar el resto); 1 = dañada (archivo que falta, hash o filas distintas):
  no se restaura, prueba con la copia anterior.
- `restore` comprueba la copia y que **ninguna** base de destino esté abierta **antes de tocar
  nada**: con la API o el servicio de líderes en marcha falla con «detén la API y el servicio de
  líderes antes de restaurar (en uso: …); no se ha tocado nada».
- Cada base se **reemplaza entera** (nunca se mezcla): la actual queda al lado como
  `<base>.antes-de-restaurar-<AAAAMMDD-HHMMSS>` (con su `.wal`, si lo había), y la carpeta
  `operation/` como `operation.antes-de-restaurar-<…>` (cada restauración con su sello: repetirla no
  pierde el original). Una base **ausente** en la copia no se toca (sigue la local). Para volver
  atrás, borra la restaurada y quita el sufijo a la apartada.
- Restaura también kill-switch y estado del servicio. La configuración versionada no se restaura
  (vive en git; la copia la conserva para auditoría). Velas: si no se copiaron, se vuelven a
  descargar solas (`EIM_AUTO_HISTORY=1`).
- Tras restaurar `leaders.duckdb`, los días adelante y la copia simulada siguen donde quedó la copia;
  lo capturado entre la copia y la restauración se pierde (el exchange solo devuelve las 10 000
  ejecuciones más recientes por líder).
- En testnet, tras restaurar: reconciliar (§2) antes de reactivar.

## 6. Proceso caído o colgado
`eim.operation run` es un vigilante: relanza la API si muere, si el latido
(`data/operation/heartbeat.json`) no avanza en 15 min o si pierde el puerto (§16), con espera
creciente (máx. 5 min). El libro
simulado y los cursores se restauran del estado. Si entra en bucle de reinicios: leer
`proceso_reiniciado` en el registro, arrancar la API a mano en primer plano para ver el error:
`python -m uvicorn eim.api.main:app --port 8000`.
Puerto ocupado: `netstat -ano | findstr :8000` y cerrar el proceso viejo.

## 7. Agentes degradados o planes vetados
Normal que el riesgo vete: cada veto queda en `GET $API/v2/risk/decisions` con su motivo. Si un
agente crítico está `degraded`/`no_data`, revisar cobertura del snapshot (`GET $API/v2/agents`) y
la fuente de datos (§3). No se fuerza la ejecución: el riesgo tiene la última palabra.
`degraded` es **un dato que falla** (excepción, tiempo agotado, huecos, fuente obsoleta), no una
limitación de la ventana: desde T209 una ficha de `literature` que no cabe en las velas cargadas o
un VWAP parcial de `vwap` solo avisan. Si «datos: N agentes degradados» se repite semana tras
semana con los mismos agentes, mirar si es eso antes de culpar a la fuente
(`PLAN/notas/T209_vetos_datos.md`).
Desde T228, `microstructure` y `liquidations` se degradan por **tiempo** sin datos o en hueco en una
ventana reciente igual en todos los marcos: más del 30 % de los últimos 7 días sin flujo de órdenes
(`metrics.missing_time_fraction`) o menos del 80 % de las últimas 24 h con las bolsas de
liquidaciones conectadas (`metrics.coverage`, media de las tres; `coverage_bars` es la cifra vieja,
solo informativa). Antes contaban velas tocadas y 4 h salía degradado casi siempre
(`PLAN/notas/T228_veto_4h.md`). Si ahora salen degradados, es un corte real de horas: mirar el
equipo de la captura (red, reinicios, `micro_hft/gaps`) y el recolector de liquidaciones (§19).
`metrics.degraded_rule`/`coverage_rule` = `velas` dice que el snapshot llegó sin los tramos de hueco
(`MarketSnapshot.data_gaps`) y decidió la regla vieja.

## 8. Copia diaria fallida o incompleta
Alerta `copia_seguridad` con el error (disco lleno, ruta inexistente, permisos). Corregir y esperar
el reintento automático (cada hora) o forzar `python -m eim.data.backup create`. La operación no
se detiene por esto.
**«Copia de seguridad incompleta»:** la copia se hizo, pero una base quedó *ausente* con el motivo
del aviso; casi siempre `leaders.duckdb` con el servicio de líderes colgado (no entregó la
instantánea) → §10, y luego `python -m eim.data.backup create` (salida 0 = completa). La retención
nunca borra la última copia completa por culpa de las incompletas.
**La copia no termina, o la API va a tirones mientras copia** (2026-12-11): mira en este orden
(1) el tamaño de las bases en `backups/eim_*/manifest.json` de varios días: si crecen decenas de MB al
día, qué tabla es (`dbs.<base>.tables`); (2) si hay otra copia a la vez (`backups/pre-import_*` a medio
escribir); (3) la carga del disco: la API hereda de la tarea programada E/S baja, y con otro programa
usando D: lee ≈ 10 veces más despacio (medido: 1,5 MB/s frente a 12–23). Cada reinicio tira la copia
en curso (`.eim_….partial`) y la siguiente empieza de cero.

## 9. Sospecha de clave comprometida (testnet)
Revocar la clave en la testnet, crear otra (solo futuros, sin retiro, con restricción de IP),
actualizar las variables de entorno y reiniciar. Las claves nunca están en el repo ni en las copias.

## 10. Servicio de líderes (copy trading) detenido o en bucle
Solo lectura de datos públicos de Hyperliquid: no hay órdenes ni dinero en juego, pero cada
minuto sin captura retrasa la aprobación de líderes (los días adelante solo cuentan con captura).
1. ¿Corre? `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? CommandLine -match 'eim\.leaders'`
   → debe haber un `supervise` y un `run`. Latido: `data/leaders/heartbeat.json` (`last_heartbeat`
   de hace < 1 min salvo en el arranque; `state` `arrancando` → `capturando`). Tablero más reciente:
   `data/leaders/board_*.json` (cada 5 min).
2. **Nada corriendo:** `powershell -ExecutionPolicy Bypass -File v2\scripts\servicio_continuo.ps1 -ConWeb`.
   Si responde «Servicio de líderes NO lanzado: …»: sin líderes en seguimiento (`watch 0x…`) o
   `data/leaders.duckdb` en uso por otro proceso (un `list`/`score` o un `run` a mano: ciérralo).
3. **Solo hay `run` (sin `supervise`):** captura huérfana o lanzada a mano; funciona pero nadie la
   relanza. Detén ambos (comando en `docs/OPERACION.md` §6) y vuelve a lanzar el script.
4. **Bucle de reinicios** (`proceso_reiniciado` repetido en `data/leaders/logs/op-AAAA-MM-DD.jsonl`):
   el motivo está en `reason` (código de salida o «latido detenido»). Detén el servicio y lánzalo
   en primer plano para ver el error: `python -m eim.leaders run --minutes 5`. Salida de consola del
   servicio: `data/operation/logs/lideres.err.log`. Causas típicas: sin red o Hyperliquid caído
   (la captura reintenta sola sin morir), disco lleno, base dañada. Con «latido detenido» mira
   también la memoria del `run` (`Get-Process -Id <pid>`): por encima de ~2 GB es que corre un
   código anterior a la evaluación incremental (2026-10-29, `docs/OPERACION.md` §6) y basta con
   relanzarlo con el código nuevo. Si `lideres.err.log` trae `compartir (leaders): OutOfMemoryException`
   o el último latido es de justo antes de una carpeta `backups/pre-import_…-leaders`, es la unión de
   la experiencia compartida con un código anterior al 2026-12-11 (§3.1 de `docs/OPERACION.md`): basta
   con relanzarlo con el nuevo. Para cortarla mientras tanto, `EIM_SHARE_AUTO=0` (apaga también la de
   la API).
5. **Base dañada:** restaurar `leaders.duckdb` de la última copia que la tenga (§5; la copia
   diaria la pide al servicio). Solo si ninguna copia la tiene: renombrar `data/leaders.duckdb` y
   volver a registrar los líderes (`add 0x… --watch`), que reinicia la cuenta de días adelante.
6. **Tras el arreglo:** el tablero se renueva en ≤ 5 min y `smart_money` vuelve a tener datos. Si
   el apagado fue largo, ver en `docs/OPERACION.md` §6 qué huecos quedan (tope de 10 000
   ejecuciones y de 24 h por líder al volver).

## 11. Copia simulada en pausa o con kill-switch (T42)
Simulación con saldo virtual: no hay dinero en juego. La pausa existe para que una diferencia
entre la copia y el líder **nunca se «arregle» operando a ciegas**.
1. Ver qué pasó: `python -m eim.leaders copy-status` y la pestaña «Líderes» → «Copia simulada»
   (motivo de la pausa, última reconciliación y bitácora). Aviso de Windows «Copia … en pausa» y
   registro en `data/leaders/logs/op-AAAA-MM-DD.jsonl` (`kind: copia`).
2. **Pausa por divergencia no explicada**: el líder tiene una posición que la copia no vio como
   señal (hueco del WS o resincronización de T40) o la subcuenta difiere del objetivo sin motivo.
   Comparar con `data/leaders/logs` y `leader_gaps`; si la causa es un hueco del flujo, reanudar.
3. **Kill-switch de la subcuenta** (caída ≥ 25 %): ya cerró todo; es propio de la subcuenta y no
   toca el kill-switch global de la operación en papel (T31).
4. Tras un reinicio del servicio (o una caída) la subcuenta se restaura de la base y relee las
   ejecuciones posteriores a su último guardado; un hueco de captura > 5 min (equipo apagado)
   se resincroniza solo con la foto real, con motivo en la bitácora (no pausa).
5. Reanudar (solo a mano): `python -m eim.leaders copy-resume 0x…` (o `--all`). El servicio lo
   aplica en ≤ 1 min; con la siguiente foto adopta la posición real del líder: cierra lo que el
   líder ya no tiene y **no** abre lo que abrió sin que lo viéramos (lo marca «apertura no vista»).

## 12. Arbitraje en testnet: pata descubierta o kill-switch (T45)
Solo testnet. Una posición de arbitraje tiene dos patas (spot largo + futuro corto) que deben
sumar cero; el ejecutor nunca deja una pata huérfana a propósito.
1. Ver el estado: `GET $API/v2/arbitrage/execution` (posiciones, último ciclo, reconciliación,
   bitácora) o `data/arb_exec/journal_AAAA-MM-DD.jsonl`; el libro está en `data/arb_exec/state.json`.
2. **DESCUBIERTA**: una orden quedó sin respuesta (red) o la segunda pata no llenó en un cierre
   urgente. La reconciliación de cada ciclo consulta las órdenes por su id (`eia-…`), aplica lo
   llenado y recorta la pata que sobra. Si persiste: comprobar conexión y claves; forzar con
   `curl -X POST -H "X-EIM-Confirm: arb-cycle" "$API/v2/arbitrage/execution/cycle"`.
3. **Kill-switch por pata incompleta** (`regla:pata`): al deshacer una pata la pérdida superó el
   tope de la decisión (50 pb del nocional, `risk_arb_v1`). Con el kill-switch activo cada ciclo
   cierra todos los arbitrajes (ambas patas). Revisar el libro de la testnet y la bitácora antes
   de desactivarlo a mano (§1). El kill-switch es el mismo del carril direccional.
4. Cerrar a mano: `POST $API/v2/arbitrage/execution/close?key=eia-…` (`X-EIM-Confirm: arb-close`)
   o todo con `/flatten` (`X-EIM-Confirm: arb-flatten`).
5. Con `EIM_ARB_EXECUTION` apagado y posiciones vivas en `state.json`, la reconciliación T30 sigue
   respetando sus futuros (no los cierra como «posición desconocida»), pero nadie las gestiona:
   volver a encenderlo o cerrarlas.

## 13. Un bot del escuadrón se cuelga, falla o cambia de versión (T60)
Síntoma: en «Escuadrón» el bot sale `cuarentena`, con señal `degraded` o con el aviso «versión cambió»; alerta `bots.<bot>` o latido `bots.service` en `degraded` en la pestaña «Operación».
Solo entra en cuarentena un bot que **vota** (hoy ninguno: ver `GET $API/v2/bots/scorecard`); uno que solo informa y falla deja la señal `degraded` y la alerta, nada más.
1. Mirar el motivo: `GET $API/v2/bots` (`reasons`, `evidence`, `quarantine`) y, desde `v2/`, `python -m eim.bots.quarantine list` (o `data/bots/quarantine.jsonl`). Un bot que se cuelga (modo B) lo mata el tiempo límite del ejecutor y solo deja una señal `degraded`: el resto del ciclo sigue.
2. Un bot en cuarentena no vota (la síntesis queda como si estuviera en `informa`). No hay que hacer nada urgente: el riesgo y la ejecución no dependen de él.
3. Versión cambiada (SHA de la ficha o parámetros): su puntuación anterior ya no vale. Volver a puntuar (`python -m eim.bots.scorecard_cli`, `docs/BOTS.md` §Cambiar de versión); mientras tanto vota solo si la nueva medición lo permite.
4. Reactivar a mano, solo tras entender la causa (desde `v2/`, **con la API en marcha**; no hay botón):
   ```bash
   python -m eim.bots.quarantine release <bot_id>@<estrategia> --by <tu nombre>
   ```
   La API relee `data/bots/quarantine.json` en el siguiente cierre de vela del escuadrón o en la siguiente consulta a `GET $API/v2/bots`, y la política recupera el voto sin reiniciar (antes de T119 había que reiniciar la API y un disparo posterior deshacía la reactivación). Comprueba: `GET $API/v2/bots` → `quarantine` sin el bot; la bitácora `quarantine.jsonl` guarda el `release` con quién lo hizo.
   Camino comprobado en T119 con el adaptador real de Hummingbot (`bollinger_v1`) y una caída del ejecutor simulada: voto perdido al instante, `list`, `release` desde otro proceso y voto recuperado en el ciclo siguiente (`tests/bots/test_t119_quarantine.py`).

## 14. Protección del bróker simulado recuperada o inconsistente (T110)
El diario `paper_protection` (en `data/paper.duckdb`, solo adición) guarda el escalón y el SL vigente
de cada operación abierta con escalera; al recalcular la vista el SL nunca queda por debajo de lo
guardado. Todo es SIMULADO.
- **«Protección recuperada del diario» (aviso):** el recálculo daba un SL menor (velas de 1 min que
  faltan, parámetros cambiados…) y se adoptó el guardado. No hay que hacer nada; si se repite tras
  cada arranque, revisar qué cambió en los datos o en `params.py`.
- **«Protección por delante de lo guardado» (info, al arrancar):** el precio siguió mientras la API
  estaba parada; se adoptó el recálculo (el mayor) y se registraron los cambios que faltaban.
- **«Protección en estado inconsistente» (crítica):** la instantánea falta o está corrupta, no cuadra
  con la operación recalculada, el recálculo la cerraría antes de lo que se vio en vivo o ya no la
  encuentra. Esa operación **no se cierra sola ni mueve su stop por lo guardado** hasta resolverla:
  ```bash
  python -m eim.paper proteccion lista --estado inconsistente      # motivo en «note»
  python -m eim.paper proteccion historial "<op_id>"                # todas sus filas
  python -m eim.paper proteccion reconciliar "<op_id>" --decision recalculo --nota "por qué"
  ```
  `recalculo` deja mandar al recálculo (la próxima pasada reanuda el diario desde él; única vía que
  puede dejar atrás un SL guardado, y queda anotada); `descartar` deja de seguirla (p. ej. la idea ya
  no existe). Con la API en marcha la CLI va por ella (`POST /v2/paper/protection/resolve`); si no,
  escribe la base directamente.
- **«Diario de protección sin verificar» (crítica):** no se pudo leer el diario; la vista se calcula
  sin suelo y marcada `protection.verified = false` en `GET $API/v2/paper`. Ver §5 si la base está dañada.

## 15. Carril HFT: bloqueo, cancelar todo, divergencia o 418 (T83)
Solo SIMULADO o TESTNET (`hft_risk_v1`); el servicio en vivo llega en T85. Cada orden del carril
lleva su `HftDecision` sellada (vigente 1 s) de `risk.hft_engine`; cancelar no la necesita. Los
hechos quedan en `HftLane.events` y en el Observatorio (componente `execution.hft`).
1. **Bloqueo + «cancelar todo» (se resuelve solo):** la vigilancia (`HftLane.tick`, con su propio
   temporizador) cancela del lado cliente todas las órdenes `eih-` vivas y veta toda orden que no
   reduzca mientras dure la causa. El detalle dice cuál:
   - `datos`: el libro tiene más de 1 s (WebSocket de mercado cortado o Binance retiene mensajes,
     como el silencio de 6–8 s visto en T78). Mirar `data/micro_hft/heartbeat.json`.
   - `libro`: hueco de secuencia (`pu`) o divergencia con el snapshot REST: espera a que el libro
     se resincronice (lo rehace el recolector, T78).
   - `reloj`: desvío local − Binance > 500 ms o sin medir. Sincronizar la hora de Windows
     (`w32tm /resync`) y comprobar el desfase en el banco (`scripts/hft_latency.py`).
   - `flujo de usuario`: la conexión del `listenKey` se cortó; los fills de ese tramo no llegan
     por evento. Al reconectar, la reconciliación los recupera consultando cada orden por su id.
   - `hombre muerto`: la estrategia dejó de latir > 3 s (proceso colgado o bucle bloqueado).
     En testnet, además, `countdownCancelAll` (15 s) deja de renovarse y Binance cancela todas
     las órdenes del símbolo aunque este proceso haya muerto.
   El aviso «desbloqueo» marca la vuelta a la normalidad; no hay que reactivar nada.
2. **Divergencia (kill-switch global y del carril, `regla:hft_reconciliacion`):** la posición
   del carril no cuadra con la del exchange tras releer todas sus órdenes. Con el kill-switch el
   carril cancela todo y cierra su inventario a mercado (reduce-only, con decisión). Antes de
   desactivar (§1, y el del carril a mano): contrastar con la web de la testnet y revisar si
   otro carril operó el mismo símbolo en la misma cuenta (su posición debe ir en `external`).
3. **Sin respuesta del exchange ≥ 30 s:** misma regla y mismo cierre ordenado.
4. **429 (límite de tasa):** el cliente deja de enviar hasta `Retry-After` (o 1 s) y el riesgo
   veta «límite del exchange»; reanuda solo. Si se repite, las tasas propias (1/3 de 300/10 s y
   1200/min) están mal o hay otro proceso usando la misma cuenta o IP.
5. **418 (IP bloqueada, 2 min–3 días):** kill-switch del carril (`regla:hft_418`), que solo se
   apaga a mano y después de que venza el bloqueo. No reiniciar en bucle: cada petición alarga
   el bloqueo. Las órdenes vivas las cancela `countdownCancelAll` (testnet) al no renovarse.
6. **Rechazos** (`HftExecutor.rejections`): `-5022` post-only que habría cruzado (el libro se
   movió en vuelo: normal, sin reintento), `-4164` nocional mínimo, `-2022` reduce-only sin
   posición. Muchos `-5022` seguidos = la estrategia cotiza demasiado cerca del otro lado.
7. **Cuenta compartida:** `countdownCancelAll` cancela TODAS las órdenes del símbolo, también
   las de otro carril. Usar una cuenta (o subcuenta) de testnet propia para el carril HFT, o
   poner `exchange_countdown_ms = 0` en una versión nueva de la configuración.

## 16. La API sin puerto (T140)
**Síntoma:** la interfaz dice «SIN CONEXIÓN» y las CLI que piden por HTTP fallan, pero el proceso
vive y el latido sigue al día. El ciclo de operación y el bróker siguen trabajando dentro del
proceso; se pierde la interfaz y todo lo que entra por HTTP. El 2026-11-06 duró casi 12 h sin que
nada avisara (`PLAN/notas/T140_api_sin_puerto.md`).

**Confirmarlo:**
```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen     # vacío: nadie escucha
python -m eim.continuity check --offline               # «la API NO escucha en 127.0.0.1:8000»
```
Si fue un cierre del socket, `data/operation/logs/vigilante.err*.log` tiene `Accept failed on a
socket`, ya con su hora. Esos registros se conservan entre arranques (los 10 últimos de cada uno).

**Qué pasa solo:** el vigilante mira cada 15 s la tabla de puertos del sistema. Con 2 min seguidos
sin escuchar reinicia la API con el motivo `puerto sin escuchar`, y deja `proceso_reiniciado` y un
aviso crítico. Si tras lanzarla el puerto no llega a abrirse, espera 20 min, porque un arranque con
el equipo cargado llegó a tardar 7. Un bucle bloqueado no cuenta: el puerto sigue en escucha, y de
eso se ocupa el latido (§6).

**Reiniciar solo la API a mano** (la captura, los líderes y la interfaz no se tocan). Pedir permiso
antes: ahí vive la corrida de T31.
```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -match '-m\s+uvicorn\s+eim\.api\.main' } |
  Select-Object ProcessId, ParentProcessId
Stop-Process -Id <pid de la hija> -Force
```
Salen dos filas: la hija es la que tiene por `ParentProcessId` el `ProcessId` de la otra. El
vigilante la relanza en segundos. `GET /v2/paper` da 503 hasta que calcula su primera vista.

**La mesa va lenta y `/v2/snapshot` tarda minutos (T206).** Desde el 2026-11-26 los agregados de
microestructura de las velas **ya cerradas** se guardan en `data/micro_cache/` (un JSON por
símbolo, marco y día) y no se recalculan: la ventana de 500 velas de 1 h dejó de releer 1,6
millones de fotos del libro en cada carga. Si se sospecha de la caché: `EIM_MICRO_CACHE=0`
recalcula todo sin tocarla, y **borrar la carpeta es seguro** (se rehace sola leyendo los Parquet).
Una vela se guarda 10 min después de cerrar y se recalcula sola si aparecen huecos que la toquen.

**Reiniciar el vigilante y la API** (hace falta para que entre un cambio del propio vigilante o de
la línea de órdenes de la API). Solo para esos dos, y luego lanza lo que falte sin duplicar nada:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\detener_servicio.ps1 -SoloCon "--port 8000"
powershell -ExecutionPolicy Bypass -File scripts\servicio_continuo.ps1 -ConWeb
```
Desde una sesión de Claude: relanzar con `Start-ScheduledTask "EIM - servicio continuo (broker simulado)"`, porque lo lanzado desde su terminal puede morir al acabar la llamada; y parar desde un archivo `.ps1`, porque `detener_servicio.ps1` también mira los `powershell.exe` y no debe encontrar sus patrones en la línea de órdenes de quien lo llama.

**La causa y la reproducción:** en Windows, `ProactorEventLoop` cierra el socket de escucha para
siempre cuando falla un `accept` (`WinError 64`), y basta con que un cliente corte con RST mientras
el bucle está ocupado. Por eso la API corre con `SelectorEventLoop` desde T140
(`eim/operation/event_loop.py`). `python -m eim.operation.accept_check` compara los dos bucles en un
puerto efímero, sin tocar los servicios. Para volver al bucle anterior basta con quitar `--loop` de
`api_cmd` (`eim/operation/__main__.py`) y reiniciar vigilante y API; la vigilancia del puerto sigue
funcionando igual.

## 17. Leer la aceptación de T78 y desplegar sin perder la corrida (T147)

**Leer el veredicto** (solo lectura; no audita, no compacta y no toca la captura):

```
python -m eim.data.collectors.hft_ops --root data --window
```

Da la mejor ventana (`best`, la que decide), la que sigue viva (`current`, con `remaining_h`) y el
reparto de las horas incompletas entre `nuestra`, `ajena`, `mantenimiento` y `sin causa`. T78 se
cumple con ≥ 72 h contiguas, ≥ 99 % de horas completas, 0 huecos sin detectar y ≥ 99 % de top-10.
`--streak` sigue dando la racha de horas seguidas de T126, ya solo como lectura informativa: una
hora al 98,x % la mandaba a cero. Las dos lecturas van también en
`data/micro_hft/qc/symbol=BTCUSDT/summary.json` (`t78_window` y `t78_streak`).

**Antes de un despliegue que reinicie la captura**, declarar sus horas: no cuentan ni cortan la
ventana, así que desplegar deja de costar la corrida.

```
python -m eim.data.collectors.hft_ops --root data --maintenance 2026-11-10T03 2026-11-10T03 --nota "despliegue de T123 y T124"
```

Las horas van en UTC y ambas se incluyen; declarar el mismo tramo dos veces no lo duplica. Queda en
`data/micro_hft/qc/symbol=BTCUSDT/maintenance.json`, que no es un JSON de QC: nada se recalifica ni
se borra, solo se dice que esas horas eran conocidas. Declarar un tramo que ya pasó vale, pero deja
rastro de cuándo se declaró (`at`): hacerlo después de un corte imprevisto para salvar una ventana
es falsearla.

**Si el vigilante aún corre con código viejo**, sus JSON salen en la versión anterior y el veredicto
se queda corto. Recalificar es seguro (conserva el veredicto anterior en `requalified`) y no
necesita los crudos:

```
python -m eim.data.collectors.hft_ops --root data --requalify 2026-10-28T23 --apply
```

Sin `--apply` solo dice qué cambiaría. Al reiniciar el vigilante deja de hacer falta.

## 18. Apagón del conjunto: el vigilante, cómo se lee y de quién es la hora (T148)

El 2026-11-09 los cinco servicios estuvieron parados **5 h 26 min** sin que nada los levantara, y el
2026-11-10 a las 00:33:49 UTC volvió a pasar (esa vez el parche provisional los levantó en ~5 min).
Ninguno de los dos tiene causa atribuible (`PLAN/notas/T148_apagon_2026-11-09.md`). Los vigilantes
de siempre solo relanzan a sus hijos; si mueren ellos, solo queda este.

**Qué hace.** La tarea programada `EIM - vigilante del conjunto` corre cada **5 min**
`v2\scripts\vigilante_conjunto.ps1` → `python -m eim.operation.fleet_watch check`. Mira los cinco
latidos (`operation/`, `paper/`, `leaders/`, `micro_hft/heartbeat.json` y la última muestra de
`data/usage/`) y, si alguno lleva **10 min** sin señal, corre `servicio_continuo.ps1` **sin
`-ConWeb`** (solo los servicios de datos; decisión del usuario).

**La interfaz, desde T206 (2026-11-26).** Aparte de los cinco, mira si alguien escucha en **5173**; si no,
tras los mismos 10 min corre el guion **con** `-ConWeb`, con su propia cuenta de intentos (0, 5, 15 y
60 min) para no gastar los de la captura ni los del bróker. Motivo: el 2026-11-25 Vite murió a las
16:27 UTC arrastrado por un cuelgue de la API y **nadie la levantó en siete horas**; los cinco estaban
vivos y cada pasada decía «ok», así que el icono del escritorio no abría nada y para quien usa el EIM
estaba caído. Se deja fuera otra vez con `EIM_FLEET_WEB=0`. Sus avisos y sus líneas del registro van
aparte (`interfaz_levantar`, `interfaz_recuperada`, `interfaz_rendirse`).
**Escuchar no basta (2026-12-18).** Ese día el disco D: falló, esbuild cayó (`0xC0000006`) y Vite
siguió escuchando sin él: la mesa daba «The service is no longer running» (error 500) y cada pasada
decía «ok». Ahora, con el puerto abierto, el vigilante pregunta a `http://127.0.0.1:5173/__eim/salud`
(lo sirve `eim/web/vite.config.ts` con una transformación mínima de esbuild): un **503 con
`"eim_web": "rota"`** cuenta como caída, con la misma espera de 10 min, y el aviso y el registro
dicen `motivo: esbuild caído`. `servicio_continuo.ps1 -ConWeb` ve lo mismo, para **solo el dueño del
5173** (y solo si es el Vite del EIM), aparta su `web.err.log` con la traza y relanza. Un Vite sin
ese punto (contesta la página) o que no contesta a tiempo no se toca. A mano:
`Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5173/__eim/salud`.
Si el arranque falla: hasta **4
intentos** con espera creciente (0, 5, 15 y 30 min) y, agotados, aviso crítico y **6 h** sin volver a
probar: un arranque roto no se arregla repitiéndolo. Avisa (registro de operación + notificación
de Windows) al levantar, al fallar, al rendirse y al volver.

**Instalarlo** (desde la carpeta principal, en `main`; retira el parche provisional
`EIM - vigilante del conjunto (T148)` si sigue registrado):

```
powershell -ExecutionPolicy Bypass -File v2\scripts\instalar_inicio_automatico.ps1 -Vigilante
```

**Comprobar que está instalado y vivo:**

```
powershell -Command "Get-ScheduledTaskInfo -TaskName 'EIM - vigilante del conjunto'"
python -m eim.operation.fleet_watch status --data-dir data
```

`LastRunTime` de hace menos de 5 min y `LastTaskResult` 0 = vivo y todo en pie (1 = sigue caído y
hay que mirarlo; 267009 = la pasada estaba corriendo). `status` da la edad de cada latido y el
estado entre pasadas (`data/operation/fleet_watch.json`: intentos, desde cuándo está caído, si se
rindió). Cada pasada deja una línea en `data/operation/logs/fleet_watch.out.log`, y cada
intervención un evento `conjunto_levantar` / `conjunto_recuperado` / `conjunto_rendirse` en
`op-*.jsonl`. Probarlo sin levantar nada: `vigilante_conjunto.ps1 -DryRun`.

**Si se rindió** (aviso «El EIM sigue caído y hay que mirarlo a mano»): leer `detail` en el último
`conjunto_levantar` (las últimas líneas de `servicio_continuo.ps1`), arreglar y arrancar a mano con
`servicio_continuo.ps1`; la siguiente pasada ve los latidos, avisa «Resuelta» y olvida los intentos.
Quitar la tarea: el mismo instalador con `-Vigilante -Quitar`. Para parar el EIM a propósito más
de 10 min, quitarla antes o el vigilante lo volverá a levantar (`detener_servicio.ps1` no la toca).

**Leer un apagón en `usage incidents`.** El registro de consumo muere con los demás, así que un
apagón se declara por su **ausencia**: un hueco de ≥ 240 s entre muestras sale como
`apagon_registro`, con `dur_s` y `edges.last_before` / `edges.first_after` (cómo estaba el equipo
justo antes y justo después; `first_after` a null = sigue callado). `usage summary` da por día
`coverage` (fracción del día realmente medida), `blind_s` y la lista `gaps`: un día con
`coverage` 0,77 no está medido entero.

```
python -m eim.operation.usage incidents --days 2 --data-dir data
python -m eim.operation.usage summary --days 2 --data-dir data
```

**De quién es la hora.** Una hora de captura incompleta es **nuestra**, aunque sus últimas marcas
digan `silencio`, si tiene **≥ 120 s perdidos que ningún tramo marcado explica** (el proceso murió y
nadie anotó nada), si cae en un hueco del registro de consumo o si no tiene JSON de QC. Lo lee
`hft_ops --window` (`attribution`, y `motivo` en cada hora incompleta de la ventana).

**Las horas de un apagón NO se declaran como mantenimiento** (§17). El mantenimiento es para cortes
previstos y decididos antes; declarar uno imprevisto a posteriori es falsear la ventana de T78.

### 18.1 Bloqueado no es muerto: red caída, servicio dentro de otro e intento sin efecto (T173)

El 2026-11-10 de 20:07:55 a 23:46:33 UTC este equipo se quedó sin DNS: el bróker simulado dejó de
latir, el vigilante gastó sus 4 intentos con `rc=0` sin efecto y se rindió. Desde T173 cada pasada
mira, **antes** de relanzar, si relanzar puede servir (`eim/operation/fleet_cause.py`):

| Acción en el registro | Qué vio | Qué hace |
|---|---|---|
| `conjunto_sin_red` | `datos_fallidos` con `red: …` en los últimos 15 min, o la alerta `desconexion:<símbolo>` abierta con la API viva | **No relanza ni gasta intento**; avisa una vez («El EIM está sin red, no caído») y sigue contando la caída. Al volver la red da **una pasada de gracia** (`esperar`) y, si el latido sigue parado, relanza |
| `conjunto_dentro_de_otro` | Falta el bróker simulado y la API late | **No relanza**: el bróker vive dentro de la API y `servicio_continuo.ps1` no puede levantarlo. Aviso **crítico** una vez: hay que reiniciar la API a mano (§16), con permiso, porque ahí vive la corrida de T31 |
| `sin_efecto: true` en `conjunto_levantar` | El arranque anterior no movió el latido de los que faltaban | Lo dice en el aviso («ese intento no contó»); `rc=0` del guion no prueba que arrancara |
| `conjunto_late_sin_producir` | La captura HFT late pero la última hora cerrada tiene `runs: 0` o libro útil < 50 % | Aviso una vez por hora («La captura HFT late pero no captura»); no relanza a quien ya late |

Ver lo mismo sin tocar nada: `python -m eim.operation.fleet_watch why --data-dir data`. Una alerta
de desconexión que quedó abierta al morir la API **no** frena el arranque: solo cuenta mientras la
API, que es quien la cerraría, sigue viva. Los avisos de espera no se repiten cada 5 min: el registro
dice cada estado una vez y vuelve a hablar cuando cambia.

**Cómo se lee un corte de red en el registro de operación:** ráfagas de `datos_fallidos` cuyo
`error` lleva el marcador `red: ` de los proveedores (el 2026-11-10, `getaddrinfo failed`), una alerta crítica
`desconexion:BTCUSDT` unos 4 min después y su «Resuelta» al volver. Si solo hay alertas de
desconexión **sin** `datos_fallidos` de red, el que se calló fue el exchange, no nuestra red.

**De quién es la hora (T78).** Las horas con ≥ 120 s de corte de la red **de este equipo** son
**nuestras** aunque el recolector las marcara `desconexion` (◆ decidida el 2026-11-11), con motivo
`red_local` en `hft_ops --window`. Reatribuidas el 2026-11-16 las 393 horas auditadas
(2026-10-28T23 → 2026-11-16T06): 74/23 → **76 nuestras / 21 ajenas** (+1 mantenimiento); cambian
2026-11-04T03 y 2026-11-06T07 (cortes de DNS de 2 y 3 min), y las 20–23 del 2026-11-10 siguen
nuestras, ahora por su motivo.

## 19. Esferas «sin datos», estado de los recolectores y de dónde corre cada servicio (T120)

**Estados de un recolector.** Una sola tabla (`eim/data/collectors/health.py::LABELS`): la usan el
vigilante (avisos y registro), `GET $API/v2/micro/status` (campos `state`, `label`, `reason`,
`age_s` = segundos desde el último latido) y la esfera, que muestra la etiqueta del recolector por
encima de lo que diga el agente. Un test comprueba que esta tabla y la del código coinciden.

| `state` | Etiqueta | Qué pasa | Qué hacer |
|---|---|---|---|
| `unidad_ausente` | unidad de datos ausente | La unidad donde vive la carpeta de datos no está (disco externo desconectado). El vigilante detiene el recolector, registra `en_pausa` una vez y espera. | Reconectar la unidad. Al volver se registra `reanudado` y la captura sigue sola, sin contar reinicios. |
| `apagado` | recolector apagado | Sin latido o latido de más de 120 s. | `servicio_continuo.ps1` (no duplica). Si sigue, §6. |
| `sin_flujo` | sin datos recientes | El proceso vive, pero no llegan mensajes de mercado hace más de 300 s (red, o WebSocket que conecta y no entrega). | Revisar la red; el recolector reconecta solo. §3. |
| `disco_bajo` | disco bajo | Menos de 5 GB libres en la unidad de datos. | Liberar espacio; la profundidad cruda se poda a 30 días. |
| `capturando` | capturando | Todo en orden. La esfera muestra entonces lo que diga el agente. | — |

Lo que dice el **agente**, no el recolector: «acumulando n/24» (aún no hay velas suficientes: horas
según el marco) y «degradado por huecos» (velas con huecos de secuencia por encima del umbral).

**Motivos de las demás esferas** (`web/src/no_data_label.ts`; el detalle completo, al pulsar la esfera):

| Etiqueta | Agente | Qué significa |
|---|---|---|
| sin motor de contexto | `context` | En este equipo no hay motor: ni Ollama (`EIM_CONTEXT_LLM=local`, que pone `servicio_continuo.ps1` si encuentra `ollama.exe`) ni `ANTHROPIC_API_KEY`. No es falta de noticias. |
| motor calculando | `context` | El modelo local está haciendo su primer análisis (minutos en CPU). |
| motor de contexto caído | `context` | El motor configurado no responde (Ollama apagado, modelo sin descargar) o devolvió una salida ilegible. |
| sin catalizadores con fuente | `context` (degradado) | El motor respondió, pero ningún titular sostiene un catalizador citable. El motor está bien. |
| sin líderes aprobados | `smart_money` | Ningún líder supera el scorecard de T41 (motivos en la pestaña «Líderes»). |
| historia corta (n/m meses) | `seasonality` | El marco no tiene cierres mensuales suficientes (en 1 h la historia guardada es de semanas). |
| sin open interest | `derivatives` | No hay serie de OI para el marco. En 4 h se usa la de 1 h muestreada en sus fronteras; en 15 m no hay. |
| (primera frase del motivo) | cualquiera | Si un motivo no tiene etiqueta propia, se muestra su primera frase: nunca «sin datos» a secas. |

**De dónde corre cada servicio.** Cada latido lleva `checkout` (la carpeta `v2/` del código que
corre) y `proc_started_at`. `GET $API/v2/health` los lista en `components` (vivo, segundos desde el
latido, PID, desde cuándo, checkout) junto con el `checkout` de la propia API. A mano:

```
python -m eim.operation.components --data-dir data --expect <carpeta v2 que debe mandar>
```

`servicio_continuo.ps1` lo corre al final: adopta lo que ya corre desde su carpeta y, si algo corre
desde otra (un worktree), lo dice con `AVISO: … corre desde …` y no lanza un duplicado encima. Para
que lo adopte: `detener_servicio.ps1 -Todo` y relanzar. «checkout sin declarar» = el servicio corre
con código anterior a T120; se ve tras relanzarlo.

**Diagnóstico repetible** de una esfera (skill `eim-diagnose-agent`): desde `v2/`,
`python -m eim.analytics.why_no_data --symbol BTCUSDT --tf 1h` lista cada agente con su estado, su
etiqueta y su motivo completo, más el estado de los recolectores y de los componentes.

## 20. Escáner multiactivo: salud, avisos y despliegue gradual (T102)

Síntoma: aviso «Cripto: sin datos / con datos obsoletos», «Escáner global: …» o «Fuente binance-futures: …», o la pestaña «Escáner» con la salud en rojo o candidatas «en sombra».

1. **Mirar la salud:** desde `v2/`, `python -m eim.scanner health` (una línea; `--json` para todo). Código 3 = sin datos u obsoleto; 4 = error.
2. **¿Corrió la tarea diaria?** `data/operation/logs/escaner_diario.log`: cada noche deja «bien: …» o «FALLO: …». Si no hay línea de anoche, el equipo estaba apagado o la tarea no está instalada: `powershell -ExecutionPolicy Bypass -File v2\scripts\escaner_diario.ps1` la corre a mano (`-Instalar` la registra; solo en la laptop).
3. **Obsoleto** (vista de más de 72 h): correr la pasada a mano (paso 2). **Sin datos** en cripto con vista fresca: el catálogo o las velas no se pusieron al día; `python -m eim.scanner sync --discover` y otra pasada.
4. **Trabajos fallidos o sin ranking:** el detalle está en `python -m eim.scanner status` y en el observatorio (servicio del escáner). Un fallo del ranking no tumba la pasada: la vista lo dice.
5. **Candidatas en sombra:** su clase o sus agentes principales se desactivaron solos tras dos revisiones malas (motivo en `data/scanner/rollout.json` y en el panel). No hay que hacer nada: vuelven solas tras dos revisiones sanas, en «alerta». El cálculo no se detiene (pre-registro de T95).
6. **El aviso no se resuelve aunque todo está bien:** las condiciones activas viven en `data/scanner/health.json` (`alerts_active`); la siguiente revisión sana emite el «Resuelta». Borrar el archivo solo hace que la próxima revisión vuelva a avisar de lo que siga mal.

Nada de esto toca T31, el bróker simulado ni la API: el escáner solo lee datos.

## 21. Pestañas negras de PowerShell que se abren solas (2026-12-09)

Con Windows Terminal como consola predeterminada (Windows 11), una tarea programada que lanza `powershell.exe -WindowStyle Hidden` abre una pestaña negra que no se oculta: el `-WindowStyle Hidden` llega cuando Terminal ya tiene la ventana. Pasaba con el vigilante (cada 5 min), los colectores de Deribit (cada hora) y las demás tareas «EIM - …».

- **Arreglo:** las tareas se lanzan con `wscript.exe //B //Nologo v2\scripts\eim_oculto.vbs /esperar "<script>.ps1" …`. wscript no tiene consola y crea el PowerShell ya oculto; con `/esperar` el Programador de tareas sigue viendo duración, resultado, «no iniciar otra instancia» y límite de tiempo. Los instaladores ya registran así las tareas nuevas.
- **Tareas ya registradas:** `powershell -ExecutionPolicy Bypass -File v2\scripts\ocultar_ventanas_tareas.ps1` (con `-Simular` para ver antes qué cambiaría). Solo cambia la acción; disparadores, ajustes y usuario se quedan. Corrige además rutas que apunten a una ubicación vieja de la carpeta. Registro en `data/operation/logs/ocultar_ventanas.log`. Hay que correrlo una vez en cada equipo.
- **Ventanas que se abren y se cierran en un instante (segunda causa):** un proceso sin consola (`pythonw`, como la pasada del orquestador que lanza el icono cada 5 min, o uno lanzado con `DETACHED_PROCESS`) que lanza `git`, `python` o `powershell` le hace abrir a cada uno su propia ventana. Todo el código que lanza procesos usa `eim/operation/nowindow.py` (`creationflags=no_window_flags()`): `CREATE_NO_WINDOW` cuando el proceso no tiene consola y 0 cuando la tiene, así que en una terminal se sigue viendo la salida. Todo lanzamiento nuevo de procesos debe usarlo y, si no captura la salida del hijo, pasarle `stdout=sys.__stdout__`: con `CREATE_NO_WINDOW` y sin eso, lo que el hijo imprime se pierde (le pasó a `priority run`).
- **No cerrar la pestaña si aparece:** cerrarla mata la pasada en curso de esa tarea (vigilante, colector…). Si sigue saliendo alguna después del arreglo, mira en el Programador de tareas cuál conserva `powershell.exe` como programa.

## 22. La API muere en bucle con código 3221226505 (2026-12-10)
`3221226505` es `0xC0000409`: un aborto nativo. No deja traza de Python ni lo ve `faulthandler`; el
módulo culpable sale en el Visor de eventos (Aplicación, «Application Error»). Si es
`_duckdb…pyd`, hay dos causas conocidas:

- **Índice de `obs.duckdb` dañado** (2026-12-10). Señal previa en `vigilante.err.log`: «Failed to
  delete all rows from index». Se repara **solo** en el arranque siguiente al FATAL, o al cuarto
  si tres pasadas seguidas del indexador mueren a medias; lo dice el registro con «observatorio:
  obs.duckdb con el índice dañado: rehecha». A mano, con la API parada:
  `python -m eim.observability.repair data/obs/obs.duckdb`. No se pierde ninguna fila y la dañada
  queda al lado como `obs.duckdb.corrupto-<sello>` (bórrala cuando ya no la quieras: pesa 1–2 GB).
- **Un parquet truncado** tras un apagón (2026-11-19, 2026-12-07): aparta el `part-*.parquet` sin
  pie `PAR1` renombrándolo a `corrupto-…`.

## 23. «compartir: … .lock: File exists» (2026-12-10)
La experiencia compartida falla en cada intento porque un `git` cortado a medias (apagón, plazo
agotado) dejó su candado dentro de `data/share_repo/…/.git/`. Se quita **solo** en el siguiente
intento en cuanto tiene más de 15 min (`LOCK_STALE_S`). A mano, sin ningún `git.exe` en marcha:
borra ese `.lock` (solo el archivo que nombra el error).

## 24. El reinicio escalonado se deshizo o no avanza (T198)
Empieza siempre por `python -m eim.operation.restart status`: dice el paso que falló, lo pendiente y
el commit retenido.

- **«Se deshizo: de vuelta en …; todo en marcha»:** con la versión nueva algo no volvió y este equipo
  corre la anterior. No hay prisa. El motivo está en `data/operation/logs/` (`vigilante.*`,
  `lideres.*`, `hft.*`; el arranque anterior del vigilante queda con su fecha). Arréglalo en una rama
  y fusiona: `main` avanza solo con el commit siguiente. Si fue cosa del equipo y no del código,
  `python -m eim.operation.restart release` deja volver a traer el mismo.
- **«SIGUE CAÍDO: …»:** ni la versión anterior volvió. «Arrancar servicio» en el icono y mira esos
  registros; si es la API en bucle, §6 y §22.
- **«no se pudo volver de versión»:** el checkout no estaba en `main` limpio. Lo relanzado corre el
  código que haya en la carpeta: resuelve los cambios locales a mano.
- **«no se deja parar»:** el servicio es de otra sesión de Windows. Lo intenta tres veces y lo deja;
  toma el código al reiniciar el equipo. Desde el 2026-12-22 cuenta solo lo que sigue vivo 20 s
  después de pararlo (`detener_servicio.ps1 -EsperaFin`): antes, un proceso que tardaba más de 0,5 s
  en morir daba este aviso sin serlo.
- **Más de 24 h «sin ventana tranquila»:** el motivo va en el mensaje (cola ocupada, huecos en la
  captura, poca RAM). Si es permanente, es un problema del equipo. Si hace falta ya, «Parar» +
  «Arrancar servicio».
- **«las dependencias nuevas no sirven»:** no se tocó nada; el porqué, en
  `data/operation/restart/env.json` y en la cola (`python -m eim.operation.jobs list`).
- **Apagarlo del todo:** `EIM_RESTART=0` (solo avisa).

## 25. La configuración del equipo no es la de su ficha, o una migración falló (T199)
Empieza siempre por `python -m eim.operation.hostconf status`: dice qué migraciones tiene este equipo,
de dónde sale cada variable y qué no cumple. El motivo va también en el aviso del icono y, para ver el
de otro equipo, en `GET /v2/orchestrator` → `peers`.

- **Ámbar, «… se puso sin migración», «ya no está» o «(la ficha dice …)»:** alguien la cambió a mano.
  Si debe quedarse, decláralo en una migración (`v2/deploy/config/`) o anótalo con `... hostconf accept
  --note "por qué"`. Si no, devuélvela a lo que dice la ficha con `setx`. Nada la corrige solo.
- **Ámbar, «falta la tarea», «está desactivada» o «lanza otra carpeta»:** una migración ya hecha no se
  repite. Regístrala con su guion de `v2/scripts/` (`-Instalar`) o, si debe llegar sola, con una
  migración nueva que la pida otra vez.
- **Rojo, «NNNN-…: …»:** esa migración no se pudo aplicar, se deshizo lo suyo y las siguientes esperan.
  Se arregla en una rama: como no está hecha en ningún equipo que la muestre en rojo, se puede corregir
  el mismo archivo; si otro equipo ya la aplicó, ese no la repite y hace falta una nueva para él.
- **Rojo, «se deshizo la última migración»:** con esa variable un servicio no volvió a arrancar; el
  motivo, en `... restart status` (§24). La variable ya tiene su valor anterior. Se quita el rojo con
  una migración nueva, con el valor bueno.
- **«y no se pudo deshacer: …»:** la variable pudo quedar a medias. Compárala con la ficha (`status`) y
  ponla a mano con `setx`.
