---
name: eim-auditoria
description: Auditoría periódica de rentabilidad, riesgo y calibración del EIM (T159, fase 25) con poco gasto de tokens. Úsala cuando se pida «auditoría», «revisión periódica», «calibración», «cómo vamos», «oportunidades de mejora/rentabilidad», al cerrar una semana de T31, o cuando la tarea programada `eim-auditoria-semanal` (lunes 03:00 UTC) la lance.
---

# Auditoría periódica EIM (desde `v2/` de la carpeta principal, rama `main`)

**Modo: SIMULADO.** La auditoría es de solo lectura: no reinicia servicios, no toca `data/`, perfiles,
catálogo ni la corrida oficial de T31. Todo lo que encuentre termina en una tarea o en una ◆, nunca
en un cambio directo.

## 0. Lo que ya está decidido (no reabrir sin el usuario)

Esto resume 158 tareas. Si un hallazgo choca con una línea de esta tabla, se informa como dato y no se propone.

**Sus cifras, re-derivables (T218).** Cada decisión y cada cifra que la sostiene están en
`v2/reports/cifras/inventario.json` (índice legible: `PLAN/CIFRAS.md`) con su valor, fecha, commit,
el comando exacto que la reproduce, sus datos y su nulidad; `python -m eim.analytics.figures verify`
recalcula las que se pueden recalcular con el disco e informa de los desvíos
(`reports/cifras/verificacion_<fecha>.md`). **Una cifra «sin fuente» o «artefacto» no se cita para
cerrar nada ni para mantener una decisión cerrada**: estas decisiones siguen vigentes por la ◆ del
usuario, no por la cifra, y un desvío de la re-derivación se informa como dato, nunca reabre nada
(en entradas o en la puerta reabriría T139 y contaría en Holm). De estas cifras, solo el signo de la
puerta (`t215_signo_puerta`) y la mejora de M8 (`t135_ic_dias`) tienen nulidad registrada; por la
regla de T216 ninguna otra decide sola. El PASA de T135 salió de una regla que no pasa la suya
(`t135_veredicto`): no se cita.

