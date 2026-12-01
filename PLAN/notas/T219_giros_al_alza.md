# T219 · El día de giro al alza, no el lado: dónde se concentra la pérdida

**Fecha:** 2026-12-01, desde `juanpablo-cpu`. **Modo: SIMULADO.** Commit de partida `4b0ac84`.
Abierta por una observación del usuario: «cuando ha habido un cambio de tendencia brusco al alza en
el precio, han sido los días que más pérdidas hemos reportado, es como si hubiéramos aprendido a
operar bien en short, pero luego cuando toca operar en long, aún no somos tan buenos».

Solo lectura: no se tocó `eim/`, ni el libro, ni los perfiles, ni la corrida de T31. Es diagnóstico
y **ninguna de estas cifras ha pasado su nulidad (T216)**: no cierra ni abre nada, y no se cita para
sostener una decisión.

**Re-derivar** (desde `v2/`, con la API viva porque `paper.duckdb` lo tiene abierto el servicio):

```
python scripts/t219_giros.py --json reports/t219_giros.json
```

**Datos:** libro oficial (universo T144, `counts_as_result`, sin `retro`) por
`GET /v2/paper/ledger.csv`, y velas de 1 h de `data/candles/symbol=BTCUSDT/timeframe=1h/data.parquet`.
**Muestra:** 850 operaciones cerradas de BTCUSDT del 2026-10-19 al 12-01, 39 días con cierres,
PnL −3 998,7 USDT. (Las 38 operaciones de ETHUSDT del 21 al 28 de octubre, +255,1 USDT, quedan
fuera: las juzgaría el retorno de BTC y el foco es solo BTC.)

## 1. La premisa es correcta: el libro pierde los días que BTC sube

| medida | valor |
|---|---|
| correlación diaria R unitario ↔ retorno de BTC | **−0,474** (t −3,28; 39 días) |
| correlación diaria PnL ↔ retorno de BTC | −0,428 (t −2,88) |
| pendiente | **−0,0221 R por operación por cada +1 % de BTC** (ee 0,0128, t −1,73) |

Los tres giros bruscos al alza de la ventana (día ≥ +1,5 % con los tres días anteriores en negativo)
son **26 % de la pérdida con 12 % de las operaciones**, y en los tres el libro estaba **entero en
corto**:

| día | BTC | 3 d antes | n | largas | PnL | R unit. |
|---|---|---|---|---|---|---|
| 2026-11-15 | +1,84 % | −8,56 % | 26 | **0** | −369,1 | −5,68 |
| 2026-11-21 | +2,17 % | −4,51 % | 56 | **0** | −537,6 | −7,16 |
| 2026-11-22 | +1,74 % | −1,17 % | 20 | **0** | −151,3 | −2,12 |

Ampliado a los cinco días de ≥ +1,5 %: los **144 cortos** que cerraron en ellos perdieron
**−2 271,2 USDT, el 57 % de la pérdida del libro con el 17 % de las operaciones**.

## 2. La atribución no se sostiene: en esos días no había largos que operar mal

Libro oficial de BTCUSDT: **781 cortos (91,9 %) y 69 largos (8,1 %)**, por el veto
`contra_tendencia` de las tres puertas de T212 (medido en T215). Por operación los dos lados son el
mismo número:

| lado | n | R/op | IC95 | PnL |
|---|---|---|---|---|
| largo | 69 | −0,089 | ±0,101 | −630,5 |
| corto | 781 | −0,045 | ±0,025 | −3 368,2 |

La diferencia (−0,044 R) cabe entera dentro del intervalo del lado largo: **con esta muestra no se
distingue un lado largo malo de uno bueno**. Y por tramo del día:

