"""Las cifras que cierran decisiones, en la comprobación de arranque (T218).

`python -m eim.continuity check` avisa (AVISO, no bloqueo) de cada cifra citable de una decisión
vinculante que lleve más de `STALE_DAYS` (un trimestre) sin re-derivarse, según el inventario
`reports/cifras/inventario.json` y las verificaciones guardadas a su lado. Sin inventario (un
checkout anterior a T218) no dice nada.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from eim.analytics.figures import STALE_DAYS
from eim.analytics.figures import inventory as I

ACTION = ("python -m eim.analytics.figures verify (las «con coste», con su propio comando: "
          "PLAN/CIFRAS.md)")


def findings(v2: Path, today: date | None = None) -> tuple[dict, list[tuple[str, str, str]]]:
    """(hechos, [(nivel «ok»/«warn», texto, acción)]) para el área «cifras»."""
    path = Path(v2) / "reports" / "cifras" / "inventario.json"
    if not path.exists():
        return {}, []
    try:
        inv = I.load(path)
    except (OSError, ValueError) as e:
        return {}, [("warn", f"no se pudo leer el inventario de cifras: {e}",
                     "python -m eim.analytics.figures check")]
    day = today or datetime.now(UTC).date()
    old = I.stale(inv, I.verifications(path.parent), day)
    figs = I.figures(inv)
    bad = sum(not I.citable(f) for f in figs)
    out = [("ok", f"{len(figs)} cifras de {len(I.decisions(inv))} decisiones · {bad} no "
                  f"citables (sin fuente o artefacto) · {len(old)} sin re-derivar en más de "
                  f"{STALE_DAYS} días", "")]
    out += [("warn", f"{x['id']} ({x['task']}, {x['status']}) sostiene "
                     f"{', '.join(x['decisions'])} y no se re-deriva desde {x['last']}", ACTION)
            for x in old]
    return {"n": len(figs), "uncitable": bad, "stale": [x["id"] for x in old]}, out
