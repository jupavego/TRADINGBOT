# T221 — Veredicto: pesos por régimen (`regime_weights`): **NO SE ADOPTA**

2026-11-29, `juanpablo-cpu`. **Modo: SIMULADO.** Pre-registro `PLAN/notas/T221_preregistro.md`
(commit `a634b8f`, 2026-11-19, anterior a toda cifra). Informe generado:
`v2/reports/t221_pesos_regimen.md` + `.json` (fuente de todas las cifras de §3 salvo que se diga
otra cosa). `SynthesisParams.regime_weights` sigue `{}`. No hay ◆: la puerta no pasó, así que no
hay multiplicadores que proponer ni diff de `params.py`.

## 1. La respuesta corta
El régimen que etiqueta `regime` **no cambia qué agente acierta lo bastante para modular los
pesos**. La única celda medible fue la de alta volatilidad: en descubrimiento, bajar `ema`,
`price_action`, `structure` y `vwap` a 0,5 y subir `levels` a 1,5 mejoró el IC de la síntesis en
+0,0047, que es la mitad de la puerta (+0,01) aun ajustado en esos mismos datos. Fuera de muestra
el signo se invierte (−0,0020) y el IC 95 % incluye el 0.

## 2. Cómo se corrió
- Orden pre-registrada, por la cola de TRADINGBOT (trabajo `20261129-092020-t221-pesos-regimen-af46`,
  IDLE, 2 procesos, `--min-ram-mb 1200`): `python -m eim.analytics.regime_weights_report --store
  data/t197_banco --workers 2`, desde `v2/` de este worktree. Panel: 2 645 s.
- Banco: `v2/data/t197_banco` (no versionado), copia idéntica, archivo a archivo, de `1h` y
  `funding` de `v2/backups/t131_banco`: BTCUSDT 1 h, 33 666 velas, 4 209 filas de funding. El
  almacén vivo no se leyó ni se escribió. El panel queda en caché en
  `v2/data/t197_banco/cache/agent_panel/BTCUSDT_1h_s4.parquet`.
- Antes de la corrida, una sonda de **solo tiempo y memoria** (40 instantes en un proceso:
  0,52 s por instante, 200 MB de pico) para estimar `--min-ram-mb`. No imprimió ninguna cifra del
  banco.
- Desviaciones del pre-registro: **ninguna**. §6 se cumple: 8 292 instantes (≥ 6 000) y `regime`
  etiqueta el 100 %.

## 3. Resultados
**Datos.** 8 292 instantes del panel (uno cada 4 velas), 2023-01-21 → 2026-11-03; descubrimiento
hasta 2024-12-12 (4 146), prueba desde ahí (4 146).

**Régimen.** Rango 6 958 (83,9 %), alta volatilidad 1 141 (13,8 %), tendencial alcista 117
(1,4 %), tendencial bajista 76 (0,9 %). En descubrimiento, 3 410 / 653 / 66 / 17: **ninguna
celda de tendencia llega a 200 muestras**, así que por la regla de §4 entran con 1,0.

**Cobertura de los agentes que votan con peso > 0.** Con datos en el 100 % de los instantes:
`elliott`, `ema`, `levels`, `price_action`, `structure`, `vwap`. `no_data` en el 100 % (sin
historia point-in-time): `derivatives`, `liquidations`, `microstructure`, `seasonality`. Fuera
de la votación y también `no_data`: `bots`, `calendar`, `intermarket`, `smart_money`,
`vol_surface`. `elliott` sale `ok` con sesgo 0 siempre (`prob_up_pct` = 50): su IC no está
definido y entra con 1,0 en todos los regímenes.

**Multiplicadores (descubrimiento).** 5 de 40 celdas salen de 1,0, todas en alta volatilidad:
`ema` 0,5 (ΔIC −0,038), `price_action` 0,5 (−0,057), `structure` 0,5 (−0,028), `vwap` 0,5
(−0,039), `levels` 1,5 (+0,040). Todos los IC globales son negativos (−0,025 a −0,056).

**Potencia (entregable 0).** ΔIC en descubrimiento +0,0047, error típico 0,0012 (n = 4 146) →
MDE **0,0034 ≤ 0,01**: hay potencia, y por eso la prueba se miró.

