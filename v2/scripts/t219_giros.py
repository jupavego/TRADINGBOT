"""T219 · ¿Dónde se concentra la pérdida del libro? El día de giro, no el lado.

Uso (desde `v2/`):
    python scripts/t219_giros.py                       # lee el libro por la API viva
    python scripts/t219_giros.py --csv libro.csv       # o un volcado ya descargado
    python scripts/t219_giros.py --json salida.json    # además, las cifras en JSON

Solo lectura. El libro se pide por `GET /v2/paper/ledger.csv` porque `paper.duckdb` lo tiene
abierto el servicio (igual que `eim.analytics.audit.sources`), y las velas salen del parquet del
disco, que no compite con nadie. No toca `eim/`, ni el libro, ni la corrida de T31.

Contesta tres preguntas, en este orden:
  1. ¿Pierde el libro los días que BTC sube? (correlación y pendiente diarias)
  2. ¿La pérdida de esos días es de los largos o de los cortos? (esperanza por lado y tramo)
  3. ¿Hay habilidad distinta por lado, o solo exposición? (la sombra, agrupada por vela)

Ninguna de estas cifras ha pasado su nulidad (T216): es diagnóstico, no cierra ni abre nada.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import duckdb

if hasattr(sys.stdout, "reconfigure"):      # la consola de Windows es cp1252
    sys.stdout.reconfigure(encoding="utf-8")

DAY_MS = 86_400_000
VELA_MS = 900_000  # la vela de 15m con que se agrupa la sombra (T215)
TRAMOS = (("fuerte al alza >= +2%", 2.0, 1e9),
          ("al alza +0,5..+2%", 0.5, 2.0),
          ("plano", -0.5, 0.5),
          ("a la baja -0,5..-2%", -2.0, -0.5),
          ("fuerte a la baja <= -2%", -1e9, -2.0))
GIRO_RET = 1.5     # qué es un giro brusco al alza: el día sube esto…
GIRO_PREV = 0.0    # …tras tres días cuyo acumulado quedó por debajo de esto


def tramo(ret: float) -> str:
    for nombre, lo, hi in TRAMOS:
        if lo <= ret < hi:
            return nombre
    return TRAMOS[0][0]


def media_ic(v: list[float]) -> dict:
    n = len(v)
    if n == 0:
        return {"n": 0, "media": None, "half": None}
    sd = st.stdev(v) if n > 1 else 0.0
    return {"n": n, "media": st.fmean(v), "half": 1.96 * sd / math.sqrt(n) if n > 1 else None}


def corr(a: list[float], b: list[float]) -> tuple[float, float]:
    ma, mb = st.fmean(a), st.fmean(b)
    num = sum((i - ma) * (j - mb) for i, j in zip(a, b, strict=True))
    den = math.sqrt(sum((i - ma) ** 2 for i in a) * sum((j - mb) ** 2 for j in b))
    r = num / den if den else 0.0
    n = len(a)
    t = r * math.sqrt((n - 2) / (1 - r * r)) if n > 2 and abs(r) < 1 else 0.0
    return r, t


def ols(pts: list[tuple[float, float]]) -> dict:
    n = len(pts)
    mx, my = st.fmean(p[0] for p in pts), st.fmean(p[1] for p in pts)
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    b = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
    a = my - b * mx
    s2 = sum((p[1] - (a + b * p[0])) ** 2 for p in pts) / (n - 2)
    se = math.sqrt(s2 / sxx)
    return {"n": n, "pendiente": b, "ee": se, "t": b / se if se else 0.0}


def libro(api: str, csv: Path | None) -> Path:
    if csv:
        return csv
    import httpx
    destino = Path("reports") / "t219_ledger.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    r = httpx.get(api.rstrip("/") + "/v2/paper/ledger.csv", timeout=300.0)
    r.raise_for_status()
    destino.write_text(r.text, encoding="utf-8")
    return destino


def vistas(con: duckdb.DuckDBPyConnection, csv: Path, velas: Path, symbol: str) -> None:
    con.execute(f"""create view L as select
      scope, symbol, cast(side as double) as side,
      cast(opened_t as double) as ot, cast(exit_t as double) as xt,
      cast(r as double) as r, coalesce(try_cast(weight as double), 1.0) as w,
      try_cast(pnl_usdt as double) as pnl,
      lower(counts_as_result) in ('true', '1') as oficial
    from read_csv_auto('{csv.as_posix()}', header=true, all_varchar=true)""")
    con.execute(f"""create view DR as with d as (
      select cast(to_timestamp(t / 1000) at time zone 'UTC' as date) as d,
             arg_min(o, t) as op, arg_max(c, t) as cl
      from read_parquet('{velas.as_posix()}') group by 1)
    select d, (cl / op - 1) * 100 as ret,
           (cl / lag(cl, 3) over (order by d) - 1) * 100 as ret3_prev from d""")
    con.execute(f"""create view X as select l.*, dr.ret, dr.ret3_prev,
      cast(to_timestamp(l.xt / 1000) at time zone 'UTC' as date) as dia
    from L l join DR dr on dr.d = cast(to_timestamp(l.xt / 1000) at time zone 'UTC' as date)
    where l.symbol = '{symbol}'""")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--api", default="http://127.0.0.1:8000")
    p.add_argument("--csv", type=Path, default=None)
    p.add_argument("--data-dir", type=Path, default=Path("data"))
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--json", type=Path, default=None)
    a = p.parse_args()

    csv = libro(a.api, a.csv)
    velas = a.data_dir / "candles" / f"symbol={a.symbol}" / "timeframe=1h" / "data.parquet"
    con = duckdb.connect()
    vistas(con, csv, velas, a.symbol)
    out: dict = {"symbol": a.symbol, "libro": str(csv)}

    # ── 0. La ventana, para saber qué mercado se está midiendo ────────────────────────────────
    dias = con.execute("""select dr.ret from DR dr where dr.d
      between (select min(dia) from X where oficial)
          and (select max(dia) from X where oficial)""").fetchall()
    sube = [r[0] for r in dias if r[0] > 0]
    baja = [r[0] for r in dias if r[0] < 0]
    out["ventana"] = {"dias": len(dias), "al_alza": len(sube), "a_la_baja": len(baja),
                      "media_alza": st.fmean(sube), "media_baja": st.fmean(baja),
                      "suma_diarios": sum(r[0] for r in dias)}
    print(f"VENTANA · {len(dias)} días: {len(sube)} al alza (media {st.fmean(sube):+.2f} %) · "
          f"{len(baja)} a la baja (media {st.fmean(baja):+.2f} %) · "
          f"suma de diarios {sum(r[0] for r in dias):+.1f} %")

    # ── 1. ¿Pierde el libro los días que sube? ────────────────────────────────────────────────
    por_dia = con.execute("""select dr.ret, x.n, x.pnl, x.ru, x.ru / x.n as rpo from (
       select dia, count(*) as n, sum(pnl) as pnl, sum(r * w) as ru
       from X where oficial group by 1) x join DR dr on dr.d = x.dia""").fetchall()
    ret = [r[0] for r in por_dia]
    out["dia"] = {
        "n_dias": len(por_dia), "n_ops": sum(r[1] for r in por_dia),
        "pnl": sum(r[2] for r in por_dia),
        "corr_pnl": corr(ret, [r[2] for r in por_dia]),
        "corr_r": corr(ret, [r[3] for r in por_dia]),
        "pendiente": ols([(r[0], r[4]) for r in por_dia]),
    }
    r_r, t_r = out["dia"]["corr_r"]
    b = out["dia"]["pendiente"]
    print(f"\nDÍA · {len(por_dia)} días con cierres, {out['dia']['n_ops']} operaciones, "
          f"PnL {out['dia']['pnl']:+.1f} USDT")
    print(f"  R del día frente al retorno de BTC: r {r_r:+.3f} (t {t_r:+.2f})")
    print(f"  pendiente {b['pendiente']:+.4f} R/op por cada +1 % de BTC "
          f"(ee {b['ee']:.4f}, t {b['t']:+.2f})")

    # ── 2. ¿De qué lado es la pérdida de esos días? ───────────────────────────────────────────
    filas = con.execute("select side, r * w as ru, pnl, ret from X where oficial").fetchall()
    out["lado_tramo"] = []
    print("\nLADO Y TRAMO (libro oficial, por día de salida)")
    print(f"  {'tramo':<24}{'lado':<7}{'n':>5}{'R/op':>9}{'±':>8}{'PnL':>10}")
    for nombre, _, _ in TRAMOS:
        for s, lab in ((1, "largo"), (-1, "corto")):
            sel = [f for f in filas if tramo(f[3]) == nombre and (f[0] > 0) == (s > 0)]
            m = media_ic([f[1] for f in sel])
            if not m["n"]:
                continue
            pnl = sum(f[2] for f in sel)
            out["lado_tramo"].append({"tramo": nombre, "lado": lab, **m, "pnl": pnl})
            print(f"  {nombre:<24}{lab:<7}{m['n']:>5}{m['media']:>9.3f}"
                  f"{(m['half'] or 0):>8.3f}{pnl:>10.1f}")
    out["lado"] = {}
    for s, lab in ((1, "largo"), (-1, "corto")):
        sel = [f for f in filas if (f[0] > 0) == (s > 0)]
        m = media_ic([f[1] for f in sel])
        out["lado"][lab] = {**m, "pnl": sum(f[2] for f in sel)}
        print(f"  TOTAL {lab:<6}n={m['n']:<5} R/op {m['media']:+.3f} ± {m['half']:.3f}  "
              f"PnL {out['lado'][lab]['pnl']:+.1f}")

    # ── 3. Los giros bruscos al alza ──────────────────────────────────────────────────────────
    giros = con.execute(f"""select dr.d, dr.ret, dr.ret3_prev, x.n, x.nl, x.pnl, x.ru from (
       select dia, count(*) as n, sum(case when side > 0 then 1 else 0 end) as nl,
              sum(pnl) as pnl, sum(r * w) as ru from X where oficial group by 1) x
       join DR dr on dr.d = x.dia
       where dr.ret >= {GIRO_RET} and dr.ret3_prev < {GIRO_PREV} order by dr.d""").fetchall()
    tot = sum(g[5] for g in giros)
    out["giros"] = {"criterio": f"ret >= +{GIRO_RET} % y 3 días previos < {GIRO_PREV} %",
                    "dias": [{"d": str(g[0]), "ret": g[1], "ret3_prev": g[2], "n": g[3],
                              "largas": g[4], "pnl": g[5], "ru": g[6]} for g in giros],
                    "pnl": tot, "n": sum(g[3] for g in giros),
                    "cuota_perdida": tot / out["dia"]["pnl"] if out["dia"]["pnl"] else None}
    print(f"\nGIROS BRUSCOS AL ALZA ({out['giros']['criterio']})")
    for g in giros:
        print(f"  {g[0]}  BTC {g[1]:+.2f} % (3 d antes {g[2]:+.2f} %)  n={g[3]:<3} "
              f"largas={g[4]:<3} PnL {g[5]:+.1f}  R {g[6]:+.2f}")
    if out["dia"]["pnl"]:
        print(f"  TOTAL {len(giros)} días: {tot / out['dia']['pnl'] * 100:.0f} % de la pérdida "
              f"con {out['giros']['n'] / out['dia']['n_ops'] * 100:.0f} % de las operaciones")

    # ── 4. Los cortos de los días al alza, y cada tanda de largos ─────────────────────────────
    cortos = con.execute(f"""select count(*), sum(pnl) from X
      where oficial and side < 0 and ret >= {GIRO_RET}""").fetchone()
    out["cortos_dias_alza"] = {"n": cortos[0], "pnl": cortos[1]}
    print(f"\nCORTOS de los días de ≥ +{GIRO_RET} %: n={cortos[0]}, PnL {cortos[1]:+.1f} USDT")
    out["tandas_largas"] = []
    print("\nCADA TANDA DE LARGOS (por día de apertura)")
    for row in con.execute(f"""select cast(to_timestamp(ot / 1000) at time zone 'UTC' as date) as d,
        count(*), sum(pnl), sum(r * w), avg(r) from L
        where oficial and side > 0 and symbol = '{a.symbol}' group by 1 order by 1""").fetchall():
        out["tandas_largas"].append({"d": str(row[0]), "n": row[1], "pnl": row[2],
                                     "ru": row[3], "r_medio": row[4]})
        print(f"  {row[0]}  n={row[1]:<3} PnL {row[2]:+9.1f}  R {row[3]:+6.2f}  "
              f"r medio {row[4]:+.3f}")

    # ── 5. La sombra, agrupada por vela de apertura (los IC honestos de T215) ─────────────────
    sombra = con.execute(f"""select cast(ot / {VELA_MS} as bigint), side, r, ret from X
      where scope = 'sombra' and r is not null""").fetchall()
    out["sombra_agrupada"] = []
    print("\nSOMBRA agrupada por vela de apertura de 15m (sin veto: se generan los dos lados)")
    for nombre, lo, hi in TRAMOS:
        for s, lab in ((1, "largo"), (-1, "corto")):
            g: dict[int, list[float]] = defaultdict(list)
            for vela, side, r, ret in sombra:
                if lo <= ret < hi and (side > 0) == (s > 0):
                    g[vela].append(r)
            m = media_ic([st.fmean(v) for v in g.values()])
            if m["n"] < 2:
                continue
            out["sombra_agrupada"].append({"tramo": nombre, "lado": lab, **m})
            print(f"  {nombre:<24}{lab:<7}velas={m['n']:<5}R/vela {m['media']:+.3f} "
                  f"± {m['half']:.3f}")

    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"\nJSON → {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
