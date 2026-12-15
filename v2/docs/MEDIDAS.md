# Medidas y su nulidad (T216)

**Regla.** Una cifra que llega a un informe o sostiene una decisión tiene que haber pasado por
datos **sin señal** y no haber visto señal en ellos más a menudo que su nivel. Una cifra sin
nulidad pasada —o cuya nulidad no pasa, o cuya medida cambió desde que la pasó— sale marcada
**«sin nulidad»** y no sostiene una decisión ni cierra una tarea.

Por qué: el 2026-11-26, al escribir la prueba de ruido de T215, salió por casualidad que el método
con que T212 §5 juzgó el signo de las puertas —promediar el retorno a 24 h de **todas** las velas
de cada tramo— daba «la puerta distingue al revés» en **10 de 12 caminatas aleatorias puras**. La
ventana de las últimas velas del tramo cae ya al otro lado del giro, y un giro es por construcción
una vuelta del precio. Ese artefacto vivió **tres días** como doctrina en la skill
`eim-auditoria` («las lentas sí distinguen») y era la cifra que habría justificado tocar la puerta.
Nada lo detectó. Midiendo desde el giro, 0 de 12.

## Las tres nulidades (`eim/analytics/nulls/__init__.py`)

| Nulidad | Qué hace | Cuándo |
|---|---|---|
| `noise_fpr` (ruido) | series sintéticas con la volatilidad de la real; con `fat_tails`, remuestreando sus cambios sin su media | precios, retornos, brutos: «¿esto ve señal en una caminata?» |
| `permutation_fpr` (permutación) | baraja las etiquetas (lado, estado de la puerta, régimen, variante/oficial); con `blocks`, cada bloque se mueve entero | una diferencia entre grupos; **por bloques** si las observaciones de un bloque no son independientes (ideas de una misma vela, las dos mesas de un par) |
| `placebo_fpr` (placebo temporal) | desplaza la señal en el tiempo, lejos de su sitio | un efecto ligado a un instante (aperturas, giros, eventos) sobre los datos reales |

Cada una devuelve un `NullResult`: repeticiones, falsos positivos, nivel declarado y si pasa. La
tolerancia es la de una binomial: pasa si los falsos positivos caben en su percentil 99 con ese
nivel y esas repeticiones (al 5 %: ≤ 31 de 400, ≤ 67 de 1 000).

## El registro (`eim/analytics/nulls/registry.py`)

Cada medida declara nombre, módulo y función, nulidad, nivel, mínimo detectable, qué decide y con
qué oportunidades de la auditoría sale. Su caso (`cases.py`, `cases_calib.py`, `cases_utility.py`…) arma una base
sintética con la **forma** de los datos reales y llama a la **función real**, sin copiarla.

- `tests/analytics/test_t216_nulls.py` recorre el registro en cada gate y **falla** si una medida
  no declara nulidad, o si la que dice pasarla da más falsos positivos de los admisibles.
- Una medida que **no pasa** se registra igual, con `passes=False` y la tarea que la arregla
  (`fix`). La prueba exige que siga sin pasar, para que la declaración no envejezca.
- `python -m eim.analytics.nulls` corre el registro completo y escribe
  `reports/nulls/nulidad_<fecha>.{json,md}` con la fecha y la huella del código de cada medida
  (la auditoría lee la más reciente; la fecha en el nombre evita ensuciar un archivo versionado). Es
  ligero (≈ 1 min, un proceso), pero con los servicios en marcha va por la cola o con
  `python -m eim.operation.priority run batch --`. Con `--solo id,id` corre esas y conserva las
  demás.

**Medida nueva** (o cambiada): una entrada en `REGISTRY` con su caso, una pasada por el gate y
`python -m eim.analytics.nulls --solo <id>`. La auditoría marca «caducada» la medida cuyo código
cambió desde su corrida (huella de la función y del módulo de su caso). La huella no ve los
cambios en funciones auxiliares: eso lo cubre el gate, que vuelve a correr cada nulidad.