| Tema | Decisión vigente | Dónde | Cifra (T218) |
|---|---|---|---|
| Para qué sirve el sistema | **D, solo análisis** (2026-11-10). Nada de operar con edge salvo que salte un disparador | T145, `reports/t145_clase_de_ventaja.md` | `t145_funding_btc_12m` viva (se re-deriva en cada auditoría) · `t145_l2_propio_dias` viva (se re-deriva en cada auditoría) · `t144_bruto_libro` viva (se re-deriva en cada auditoría) |
| Entradas direccionales | Cerrada con **P1** (vinculante, fecha límite 2027-05-06). Reabrir exige una fuente con ≥ 1 año de historia propia | T139 | `t139_recomendacion` re-derivable con coste · `t139_familia_holm` re-derivable con coste · `t215_signo_puerta_15m` re-derivable · `t215_signo_puerta_1h` re-derivable · `t212_signo_rapida_tramos` **artefacto** · `t212_signo_lenta_1h_tramos` **artefacto** · `t212_signo_lenta_4h_tramos` **artefacto** |
| Salidas | Ninguna de 87 variantes se adopta; la escalera sigue | T134 | `t134_rechazadas` re-derivable con coste |
| Apartar el stop / filtrar por costo | Cerrada: 0 de 520 versiones | T137 | `t137_validadas` re-derivable con coste · `t137_intentos` re-derivable con coste |
| M8 | Medida en papel (A/B de 4 semanas, cerrado 2026-12-09): en datos nuevos mejora a la escalera **solo por costo** (+0,027 R, IC por días [+0,0002, +0,055], p exacta 0,036) y sigue perdiendo; **no se adopta** | T135 | `t135_delta_m8` re-derivable con coste |
| Qué se adapta solo | **Solo costo y riesgo**, con umbral escrito en `AUTO_ADAPT` (`eim/paper/t143_config.py`) y en la corrida aparte `t143` | T143, memoria «automejora acotada» | sin cifra: la sostiene ◆ del usuario (automejora acotada); el umbral es configuración, no una cifra medida |
| Universo de resultados | Libro de los 4 perfiles, vivas, con peso, **sin `retro`** (`counts_as_result`) | T144 | sin cifra: la sostiene definición de T144 (`counts_as_result`) |
| Al cerrar T31 (2026-11-27) | Encender `risk_includes_costs` y el freno gradual; decidir si la variante t143 pasa a oficial | `PLAN/T31.md`, T136 | sin cifra: la sostiene plan de T31 y T136 (fecha, no cifra) |
| Dinero real | Imposible: puerta T27 no pasa | T27, T31 | `t27_c2_p_holm_btc` re-derivable con coste |
| Puerta alternativa | ◆ **cerrada por el usuario** (2026-11-26): no se pre-registra, ni en sombra. Las puertas lentas giran 3 y 1 vez en 98 d: nada medible | T215, BACKLOG T159 | `t215_giros_1h` re-derivable · `t215_giros_4h` re-derivable |
| Nulidad obligatoria | Una cifra **sin nulidad pasada** (columna «Nulidad (T216)» y §7 del informe) no sostiene una decisión ni cierra una tarea: se informa y nada más | T216, `v2/docs/MEDIDAS.md` | sin cifra: la sostiene regla escrita (T216, `CLAUDE.md`); sus medidas se re-derivan con `python -m eim.analytics.nulls` |
| Multiplicidad | Todo intento cuenta en Holm (familia 841) | T49, T139 | `t139_familia_holm` re-derivable con coste |
| Calibración | Recalibrar cerrado: M1 y M2 fallaron su pre-registro; el motor está casi calibrado en el banco (ECE 0,024) y los desvíos en vivo son de régimen | T160 | `t160_ece_banco` re-derivable con coste · `t160_metodo_adoptado` re-derivable con coste · `calib_n_efectiva` viva (se re-deriva en cada auditoría) |
| Foco | Solo BTCUSDT | T122 | sin cifra: la sostiene ◆ del usuario (T122, 2026-10-22) |

**Lectura honesta de «rentabilidad»:** el bruto del libro es ≈ 0 R. Las palancas de costo y riesgo
solo **reducen la pérdida**; no crean ventaja. Lo que podría cambiar el signo son los **disparadores
de T145** (funding ≥ 4 % anual en 12 m → reabrir carry; 1 año de L2 propio → valorar microestructura)
y la calidad del análisis (calibración), que es el producto bajo la decisión D. Dilo así en el informe.

## 1. Línea base (primera auditoría, 2026-11-11, `reports/audit/audit_2026-11-11.json`)

n = 250 · E[R] −0,131 R (IC −0,233 … −0,030) · bruto −0,009 · costo 0,123 R (14,4 pb) · acierto 68,0 %
frente a un equilibrio del 77,4 % · PnL −1 674 USDT con 1 795 de fricción · entradas límite −0,050 R
frente a mercado −0,174 · 15 m es el marco menos malo (+47,6 USDT) aunque es el más caro · variante
t143 con n = 19 · funding 12 m BTC 3,54 % (**cerca** del 4 %), ETH 2,47 % · L2 propio 45 días · captura HFT
77,8 % de horas completas · calibración BTC 1 h: Brier skill −0,010, acierto direccional 40,7 %, «bull»
sobrestimado (27 % de probabilidad media frente a 15 % real).

**Segunda auditoría (2026-11-16, ya con T175):** n = 410 · E[R] −0,110 R (IC −0,179 … −0,042) ·
bruto +0,016 · costo 0,126 R · acierto 72,4 % frente a 81,1 % · PnL −2 552 USDT con 2 781 de
fricción · variante t143 **+0,011 R/op emparejada** (115 comunes; sin emparejar daba −0,032) ·
la variante sigue operando 15 m a 0,157 R vividos (agresivo 0,180) · funding 12 m BTC 3,51 % ·
calibración BTC 1 h: Brier skill −0,004, acierto direccional 46,8 %, n efectiva 29,5 («bear»
27 % frente a 45 %, dentro de 2 errores típicos) · BTC 4 h: n efectiva 4,2, no se lee.

