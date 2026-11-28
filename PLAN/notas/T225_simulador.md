# T225 · Por qué el simulador de `canal_ruptura` gana sin señal, y cuánto de su bruto es del mercado

**Fecha:** 2026-11-28, desde `juanpablo-cpu`. **Modo: SIMULADO.** Solo análisis (T145 D): no se
operó nada ni se tocó el libro, la cantera, `prereg_apertura_v1` ni su huella. `apertura.canal_op`
sigue igual: es el método congelado del pre-registro y T211 lo usa cada día.

## 1. El mecanismo (criterio 1)

T216 encontró que `canal_op(..., "ruptura")` gana +1,21 pb por operación sobre ruido puro y
apuntó, sin confirmarlo, a que no mira el minuto de la ruptura. **Era otra cosa.** Con el camino
fino de cada apertura sintética se puede comparar el simulador con la verdad (2 000 aperturas por
fila, σ = 6 pb/min, sin costo):

| Saltos del precio por minuto | `canal_op` | verdad (llenado al primer precio que pasa el nivel) | A: minuto de la ruptura | B: llenar al nivel exacto |
|---|---|---|---|---|
| 10 | +1,66 | +0,24 | +0,03 | **+1,40** (t 37) |
| 40 | +0,79 | 0,00 | +0,05 | **+0,74** (t 38) |
| 160 | +0,33 | −0,18 | +0,14 | **+0,37** (t 40) |

- **B, el que domina:** la entrada al romper el borde y la salida por stop son órdenes que se
  disparan al cruzar un nivel y se llenan al primer precio disponible **más allá** de él.
  `canal_op` las llena en el nivel (`apertura.py:188`, `fill = (i, +1.0, alto)`, y
  `apertura.py:149`, `return stop, ...`): el mejor llenado posible. En un mercado que salta, el
  primer precio pasado el nivel lo rebasa de media 0,5826 veces el salto (constante de Siegmund),
  y esa diferencia es el bruto que aparece sin señal. Cae a la mitad cada vez que el salto se
  divide por 4 (como 1/√saltos): no es una propiedad de BTC, sino de **cuánto se desliza de
  verdad** una orden de tipo stop, que una vela de 1 m no muestra.
- **A, pequeño:** `canal_op` busca objetivo y stop desde el minuto siguiente
  (`apertura.py:200`, `_salida(bars, i + 1, ...)`), así que no ve el stop que se toca después de
  entrar si el precio se recupera antes de cerrar el minuto. Pesa +0,03 a +0,14 pb.
- La «verdad» da ≈ 0 en las tres resoluciones, como debe en una martingala (teorema de parada
  opcional): la vara está bien hecha.
- En un camino **continuo** (máximo y mínimo exactos del puente browniano), donde llenar al nivel es
  exacto, `canal_op` queda en **+0,13 pb (t 0,6)**: solo A.
- Ojo con lo que dice el pre-registro: «nada de deslizamiento favorable: el llenado es al nivel
  exacto» figura entre sus **supuestos conservadores**. Lo es para el objetivo, que es una orden
  límite. Para las dos órdenes de tipo stop es el supuesto **más optimista** posible.

Las pruebas `tests/analytics/test_t225_simulador.py` lo muestran con velas hechas a mano: una vela
que abre por encima del borde y `canal_op` compra a 101 en un minuto que no bajó de 101,4; una que
salta por debajo del stop y vende a 100 en un minuto cuyo máximo fue 99,6; un camino que salta de
100,95 a 101,6 dentro del minuto, que da la misma vela que uno que pasa por 101; y un stop tocado
en el minuto de la ruptura que `canal_op` no ve.

## 2. El simulador honesto (criterio 3)

`v2/eim/analytics/apertura_sim.py`, `ruptura_op(..., desliz_bps, minuto)`:

- cada orden de tipo stop se llena `desliz_bps` peor que su nivel, y a la apertura de la vela si
  esta ya abre más allá (un hueco entre velas). El objetivo, orden límite, se llena a su nivel;
- el minuto de la ruptura se mira: `"orden"` cuenta el stop si la vela cierra más allá de él, o si
  lo toca y el orden habitual de una vela (primero el extremo más cercano a la apertura) lo pone
  después de la entrada; `"peor"` cuenta todo toque como stop (cota pesimista); `"ciego"` es
  `canal_op`;
- con `"ciego"` y deslizamiento 0 da **exactamente** `canal_op` (11 891 de 11 891 operaciones).

Su sesgo sobre ruido, con el deslizamiento que de verdad tiene cada mercado (≈ 3 000 aperturas por
fila, pb por operación):

| Mercado | deslizamiento declarado | `canal_op` | `orden` | `peor` |
|---|---|---|---|---|
| salta 10 veces/min | 1,11 | +1,53 (t 7,4) | −0,35 (t −1,6) | −1,83 |
| salta 40 veces/min | 0,55 | +0,70 (t 3,3) | −0,36 (t −1,6) | −1,77 |
| salta 160 veces/min | 0,28 | +0,60 (t 2,7) | +0,02 (t 0,1) | −1,89 |
| continuo | 0 | +0,13 (t 0,6) | −0,03 (t −0,1) | −1,80 |

`orden` no se distingue de 0 en ningún mercado: es el simulador de referencia. `peor` es una cota
inferior. En el registro de T216 entra como `t225_ruptura_honesta` (ruido con 10 saltos por
minuto y su deslizamiento de 1,1 pb): la regla congelada **no pasa con ruido** en 0 de 40 muestras,
frente a 40 de 40 con `canal_op` sobre las mismas aperturas.

Lo que **no** resuelve: el deslizamiento verdadero de BTCUSDT en una ruptura de 1 m. Hace falta el
libro o las operaciones sueltas (`aggTrades`), no velas. Por eso la línea base se da con 0; 0,5; 1 y
2 pb.
