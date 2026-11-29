# Pesos por régimen en la síntesis (T221)

Generado 2026-11-29 10:05 UTC con `python -m eim.analytics.regime_weights_report`. Análisis histórico sobre una copia: **no es una promesa de resultados**.

## Veredicto: **NO SE ADOPTA**

dIC -0.0020 (IC95 [-0.004731133421668845, 0.0006367927344919082]) frente a la puerta +0.01; dE[R] +0.0421

`SynthesisParams.regime_weights` sigue `{}`: esta tarea mide y no adopta.

## Datos

- Almacén: `data/t197_banco` (copia del banco de T131; el almacén vivo no se lee ni se toca).
- BTCUSDT 1h, 2023-01-21 → 2026-11-03: **8292 instantes** del panel (uno cada 4 velas).
- Partición: descubrimiento hasta 2024-12-12, prueba desde ahí.
- `regime` etiqueta 8292 instantes (100.0%).

| Régimen | Instantes |
|---|---|
| tendencial alcista | 117 |
| tendencial bajista | 76 |
| rango | 6958 |
| alta volatilidad | 1141 |

Agentes que votan con peso > 0 y entran en la medición: `derivatives`, `elliott`, `ema`, `levels`, `liquidations`, `microstructure`, `price_action`, `seasonality`, `structure`, `vwap`.

### Cobertura real por agente (fracción de instantes en cada estado)

| Agente | ok | degradado | sin datos |
|---|---|---|---|
| `bots` | 0.00 | 0.00 | 1.00 |
| `calendar` | 0.00 | 0.00 | 1.00 |
| `derivatives` | 0.00 | 0.00 | 1.00 |
| `elliott` | 1.00 | 0.00 | 0.00 |
| `ema` | 1.00 | 0.00 | 0.00 |
| `intermarket` | 0.00 | 0.00 | 1.00 |
| `levels` | 1.00 | 0.00 | 0.00 |
| `liquidations` | 0.00 | 0.00 | 1.00 |
| `literature` | 1.00 | 0.00 | 0.00 |
| `microstructure` | 0.00 | 0.00 | 1.00 |
| `price_action` | 1.00 | 0.00 | 0.00 |
| `regime` | 1.00 | 0.00 | 0.00 |
| `seasonality` | 0.00 | 0.00 | 1.00 |
| `smart_money` | 0.00 | 0.00 | 1.00 |
| `structure` | 1.00 | 0.00 | 0.00 |
| `technical` | 1.00 | 0.00 | 0.00 |
| `vol_surface` | 0.00 | 0.00 | 1.00 |
| `vwap` | 1.00 | 0.00 | 0.00 |

## Multiplicadores de descubrimiento

Escalera pre-registrada: 1,5 si el IC del agente en ese régimen supera su IC global en ≥ 0.02; 0,5 si queda ≤ −0.02; 1,0 en otro caso y siempre que haya menos de 200 muestras.

