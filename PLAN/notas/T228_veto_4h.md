# T228 — Por qué la corrida de operación veta todo en 4h (diagnóstico)

Medido el 2026-11-29 ≈ 10:00 UTC en `juanpablo-cpu`, al cerrar T209. Fuentes: API viva
(`/v2/reports`, `/v2/agents`), `v2/data/operation/logs/op-*.jsonl`, la tabla de huecos
`v2/data/micro/gaps` (instantes, con `stream`), los tramos de la captura HFT
`v2/data/micro_hft/gaps` (con `stream`, `cause`, `start_ns`, `end_ns`) y la caché de agregados
`v2/data/micro_cache` (qué velas tienen datos). No se leyeron trades ni fotos del libro.

## 1. El síntoma
- Desde el despliegue de T209 (2026-11-27 19:24:49 UTC) la corrida tuvo **7 decisiones con plan, todas
  de 4h**: 6 vetadas por «datos: 2 agentes degradados: liquidations, microstructure» y 1 aprobada y
  ejecutada (29-nov 04:01 UTC), justo en el **único** cierre de 4h de la semana en que `liquidations`
  salió `ok` (cobertura 0,83).
- Informes vivos de 4h, del 22-nov 20:00 al 29-nov 08:00 UTC (57 cierres): `microstructure` degradado
  en **57** (fracción de velas incompletas 0,61–0,65) y `liquidations` en **56** (cobertura 0,38–0,83).
- En 1h, la misma semana (178 cierres): `microstructure` 0 degradados (19 %), `liquidations` 7, y
  nunca los dos a la vez. **1h está sano; el problema es solo de 4h.**
- Simulado para cada cierre de los últimos 30 días con la misma regla del agente (ventana de 500
  velas, umbrales vivos): en 4h `microstructure` degradado en el 100 % de los cierres, `liquidations`
  en el 99 % y los dos a la vez en el 99 %.

## 2. `microstructure`: tres capas
El agente marca `degraded` si más del 30 % (`max_incomplete`) de las velas **con datos de toda la
ventana** tienen algún hueco. Una vela es incompleta si cualquier instante de hueco cae dentro
(`eim/data/micro.py::_instants`). En 4h la ventana de 500 velas son 83 días y abarca toda la
recolección: 197 velas con datos desde el 2026-10-22.

| Huecos que cuentan | 4h, toda la ventana | 4h, 14 d | 4h, 7 d | 4h, 4 d | 1h, toda (20 d) |
|---|--:|--:|--:|--:|--:|
| Regla viva (todos) | **120/197 = 61 %** | 43/82 = 52 % | 20/41 = 49 % | 8/23 = 35 % | 95/489 = 19 % |
| Sin `liq:*` (arreglo de T150) | 67/197 = 34 % | 19/82 = 23 % | 10/41 = 24 % | 6/23 = 26 % | 39/489 = 8 % |
| Solo la captura HFT | 47/197 = 24 % | 19/82 = 23 % | 10/41 = 24 % | 6/23 = 26 % | 39/489 = 8 % |
| Solo `liq:*` | 96/197 = 49 % | 37/82 = 45 % | 14/41 = 34 % | 4/23 = 17 % | 73/489 = 15 % |
| Solo `ws` (recolector viejo de T23) | 28/197 = 14 % | 0 | 0 | 0 | 0 |

La primera fila reproduce el 61 % que publica el agente en vivo.

1. **Las reconexiones del recolector de liquidaciones cuentan como huecos del flujo.** Es el fallo de
   T150. Su arreglo existe (`OLD_GAP_SQL`), pero está detrás de `EIM_MICRO_IGNORE_LIQ_GAPS=1`, que se
   iba a encender al cerrar T31 (BACKLOG T150 (6); `docs/OPERACION.md` §2). T31 cerró el 27-nov y
   **no está puesto**: la variable no existe ni en el entorno de usuario ni en el de máquina, y
   `servicio_continuo.ps1` solo pasa a los servicios las `EIM_*` del usuario. Con el arreglo:
   61 % → 34 % en 4h, 19 % → 8 % en 1h.
2. **Los huecos viejos se quedan meses en la ventana de 4h.** Las reconexiones reales del recolector
   de T23 (flujo `ws`, del 22-oct al 2-nov) son el 14 % de las velas de la ventana. En 1h ya salieron
   (la ventana son 20 días); en 4h siguen dentro hasta ~2027-01-24 y solo se diluyen. Con el arreglo
   de T150 y el ritmo de la última semana (~24 %), el 34 % bajaría del 30 % en unas 130 velas
   (≈ 22 días, hacia el 2026-12-21), y una semana mala lo devuelve arriba.
