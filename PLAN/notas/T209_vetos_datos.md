# T209 — Recuento retro de los vetos por datos de la corrida de operación

Fuente: `v2/data/operation/logs/op-2026-1*.jsonl` de `juanpablo-cpu` (eventos `decision` con plan,
del 2026-10-19 al 2026-11-23 ≈ 02:00 UTC). Medido el 2026-11-23.

## Cómo se cuenta
- **Decisión:** un evento `decision` con plan, sin repetir el mismo plan dentro del mismo minuto (el
  registro escribe cada decisión dos veces: `decision` y dentro de `ciclo`).
- **Plan:** un mismo plan se vuelve a decidir mientras sigue vigente, sobre todo tras cada reinicio
  de la API. Por plan se toma su **primera** decisión.
- **Con T209:** `literature` y `vwap` dejan de degradarse por la ventana. En 1h con 500 velas, esas
  eran **todas** sus degradaciones: `literature` solo se degradaba por fichas que no cabían y `vwap`
  solo por períodos parciales. Así que, para la regla de datos, el recuento sin ellos es exacto. Lo
  que no se puede rehacer es la síntesis: con `vwap` votando entero a fin de mes, algún plan habría
  salido distinto o no habría salido.

## Por decisión
| Semana | Decisiones | Aprobadas | Vetadas por datos | Pasarían datos | Sin otro veto |
|---|--:|--:|--:|--:|--:|
| W43 | 10 | 5 | 1 | 1 | 0 |
| W44 | 15 | 1 | 14 | 4 | 3 |
| W45 | 29 | 0 | 29 | 15 | 9 |
| W46 | 8 | 1 | 7 | 5 | 0 |
| W47 | 8 | 0 | 8 | 8 | 8 |
| **Total** | **70** | **7** | **59** | **33** | **20** |

## Por plan (primera decisión de cada uno)
**34 planes distintos**, 6 con alguna decisión aprobada. **26 se vetaron por datos** en su primera
decisión; con T209, **12 habrían pasado** el filtro de datos y **5** no tenían ningún otro veto.

## Lo que sigue vetado, y está bien
- 25 decisiones por `liquidations` + `microstructure` y 1 por `calendar` + `liquidations`: son
  datos que fallan (huecos de secuencia en la captura HFT por encima del 30 %, el dataset de
  liquidaciones obsoleto o sin cobertura, un problema del calendario). La regla debe seguir
  vetándolas; `tests/agents/test_window_t209.py::test_two_real_degradations_still_veto` lo fija.
- De las 33 que pasarían el filtro de datos, 13 tenían otro veto: «operaciones abiertas» (12) y
  «vigencia» (3); algunas tenían los dos.

## Lectura
La corrida de T31 no estaba midiendo la estrategia sino una regla de datos mal alimentada: en W45 no
se aprobó ninguna de 29 decisiones y en W47 ninguna de 8, y en las dos semanas el motivo común era
`literature`. El arreglo devuelve a la corrida las decisiones que solo vetaba la ventana. Con lo que
hay no se puede decir si esas operaciones habrían ganado.

## Verificación en vivo (2026-11-29 ≈ 09:15 UTC, `juanpablo-cpu`)
- **Despliegue:** el usuario fusionó el PR #349 el 2026-11-27 a las 19:21 UTC y `sincronizar_main.ps1`
  relanzó la API a las **19:24:49 UTC** (registro del vigilante). Fue 4 h 35 min **antes** del
  encendido de las 00:00 UTC del 28-nov que pedía esperar el freno, y dentro de las últimas 4 h 10 min
  de las 4 semanas de T31 (que acababan a las 23:35 UTC). El universo oficial de T31 se cortó a las
  14:38 UTC y no lo incluye; el «periodo completo» de `T31_cierre.md` §6 sí incluye ese tramo. En él
  la estrategia `agente_vwap` abrió 3 operaciones a las 20:00 UTC (Moderado 2, Agresivo 1; +10,34 USDT
  entre las tres). No se puede saber si habrían salido igual sin T209: `agente_vwap` ya operaba con
  `vwap` degradado (23-nov), y lo único que cambió fue el estado, no el sesgo.
- **Estados:** el primer informe `ok` de `literature` y de `vwap` en 1h es el de las 20:00 UTC del
  27-nov. Hoy (día 29, cuando antes `vwap` estaría degradado) los dos salen `ok`, con los avisos
  «fuera de alcance con 500 velas de 1h: murphy_weekly_rule (pide 673)» y «VWAP mensual parcial … no
  fallo de datos», y `metrics.rules_out_of_window` / `metrics.partial_periods`. En 1h no hay ningún
  agente `degraded`; los `no_data` (`context`, `seasonality`, `smart_money`, `vol_surface`) no
  cuentan para la regla.
- **Regla de datos sobre los informes vivos** (`check_data` con `risk_v2`, sin llamar a `GET /v2/risk`,
  que registra la decisión): 1h → pasa, «degradados: 0»; 4h → veta, «2 agentes degradados:
  liquidations, microstructure».
- **Decisiones con plan desde el despliegue** (`op-*.jsonl`, sin repetir plan y minuto): **7, todas de
  4h**; 1 aprobada y ejecutada (29-nov 04:01 UTC, la primera aprobada desde el 10-nov 01:01 UTC) y 6
  vetadas por `liquidations` + `microstructure` (una además por «operaciones abiertas»). **Ninguna
  cita `literature` ni `vwap`.** El último veto con ellos fue el 25-nov 12:02 UTC.
- **Plan de 1h:** no ha salido ninguno desde el 25-nov 12:02 UTC (el agente `plan` responde «sin plan
  vigente»). Es lo normal en esta corrida: hubo tramos de varios días sin plan de 1h (10→18 y 18→22
  de noviembre). Lo que el criterio pedía ver en ese plan ya se ve en sus entradas: con los informes
  de 1h de hoy, la regla de datos no vetaría.
- **Alerta `agentes_degradados`:** la última con `literature` o `vwap` es del 27-nov 17:00 UTC. Desde
  el despliegue saltó 2 veces (28-nov: `plan`; `arbitrage` + `plan`) y ninguna el 29-nov.
- **Ventana de T31 completa** (2026-10-30 23:35 → 2026-11-27 23:35 UTC): 76 decisiones con plan, 2
  aprobadas y 74 vetadas por datos, **68 de ellas con `literature` o `vwap`**.

## Lo que queda: 4h
Ahora que 1h no se veta por la ventana, el que veta es 4h: `microstructure` cuenta las velas con
huecos de secuencia en **toda** la parte de la ventana que cubre la recolección (198 velas de 4h,
unos 33 días, que llegan a los huecos del 2 al 10 de noviembre) y sale 61 % frente al 30 % que
permite; en 1h la misma ventana cubre 20 días y sale 19 %. `liquidations` sale 79 % de cobertura
frente al 80 % que pide (95,8 % en 1h). Diagnosticado el mismo día: es el problema de T209 en otro
marco (la completitud cuenta velas, no tiempo) más el interruptor de T150 sin encender → **T228**
(`PLAN/notas/T228_veto_4h.md`).