**Tercera auditoría (2026-11-23):** n = 643 · E[R] −0,076 R (IC −0,124 … −0,028) · bruto +0,049 ·
costo 0,126 R · acierto 77,8 % frente a 83,9 % · PnL −2 585 USDT · 7 d: n = 233, E[R] −0,016 ·
funding 12 m BTC 3,435 % (sigue «cerca» del 4 %) · calidad HFT 0,972. Δ frente al 11-16: E[R] +0,034,
acierto +5,3 pts, PnL −33. **Ese «giro» no es medible** y la retroalimentación del 2026-11-23 lo dejó
escrito (`PLAN/notas/T210_utilidad_perfiles.md`): ΔE[R] W46 → W47 = +0,0485 ± 0,0845 (t = 1,12), la
diferencia mínima detectable entre dos semanas de ~230 operaciones es 0,121 R/op y lo observado pediría
≈ 12 semanas. Lo que mueve la utilidad es **cuántas operaciones tocan el tope completo** (29 de 233 en
W47 = −1 611 USDT frente a +1 490 de las otras 204), y los cuatro perfiles son **una apuesta con cuatro
tamaños** (587 de 643 operaciones cortas, 91 %), no cuatro muestras independientes.

**La puerta del marco mayor llega tarde y la rápida no informa (T212, 2026-11-23).** El lado del libro
lo fija `ProfileParams.htf` (15m → 1h EMA21/55, 1h → 4h EMA21/55, 4h → 4h EMA50/200) con el veto
`contra_tendencia`: 575 de 609 operaciones de BTCUSDT son cortas (94,4 %). Con el mínimo del 11-21 en
55 127 y el precio a +15,8 %, la puerta de 15m giró **35 h** tarde y las de 1h y 4h siguen bajistas tras
**758 y 718 h**; las aperturas posteriores al mínimo son 49, 45 cortas, **−731,7 USDT**. Antes de
proponer acelerarla: en los 95 días de velas de 1 h del disco la puerta rápida cambia **39 veces** y **no
distingue dirección** (retorno a 24 h: −0,338 % alcista frente a −0,158 % bajista), mientras las lentas sí
(+0,455 % y +0,234 %) — **las tres cifras son un artefacto del método** (inventario T218:
`t212_signo_rapida_tramos`, `t212_signo_lenta_1h_tramos`, `t212_signo_lenta_4h_tramos`, detectado el
2026-11-26) **y no se citan: T215 corrige el método, más abajo**. Acortar las EMAs cambia sesgo por ruido, y tocar la puerta **reabre T139 P1**: es
◆ del usuario, nunca una propuesta de la auditoría. Detalle: el universo oficial incluye 38 operaciones
de ETHUSDT (+255,1 USDT) del 10-21 al 10-28, anteriores al foco T122.

**Cuarta auditoría (2026-11-26):** n = 726 · E[R] −0,074 R (IC −0,118 … −0,030) · bruto +0,051 ·
costo 0,125 R · acierto 78,1 % frente a 84,2 % · PnL −2 915 USDT · 7 d: n = 250, E[R] −0,040 ·
funding 12 m BTC 3,477 % (sigue «cerca» del 4 %) · calidad HFT 0,958. Δ frente al 11-23: E[R] +0,002,
PnL −330: dentro del ruido.