3. **El umbral cuenta velas, no tiempo.** Huecos de la captura HFT en la última semana: 12 episodios.
   Nueve duran de 1 a 47 s, y tres son largos: el 28-nov de 00:19 a 00:32 (13 min) y el 29-nov de
   04:35 a 05:00 (25 min), los dos con `getaddrinfo failed` en las tres bolsas a la vez (el 28-nov
   el equipo se quedó sin red; el 29-nov fue el apagado de un reinicio, arranque a las 04:55), y el 28-nov de 14:59 a 15:14 (15 min, `sin_libro`). Sumados son ≈ 0,5 % del tiempo de la
   semana, pero dejan incompletas el **24–26 % de las velas de 4h** frente al 8 % de las de 1h: una
   vela de 4h tiene cuatro veces más exposición. Con esta captura, 4h vive al borde del 30 % aunque
   no falle nada más.

## 3. `liquidations`: una cobertura de 4 días en 4h y de 1 día en 1h
`flow.py` calcula la cobertura como la fracción de las **últimas 24 velas** sin ninguna reconexión en
ninguna de las tres bolsas, y degrada por debajo de 0,8 (`min_coverage`). En 4h son 4 días; en 1h,
uno. Desde el 15-nov hubo 52 episodios de reconexión:
- Unas 2–4 al día de **una sola bolsa**, de segundos (sobre todo OKX, «no close frame received or
  sent»; Bybit; Binance con «keepalive ping timeout»).
- Tres **cortes de red del equipo**, con `getaddrinfo failed` en las tres bolsas: el 20-nov de 06:16 a
  06:17 y de 07:15 a 07:19, el 28-nov de 00:19 a 00:30 y el 29-nov de 04:35 a 04:55 UTC. El del 29-nov acaba con un
  reinicio del equipo (arranque a las 04:55 UTC): fue el apagado, no la red.

En 4h, con 2–4 reconexiones al día repartidas, caen 5–15 de las 24 velas: cobertura 0,38–0,83. En
1h, con 24 velas de un día, ≈ 0,96. Lo que se pierde en cada reconexión de una bolsa son segundos de
una de las tres fuentes. El arreglo de T150 no toca esto.

## 4. Lectura
En 4h, `degraded` no dice «los datos fallan ahora». Dice «hubo un segundo de hueco en los últimos 4
días» (`liquidations`) o «en los últimos 83 días» (`microstructure`), y eso es lo normal de esta
captura. Es la clase de problema de T209 en otro marco: la unidad de medida (la vela) no escala con
el marco, y la regla de riesgo veta con dos degradaciones. Hay además un paso pendiente y olvidado:
encender el arreglo de T150 al cerrar T31.

Sí son fallos reales, y conviene que se sigan viendo: los cortes de red y los reinicios del equipo (minutos) y los
tramos `secuencia`/`sin_libro` de la captura. Son de segundos a minutos al día, no del 25–60 % del
tiempo.

## 5. Efecto fuera de la corrida
- **Síntesis:** `microstructure` vota con peso 1 y solo con cobertura en vivo. Degradado, pesa la mitad
  (`degraded_factor`), y con más del 50 % de sus 48 últimas velas degradadas no vota. En 4h lleva
  semanas sin voto. `liquidations` es informativo (no vota). Arreglarlo devuelve el voto de
  `microstructure` en 4h, y eso mueve la síntesis de 4h también para el libro de los cuatro perfiles.
- **Bróker simulado:** lee la misma microestructura que el agente (por eso T150 dejó el interruptor
  apagado hasta el cierre de T31).

## 6. Cómo se midió
Con el código de `eim.data.micro` del 2026-11-29: `_read_gaps` y `_instants` para los huecos de cada
regla (alternando el filtro de `liq:*` y separando los tramos HFT de `HFT_GAP_SQL`), y
`micro_cache.load(..., ignore_liq=False)` para las velas con datos (las que tienen trades o fotos).
Ventanas del informe vivo: 4h desde 1788739200000 hasta 1795924800000 y 1h desde 1794142800000
hasta 1795939200000. La simulación de 30 días repite la regla de cada agente en cada cierre: ventana
de 500 velas y `max_incomplete` para `microstructure`; últimas 24 velas y `min_coverage` para
`liquidations`, contando como vista toda vela posterior al arranque del recolector. Son recuentos
descriptivos de calidad de datos, sin afirmar ninguna señal. Los scripts fueron de un solo uso: se
rehacen con estas dos funciones.

