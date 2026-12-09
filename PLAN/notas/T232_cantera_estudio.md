# T232 · punto 7 — ¿Llevar las reglas de los libros a la cantera para juntar muestra? (◆)

**Modo SIMULADO.** Estudio para una decisión del usuario; no se ha tocado la cantera. Cifras de
potencia sobre datos **sintéticos** (d ~ N(μ, 1 R)), nunca de mercado: las de la cantera con
`eim.nursery.calibrate.power` (las mismas reglas del escalafón de `cantera_v1`, 20 000
simulaciones, semilla 1702); las de M2 con su función real (`measures.boot_t_ci`, 200
simulaciones por casilla). Ritmo de muestra: libro central exportado por `juanpablo-cpu` el
2026-12-09 (`paper_ledger.parquet`), solo recuentos.

## Lo que hay hoy
- Las 9 versiones de la familia `literatura` (T54) ya operan **hacia adelante en la sombra**
  desde el 2026-10-22: 108 operaciones vividas de BTCUSDT en 45 días (≈ 2,4 por día entre las 8
  versiones con datos; 73 en los últimos 28 días). Las dos de 1 h concentran casi todo:
  `lit_envolvente@1h` 38, `lit_rsi_recruce@1h` 28; las de 4 h, entre 3 y 9.
- Desde T232, M2 las mide sola cada lunes, con miradas a 30, 60 y 120 operaciones y Bonferroni
  sobre las 9 (pre-registro §1–§3).
- `cantera_v1` (T170): familia fija m = 50 (42 dentro y 8 plazas de reserva), e-BH con q = 0,10
  (un ascenso en solitario exige e ≥ m/q = **500**), reloj de 182 días desde el alta
  (2026-11-17 → mirada final ≈ 2027-05-18), gemelos aleatorios pareados como control.

**Lo importante:** ninguna opción hace que las reglas disparen más. Disparan cuando el patrón
aparece (≈ 7 % de las velas) y llevan una operación a la vez por marco, en la sombra y en la
cantera igual. La cantera aporta **mejor estadística** (e-proceso válido en cualquier momento,
control por gemelos, ejecución más realista), no más operaciones. Lo único que daría más muestra
sería abrir más marcos o más símbolos, y los dos están cerrados por decisiones previas (15 m:
costo de 0,48 R por operación, T48b/T54; solo BTCUSDT, decisión del 2026-11-18).

## Opciones

### A · Plazas de reserva de `cantera_v1` — no la permite su pre-registro
Las 8 plazas son **solo** para reentradas (versión nueva de un prospecto dado de baja, también de
los descartados por el examen físico) o para los prospectos en reserva de T167, cada una con
causa nombrada y ◆. Las reglas de los libros no son ni lo uno ni lo otro: meterlas sería cambiar
`cantera_v1`, y por su propia regla eso es `cantera_v2` (reloj nuevo). Además m seguiría en 50
(umbral 500) y quedarían ≈ 160 días de fase:

| μ (R por op.) | 100 op. | 150 op. | 250 op. |
|---|---|---|---|
| 0,10 | 0,2 % | 0,5 % | 1,4 % |
| 0,25 | 6,5 % | 22 % | 56 % |
| 0,50 | 82 % | 99 % | 100 % |

Con ≈ 1 operación al día en la mejor regla, no llegaría a 250 antes de la mirada final.

### B · `cantera_lit_v1`: familia aparte, pre-registrada
Un pre-registro propio con las 9 versiones de T54 como familia (m = 9: umbral e ≥ **90**), su
reloj, sus cuentas en el libro de la cantera (`paper_cantera.duckdb`) y las mismas reglas del
escalafón y los gemelos. **No toca** a las 42 de `cantera_v1` ni su corrección: son familias
separadas. Potencia de un ascenso en solitario:

| μ (R por op.) | 60 op. | 100 op. | 150 op. | 250 op. | 400 op. |
|---|---|---|---|---|---|
| 0,10 | 0,3 % | 1,0 % | 2,3 % | 4,9 % | 9,7 % |
| 0,25 | 4,5 % | 20 % | 42 % | 75 % | 95 % |
| 0,50 | 58 % | 95 % | 100 % | 100 % | 100 % |

A favor: se puede mirar cuando se quiera sin gastar α (e-proceso), los gemelos restan lo que da
el mercado por el lado, y la ejecución es la de la cantera (maker en 1 h y 4 h, puerta de costo de
0,3 R, AUTO_ADAPT de costo y riesgo). En contra: no acelera la muestra; es trabajo nuevo
(pre-registro, alta, miembros con huella, revisiones) y carga en `juanpablo-cpu`, donde vive la
cantera; y con μ = 0,10 R tampoco se vería nada en meses.

### C · No hacerlo (seguir con M2 en la sombra)
Ya está en marcha y no cuesta nada más. Potencia de M2 en una mirada (bootstrap-t, Bonferroni
entre 9):

| μ (R por op.) | 30 op. | 60 op. | 120 op. |
|---|---|---|---|
| 0,10 | 1 % | 0 % | 2,5 % |
| 0,25 | 3 % | 10,5 % | 29 % |
| 0,50 | 31,5 % | 78 % | 99 % |

Primeras miradas: `lit_envolvente@1h` ya pasa de 30 (la hará la tarea automática en su primera
pasada), `lit_rsi_recruce@1h` en ≈ 3 días; las demás entre 1 y 25 meses.

## Comparación rápida
| | Muestra | Potencia a 120–150 op. (μ = 0,25) | Toca `cantera_v1` | Trabajo |
|---|---|---|---|---|
| A | igual | 6–22 % | sí (es `cantera_v2`) | medio |
| B | igual | ≈ 20–42 % | no | alto |
| C | igual | ≈ 29 % (120 op.) | no | ninguno |

## Recomendación (la decisión es tuya)
**C ahora**, y dejar B como confirmación: si una regla sale positiva en una mirada de M2, darla de
alta en una `cantera_lit_v1` pre-registrada para confirmarla con datos nuevos, gemelos y e-proceso
antes de acercarla a T49 y a los perfiles. A no es válida tal como está escrito `cantera_v1`.

## Decisión del usuario (2026-12-09): **C**
No se llevan las reglas de los libros a la cantera; siguen midiéndose solas en la sombra con M2 (re-medición de cada lunes). `cantera_v1` no se toca. **Disparador para reabrir B:** una ◆ de M2 con signo positivo para alguna regla (mirada que cumple el criterio del pre-registro §3) → proponer una `cantera_lit_v1` pre-registrada solo con esa regla, para confirmarla con datos nuevos, gemelos y e-proceso antes de acercarla a T49 y a los perfiles.
