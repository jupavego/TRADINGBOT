"""T135 — la nulidad del veredicto sobre los pares REALES de la copia (T216, cierre 2026-12-09).

    python scripts/t135_nulidad_real.py --data backups/t135_ab

Rehace los pares del informe (`scripts/t135_ab_m8.py report`) sin escribir ni el informe ni el
veredicto, comprueba que dan las cifras de `reports/t135_ab/veredicto.json` y corre sobre ellos las
mismas funciones que el registro de nulidades (`eim.analytics.nulls.cases_salidas`): el signo de
cada día barajado, para la regla congelada, para el IC por días y para la p exacta. Mide también
la forma del panel con que está hecha la base sintética del registro. Escribe
`reports/t135_ab/nulidad_real.json`. Por la cola (≈ 2 min, 1,4 GB):

    python -m eim.operation.jobs --data-dir data submit --name t135-nulidad --min-ram-mb 2500 -- \
        python scripts/t135_nulidad_real.py --data backups/t135_ab
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import t135_ab_m8 as AB  # noqa: E402

from eim.analytics.nulls import cases_salidas as S  # noqa: E402
from eim.paper.exits import ab_live, bench  # noqa: E402

SEED = 216
REPS, P_REPS = 400, 20_000


def shape(p: S.Panel) -> dict:
    """Lo que la base sintética imita: dispersión, ceros, colas y el peso del día."""
    d = p.vals[1::2] - p.vals[0::2]
    keys, inv, cnt = np.unique(p.day, return_inverse=True, return_counts=True)
    means = np.bincount(inv, weights=d) / cnt
    within = float(np.mean([d[inv == k].var(ddof=1) for k in range(keys.size) if cnt[k] > 1]))
    nz = d[np.abs(d) > 1e-12]
    z = (nz - nz.mean()) / nz.std()
    return {"n": int(d.size), "days": int(keys.size), "per_day": [int(cnt.min()),
            float(np.median(cnt)), int(cnt.max()), float(cnt.std())],
            "sd": float(d.std(ddof=1)), "share_zero": float(1 - nz.size / d.size),
            "sd_nonzero": float(nz.std(ddof=1)),
            "excess_kurtosis_nonzero": float(np.mean(z ** 4) - 3),
            "sd_day_means": float(means.std(ddof=1)),
            "sd_day_means_if_independent": float(np.sqrt(within / cnt.mean()))}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--frozen", default=str(AB.FROZEN))
    ap.add_argument("--verdict", default="reports/t135_ab/veredicto.json")
    ap.add_argument("--out", default="reports/t135_ab/nulidad_real.json")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = Path(a.data)
    AB._refuse_live(data)
    frozen = ab_live.load_frozen(a.frozen)
    w = AB.World(data, frozen["prereg"])
    of = ab_live.quantile_of(frozen)
    base, cand = ab_live.pick(w.variants(lambda q: of if q == ab_live.QUANTILE else None))
    b = bench.run(ab_live.counted_ideas(w.ideas, frozen), [base.policy, cand.policy], w.ctx,
                  w.pr.risk_usd)
    ev = ab_live.evaluate(b, frozen, int(w.path.t[-1]), AB._mechanics(w))
    first = json.loads(Path(a.verdict).read_text(encoding="utf-8"))
    same = (ev["n"] == first["n"] and abs(ev["delta"] - first["delta"]) < 1e-12
            and ev["last_iso"] == first["at"])
    rows = b.paired()
    p = S.real_panel([r.by_policy[ab_live.BASE].r for r in rows],
                     [r.by_policy[ab_live.CANDIDATE].r for r in rows],
                     [r.by_policy[ab_live.CANDIDATE].day for r in rows], ev["weeks"])
    out = {"verdict_reproduced": same, "verdict": first, "n": ev["n"], "delta": ev["delta"],
           "ci": ev["ci"], "gross_part": ev["gross_r_candidate"] - ev["gross_r_base"],
           "cost_part": ev["cost_r_base"] - ev["cost_r_candidate"], "seed": SEED,
           "shape": shape(p),
           "rule_fpr": S.verdict_fpr(p, REPS, SEED + 1).as_dict(),
           "ci_fpr": S.ci_fpr(p, REPS, SEED + 1).as_dict(),
           "exact_p_one_sided": S.exact_p(p, P_REPS, SEED), "exact_p_reps": P_REPS}
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("verdict_reproduced", "n", "delta", "ci",
                                          "exact_p_one_sided")}, indent=1))
    print("regla:", out["rule_fpr"], "\nIC:", out["ci_fpr"], "\nforma:", out["shape"])
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