## 7. Lo implementado (◆ del usuario 2026-11-30: opción A)
- **Medida en tiempo** (`eim/agents/data_time.py`, puro): fracción de una ventana reciente fija sin
  datos o en hueco. Los tramos se unen (lo que cae a la vez en dos fuentes cuenta una vez), un hueco
  anotado sin duración cuenta 1 s y una vela sin ningún dato cuenta entera.
  - `microstructure`: ventana de 7 días (desde la primera vela con recolección); degradado si más del
    30 % (`max_incomplete`) está sin datos o en hueco. Métricas `missing_time_fraction`,
    `missing_time_hours` y `degraded_rule`; `incomplete_fraction` se publica igual y ya no decide.
    Degradado sigue partiendo por la mitad la confianza: es la señal de que faltan datos **ahora**.
  - `liquidations`: ventana de 24 h; cobertura = 1 − la fracción media por bolsa del tiempo sin
    conexión; degradado bajo 0,8 (`min_coverage`). `coverage_bars` es la cifra vieja.
- **Los tramos** (`eim/data/data_gaps.py`, en `MarketSnapshot.data_gaps`): los de `micro._read_gaps`
  (los mismos que marcan velas incompletas, con el interruptor de T150) y, por bolsa, del fallo
  apuntado (`liq:<bolsa>` en `micro/gaps`) a la siguiente marca `alive:<bolsa>` (cada 30 s), más los
  silencios de marcas de más de 90 s (el proceso entero parado no apunta fallos).
- **Qué cambia en la semana medida:** los segundos de reconexión pesan segundos. El corte de red del
  28-nov (13 min) y el reinicio del 29-nov (25 min) siguen viéndose (con el resto, ≈ 0,5 % de 7 días;
  ≈ 1–2 % de un día en `liquidations`), pero no degradan: para eso hace falta perder horas. Las pruebas
  (`v2/tests/agents/test_t228_gap_time.py`, `test_t228_risk.py`) fijan las dos cosas.
  *Corrección del 2026-11-30 (§9):* en la micro solo se ven los cortes que la captura deja anotados.
  El del 28-nov sí. El reinicio del 29-nov no dejó ningún tramo, y en vivo la micro de 4h mide
  0,17 % de 7 días.
- **El interruptor** `EIM_MICRO_IGNORE_LIQ_GAPS=1` se enciende en `juanpablo-cpu` con
  `v2/scripts/t228_interruptor.ps1` (variables del usuario y reinicio de la operación en papel).
  Ya estaba encendido desde el 29-nov 19:14 UTC (§9).

## 8. Recuento retro (2026-11-30, `juanpablo-cpu`)
`v2/scripts/t228_recuento.py` repite el método del §6 con los agentes tal cual. Para cada cierre de
1h y 4h de los últimos 30 días construye el snapshot de 500 velas de ese instante y cuenta cuántos
cierres dejan a los dos agentes degradados a la vez. Lo hace en cuatro variantes: regla vieja y
nueva, con y sin el interruptor.

Datos de la corrida:
- Trabajo `20261130-160345-t228-recuento-702e`, por la cola; 30 s, rc 0.
- Cierres del 31-oct 20:00 al 30-nov 16:00 UTC.
- Salida en `v2/reports/t228_recuento.{md,json}`, que no se versiona.

«Pasan» = no los dos degradados a la vez. Un cierre con algún agente en `no_data` cuenta como «pasa».

| Marco | Variante | Cierres | `microstructure` degr. | `liquidations` degr. | Vetados (los dos) | Pasan |
|---|---|--:|--:|--:|--:|--:|
| 1h | vieja_sin_interruptor | 720 | 360 | 258 | 145 | 575 |
| 1h | vieja_con_interruptor | 720 | 139 | 258 | 88 | 632 |
| 1h | nueva_con_interruptor | 720 | 43 | 79 | 17 | 703 |
| 1h | nueva_sin_interruptor | 720 | 43 | 79 | 17 | 703 |
| 4h | vieja_sin_interruptor | 180 | 176 | 173 | 169 | 11 |
| 4h | vieja_con_interruptor | 180 | 176 | 173 | 169 | 11 |
| 4h | nueva_con_interruptor | 180 | 7 | 19 | 2 | 178 |
| 4h | nueva_sin_interruptor | 180 | 7 | 19 | 2 | 178 |

Medianas con la regla nueva:
- **Tiempo sin datos de la micro (7 días):** 2,3 % en 4h y 3,1 % en 1h, con máximos de 42 % y 49 %.
- **Cobertura de 24 h de `liquidations`:** 0,999 en los dos marcos, con mínimos de 0,14 y 0,05.

