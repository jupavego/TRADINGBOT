"""Simulador honesto de `canal_ruptura` sobre velas de 1 m (T225). Funciones puras.

No sustituye a `apertura.canal_op`: ese es el método congelado de `prereg_apertura_v1` y sigue
midiendo su muestra hacia delante sin cambiar. Este es el que se usa para saber cuánto de su
bruto es del simulador y no del mercado (`PLAN/notas/T225_simulador.md`).

Lo que `canal_op` da por supuesto y aquí se declara:

1. **Llenado al nivel exacto de las órdenes de tipo stop.** La entrada al romper el borde y la
   salida por stop son órdenes que se disparan al cruzar un nivel y se llenan al primer precio
   disponible **más allá** de él. Llenarlas en el nivel es el mejor llenado posible, no el
   conservador. Aquí, cada una se llena `desliz_bps` peor que su nivel, y si la vela ya abre más
   allá del nivel (un hueco entre velas), a su apertura. El objetivo es una orden límite: se
   llena a su nivel, como antes. El deslizamiento verdadero no se ve en velas de 1 m y se informa
   con varios valores.
2. **El minuto de la ruptura.** `canal_op` busca objetivo y stop desde el minuto siguiente, así
   que no ve el stop que se toca dentro del minuto de la entrada si el precio se recupera antes de
   cerrarlo. Con `minuto`:
   - `"ciego"`: como `canal_op`;
   - `"orden"`: si la vela cierra ya más allá del stop, el stop se tocó después de la entrada; si
     solo su mínimo (su máximo, en corto) lo toca, se supone el orden habitual de una vela:
     primero el extremo más cercano a la apertura;
   - `"peor"`: todo toque del stop en ese minuto cuenta como stop (cota pesimista: también cuenta
     el que ocurrió antes de la entrada).

Con `minuto="ciego"` y `desliz_bps=0` da exactamente lo mismo que `canal_op(..., "ruptura")`,
salvo en los huecos.
"""

from __future__ import annotations

import numpy as np

from eim.analytics import apertura as A

MINUTO = ("ciego", "orden", "peor")


def _entrada(bars: A.Bars, i0: int, k: int, ventana: int) -> tuple | None:
    """La misma detección de ruptura que `canal_op`: (minuto, lado, nivel) o un motivo."""
    alto, bajo = A.canal(bars, i0, k)
    for i in range(i0 + k, i0 + k + ventana):
        if not (np.isfinite(bars.h[i]) and np.isfinite(bars.low[i])):
            continue
        if bars.h[i] > alto and bars.low[i] < bajo:
            return ("ambigua",)
        if bars.h[i] > alto:
            return i, 1.0, alto
        if bars.low[i] < bajo:
            return i, -1.0, bajo
    return ("sin_llenar",)


def _peor(px: float, compra: float, desliz: float) -> float:
    """Un precio `desliz` pb peor para quien opera: más caro si compra (+1), más barato si vende
    (−1). Al entrar se compra en el lado de la posición; al salir, en el contrario."""
    return px * (1.0 + compra * desliz / 1e4)


def _minuto_entrada(bars: A.Bars, i: int, lado: float, obj: float, stop: float,
                    modo: str) -> str | None:
    """Qué pasa después de la entrada dentro del minuto de la ruptura: "stop", "objetivo" o nada."""
    o, h, lo, c = bars.o[i], bars.h[i], bars.low[i], bars.c[i]
    toca_stop = lo <= stop if lado > 0 else h >= stop
    toca_obj = h >= obj if lado > 0 else lo <= obj
    if modo == "ciego":
        return None
    cierra_fuera = c <= stop if lado > 0 else c >= stop
    if cierra_fuera:
        return "stop"
    if toca_stop:
        if modo == "peor":
            return "stop"
        # Orden habitual: primero el extremo más cercano a la apertura. Si ese es el del lado de la
        # ruptura (el máximo, en largo), la entrada fue antes y el toque del stop vino después.
        cerca_ruptura = (h - o) <= (o - lo) if lado > 0 else (o - lo) <= (h - o)
        if cerca_ruptura:
            return "stop"
    if toca_obj:
        return "objetivo"
    return None


def _salida(bars: A.Bars, s: int, e: int, lado: float, obj: float, stop: float,
            desliz: float) -> tuple[float, int, str]:
    """Como `apertura._salida`, pero el stop se llena a la apertura si la vela abre ya más allá
    de él sin que la anterior lo hubiera cruzado (un hueco), y siempre `desliz` peor."""
    for j in range(s, e):
        h, lo, o = bars.h[j], bars.low[j], bars.o[j]
        if not (np.isfinite(h) and np.isfinite(lo)):
            continue
        st = lo <= stop if lado > 0 else h >= stop
        ob = h >= obj if lado > 0 else lo <= obj
        if st:
            prev = bars.c[j - 1]
            ya = np.isfinite(prev) and (prev <= stop if lado > 0 else prev >= stop)
            hueco = np.isfinite(o) and not ya and (o < stop if lado > 0 else o > stop)
            px = o if hueco else stop
            return _peor(px, -lado, desliz), j - s + 1, "stop"
        if ob:
            return obj, j - s + 1, "objetivo"
    return float(bars.c[e - 1]), e - s, "tope"


def ruptura_op(bars: A.Bars, i0: int, k: int, ventana: int, tope: int, costo_bps: float,
               desliz_bps: float = 0.0, minuto: str = "orden") -> dict | None:
    """`canal_ruptura` con llenados de stop honestos. None si falta vela, como `canal_op`."""
    if minuto not in MINUTO:
        raise ValueError(f"minuto debe ser uno de {MINUTO}")
    bordes = A.canal(bars, i0, k)
    if bordes is None or i0 + k + ventana + tope >= len(bars):
        return None
    alto, bajo = bordes
    ancho, medio = alto - bajo, 0.5 * (alto + bajo)
    base = {"ancho_bps": 1e4 * ancho / medio}
    e = _entrada(bars, i0, k, ventana)
    if len(e) == 1:
        return {"lleno": False, "ambigua": e[0] == "ambigua", **base}
    i, lado, nivel = e
    o = bars.o[i]
    hueco = np.isfinite(o) and (o > nivel if lado > 0 else o < nivel)
    ent = _peor(o if hueco else nivel, lado, desliz_bps)
    obj, stop = nivel + lado * ancho, medio
    dentro = _minuto_entrada(bars, i, lado, obj, stop, minuto)
    if dentro == "stop":
        sal, dur, motivo = _peor(stop, -lado, desliz_bps), 0, "stop"
    elif dentro == "objetivo":
        sal, dur, motivo = obj, 0, "objetivo"
    else:
        sal, dur, motivo = _salida(bars, i + 1, i + 1 + tope, lado, obj, stop, desliz_bps)
    bruto = 1e4 * lado * (sal / ent - 1.0)
    return {"lleno": True, "ambigua": False, **base, "lado": lado, "entrada": float(ent),
            "hueco_entrada": bool(hueco), "espera_min": i - (i0 + k) + 1, "dur_min": dur,
            "motivo": motivo, "en_minuto_ruptura": dentro is not None,
            "bruto_bps": float(bruto), "neto_bps": float(bruto - costo_bps)}