**El lado del libro, medido (T215, 2026-11-26).** Si se pregunta por el sesgo —«muchos cortos, pocos
largos»— la respuesta son estas tres cifras y no hace falta rehacerla: **652 de 726 operaciones son
cortas (89,8 %)**, con 15 días seguidos sin una sola larga (11-08 → 11-22) y 19/236 en los últimos
7 días; **dos de las tres puertas de T212 no han girado en 34 días** (1h bajista 821 h, 4h bajista
781 h), así que los marcos 1h y 4h solo pueden vender, mientras la rápida giró **tres veces en
cuatro días** y sus 18 largos del 11-23 perdieron −302,4 USDT. **Y el sesgo no es la fuga:** en la
sombra sin veto (11-19 → 11-25) el lado largo rinde −0,333 R (n = 420) frente a **+0,156** del corto
(n = 667), diferencia −0,490 ± 0,154 y −0,530 ± 0,204 agrupando por vela de apertura; en el libro
oficial queda dentro del ruido (−0,165 ± 0,299). Operar más largos habría perdido más. El costo del
retraso que midió T212 sigue en pie y es compatible: el sesgo cuesta **en los giros**. Cambiar la
puerta sigue siendo ◆ del usuario (T139 P1). Detalle: `PLAN/notas/T215_sesgo_direccional.md`.
**Desde T215 esto no se mide a mano:** la auditoría lo trae en el encabezado («LADO: …»), en la
línea «PUERTAS: …» y en la §6 del informe.

**Corrección a §5 de T212, medida al implementar T215:** el signo de una puerta **no** se juzga
promediando todas las velas de sus tramos (la ventana de las últimas cae al otro lado del giro, y
así 10 de 12 caminatas aleatorias puras aparentan señal). Medido **desde el giro**, en los 98 días
de velas del disco **ninguna** de las tres puertas distingue dirección: 15m +0,220 % con mínimo
detectable ±1,157 % (40 giros), 1h +1,973 % ± 6,206 % (3 giros) y 4h sin muestra (1 giro)
(re-derivables: `t215_signo_puerta_15m`, `t215_signo_puerta_1h`, `t215_giros_1h`, `t215_giros_4h`). Ya no
vale decir «las lentas sí distinguen»: era el mismo artefacto con el signo a favor, y la falta de
giros es justo lo que haría inmedible cualquier puerta alternativa (T139 P1).

**Quinta trampa, de T210: leer una diferencia semanal sin su diferencia mínima detectable.** Con la
varianza de la escalera (sd ≈ 0,46 R) y operaciones independientes una semana distinguiría ≈ 0,12 R/op,
pero **no lo son**: las de un mismo día comparten el camino del BTC (ICC 0,091 con ≈ 24 por día,
efecto de diseño ≈ 3,1), así que la dmd real de un ΔE[R] semanal es **≈ 0,24–0,27 R/op** y la de
un E[R] de perfil ≈ 0,09–0,11. Cualquier Δ menor se informa «dentro del ruido» y no se convierte en
hallazgo, ni al alza ni a la baja. Desde T210 la herramienta lo trae hecho: dmd junto a cada E[R]
(tablas de §1 y consola), la tabla «últimos 7 días frente a los 7 anteriores» por perfil, la dmd
del cambio desde la auditoría anterior (`DESDE …: all.e_r +0.046 (dmd ±0.109: ruido)`) y, en el
semanal, la sección «La utilidad, con su potencia» (nulidades `t210_giro_semana` y `t210_er_cero`).
Un E[R] **frente a 0** no se lee así: una pérdida que su IC por días separa de 0 sale «frágil», no
«ruido» (2026-12-14: −0,064 R/op, IC por días −0,118 … −0,010, dmd ±0,078). El IC 95 % de siempre
supone operaciones independientes y es ≈ 1,7× estrecho; el bueno es el «por días». Y antes de
leer una utilidad por perfil, mira su **partición**: 207 topes completos (`SL`) dejaron −12 564 USDT
y el resto +8 505 (1 tope ≈ 6,6 ganancias); el signo lo ponen los topes, no la ventaja. Los
perfiles no son cuatro muestras: 90 % cortas y ρ̄ diaria +0,24 (≈ 2 independientes de 3).

**Sexta trampa, de T215: contar el sesgo como si fuera la causa.** El desequilibrio es del veto, no de
las estrategias (la sombra genera 39 % de largos), y en una ventana en que el lado largo rinde peor,
«pocos largos» no explica la pérdida: el bruto es positivo y lo que la produce es el costo. El sesgo
se informa con su cifra y con el contraste de los dos lados agrupado por vela de apertura, nunca como
hallazgo por sí solo.