## Dónde se lee

- **Auditoría** (`python -m eim.analytics.audit`): columna «Nulidad (T216)» en las oportunidades,
  una línea junto a la calibración, al contraste de los lados y al signo de las puertas, la §7
  con el registro entero y la línea `NULIDAD:` de la consola.
- **Estado de hoy**: la corrida más reciente de `v2/reports/nulls/` (la versionada más reciente es `nulidad_2026-12-14.md`). Lo medido al implementar T216 está en
  `PLAN/notas/T216_nulidad.md`.

## Trampas que la nulidad ya cazó

1. **Promediar las velas de un tramo** para juzgar una puerta (T212 §5): 10 de 12 caminatas.
2. **Contar ideas solapadas como independientes** (contraste de lados por idea): con el lado
   barajado por vela da señal en el 21 % de las permutaciones; agrupado por vela, en el 2,5 %.
3. **Un umbral fijo sin corrección por muestra** en la calibración: con muestra efectiva 30, el
   ECE de un pronóstico perfecto pasa el 0,05 del vigía en el 35 % de las muestras, y un
   pronóstico sin información «mejora a la caminata» (skill > 0,02) en el 7,6 %. T224 los juzga
   con su muestra (`eim/forecast/calib_null.py`): el ECE contra el p95 del de un pronóstico perfecto
   con las mismas probabilidades y la misma muestra (2,8 %), y «mejoran» solo si el IC 95 % del
   skill por bloques de un horizonte excluye el 0 (0,2 %). Con muestra efectiva 30 la calibración
   solo ve desvíos grandes: un sesgo de 10 pp pasa desapercibido 4 de cada 5 veces.
4. **Un simulador que gana sin señal**: el de las variantes de canal de T211, sobre ruido puro con
   velas que salen de su propio camino (10 sub-pasos por minuto), gana +1,21 pb por operación
   (t 5,71). T225 aisló por qué: llena **al nivel exacto** la entrada por ruptura y el stop, que
   son órdenes de tipo stop y se llenan al primer precio más allá del nivel. Gana lo que esas
   órdenes se deslizan de verdad, cae como 1/√(saltos por minuto) y en un camino continuo queda en
   +0,13 pb. Lección general: **un llenado «al nivel» es el mejor posible para una orden de tipo
   stop**, no el conservador. El simulador honesto (`apertura_sim.ruptura_op`) declara el
   deslizamiento y pasa su nulidad (`t225_ruptura_honesta`).
5. **Un IC t de Student con R de escalera y poca muestra** (T232, M2): con 30 operaciones por
   regla y Bonferroni entre 9, sobre R de media cero con la forma de la escalera (muchas ganancias
   pequeñas, pocas pérdidas de casi 1 R) el IC excluía el 0 en el 4,25 % de las muestras frente a
   un nivel de 1,67 %, y siempre **al alza**: una muestra con pocas pérdidas sale con media alta y
   desviación baja. Con 60 tampoco pasa; con 120, sí. El bootstrap-t (studentizado) da 0 de 400
   (`t232_regla_neta`). Lección: con R asimétrico y n pequeño, el IC t «ve» reglas que ganan.
6. **Un A/B que «pasa» si su IC contiene la estimación previa** (T135, criterio 7 de §5.4): la
   regla congelada (ΔE[R] > 0 y el IC 95 % por días contiene el +0,049 de T134) no pide que el IC
   excluya el 0. Con el signo de cada día barajado sobre los pares reales, a una M8 sin efecto le
   dice PASA el **10 %** de las veces (`t135_veredicto`); con un IC más ancho, el 23 %. Dio PASA
   y no se cita. Lo citable es el IC por días excluyendo el 0 (`t135_ic_dias`, 3,75 % frente al
   2,5 %: algo estrecho con 29 días) y la **p exacta por días** (0,036). Lección: un pre-registro
   de A/B tiene que pedir que el efecto se distinga de 0, no solo que sea compatible con lo
   esperado; y con menos de ~30 bloques, la p exacta por permutación manda sobre el bootstrap.
