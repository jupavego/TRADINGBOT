# T216 · Prueba de nulidad obligatoria: lo que salió al pasar las medidas por datos sin señal

**Fecha:** 2026-11-28, desde `juanpablo-cpu`. **Modo: SIMULADO.** Solo análisis (T145 D): no se
cambió ninguna medida por lo que dijera su nulidad, ni se tocó `ExecParams.htf`, `vetoes.py`,
`params_fingerprint`, el libro ni la corrida de T31. Lo único que cambia en el código existente es un
`TypeError` de formato (§5).

## 1. Lo construido

- `v2/eim/analytics/nulls/__init__.py`: las tres nulidades, funciones puras (`noise_fpr`,
  `permutation_fpr`, `placebo_fpr`, más el bucle común `fpr`) y `NullResult`. La tolerancia sale de
  una binomial: pasa quien cabe en el percentil 99 con su nivel y sus repeticiones.
- `nulls/cases.py` y `nulls/cases_calib.py`: un caso por medida. Arma una base sintética con la
  forma de los datos de noviembre y llama a la **función real** de la medida.
- `nulls/registry.py`: el registro de las 8 medidas, con nombre, módulo, función, nulidad, nivel,
  mínimo detectable, qué decide y qué oportunidades sostiene. Lleva además la huella del código y
  la regla escrita. `python -m eim.analytics.nulls` lo corre y escribe
  `v2/reports/nulls/nulidad_<fecha>.{json,md}` (la de hoy, versionada: `nulidad_2026-11-28`).
- `audit/nullity.py`: el sello del informe. Columna «Nulidad (T216)» en las oportunidades,
  líneas junto a la calibración, al contraste y al signo de las puertas, §7 con el registro y
  línea `NULIDAD:` en la consola.
- Pruebas: `v2/tests/analytics/test_t216_nulls.py` (19 pruebas, ≈ 15 s). Recorren el registro en
  cada gate y fallan si una medida no declara nulidad o si da más falsos positivos de los que
  declara.

## 2. La corrida publicada (2026-11-28, semilla 216)

| Medida | Tarea | Nulidad | Falsos positivos | Admisibles | Estado |
|---|---|---|---|---|---|
| Signo de cada puerta (desde el giro) | T215 | ruido | 4/400 (1,0 %) | ≤ 31 | pasa |
| Los dos lados, agrupados por vela | T215 | permutación por vela | 10/400 (2,5 %) | ≤ 31 | pasa |
| Bruto por estrategia con Holm | T175 | ruido (forma de la escalera) | 7/400 (1,8 %) | ≤ 31 | pasa |
| Variante frente a oficial, emparejada | T175 | permutación dentro del par | 22/400 (5,5 %) | ≤ 31 | pasa |
| Sesgo de escenario con muestra efectiva | T175 · T160 | ruido (pronóstico calibrado) | 14/400 (3,5 %) | ≤ 31 | pasa |
| Brier skill «mejoran» (> 0,02) | T19 · T160 | permutación de días | 76/1000 (7,6 %) | ≤ 67 | **no pasa** → T224 |
| ECE frente al 0,05 del vigía | T184 · T19 | ruido (pronóstico calibrado) | 139/400 (34,8 %) | ≤ 31 | **no pasa** → T224 |
| Bruto de `canal_ruptura` (simulador `canal_op`) | T211 | ruido (velas realistas) | 98/100 (98 %) | ≤ 7 | **no pasa** → T225 |

Las cinco que pasan son las que **sostenían decisiones** en las auditorías de noviembre. Su
nulidad confirma lo que T175 y T215 ya habían corregido a mano.

## 3. Las tres que no pasan

**ECE del vigía (T184).** `WatchParams.ece_warn = 0,05` pide «vigilar» desde una muestra efectiva
de 20. Con un pronóstico **perfectamente calibrado** (deriva diaria conocida, probabilidades de
«bull» entre ≈ 0,15 y 0,45, 750 pronósticos a 25 velas = muestra efectiva 30), el ECE pasa de 0,05
en el **34,8 %** de las muestras. El ECE tiene sesgo al alza con poca muestra, y un umbral fijo no lo
corrige. De paso: con probabilidades constantes el ECE de 10 tramos es **degenerado** (los tres
escenarios caen en el mismo tramo y sale 0 exacto), y por eso la nulidad necesita probabilidades que
varíen.

**Brier skill (T19, T160).** `calibration.verdict` dice «las probabilidades mejoran a la caminata
aleatoria» con skill > 0,02, sin error típico. Con los días de pronóstico barajados frente a los de
resultado (no queda ninguna información y se conserva cuánto varían y cuánto persisten), el skill
pasa de 0,02 en el **7,6 %** de 1 000 permutaciones, frente al 5 % declarado.