**Frente al §1.** El §1 simulaba con la regla vieja: en 4h, la micro degradada en el 100 % de los
cierres, `liquidations` en el 99 % y los dos a la vez en el 99 %. Aquí, con la misma regla y los
agentes tal cual, salen 98 %, 96 % y 94 %. La diferencia viene de que la ventana se corrió 1,3 días y
de los cierres en `no_data`. **El recuento confirma el diagnóstico.**
- Con la regla vieja, 4h solo pasaba el filtro de datos en 11 de 180 cierres.
- En 4h el interruptor no cambia nada: la micro se queda en el 34 %, por encima del 30 %. Es la
  opción B descartada.
- Con la regla nueva pasan 178 de 180 en 4h y 703 de 720 en 1h. Los dos marcos dicen lo mismo sobre
  los mismos episodios, y el interruptor ya no mueve el estado.

**Lo que sigue degradado con la regla nueva son cortes reales.** Todos los episodios tienen horas sin
ningún dato de micro (`no_data` en 1h) o silencios de las marcas de vida del recolector de
liquidaciones en las tres bolsas a la vez:

| Episodio (UTC) | Qué falló | Cierres de 4h degradados |
|---|---|---|
| 31-oct → 2-nov | Final del recolector de T23 y caída de las tres bolsas del 31-oct 21:46 al 1-nov 20:35 (22,8 h) | micro: 5 (31-oct 20:00 → 1-nov 12:00) y 2 (2-nov 08:00 y 12:00); `liquidations`: 4 (2-nov 00:00 → 12:00). **Los dos a la vez: 2-nov 08:00 y 12:00**, los 2 únicos vetados |
| 3-nov 09:43 → 15:58 | Las tres bolsas (6,2 h), sin micro en 1h de 15:00 a 17:00 | `liquidations`: 5 (3-nov 16:00 → 4-nov 08:00) |
| 9/10-nov | ≈ 5,5 h sin bolsas (media de las tres), sin micro el 10-nov de 00:00 a 01:00 | `liquidations`: 5 (10-nov 00:00 → 16:00) |
| 18-nov | ≈ 5,6 h sin bolsas (media de las tres), sin micro de 13:00 a 14:00 | `liquidations`: 5 (18-nov 16:00 → 19-nov 08:00) |

Los 17 cierres de 1h con los dos degradados son el mismo primer episodio (1-nov 23:00 → 2-nov 15:00).

**Dos límites vistos al recontar** (no los introduce T228, pero T228 los hace visibles; T231):
1. **`liquidations` no ve una caída mientras dura.** Su ventana de 24 h termina en la última vela
   de flujo, no en el `asof` (`flow.time_coverage`). Con el recolector muerto no hay velas nuevas, y
   el agente sigue `ok` con la cobertura de las 24 h anteriores a la caída. Del 1-nov 00:00 al 12:00
   (4h) dio 0,871, con las tres bolsas calladas desde el 31-oct 21:46. Solo degrada después, durante
   las 24 h siguientes a la vuelta. La regla vieja hacía lo mismo.
2. **La micro no cuenta las caídas que no dejan tramo** (reinicios y cuelgues del equipo; §9).

## 9. Verificación en vivo (2026-11-30, `juanpablo-cpu`)
- **El interruptor ya estaba encendido.** El 30-nov a las 15:55 UTC la variable de usuario ya valía
  `1`. Llega a los servicios desde el arranque del 29-nov a las 19:14:45 UTC (`servicio_iniciado`,
  tras el reinicio del equipo de las 19:11), aunque el diagnóstico de esa mañana no la encontró. No
  consta quién la puso (BACKLOG T228). Se ve en los informes vivos de la micro:
  - en 1h, de 0,194 de velas incompletas (29-nov 17:00) a 0,080 (19:00);
  - en 4h, de 0,605 (16:00) a 0,343 (20:00).
- **El código de T228 entró en la API a las 15:44:29 UTC:** `sincronizar_main` trajo el #402 y el
  vigilante relanzó la API, que heredó el entorno del vigilante (con el interruptor).
- **Se repitieron a mano los pasos de `t228_interruptor.ps1`** (sin el script, que pide confirmación
  con `Read-Host`). Hora anotada: 15:57:50 UTC (1796054270507). Se volvió a poner la variable, se
  paró la operación con `detener_servicio.ps1` y se relanzó con `servicio_continuo.ps1 -ConWeb`. La
  API nueva arrancó a las 15:58:21. Mismo código y mismo entorno: no cambió nada.
