"""Las cifras que cierran decisiones, re-derivables (T218).

El 2026-11-26 se comprobó que una cifra que había pasado a doctrina —el −0,180 % con que T212 §5
juzgó el signo de la puerta rápida— era un artefacto del método (10 de 12 caminatas aleatorias
puras daban «señal», T215 §6 y T216), y que **ninguna** de las cifras que sostienen las decisiones
vinculantes de §0 de la skill `eim-auditoria` llevaba el comando que la produjo, su commit ni la
fecha en que se recalculó por última vez. Este paquete lo arregla:

- **Inventario** (`v2/reports/cifras/inventario.json`, índice legible en `PLAN/CIFRAS.md`): cada
  decisión vinculante y cada cifra que la sostiene, con valor, unidad, fecha, commit, el comando
  exacto que la reproduce, los datos que necesita, el equipo donde viven y su nulidad (T216).
- **Re-derivación** (`python -m eim.analytics.figures verify`): recalcula lo que se puede recalcular
  con los datos del disco e informa de los desvíos (`reports/cifras/verificacion_<fecha>.md`).
- **Consecuencia**: una cifra «sin fuente» o «artefacto» no se cita para cerrar nada ni para
  mantener una decisión cerrada; la decisión sigue vigente por la ◆ del usuario, no por la cifra.
- **Protocolo**: `eim.continuity check` avisa de las cifras de una decisión que llevan más de un
  trimestre sin re-derivarse (`STALE_DAYS`).

Fuera de alcance, por escrito: reabrir una decisión por lo que diga la re-derivación (es ◆ del
usuario y, en entradas o en la puerta, reabre T139 y cuenta en Holm) y recalcular bancos o
backtests completos: esas cifras quedan «re-derivables con coste» y se programan aparte.

    python -m eim.analytics.figures check | render [--check] | verify [--solo id,id] | stale
"""

from __future__ import annotations

from pathlib import Path

#: Estados de una cifra en el inventario.
REDERIVABLE = "rederivable"     # `verify` la recalcula con los datos del disco (ligero)
COSTLY = "con_coste"            # rehacerla exige un banco o un backtest: se comprueba su registro
LIVE = "vivo"                   # cambia con el tiempo (libro, funding): se mira su condición
NO_SOURCE = "sin_fuente"        # nadie puede volver a derivarla: no se cita para nada
ARTIFACT = "artefacto"          # se comprobó que era un artefacto del método: no se cita
STATUSES = (REDERIVABLE, COSTLY, LIVE, NO_SOURCE, ARTIFACT)
#: Las que nunca pueden citarse para cerrar una tarea ni para mantener una decisión cerrada.
UNCITABLE = (NO_SOURCE, ARTIFACT)

STATUS_TEXT = {
    REDERIVABLE: "re-derivable",
    COSTLY: "re-derivable con coste",
    LIVE: "viva (se re-deriva en cada auditoría)",
    NO_SOURCE: "**sin fuente**",
    ARTIFACT: "**artefacto**",
}

#: Un trimestre: más que esto sin re-derivarse y `eim.continuity check` avisa.
STALE_DAYS = 92

RULE = ("Una cifra «sin fuente» o «artefacto» no puede citarse para cerrar nada ni para mantener "
        "una decisión cerrada: la decisión sigue vigente por la decisión del usuario, no por la "
        "cifra (T218). Una cifra re-derivable que no ha pasado su nulidad tampoco decide (T216).")

V2 = Path(__file__).resolve().parents[3]
DIR = V2 / "reports" / "cifras"
INVENTORY = DIR / "inventario.json"
INDEX = V2.parent / "PLAN" / "CIFRAS.md"