| Mitad de prueba | Plana | Por régimen | Diferencia | IC 95 % |
|---|---|---|---|---|
| IC a 4 velas (**primaria**) | −0,0538 | −0,0558 | **−0,0020** | [−0,0047, +0,0006] |
| IC a 24 velas (descriptiva) | −0,0252 | −0,0211 | +0,0041 | [−0,0039, +0,0126] |
| Sharpe, backtest T25 (descriptiva) | −2,73 | −2,30 | +0,43 | — |
| E[R] neto por operación (descriptiva) | −0,291 | −0,249 | +0,042 | — |
| Operaciones | 331 | 331 | — | — |

**Puerta.** (1) MDE ≤ 0,01: sí. (2) ΔIC ≥ +0,01 con IC 95 % que excluya el 0: **no** (ΔIC
negativo). (3) ΔE[R] ≥ 0: sí, pero no basta: las tres o nada. → **NO SE ADOPTA.**

## 4. Nulidad (T216)
Las cifras que deciden son el MDE (puerta 1) y el IC de la primaria (puerta 2), las dos de
`regime_weights.block_delta`. No estaba en el registro porque la medición es de antes de T216, y
entra ahora como `t221_pesos_regimen` (`eim/analytics/nulls/cases_regime.py`, ruido, nivel
2,5 %). La base imita el panel: 4 146 instantes, 84 % rango y 14 % alta volatilidad,
multiplicadores solo en alta volatilidad, sesgos persistentes y retornos de colas gruesas sin
señal, el doble de volátiles en alta volatilidad.
- Registro: **5 de 100** veces el IC excluye el 0 por abajo; se admiten 7: **pasa**
  (`v2/reports/nulls/nulidad_2026-11-29.md`).
- Sonda de calibración del bootstrap (200 series sin señal, misma base): el error típico del
  bootstrap es 0,0034 frente a una sd real de 0,0038, el **91 %**. El IC excluye el 0 un 4 % de
  las veces por abajo y un 3 % por arriba: **7 % en total frente al 5 % nominal**. Con 24 bloques
  de 30 días el bootstrap queda algo estrecho.
- Qué cambia en T221: nada. Corrigiendo ese 9 %, el MDE real es ≈ 0,0038, todavía muy por debajo
  de 0,01, y la potencia se sostiene. El IC de la prueba, ensanchado igual, sigue incluyendo el 0
  con un ΔIC negativo. Un IC estrecho haría más fácil adoptar, no menos: «no se adopta» es la
  lectura conservadora.
- La secundaria y el backtest **no tienen nulidad**: son descriptivos y no deciden nada (como
  declaraba el pre-registro).

## 5. Lectura
- **Qué dice.** En el único régimen con muestra, la idea razonable («en alta volatilidad, menos
  tendencia y más niveles») no sobrevive fuera de muestra. Encaja con T133 (salidas por régimen,
  descartada en su cota del oráculo) y T166 (modelos de volatilidad, sin potencia): las tres vías
  «regime-aware» están medidas y ninguna pasa.
- **Qué no dice.** Nada sobre tendencia: `regime` casi nunca la etiqueta (2,3 % de los
  instantes), así que esa pregunta no se pudo hacer con este detector (BACKLOG T221 (1)). Tampoco
  sobre los agentes sin historia point-in-time, ni sobre otros activos o marcos (un intento). Se
  midió la síntesis v1 (`eim.synthesis.synthesize`), que es la que tiene `regime_weights`.
- **Contexto.** Con pesos planos o por régimen, la señal de la síntesis pierde con costos
  (−0,29 y −0,25 R por operación, 331 operaciones). Modular pesos no convierte en ganadora una
  señal que pierde. Su IC a 4 velas es negativo en las dos variantes (reversión, como en T35):
  es descriptivo, **sin nulidad**, y queda en BACKLOG T221 (3).
- El 84 % de «rango» del histórico va en la línea de lo que contó la sesión que encargó este
  cierre en la vista de papel de la API (cierres del 19-oct al 28-nov): el 72 % de las operaciones
  en régimen «range». Esa cifra no se volvió a medir aquí.

## 6. Qué queda
- `regime_weights = {}` y ninguna llamada de producción pasa `regime=` a `synthesize`. Nada que
  desplegar.
- BACKLOG T221 (1) detector de tendencia, (2) `elliott` sin sesgo en el histórico, (3) IC negativo
  de la síntesis.
- Al fusionar: quitar la regla de T221 del Vigía del móvil (`~/.claude/eim-vigia/estado_tareas.py`,
  fuera del repo). La fila de `PLAN/CONDICIONANTES.md` ya se borró en esta rama.
