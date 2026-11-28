# T224 · Los umbrales de calibración, con su muestra

**Fecha:** 2026-11-28, desde `juanpablo-cpu`. **Modo: SIMULADO.** No se recalibra el pronóstico
(T160 cerró esa línea), ni se cambian su horizonte, sus escenarios o su motor, ni se toca la corrida
de T31. Lo que cambia es **cómo se juzga** la calibración que ya se mide.

## 1. El problema (de T216)

Con muestra efectiva 30, la de noviembre, los dos umbrales fijos veían señal en el ruido:

- **ECE > 0,05** («calibración imperfecta» en la pestaña, «vigilar» en el vigía de T184): un
  pronóstico **perfecto** lo pasaba en el 34,8 % de las muestras. El ECE tiene sesgo al alza con
  poca muestra.
- **Brier skill > 0,02** («las probabilidades mejoran a la caminata aleatoria»): un pronóstico
  **sin información** lo pasaba en el 7,6 %, frente al 5 %, porque el skill no llevaba su error.

## 2. Lo construido

`v2/eim/forecast/calib_null.py`, puro y vectorizado (una llamada a `summarize` tarda decenas de
milisegundos más):

- **`ece_null`** (criterio 1): los cuantiles del ECE de un pronóstico perfecto **con las mismas
  probabilidades y la misma muestra**. Los resultados se remuestrean desde las probabilidades del
  propio pronóstico. Como los horizontes se solapan, el de cada origen sale de la suma móvil de un
  horizonte de una caminata latente: los orígenes vecinos comparten casi todo su camino, como en
  vivo. Los escenarios van en su orden natural (bear < neutral < bull), con la misma regla de
  tramos que `calibration_curve`. Semilla fija: la misma muestra da siempre el mismo umbral.
- **`skill_ci`** (criterio 2): IC 95 % del Brier skill por bloques móviles de un horizonte
  (bootstrap), con el valor crítico de una t con tantos grados de libertad como bloques menos uno.
- `calibration.summarize` publica los dos junto al ECE y al skill (`ece_null`, `brier_skill_ci`).
  Las frases de `verdict`, que la pestaña ya enseña, los llevan dentro: «mejoran» solo si el IC
  excluye el 0; «calibración imperfecta» solo si el ECE pasa el p95 de su nulidad. Si no, dicen
  que está dentro de lo que da un pronóstico perfecto con esa muestra.
- **Vigía, versión nueva** (criterio 3): `WatchParams.version = "2026-11-28"`, con la historia en
  `calib_watch.VERSIONS`. «Vigilar» si el ECE pasa el p95 de su nulidad y «alerta» si pasa el p99.
  Antes eran 0,05 y 0,10 fijos. Cada revisión guarda su `params_version` y su `ece_null`/IC en
  `data/calibration/watch.jsonl`, que solo se añade: las revisiones de antes se quedan como
  estaban. La interfaz no cambia de código, porque ya pinta los motivos y el veredicto.
- Un caso límite: si todas las probabilidades caen en el mismo tramo (1/3 constante, por ejemplo),
  el ECE de tres clases es 0 por construcción, el real y el de la nulidad. Un residuo de redondeo de
  1e-14 disparaba la alerta; `calib_null.exceeds` compara con una tolerancia de 1e-9.

## 3. Falsos positivos y potencia

Bases del caso de T216 (`nulls/cases_calib.py`: un pronosticador que conoce la deriva diaria, 750
pronósticos a 25 velas = muestra efectiva 30). Medido con 200 muestras:

| | Regla de antes | Regla nueva |
|---|---|---|
| ECE de un pronóstico perfecto | > 0,05 en 64/200 (32 %) | > su p95 en 5/200 (2,5 %) |
| Brier skill sin información | > 0,02 en 15/200 (7,5 %) | IC excluye el 0 en 0/200 |

Potencia del ECE frente a un pronóstico descalibrado de verdad (probabilidad pasada de «bear» a
«bull», 40 muestras por casilla):

| Sesgo | muestra efectiva 30 | muestra efectiva 120 |
|---|---|---|
| +5 pp | 3/40 | 2/40 |
| +10 pp | 8/40 | 23/40 |
| +15 pp | 22/40 | 39/40 |
| +20 pp | 29/40 | 40/40 |

Potencia del «mejoran» con muestra efectiva 30: un pronóstico con la información de una deriva
diaria de 0,0004 por vela «mejora» en 23 de 100 muestras, y con 0,0008 en 55 de 100.

**Lo que esto quiere decir:** con la muestra de hoy, la calibración solo puede ver desvíos
grandes. Un sesgo de 10 pp en un escenario pasa desapercibido 4 de cada 5 veces, y eso es la
muestra, no la regla. La regla de antes «veía» más porque veía también lo que no había.

## 4. En el registro de T216 (criterio 4)

Corrida `t224-nulidades` por la cola (`python -m eim.analytics.nulls --solo
calib_muestra_efectiva,calib_ece,calib_brier_skill`, 90 s), en `v2/reports/nulls/nulidad_2026-11-28.md`:

| Medida | Antes (T216) | Ahora | Admisibles | Estado |
|---|---|---|---|---|
| `calib_ece` (vigía, nivel 5 %) | 139/400 (34,8 %) | **11/400 (2,8 %)** | ≤ 31 | pasa |
| `calib_brier_skill` («mejoran», nivel 2,5 %) | 76/1000 (7,6 %) | **2/1000 (0,2 %)** | ≤ 37 | pasa |
| `calib_muestra_efectiva` (sin cambios, vuelta a correr porque cambió su caso) | 14/400 | 14/400 (3,5 %) | ≤ 31 | pasa |

Las dos quedan con `passes=True` y sin `fix`. El nivel del skill pasa al 2,5 %, el de que un IC
95 % excluya el 0 por arriba. Ya pasan 8 de las 9 medidas del registro. La que no,
`t211_apertura`, es la trampa documentada de una línea cerrada (T225).

## 5. Fuera de alcance

- El **pinball skill** de la distribución terminal sigue con su 0,02 fijo en `verdict`, y no está
  en el registro: sale «sin nulidad». Anotado en `PLAN/BACKLOG.md`.
- El suelo del vigía para «peor que la caminata» (`skill_floor = −0,05`) sigue fijo. No afirma
  una mejora, y por eso no estaba en el registro. Anotado también.
- La suma móvil de la nulidad supone un pronóstico por vela. Con huecos en los pronósticos
  persistidos el solape real es menor, y el umbral, algo más ancho de lo justo (conservador).
