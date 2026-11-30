# Re-derivación de las cifras — 2026-11-30

**Modo: SIMULADO.** `python -m eim.analytics.figures verify` (T218) en el equipo `laptop`. Inventario: `v2/reports/cifras/inventario.json` (índice en `PLAN/CIFRAS.md`).

> Una cifra «sin fuente» o «artefacto» no puede citarse para cerrar nada ni para mantener una decisión cerrada: la decisión sigue vigente por la decisión del usuario, no por la cifra (T218). Una cifra re-derivable que no ha pasado su nulidad tampoco decide (T216).

Resumen: coincide: 2 · **DESVÍO**: 2 · no citable: 3 · registro coincide: 8 · condición se mantiene: 3 · recalculada (sin condición): 1

| Cifra | Tarea | Estado | Declarada | Recalculada | Resultado | Nulidad (T216) | Nota |
|---|---|---|---|---|---|---|---|
| `t145_funding_btc_12m` | T145 | viva (se re-deriva en cada auditoría) | 0,03477 | 0,0351 | condición se mantiene | no aplica: es un dato de mercado contra un umbral fijado antes (T145 §1), no un contraste | reports/audit/audit_2026-11-16.json (2026-11-16); D se mantiene mientras el funding de 12 m siga por debajo del 4 % anual |
| `t145_l2_propio_dias` | T145 | viva (se re-deriva en cada auditoría) | 45 | 45,02 | condición se mantiene | no aplica: es un recuento de días contra un umbral fijado antes | reports/audit/audit_2026-11-16.json (2026-11-16); D se mantiene mientras no haya 1 año de L2 propio |
| `t144_bruto_libro` | T144 · T175 | viva (se re-deriva en cada auditoría) | 0,051 | 0,01567 | condición se mantiene | sin nulidad: el bruto del libro entero no está en el registro (el de cada estrategia sí: `t175_bruto_holm`) | reports/audit/audit_2026-11-16.json (2026-11-16); la lectura honesta («el costo se come el bruto: las palancas solo reducen la pérdida») se mantiene mientras el bruto quede por debajo del costo |
| `t139_recomendacion` | T139 | re-derivable con coste | P1 | P1 | registro coincide | interna: V3 de T49 (lado aleatorio, 33 640 réplicas) con Holm en la familia de 841; no está en el registro de T216 | reports/t139_entradas.json; rehacer el banco de T139 en juanpablo-cpu (≈ 13 min por la cola); pre-registro `prereg_t139_v1` (commit 3d396f7) |
| `t139_familia_holm` | T139 · T49 | re-derivable con coste | 841 | 841 | registro coincide | no aplica: es un recuento (el tamaño de la familia), no un contraste | reports/t139_entradas.json; recontar el registro de intentos de `data/paper.duckdb` exige el servicio parado o una ruta de la API que lo publique (BACKLOG T218); T95 amplió después la familia del escáner a 1 141 |
| `t215_signo_puerta_15m` | T215 | re-derivable | 0,22 | 0,1453 | **DESVÍO** | `t215_signo_puerta`: ruido · 4/400 falsos positivos (1.0%), admisibles ≤ 31 · pasada 2026-11-28 | velas BTCUSDT 1h+1h del disco, 2026-08-20 → 2026-11-26T05:00 (2026-11-26) |
| `t215_signo_puerta_1h` | T215 | re-derivable | 1,973 | 1,58 | **DESVÍO** | `t215_signo_puerta`: ruido · 4/400 falsos positivos (1.0%), admisibles ≤ 31 · pasada 2026-11-28 | velas BTCUSDT 1h+4h del disco, 2026-08-20 → 2026-11-26T05:00 (2026-11-26) |
| `t212_signo_rapida_tramos` | T212 | **artefacto** | -0,18 | — | no citable | no la pasa: el mismo método da «señal» en 10 de 12 caminatas aleatorias puras | **artefacto** |
| `t212_signo_lenta_1h_tramos` | T212 | **artefacto** | 0,455 | — | no citable | no la pasa: es el mismo artefacto con el signo a favor | **artefacto** |
| `t212_signo_lenta_4h_tramos` | T212 | **artefacto** | 0,234 | — | no citable | no la pasa: mismo artefacto | **artefacto** |
| `t134_rechazadas` | T134 | re-derivable con coste | 87 | 87 | registro coincide | interna: control y PBO del pre-registro `prereg_t131_v3` (semilla 131); no está en el registro de T216 | reports/exits_ab.json; rehacer el banco de salidas en juanpablo-cpu (≈ 53 min por la cola) |
| `t137_validadas` | T137 | re-derivable con coste | 0 | 0 | registro coincide | interna: V3 de T49 (lado aleatorio, 33 280 réplicas) con Holm en la familia de 832; no está en el registro de T216 | reports/t137_entrada.json; rehacer la puerta sobre el banco en juanpablo-cpu (≈ 5 min por la cola); pre-registro `prereg_t137_v1` (commit 213247f) |
| `t137_intentos` | T137 | re-derivable con coste | 520 | 520 | registro coincide | no aplica: es un recuento | reports/t137_entrada.json; ídem `t137_validadas` |
| `t27_c2_p_holm_btc` | T27 | re-derivable con coste | 1 | 1 | registro coincide | interna: C2 es en sí una nulidad (lado aleatorio, ≥ 500 réplicas) con Holm; no está en el registro de T216 | reports/edge/edge_results.json; la puerta completa con 500 réplicas; sus 7 ventanas de BTC se repitieron bit a bit con `python -m eim.repro repetir` (T124, 2026-11-09) |
| `t215_giros_1h` | T215 | re-derivable | 3 | 3 | coincide | no aplica: es un recuento de giros (la muestra con que se juzgaría una puerta) | velas BTCUSDT 1h+4h del disco, 2026-08-20 → 2026-11-26T05:00 (2026-11-26) |
| `t215_giros_4h` | T215 | re-derivable | 1 | 1 | coincide | no aplica: es un recuento de giros | velas BTCUSDT 1h+4h del disco, 2026-08-20 → 2026-11-26T05:00 (2026-11-26) |
| `t160_ece_banco` | T160 | re-derivable con coste | 0,0239 | 0,02389 | registro coincide | sin nulidad: el ECE del banco no está en el registro (el del vivo frente a su nulidad sí: `calib_ece`, T224) | reports/t160_recalibracion.json; rehacer el banco de T160 (≈ 135 s por la cola) con la copia `eim_20261111-000001`, que rota con las copias locales: si ya no existe, el tramo en vivo pasa a sin fuente |
| `t160_metodo_adoptado` | T160 | re-derivable con coste | — | — | registro coincide | interna: Holm del pre-registro de T160 (commit 92f6e12); no está en el registro de T216 | reports/t160_recalibracion.json; ídem `t160_ece_banco` |
| `calib_n_efectiva` | T160 · T175 | viva (se re-deriva en cada auditoría) | 29,5 | 29,5 | recalculada (sin condición) | no aplica: es un tamaño de muestra (con él se juzgan `calib_ece` y `calib_brier_skill`) | reports/audit/audit_2026-11-16.json (2026-11-16) |

Desvíos: 2 (t215_signo_puerta_15m, t215_signo_puerta_1h). Un desvío **no reabre** ninguna decisión: se lleva al usuario como dato (◆) y, si toca entradas o la puerta, reabriría T139 y contaría en Holm (T49).
