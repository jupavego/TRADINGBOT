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

## 3. La línea base 2024–2026, rehecha (criterio 4)

Las mismas 1 522 562 velas de 1 m que T211 (2024-01-01 → 2026-11-23 08:01 UTC, 100 % de la
rejilla), bajadas otra vez porque el parquet de entonces no se guardó:
`v2/data/apertura/linea_base/btcusdt_1m_2024-01-01_2026-11-23.parquet`, a 1 petición por segundo
para no quitar cuota a la captura. Informe: `v2/reports/apertura/linea_base_t225_2026-11-28.md`
(`python -m eim.analytics.apertura_base <parquet>`, por la cola: 90 s). La línea base del
pre-registro no se toca: sigue en `prereg_apertura_v1.json`, y esta va al lado.

Bruto por operación, sin costo, en pb (t entre paréntesis):

| Plaza | pre-registro | `canal_op` | honesto, 0 pb | 0,5 pb | **1 pb** | 2 pb | cota `peor` | stops |
|---|---|---|---|---|---|---|---|---|
| Tokio | +1,55 | +1,54 (2,8) | +1,55 | +0,75 | **−0,05** | −1,65 | +0,61 | 60 % |
| Hong Kong | +2,24 | +2,23 (3,8) | +2,22 | +1,44 | **+0,67** (1,1) | −0,89 | +0,97 | 55 % |
| Londres | +1,57 | +1,57 (3,4) | +1,49 | +0,70 | **−0,09** | −1,68 | +0,56 | 58 % |
| Nueva York | +4,14 | +4,14 (3,7) | +4,03 | +3,25 | **+2,46** (2,2) | +0,88 | +1,41 | 57 % |
| CME | +1,67 | +1,67 (3,0) | +1,66 | +0,85 | **+0,05** | −1,56 | +0,10 | 61 % |

- `canal_op` reproduce el pre-registro (n 742–746 frente a 745–747; la diferencia es de selección).
- En las velas reales, el minuto de la ruptura y los huecos pesan casi nada (honesto a 0 pb ≈
  `canal_op`). Lo que decide es el **deslizamiento**: cada pb por llenado de stop quita ≈ 1,6 pb
  (la entrada siempre, y el stop en el 55–61 % de las operaciones).
- Con 1 pb, tres de las cinco plazas se quedan en cero.

## 4. El placebo temporal (criterio 2)

La misma regla, en las mismas fechas, de ±1 h a ±12 h de cada apertura cada 15 min (sin las
operaciones a menos de 45 min de una apertura): 78–83 horas placebo por plaza.

| Plaza | apertura, `canal_op` | placebo, media ± sd | placebos que pasan sin costo | apertura con 1 pb | placebo con 1 pb | pasan con 1 pb | percentil de la apertura con 1 pb (pb · anchos) |
|---|---|---|---|---|---|---|---|
| Tokio | +1,54 | +1,38 ± 0,76 | 54/81 | −0,05 | −0,19 | 1/81 | 62 · 52 |
| Hong Kong | +2,23 | +1,38 ± 0,75 | 53/81 | +0,67 | −0,20 | 1/81 | 89 · 91 |
| Londres | +1,57 | +1,46 ± 1,00 | 47/78 | −0,09 | −0,13 | 2/78 | 54 · 44 |
| Nueva York | +4,14 | +1,27 ± 1,26 | 47/80 | +2,46 | −0,33 | 3/80 | 99 · 98 |
| CME | +1,67 | +1,17 ± 0,77 | 49/83 | +0,05 | −0,41 | 3/83 | 73 · 67 |

- **El bruto positivo no es de la apertura: sale a cualquier hora.** Con `canal_op`, a una hora
  cualquiera la ruptura gana +1,2 a +1,5 pb y la regla «pasa» sin costo en 47–54 de cada ~80
  horas. Que las 5 plazas dieran bruto positivo era lo esperable, no un hallazgo.
- Con 1 pb de deslizamiento, las horas placebo caen a −0,1…−0,4 pb y pasan 1–3 de ~80, lo que
  daría el ruido al 2,5 %. **Ese bruto genérico mide lo mismo que ≈ 1 pb por llenado de stop.**
  Las velas de 1 m no distinguen si es deslizamiento que el simulador no cobra o un impulso real
  de las rupturas a cualquier hora. En los dos casos, no es de la apertura.
- Lo único que se separa de su placebo es **Nueva York**: +2,46 pb con 1 pb de deslizamiento
  (t 2,2; percentil 99 en pb y 98 en anchos, así que no es solo que su canal sea el doble de
  ancho), y algo Hong Kong (+0,67, t 1,1). Pero Nueva York se mira después de ver las cinco: con
  Holm sobre 5 plazas, t 2,2 no llega. Y +2,46 pb está muy por debajo del costo.

## 5. Una cosa más del costo

`prereg_apertura_v1` cobra a `canal_ruptura` el costo de órdenes límite (6,3 pb ida y vuelta).
Pero la entrada al romper el borde es una orden de tipo stop, que toma liquidez (4,5 pb), y la
salida por stop también. Solo el objetivo es límite (1,8 pb). Con un 58 % de stops, el costo medio
real es ≈ 4,5 + 0,42 × 1,8 + 0,58 × 4,5 ≈ **7,9 pb**, no 6,3. No se cambia: está congelado.

## 6. Lo que queda para la ◆ (criterio 5)

La candidata **pierde la razón por la que lo era**. Su «bruto positivo en las 5 plazas» sale
igual a cualquier hora, y es del tamaño de ≈ 1 pb de deslizamiento por llenado. La única plaza que
se separa (Nueva York) da +2,46 pb brutos frente a ≈ 7,9 pb de costo. El veredicto congelado
saldrá NO PASA por el costo, pero no hace falta esperar a 2027-11-24 para saber que no hay patrón
de apertura operable.

**◆ del usuario (2026-11-28): «Sí, ciérrala».** `canal_ruptura` queda rechazada y la línea de
T211 deja de medirse (T211 ☑). La tarea programada `EIM - seguimiento del patron de apertura
(T211)` quedó **desactivada**, no borrada. `prereg_apertura_v1`, su huella y
`data/apertura/aperturas.jsonl` siguen intactos. En el registro de T216, `t211_apertura` se queda
como trampa documentada (sigue sin pasar, `fix` = línea cerrada) y `t225_ruptura_honesta` es la
vara para cualquier bruto de rupturas de 1 m que se mida en adelante.

## 7. Las otras variantes y los límites

- `contra_a_3m` entra a la apertura de una vela y sale al cierre de otra: no tiene órdenes de tipo
  stop, así que este sesgo no la toca.
- `canal_rebote` entra con una orden límite (llenarla al nivel es correcto) pero sale por stop al
  nivel exacto: tiene la mitad del sesgo, a su favor. Su bruto ya era negativo en las 5 plazas
  (−0,71 a −4,67 pb), así que con el sesgo quitado sería peor. Se deja de medir con la línea.
- **Lo que no se midió:** el deslizamiento real de BTCUSDT en una ruptura de 1 m, que hace falta
  para separar «deslizamiento no cobrado» de «impulso real de las rupturas a cualquier hora». Pide
  operaciones sueltas (`aggTrades`) o el libro. Anotado en `PLAN/BACKLOG.md`, sin tarea: hoy no hay
  ninguna estrategia de rupturas de 1 m que lo necesite.
- Las mediciones sintéticas corrieron en tandas cortas de un proceso (`priority run batch`). La
  línea base y el placebo fueron por la cola (`t225-linea-base`, 90 s).