| Agente | Régimen | n | IC en el régimen | IC global | Multiplicador | Por qué |
|---|---|---|---|---|---|---|
| `derivatives` | tendencial alcista | 0 | — | — | 1 | n = 0 < 200 |
| `derivatives` | tendencial bajista | 0 | — | — | 1 | n = 0 < 200 |
| `derivatives` | rango | 0 | — | — | 1 | n = 0 < 200 |
| `derivatives` | alta volatilidad | 0 | — | — | 1 | n = 0 < 200 |
| `elliott` | tendencial alcista | 66 | — | — | 1 | n = 66 < 200 |
| `elliott` | tendencial bajista | 17 | — | — | 1 | n = 17 < 200 |
| `elliott` | rango | 3410 | — | — | 1 | IC no definido (sin varianza) |
| `elliott` | alta volatilidad | 653 | — | — | 1 | IC no definido (sin varianza) |
| `ema` | tendencial alcista | 66 | +0.1198 | -0.0525 | 1 | n = 66 < 200 |
| `ema` | tendencial bajista | 17 | +0.2721 | -0.0525 | 1 | n = 17 < 200 |
| `ema` | rango | 3410 | -0.0441 | -0.0525 | 1 | dIC +0.0083 |
| `ema` | alta volatilidad | 653 | -0.0907 | -0.0525 | 0.5 | dIC -0.0382 |
| `levels` | tendencial alcista | 66 | +0.3277 | -0.0251 | 1 | n = 66 < 200 |
| `levels` | tendencial bajista | 17 | +0.2843 | -0.0251 | 1 | n = 17 < 200 |
| `levels` | rango | 3410 | -0.0364 | -0.0251 | 1 | dIC -0.0112 |
| `levels` | alta volatilidad | 653 | +0.0151 | -0.0251 | 1.5 | dIC +0.0402 |
| `liquidations` | tendencial alcista | 0 | — | — | 1 | n = 0 < 200 |
| `liquidations` | tendencial bajista | 0 | — | — | 1 | n = 0 < 200 |
| `liquidations` | rango | 0 | — | — | 1 | n = 0 < 200 |
| `liquidations` | alta volatilidad | 0 | — | — | 1 | n = 0 < 200 |
| `microstructure` | tendencial alcista | 0 | — | — | 1 | n = 0 < 200 |
| `microstructure` | tendencial bajista | 0 | — | — | 1 | n = 0 < 200 |
| `microstructure` | rango | 0 | — | — | 1 | n = 0 < 200 |
| `microstructure` | alta volatilidad | 0 | — | — | 1 | n = 0 < 200 |
| `price_action` | tendencial alcista | 66 | +0.0860 | -0.0348 | 1 | n = 66 < 200 |
| `price_action` | tendencial bajista | 17 | +0.0434 | -0.0348 | 1 | n = 17 < 200 |
| `price_action` | rango | 3410 | -0.0213 | -0.0348 | 1 | dIC +0.0135 |
| `price_action` | alta volatilidad | 653 | -0.0916 | -0.0348 | 0.5 | dIC -0.0568 |
| `seasonality` | tendencial alcista | 0 | — | — | 1 | n = 0 < 200 |
| `seasonality` | tendencial bajista | 0 | — | — | 1 | n = 0 < 200 |
| `seasonality` | rango | 0 | — | — | 1 | n = 0 < 200 |
| `seasonality` | alta volatilidad | 0 | — | — | 1 | n = 0 < 200 |
| `structure` | tendencial alcista | 66 | +0.0821 | -0.0562 | 1 | n = 66 < 200 |
| `structure` | tendencial bajista | 17 | +0.0466 | -0.0562 | 1 | n = 17 < 200 |
| `structure` | rango | 3410 | -0.0493 | -0.0562 | 1 | dIC +0.0069 |
| `structure` | alta volatilidad | 653 | -0.0840 | -0.0562 | 0.5 | dIC -0.0278 |
| `vwap` | tendencial alcista | 66 | -0.2175 | -0.0280 | 1 | n = 66 < 200 |
| `vwap` | tendencial bajista | 17 | -0.2132 | -0.0280 | 1 | n = 17 < 200 |
| `vwap` | rango | 3407 | -0.0149 | -0.0280 | 1 | dIC +0.0132 |
| `vwap` | alta volatilidad | 653 | -0.0669 | -0.0280 | 0.5 | dIC -0.0388 |

Candidato: `{"volatile": {"ema": 0.5, "levels": 1.5, "price_action": 0.5, "structure": 0.5, "vwap": 0.5}}`.

## Potencia (entregable 0, antes de mirar la prueba)

- ΔIC en descubrimiento: +0.0047 (n = 4146, error estándar +0.0012).
- Mejora mínima detectable en la prueba (n = 4146, 80 % de potencia, α = 0,05 bilateral): **+0.0034**, puerta 0.01.

## Fuera de muestra (mitad de prueba)

| Métrica | Plana | Por régimen | Diferencia | IC95 |
|---|---|---|---|---|
| IC a 4 velas (primaria) | -0.0538 | -0.0558 | -0.0020 | [-0.0047, +0.0006] |
| IC a 24 velas | -0.0252 | -0.0211 | +0.0041 | [-0.0039, +0.0126] |
| Sharpe (backtest T25) | -2.73 | -2.30 | +0.43 | — |
| E[R] por operación | -0.291 | -0.249 | +0.042 | — |
| Operaciones | 331 | 331 | — | — |

## Método

- Panel de T44 sin cambios (`agent_panel`), un instante cada 4 velas, calentamiento de 500 velas y snapshots idénticos a los que vería el sistema.
- Métrica primaria: IC de Spearman entre `sesgo × confianza` de la síntesis y el log-retorno a 4 velas, muestras sin solape; IC95 por bootstrap emparejado en bloques de 30 días (1 000 remuestreos, misma semilla en las dos variantes). Secundaria: 24 velas y el backtest de T25 con costos de perpetuo y el funding del banco.
- Puerta pre-registrada: MDE ≤ 0.01, ΔIC ≥ +0.01 con IC95 que excluya 0 y ΔE[R] ≥ 0. Las tres, o no se adopta.

## Limitaciones

- Un solo activo y un solo marco (BTCUSDT 1 h): más combinaciones serían más intentos y el pre-registro declara uno.
- Sin historia point-in-time de open interest, long/short, base, calendario, líderes, arbitraje ni microestructura: sus agentes salen `no_data` en el panel (la tabla de cobertura lo muestra), así que la síntesis histórica usa menos agentes que la de vivo.
- Ninguna llamada de producción pasa hoy `regime=` a `synthesize`: adoptar los multiplicadores exigiría además cablear la etiqueta en esas llamadas.
- Una sola regla de operación fija, sin optimizar, igual que en T44.