7. **Un bootstrap por días sueltos cuando los días se parecen** (T187–T189): el IC al 98,33 % por
   bloques de día con que `paper.asymmetry` iba a adoptar reglas **solo** da PASA sin efecto el
   **7,8 %** de las veces en T189 a 1 h (78 de 1 000) frente al 2,5 % que promete con sus tres
   miradas, y el 7,6 % sobre ideas reales por semanas enteras; con los días sueltos, el 2,8 %
   (`t187_veredicto`, **no pasa**). El ahorro de una orden límite sube y baja con la volatilidad y
   el fin de semana, y unas pocas velas al mes lo deciden. El pre-registro está congelado y no se
   arregla: desde el 2026-12-11 (◆) el vigía solo avisa (`PLAN/notas/T187_nulidad.md`). Lección: el
   bloque tiene que ser más largo que la racha, y una medida que **adopta sola** pasa su nulidad
   antes de encenderse, no después.
8. **Una dmd que supone operaciones independientes** (T210): las del libro cierran ≈ 24 por día y
   comparten el camino del BTC (ICC 0,091 en el libro del 2026-12-14). Con un choque común por día
   de esa forma, la lectura «el ΔE[R] semanal supera su dmd» sin corregir da giro sin efecto el
   **18 %** de las veces y «el E[R] se distingue de 0» el **14 %**, frente al 5 % prometido; con el
   efecto de diseño 1 + (n̄ − 1)·ICC, el 0,75 % y el 3,25 % (`t210_giro_semana` y `t210_er_cero`,
   corrida del 2026-12-14: 3/400 y 13/400). Lección: la unidad independiente es el día, no la
   operación; la dmd real de una semana es ≈ 0,24–0,27 R/op, el doble de la que se citaba.

## Las cifras que cierran decisiones, re-derivables (T218)

La nulidad dice si un **método** distingue señal de ruido; no dice si una **cifra concreta** se
puede volver a sacar. Hasta T218, las cifras que sostienen las decisiones vinculantes de §0 de la
skill `eim-auditoria` (0 de 520 versiones, 87 salidas rechazadas, familia de Holm 841, ECE 0,024…)
estaban escritas en notas sin el comando que las produjo, y una de ellas (−0,180 % de T212 §5) era
un artefacto que pasó tres días como doctrina.

- **Inventario**: `v2/reports/cifras/inventario.json` (índice generado: `PLAN/CIFRAS.md`). Por
  cada decisión, las cifras que la sostienen; por cada cifra, valor, unidad, fecha, commit,
  comando exacto, datos, equipo donde viven, nulidad de T216 (o por qué no aplica) y estado:
  **re-derivable** (`verify` la recalcula con el disco), **con coste** (banco o backtest: se
  comprueba su informe y rehacerla se programa aparte), **viva** (libro, funding: la re-deriva
  cada auditoría y se mira su condición), **sin fuente** o **artefacto** (no se citan).
- **Re-derivar**: `python -m eim.analytics.figures verify` (ligero; con los servicios en marcha,
  con `python -m eim.operation.priority run batch --`). Escribe
  `reports/cifras/verificacion_<fecha>.{json,md}` y sale con 1 si hay un desvío, un registro que no
  cuadra, una condición que ya no se mantiene o datos perdidos en su propio equipo.
- **Consecuencia**: una cifra «sin fuente» o «artefacto» no se cita para cerrar nada ni para
  mantener una decisión cerrada; la decisión sigue vigente por la ◆ del usuario. Un desvío **no
  reabre** nada: se lleva al usuario como dato (y en entradas o en la puerta reabriría T139 y
  contaría en Holm).
- **Protocolo**: cerrar una tarea que produzca una cifra que sostenga una decisión obliga a
  añadirla al inventario (`figures check` y `render`); `python -m eim.continuity check` avisa de
  cada cifra citable que lleve más de un trimestre sin re-derivarse.