**Tres trampas que T175 quitó de la herramienta y que no hay que reintroducir a mano:**
comparar medias de dos mesas que toman ideas distintas (se empareja por perfil e idea); llevar al
usuario una estrategia porque su **neto** pierde (el costo solo ya lo produce: se juzga el bruto con
Holm entre las legibles); y dar por aplicada una palanca `auto` sin mirar el libro de la variante
(`auto_no_refleja_<marco>`). Y una cuarta: leer una calibración por su número de pronósticos y
no por su muestra efectiva (los horizontes se solapan: 105 pronósticos de 4 h son ≈ 4).

**Séptima trampa, de T216: dar por buena una medida que nunca se pasó por datos sin señal.** El
método con que T212 §5 juzgó el signo de las puertas —promediar el retorno a 24 h de **todas** las
velas de cada tramo— daba «la puerta distingue al revés» en **10 de 12 caminatas aleatorias
puras**, vivió **tres días** en esta misma sección como doctrina («las lentas sí distinguen») y era
la cifra que habría justificado tocar la puerta, cerrada con T139 P1. Nadie lo vio: salió por
casualidad al escribir la prueba de ruido de T215. Desde T216 cada medida que decide algo está en
`eim/analytics/nulls/registry.py` con su nulidad (ruido, permutación o placebo), el gate la vuelve
a correr y el informe la sella. **Antes de llevar una cifra al usuario, mira su columna «Nulidad
(T216)»**: si dice «sin nulidad», se informa y no se propone nada con ella. Corrida del
2026-11-28 (`reports/nulls/nulidad_2026-11-28.md`): pasan el signo de la puerta (1,0 %), el contraste de los
lados (2,5 %), el bruto con Holm (1,8 %), la diferencia emparejada (5,5 %) y el sesgo de escenario
con muestra efectiva (3,5 %). El ECE y el «mejoran» del Brier skill no pasaban con sus umbrales
fijos (34,8 % y 7,6 %). Desde T224 se juzgan con su muestra (ECE frente a su nulidad, skill con su
IC por bloques) y pasan (2,8 % y 0,2 %), pero con muestra efectiva 30 solo ven desvíos grandes: un
«dentro de lo que da un pronóstico perfecto» **no es** «calibrado». La que sigue sin pasar es el
bruto de `canal_op`, el simulador de canal de T211 (+1,21 pb por operación sobre ruido, t 5,71).
T225 lo aisló: llena **al nivel exacto** las órdenes de tipo stop (la entrada por ruptura y el
stop), que es el mejor llenado posible, no el conservador. Su simulador honesto
(`apertura_sim.ruptura_op`, con deslizamiento declarado) sí pasa (`t225_ruptura_honesta`). Con las
velas reales, el «bruto positivo en las 5 plazas» sale **igual a cualquier hora** y desaparece con
1 pb de deslizamiento por llenado (`PLAN/notas/T225_simulador.md`). **Una cifra de un simulador
de órdenes stop sin deslizamiento declarado no se lleva al usuario.** Corrida del 2026-11-29
(`nulidad_2026-11-29.md`): entra el IC por bloques del ΔIC de los pesos por régimen de T221
(`t221_pesos_regimen`, 5/100 al 2,5 %, pasa); con 24 bloques de 30 días su error típico queda al
91 % del real, así que un IC por bloques de ese tamaño es algo estrecho: vale para un «no», mira
con cuidado un «sí» justo.