**El simulador de las variantes de canal (T211).** Es el hallazgo grave. Dos construcciones de
la vela de 1 m, sobre la misma caminata pura (σ = 6 pb/min, 3 000 aperturas independientes, sin
costo):

| Vela | n | bruto medio | t |
|---|---|---|---|
| alto y bajo sacados al azar alrededor de apertura y cierre | 2 903 | +0,10 pb | +0,43 |
| alto y bajo del camino que recorre el minuto (10–20 sub-pasos), como una vela real | 2 963 | **+1,21 pb** | **+5,71** |

Con velas realistas, `canal_op(..., "ruptura")` **gana sin ninguna señal**, y la regla congelada de
`prereg_apertura_v1` (t ≥ 2 con la n mínima de 650) daría PASA sin costo en 98 de 100 muestras de
ruido. Lo probable, sin confirmar, es que el simulador no mire lo que pasa **dentro del minuto de
la ruptura**: entra al nivel del borde y empieza a buscar objetivo y stop en el minuto siguiente,
así que no ve los stops que se tocan dentro de ese minuto, y el que salta el stop con hueco se llena
al nivel del stop y no peor. Como el stop está a media anchura y el objetivo a una entera, lo que no
ve son sobre todo pérdidas. Todo el simulador se mide en anchos del canal, así que el sesgo debe
escalar con la volatilidad por minuto (≈ 0,2 σ). Eso no se ha medido con otra σ.

Lo que implica:
- El «único bruto positivo en las 5 plazas» (+1,55 a +4,14 pb) que hizo de `canal_ruptura` la
  candidata del pre-registro es **compatible con ser entero este artefacto**. Hasta medirlo con las
  velas reales no es un hallazgo.
- El veredicto congelado hoy lo protege **el costo** (6,3 pb ida y vuelta por encima de un sesgo de
  ≈ 1–3 pb), no la medida. Con más volatilidad por minuto, el sesgo podría superar al costo y la
  regla pasaría con ruido.
- `prereg_apertura_v1` no se toca: está congelado y cualquier cambio es otra versión con otro reloj.
  Medirlo sobre las velas reales (placebo temporal en horas que no son aperturas), corregir el
  simulador y, si la candidata se cae, la ◆ de la versión 2 o cerrar la línea: **T225**.

## 4. Los controles sesgados a propósito (criterio 6)

- **El método de T212 §5** (retorno a 24 h de todas las velas de cada tramo, promediado) sobre la
  misma base de ruido: la mayoría de las 40 repeticiones «distinguen». Midiendo desde el giro
  (`gate_sign`), la medida pasa. Es el caso de las 10 de 12 caminatas, ya como prueba.
- **El contraste de lados por idea** (sin agrupar por vela), con el lado barajado por vela: ve
  señal en el **21 %** de las permutaciones. Agrupado, en el 4 % con 100 repeticiones y en el 2,5 %
  con 400. Es la trampa que T215 evitó agrupando.

## 5. Un arreglo de paso

`levers.calibration_opps` fallaba con `TypeError` si el acierto direccional era `None` (sin ningún
pronóstico con dirección): `d.get('accuracy', 0)` devuelve `None` cuando la clave existe. Pasa a
`d.get('accuracy') or 0` en sus dos líneas, y lo mismo en la línea de calibración del informe. No
cambia ninguna cifra.

## 6. Límites declarados

- Las bases son **sintéticas** (las pruebas no usan la red ni el disco). Tienen la forma medida en
  noviembre, pero no la serie real. El placebo sobre las velas reales lo hace T225 para la apertura.
- La huella que marca una medida como «caducada» mira la función de la medida y el módulo de su
  caso, no las funciones auxiliares. Eso lo cubre el gate, que vuelve a correr cada nulidad.
- Una lección del primer intento con la apertura: un placebo sobre **una sola** base fija da
  repeticiones correlacionadas (desplazar 200 veces la misma serie son pocas muestras
  independientes), y la tolerancia binomial deja de valer. Con datos sintéticos se genera una base
  nueva en cada repetición.
- El equipo estaba con 0,7 GB libres de 16 y con la cola parada (`gate-t222` fallido tras 2,9 h y
  5 pausas, `gate-t223` esperando margen). Las mediciones se hicieron en tandas cortas, un proceso
  y menos de 200 MB, con `priority run batch`. La corrida de prueba en la cola se canceló.

## 7. Qué se abre

- **T224** (fase 33): los umbrales de calibración con su muestra. El ECE del vigía y el «mejoran»
  del Brier skill, juzgados contra su propia nulidad y no contra una cifra fija.
- **T225** (fase 33): el simulador de las variantes de canal, medido sobre las velas reales y
  corregido. Si la candidata se cae, ◆ del usuario sobre `prereg_apertura_v2` o cerrar la línea.