| tramo del día | lado | n | R/op | IC95 | PnL |
|---|---|---|---|---|---|
| fuerte al alza ≥ +2 % | largo | 8 | **+0,027** | ±0,013 | +18,5 |
| fuerte al alza ≥ +2 % | corto | 98 | **−0,198** | ±0,094 | **−1 750,8** |
| al alza +0,5…+2 % | largo | 5 | +0,389 | ±0,177 | +160,3 |
| al alza +0,5…+2 % | corto | 143 | −0,101 | ±0,077 | −1 343,4 |
| plano | largo | 28 | −0,105 | ±0,164 | −296,8 |
| plano | corto | 74 | −0,049 | ±0,071 | −351,6 |
| a la baja −0,5…−2 % | largo | 6 | +0,256 | ±0,178 | +158,6 |
| a la baja −0,5…−2 % | corto | 156 | −0,021 | ±0,052 | −202,8 |
| fuerte a la baja ≤ −2 % | largo | 22 | −0,315 | ±0,176 | −671,1 |
| fuerte a la baja ≤ −2 % | corto | 310 | **+0,018** | ±0,029 | +280,4 |

Los días fuertes al alza los pagan los cortos; los ocho largos que hubo ganaron. Y **tampoco se
«opera bien en short»**: incluso en los días fuertes a la baja el lado corto deja +0,018 R/op. No
hay dos habilidades, hay **una exposición**: cada lado pierde cuando el día va en su contra, y como
el 92 % del libro es corto, el golpe de un día al alza llega entero y la ganancia de un día a la
baja no lo compensa. Es la misma lectura de T31 (sin ventaja, −0,06 R) y de T215 (bruto +0,051 R
frente a 0,125 R de fricción).

## 3. Lo que sí hay detrás de la intuición: el largo llega tarde

Cada tanda de largos del libro, por día de apertura. Son nueve, y las dos grandes son las dos que
pierden:

| día | n | PnL | R unit. | r medio |
|---|---|---|---|---|
| 2026-10-19 | 2 | +104,7 | +1,08 | +1,443 |
| 2026-10-20 | 1 | +34,7 | +0,40 | +1,609 |
| **2026-10-21** | **13** | **−604,6** | **−5,40** | **−0,904** |
| 2026-10-22 | 1 | −27,6 | −0,55 | −1,101 |
| 2026-11-04 | 8 | +18,5 | +0,21 | +0,077 |
| 2026-11-05 | 8 | +78,1 | +0,54 | +0,140 |
| **2026-11-23** | **29** | **−403,2** | **−4,11** | **−0,290** |
| 2026-11-24 | 1 | +10,2 | +0,11 | +0,108 |
| 2026-11-27 | 6 | +158,6 | +1,54 | +0,314 |

Las dos se abrieron **después** de la subida: el 10-21 con +2,4 % acumulado en los tres días
anteriores y el 11-23 con +3,95 %, cuando la puerta rápida (15m → 1h EMA21/55) acababa de girar a
alcista — el giro del 11-22 17:00 UTC que T215 ya documentó. No es el lado: es el **retraso de la
puerta**, el costo que midió T212. El sistema solo puede comprar cuando el movimiento ya ocurrió.

## 4. Lo que esta muestra no puede decir

- **La ventana es un mercado a la baja:** 42 días, suma de retornos diarios **−29,5 %**, 22 días a
  la baja de −2,27 % de media frente a 20 al alza de +1,02 %. Cualquier lado largo saldría mal.
- Agrupando la sombra por vela de apertura de 15 m (los IC honestos de T215, porque decenas de
  estrategias miran la misma vela), **en los días fuertes al alza ningún lado se distingue de cero**:
  largo +0,088 ±0,257 (108 velas), corto −0,129 ±0,218 (120 velas). Solo los días fuertes a la baja
  tienen señal: largo −0,967 ±0,083 (356), corto +0,684 ±0,118 (425).
- Con 69 largos el IC del lado largo va de −0,19 a +0,01 R: no hay potencia para juzgar el lado.

## 5. Qué entra en T219

El criterio 1 de T219 ya pide el reparto y la concentración por lado, marco, perfil, estrategia,
apalancamiento y régimen. Lo que este diagnóstico añade y no estaba pedido es la **otra mitad de la
concentración: en qué días se materializa la pérdida**, que es donde el usuario vio el problema y el
sistema no avisa. Queda como **criterio 6** de `PLAN/T219.md`. Describe; no corrige (T145 D, y la
puerta sigue cerrada por T139 P1).