**La composición del libro, medida sola (T219, 2026-12-15).** Lo que antes se veía de refilón
—15 días sin una larga, conservador plano, fichas en otra contabilidad, cuatro perfiles que son una
apuesta— ya no se cuenta a mano: la consola trae `COMPOSICIÓN`, `INDEPENDENCIA`, `CONTABILIDADES`
y `AVISOS (T219)`, y el informe su §8 (reparto y concentración HHI por lado, marco, perfil,
estrategia, apalancamiento y régimen, con su Δ desde la anterior; riesgo vivo; actividad por
perfil; las tres contabilidades; la cadena de independencia). El orquestador la repite cada día
(`--composicion` → `reports/audit/composicion_<fecha>.md`). Primera lectura (2026-12-15, n = 1 221):
**4 avisos** — conservador 47 d sin abrir con 666 rechazos en 7 d (todos `observacion`); el 84 % del
riesgo vivo en **una idea** (`ind_supertrend` 4h corta en tres perfiles), que dispara a la vez el
del marco y el de la estrategia; fichas −1 800 USDT frente a libro −4 305 (501 frente a 1 183
operaciones: es **cobertura**, no cálculo; `accounting` cuadra al céntimo). Independencia: 1 221
operaciones = 907 ideas = 602 decisiones (marco, vela, lado) = **67 apuestas direccionales** (lado,
día) en 54 d; muestra efectiva ≈ 396 (ICC 0,091); perfiles ≈ 2,0 de 3. **Los avisos no son
oportunidades:** no llevan vía, no piden nulidad y no abren ni cierran nada (T145 D); se citan con
su cifra y su umbral. Un aviso que se repite semana tras semana (el de las fichas, mientras sigan
siendo «la vista» de T210) se dice en una línea, sin convertirlo en hallazgo nuevo.

## 2. Procedimiento (5 pasos; no leas nada más salvo que un paso lo pida)

1. **Correr** (≈ 30 s, ligero, no hace falta la cola; la API tiene que estar en marcha):
   `python -m eim.analytics.audit` → lee **solo la salida de consola** (≈ 25 líneas). El informe
   completo queda en `reports/audit/audit_<fecha>.md` y el JSON al lado (es la referencia de la
   próxima vez). Sin API: `--ledger libro.csv`. Sin red: `--sin-red` (funding «sin medir»).
   En el equipo de la cantera, antes: `python -m eim.nursery report --sin-biblioteca` refresca
   `reports/nursery/latest.json`, que la auditoría lee en su §5 (T172). Esa lectura **no es una
   mirada** del escalafón: ascensos y bajas solo en las revisiones mensuales.
2. **Hitos de calendario** (comprueba la fecha de hoy contra esta lista; actualízala al cerrarse uno):
   - 2026-11-17 → T128 cerrada: la base de líderes crece ≈ +53 MB/día (antes ≈ +90); lo que falta es T178.
   - 2026-11-27 → **cierre de T31**: informe final, `risk_includes_costs` y freno gradual, ◆ sobre la variante t143.
   - 2026-12-06 → T135: cumplido. PASA el 2026-12-07 (Δ +0,027 R, solo costo) y T135 cerrada el
     2026-12-09 sin adoptar M8 (`reports/t135_ab/`).
   - 2026-12-17 03:25 UTC → **primera revisión de la cantera** (día 30 de `cantera_v1`); el
     informe de T172 sale solo al día siguiente (`reports/nursery/`). Siguientes: días 61, 91,
     121, 152 y **182 = 2027-05-18, cierre de la fase** (◆ de graduaciones, aunque no haya ninguna).
   - T78: cumplida al cerrar la hora 2026-11-14T07 UTC (72 h seguidas desde la 11T08); el cierre en `PLAN/STATUS.md` va con su gate.
   - 2027-05-06 → fecha límite de T139. 2027-10 → disparador A de T145.
3. **Clasificar cada oportunidad por su vía** (columna «vía» del informe):
   - `auto` → ya se adapta sola; solo comprueba que la variante t143 lo refleja.
   - `variante` → se puede proponer como corrida aparte (`EIM_PAPER_VARIANTS`), nunca en la oficial.
   - `◆` → pregunta al usuario, con la cifra y la vía; no la implementes.
   - `cerrada` → se informa en una línea, sin proponer nada.
   - `esperar` → anota cuánto falta (p. ej. n de la variante).