- **Estado de ahora** (`t228_recuento.py --ahora`, mismo código; el interruptor solo cambia en el
  proceso). Coincide con `/v2/reports` del cierre de las 16:00:

  | Marco | Interruptor | `microstructure` | velas incompl. | tiempo sin datos (7 d) | `liquidations` | cobertura 24 h | cob. en velas |
  |---|---|---|--:|--:|---|--:|--:|
  | 1h | apagado | ok · tiempo | 0,198 | 0,0078 | ok · tiempo | 0,933 | 0,958 |
  | 4h | apagado | ok · tiempo | 0,600 | 0,0019 | ok · tiempo | 0,933 | 0,875 |
  | 1h | encendido | ok · tiempo | 0,084 | 0,0077 | ok · tiempo | 0,933 | 0,958 |
  | 4h | encendido | ok · tiempo | **0,340** | **0,0017** | ok · tiempo | **0,933** | 0,875 |

  Con la regla nueva el interruptor ya no decide el estado (en tiempo apenas mueve la cifra), pero
  sigue contando en `incomplete_fraction`, que es la que usa la cantera (BACKLOG T228).
- **Informes vivos del cierre de 4h de las 16:00** (API nueva):
  - `microstructure` sale `ok` con `degraded_rule` «tiempo». Sin datos, 0,0017 de 168 h; velas
    incompletas, 0,340.
  - `liquidations` sale `ok` con `coverage_rule` «tiempo». Cobertura, 0,933 (0,875 en velas).
  - Los de 4h de las 08:00 y 12:00 (código viejo, ya con el interruptor) daban la micro `degraded`
    (0,343 y 0,341) y `liquidations` `ok` (0,875).
- **Decisión de 4h de las 16:01:11 UTC** (`plan:1795867200000`): vetada por «vigencia: R:R al precio
  actual 1.35 < 1.50» y por «operaciones abiertas: 1 abiertas en BTCUSDT (máx. 1)». Ninguna razón de
  datos. Se leyó del registro de operación (`op-2026-11-30.jsonl`, el mismo que sirve
  `/v2/risk/decisions`). A las 16:03 UTC la sesión de T116 paró todos los servicios, con el permiso del
  usuario, para sus gates con el equipo descargado, así que la API ya no respondía.
- **Segundo cierre, 20:00 UTC** (servicios de vuelta a las 17:37). `/v2/risk/decisions?symbol=BTCUSDT&tf=4h`
  da la de las 16:01 igual que el registro. La de las 20:01 (`plan:1795881600000`) se vetó solo por
  «operaciones abiertas: 1 abiertas en BTCUSDT (máx. 1)». En ese cierre los dos agentes siguen `ok` con
  la regla «tiempo»: micro 0,0017 sin datos y 0,343 de velas incompletas, `liquidations` 0,933.
- **Planes de 4h desde el despliegue de T209** (registro de operación):

  | Tramo | Con plan | Vetados por datos | Aprobados y ejecutados |
  |---|--:|--:|--:|
  | T209 → interruptor (27-nov 19:24 → 29-nov 19:14) | 9 | 8 | 1 (29-nov 04:01) |
  | Solo interruptor (29-nov 19:14 → 30-nov 15:44) | 3 | 1 (29-nov 20:01, los dos) | 1 (30-nov 08:00) |
  | T228 (desde el 30-nov 15:44) | 2 | 0 | 0 (R:R y operación abierta) |

- **Lo que sí sigue viéndose:** la cobertura de 0,933 de `liquidations` son unas 1,6 h sin bolsas
  en las últimas 24 h. Es el cuelgue del equipo del 29-nov, de las 17:39 al reinicio de las 19:11
  (los cortes del equipo, fuera de alcance). Volverá a ≈ 0,99 cuando salga de la ventana (30-nov
  ≈ 19:15 UTC).
- **Hallazgo: la micro no ve las caídas de la captura que no dejan tramo.** Ni ese cuelgue ni el
  reinicio del 29-nov de 04:35 a 05:00 dejaron tramo en `micro_hft/gaps`: al volver, la captura solo
  apunta registros `desconexion` de duración 0. En 7 días solo hay dos tramos de 1 min o más: el 28-nov
  a las 00:19 (12,7 min) y el 30-nov a las 06:02 (1,3 min).
  - En 4h la micro cuenta unos 17 min sin datos.
  - En 1h cuenta una hora más, porque la vela del 29-nov de las 18:00 no tiene ningún dato y cuenta
    entera.
  - El estado no cambia (el umbral son 50 h), pero la cifra se queda corta y difiere entre marcos
    (BACKLOG T228).
