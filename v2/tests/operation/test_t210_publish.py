"""T210: el informe semanal y la auditoría no publican un E[R] ni un ΔE[R] por perfil sin su dmd.

Criterio 1 de T210: «una prueba falla si se publica un ΔE[R] por perfil sin su dmd». Se mira lo
que de verdad se publica (el JSON y el Markdown), con el libro real de W43–W46 para el semanal y
un libro de tres semanas para la auditoría; y, de paso, la partición topes / resto (criterio 2) y
el lado y la correlación diaria (criterio 4).
"""

from __future__ import annotations

import csv
import re

import pytest

from eim.analytics.audit import build, kpis, render
from eim.operation import report, weekly
from eim.paper import utility_read as ur
from tests.paper.test_cuadre_w43_w46 import FIXTURE, compose, monday
from tests.paper.test_t210_utility import assert_every_figure_has_its_dmd, book


def table(md: str, title: str) -> tuple[list[str], list[list[str]]]:
    """Cabecera y filas de la primera tabla Markdown que sigue al título dado."""
    lines = md.splitlines()
    i = next(k for k, ln in enumerate(lines) if title in ln)
    while not lines[i].startswith("|"):
        i += 1
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in lines[i:]
             if ln.startswith("|")]
    stop = next((k for k, ln in enumerate(lines[i:]) if not ln.startswith("|")), None)
    cells = cells[:stop] if stop is not None else cells
    return cells[0], cells[2:]


def every_delta_has_its_dmd(head: list[str], rows: list[list[str]]) -> int:
    d, m = head.index("ΔE[R]"), head.index("dmd")
    shown = [r for r in rows if r[d] != "—"]
    for r in shown:
        assert r[m] != "—", f"ΔE[R] {r[d]} publicado sin dmd: {r}"
    return len(shown)


@pytest.fixture(scope="module")
def w46() -> dict:
    with FIXTURE.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return compose(rows, monday(2026, 46))


def test_el_semanal_publica_cada_delta_con_su_dmd(w46: dict):
    u = w46["utility"]
    assert u["available"] and u["unit"] == "semanas"
    assert assert_every_figure_has_its_dmd(u) >= 2               # total y al menos un perfil
    assert assert_every_figure_has_its_dmd({"by_profile": w46["official"]["by_profile"]}) >= 1
    md = report.render_md(w46)
    head, rows = table(md, "La utilidad, con su potencia (T210)")
    assert every_delta_has_its_dmd(head, rows) >= 2
    assert "Lectura" in head and any("dentro del ruido" in "".join(r) for r in rows)


def test_el_semanal_parte_la_utilidad_y_dice_el_lado(w46: dict):
    off = w46["official"]
    s = off["split"]
    assert s["stops"]["n"] + s["rest"]["n"] == off["n"]
    assert s["stops"]["pnl_usdt"] + s["rest"]["pnl_usdt"] == pytest.approx(off["pnl_usdt"])
    md = report.render_md(w46)
    head, rows = table(md, "| Alcance | Operaciones en el tramo")
    assert {"dmd", "Topes completos (n · USDT)", "Resto (n · USDT)"} <= set(head)
    assert all(r[head.index("dmd")] != "—" for r in rows if r[head.index("R medio")] != "—")
    assert "Una apuesta, no cuatro" in md and "cortas" in md


def test_el_semanal_sin_libro_no_inventa_la_comparacion():
    u = weekly.utility(None, 0, weekly.WEEK_MS)
    assert not u["available"]


# --- auditoría --------------------------------------------------------------------------------

NOW = ur.DAY_MS * 21 + (1_800_000_000_000 - 1_800_000_000_000 % ur.DAY_MS)


def audit_rows() -> list[dict]:
    rows = []
    for r in book():
        rows.append(r | {"timeframe": "1h", "kind": "market", "fees": 0.5, "slip": 0.0,
                         "funding": 0.0, "notional": 5000.0, "strategy": "s1",
                         "leverage": 3.0, "cost_params": "{}", "counts_as_result": True,
                         "exclusion": ""})
    return rows


def test_la_auditoria_publica_cada_er_y_delta_con_su_dmd():
    a = build.build(audit_rows(), NOW, "2026-12-14T00:00:00Z")
    b = a["book"]
    for k in ("all", "last28", "prev7", "last7"):
        assert b[k]["mde_r"] is not None and b[k]["e_r_reading"], k
    assert all(s["mde_r"] is not None and "split" in s for s in b["by_profile"].values())
    wd = b["week_delta"]
    assert assert_every_figure_has_its_dmd(wd) == 1 + len(wd["by_profile"])
    md = render.markdown(a | {"paths": {"md": "x.md", "json": "x.json"}})
    head, rows = table(md, "| Grupo | n | Acierto")
    assert "dmd" in head and all(r[head.index("dmd")] != "—" for r in rows if r[1] != "0")
    head, rows = table(md, "Los últimos 7 días frente a los 7 anteriores")
    assert every_delta_has_its_dmd(head, rows) >= 2
    head, rows = table(md, "Perfil (con su potencia y su partición")
    assert {"dmd", "Topes completos (n · USDT)", "Resto (n · USDT)"} <= set(head)
    assert len(rows) == 3 and all(r[head.index("dmd")] != "—" for r in rows)
    assert "Una apuesta, no cuatro" in md and "Partición (T210)" in md
    assert re.search(r"SEMANA \(T210\): ΔE\[R\] [+-]\d\.\d{3} \(dmd ±\d\.\d{3}\)",
                     render.console(a | {"paths": {"md": "x.md", "json": "x.json"}}))


def test_el_cambio_desde_la_auditoria_anterior_lleva_su_dmd():
    rows = audit_rows()
    first = build.build([r for r in rows if r["exit_t"] < NOW - 7 * ur.DAY_MS],
                        NOW - 7 * ur.DAY_MS, "2026-12-07T00:00:00Z")
    second = build.build(rows, NOW, "2026-12-14T00:00:00Z", prev=first)
    m = second["deltas"]["metrics"]
    for k in ("all.e_r", "last7.e_r"):
        assert m[k]["mde"] is not None and m[k]["reading"] in (ur.BELOW, ur.ABOVE), k
    md = render.markdown(second | {"paths": {"md": "x.md", "json": "x.json"}})
    assert re.search(r"`all\.e_r`: .*; dmd ±\d\.\d{3}: ", md)


def test_una_auditoria_anterior_a_t210_se_lee_por_su_ic():
    # una auditoría vieja no guardaba `sd_r`: la dmd de los 7 días sale de su IC 95 %
    rows = audit_rows()
    first = build.build([r for r in rows if r["exit_t"] < NOW - 7 * ur.DAY_MS],
                        NOW - 7 * ur.DAY_MS, "2026-12-07T00:00:00Z")
    sd = first["book"]["last7"].pop("sd_r")
    second = build.build(rows, NOW, "2026-12-14T00:00:00Z", prev=first)
    assert sd > 0 and second["deltas"]["metrics"]["last7.e_r"]["mde"] is not None


def test_kpis_sin_filas_no_rompen():
    k = kpis.book_kpis([], NOW)
    assert k["all"]["n"] == 0 and k["week_delta"]["total"]["verdict"] == ur.NO_SAMPLE


def test_la_guardia_del_markdown_falla_si_falta_la_dmd():
    md = "## X\n\n| Alcance | ΔE[R] | dmd |\n|---|--:|--:|\n| moderado | +0.070 | — |\n"
    with pytest.raises(AssertionError, match="sin dmd"):
        every_delta_has_its_dmd(*table(md, "## X"))