4. **Profundizar solo si** hay una oportunidad nueva, un disparador nuevo o «cerca», o el ΔE[R] de
   los últimos 7 días sale **por encima de su dmd** (línea `SEMANA (T210)`). Dónde mirar, y nada más:
   - costo → `eim/paper/cost_ledger.py`, `reports/t143_maker.md`, `/v2/paper/variant/t143`
   - riesgo → `reports/t136_riesgo.md`, `eim/paper/risk_budget.py`
   - calibración → `/v2/calibration?symbol=BTCUSDT&tf=1h`, `reports/t150_calibracion.md`, `PLAN/T160.md`
   - catálogo → `PLAN/T49.md` (la puerta) antes de sugerir retirar una estrategia; Holm cuenta.
     La palanca ya filtra por bruto con Holm (T175): `estrategias_por_costo` es informativa
   - datos HFT → `python -m eim.operation.usage incidents --days 7` (T141/T148)
   - disparador de funding → `reports/arbitrage_edge.md` y BACKLOG T145 (3): pre-registro propio, sin la tenencia de 2 160 h
5. **Cerrar** (en un worktree propio si hay que escribir en `PLAN/`, nunca en la carpeta principal):
   - una entrada corta al final de `PLAN/BITACORA.md` (fecha, 3 cifras clave con su Δ, hallazgos, ◆);
   - cada hallazgo accionable → una tarea `PLAN/Txx.md` de la fase 25 o una línea en `PLAN/BACKLOG.md`
     bajo T159 con su estado delante, `[→ Txx]` o `[caduca AAAA-MM-DD · reabre: …]` (T220; regla del
     usuario: los diagnósticos acaban en el plan, no en una lista suelta);
   - si algo cambió en §0 o §1 de esta skill, actualízala en el mismo PR;
   - si la tarea produjo una cifra que **sostiene una decisión vinculante**, entra en el inventario
     (`v2/reports/cifras/inventario.json`: valor, unidad, fecha, commit, comando exacto, datos,
     equipo, nulidad) antes de cerrarla, y se corren `python -m eim.analytics.figures check` y
     `render` (→ `PLAN/CIFRAS.md`); la columna «Cifra (T218)» de §0 la cita (T218). Una cifra que no
     se pueda re-derivar entra como «sin fuente», y así sale en §0.

## 3. Presupuesto de tokens

- No leas `ESTADO_PROYECTO.md`, `BITACORA.md` ni `STATUS.md` enteros: esta skill ya resume lo necesario.
- No abras el `.md` del informe salvo para la sección que necesites (`Grep` por el título).
- No relances backtests, bancos ni el gate para auditar. Si un hallazgo los pide, eso es una tarea.
- Un hallazgo sin cifra del informe no se escribe.

## 4. Mantener la herramienta

Las reglas viven en `eim/analytics/audit/levers.py` (umbrales arriba del archivo) y las cifras en
`kpis.py`. Los avisos de composición (T219) tienen sus umbrales en `drift.py` (perfil parado,
lado, riesgo vivo) y `accounts.py` (contabilidades); el reparto en `composition.py`, la
independencia en `independence.py` y el texto en `compose_render.py`; pruebas en
`tests/analytics/test_t219_composition.py`. Cambiar un umbral es cambiar código, con su prueba. Una palanca nueva = una función con su vía, su referencia y su prueba en
`tests/analytics/test_audit.py`. Si cambia una decisión de §0, cambia también la vía en `levers.py`.
Si la palanca nueva **decide** algo con un estadístico, entra además en el registro de nulidades
(`eim/analytics/nulls/registry.py`, con su caso y los ids de oportunidad que sostiene) y se corre
`python -m eim.analytics.nulls --solo <id>` (por la cola o con `priority run batch`); sin eso el
informe la saca «sin nulidad». Detalle: `v2/docs/MEDIDAS.md`. Si además sostiene una decisión de
§0, va al inventario de cifras con su receta (`eim/analytics/figures/recipes.py`), y la prueba
`tests/analytics/test_t218_figures.py` comprueba que §0 y el inventario dicen lo mismo.
