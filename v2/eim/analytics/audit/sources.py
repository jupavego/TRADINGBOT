"""Entradas de la auditoría (T159): la API local, el QC de la captura HFT y el funding público.

Solo lectura. El libro se lee por la API porque `paper.duckdb` lo tiene abierto el servicio
(diagnóstico de la fase 24, §8). El funding sale del REST público de Binance con el proveedor que
ya usa el arbitraje (`BinanceArbData`), sin claves; con `--sin-red` se marca «sin medir».
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

YEAR_MS = 365 * 86_400_000


def fetch_csv(api: str, path: str, timeout: float = 60.0) -> list[dict]:
    r = httpx.get(api.rstrip("/") + path, timeout=timeout)
    r.raise_for_status()
    return list(csv.DictReader(io.StringIO(r.text)))


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def variants(api: str) -> list[str]:
    try:
        r = httpx.get(api.rstrip("/") + "/v2/paper/variant", timeout=15.0)
        r.raise_for_status()
        return [v["name"] for v in r.json().get("variants", [])]
    except (httpx.HTTPError, ValueError, KeyError):
        return []


def paper_view(api: str, symbol: str = "BTCUSDT") -> dict:
    """La vista de la mesa (`GET /v2/paper`), leída una sola vez por auditoría.

    De ella salen la puerta del marco mayor (T212), las fichas del panel, `accounting` y las
    posiciones abiertas (T219). Si la API no responde, o la vista se está recalculando, la
    auditoría sigue sin ella y lo dice.
    """
    try:
        r = httpx.get(api.rstrip("/") + "/v2/paper", params={"symbol": symbol}, timeout=90.0)
        r.raise_for_status()
        d = r.json()
        return d if isinstance(d, dict) else {}
    except (httpx.HTTPError, ValueError):
        return {}


def gates(api: str, symbol: str = "BTCUSDT", view: dict | None = None) -> list[dict]:
    """T212: la puerta del marco mayor tal como la publica la mesa (`htf_gates`).

    Si la API es anterior a T212, o la vista está recalculándose, la auditoría sigue sin ella.
    """
    v = paper_view(api, symbol) if view is None else view
    return list((v or {}).get("htf_gates") or [])


def rejections(api: str, profiles: tuple[str, ...], now_ms: int, days: int,
               symbol: str = "BTCUSDT", limit: int = 2000) -> dict:
    """T219: los rechazos de cada perfil en la ventana, de la bitácora (`/v2/paper/journal`).

    Una página de `limit` eventos, los más recientes; si acaba dentro de la ventana, el recuento
    sale como «al menos». Sin respuesta, el perfil queda «sin medir» (`None`), no en 0.
    """
    from eim.analytics.audit.drift import count_rejections

    out: dict[str, dict | None] = {}
    for pid in profiles:
        try:
            r = httpx.get(api.rstrip("/") + "/v2/paper/journal", timeout=60.0,
                          params={"symbol": symbol, "profile": pid, "cat": "rechazada",
                                  "limit": limit})
            r.raise_for_status()
            evs = list(r.json().get("events") or [])
        except (httpx.HTTPError, ValueError, AttributeError):
            out[pid] = None
            continue
        out[pid] = count_rejections(evs, now_ms, days, limit)
    return out


def candles(data_dir: Path, symbol: str = "BTCUSDT", tfs: tuple[str, ...] = ("1h", "4h"),
            bars: int = 3000) -> dict:
    """Velas del disco para el signo de las puertas (T215): solo lectura, sin tocar la API.

    El almacén es parquet, así que leerlo no compite con el servicio (al contrario que
    `paper.duckdb`). Si no hay velas de un marco, ese marco se queda sin medir.
    """
    from eim.data.store import Store

    st = Store(data_dir)
    out = {}
    for tf in tfs:
        try:
            out[tf] = st.read_candles(symbol, tf, last=bars)
        except Exception:               # noqa: BLE001 — sin velas = sin medir, no un fallo
            out[tf] = []
    return out


def calibration(api: str, symbol: str = "BTCUSDT", tf: str = "1h") -> dict:
    """Pronósticos persistidos frente a velas (T19/T26), tal como los publica la API."""
    try:
        r = httpx.get(api.rstrip("/") + "/v2/calibration", params={"symbol": symbol, "tf": tf},
                      timeout=60.0)
        r.raise_for_status()
        return {"symbol": symbol, "tf": tf, **r.json()}
    except (httpx.HTTPError, ValueError):
        return {}


def hft_quality(data_dir: Path, symbol: str = "BTCUSDT") -> dict:
    """Horas completas de la ventana del QC y días de libro L2 auditados (desde `t78_streak.since`)."""
    p = data_dir / "micro_hft" / "qc" / f"symbol={symbol}" / "summary.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"source": str(p), "pct_complete": None, "l2_days": None}
    streak = d.get("t78_streak") or {}
    since = streak.get("since")
    days = None
    if since:
        t0 = datetime.strptime(since, "%Y-%m-%dT%H").replace(tzinfo=UTC)
        days = (datetime.now(UTC) - t0).total_seconds() / 86_400
    return {"source": str(p), "generated_at": d.get("generated_at"),
            "pct_complete": d.get("pct_complete"), "window_h": d.get("window_h"),
            "streak_h": (streak.get("current") or {}).get("hours"),
            "best_streak_h": (streak.get("best") or {}).get("hours"), "l2_days": days}


def funding_apr(symbols: tuple[str, ...], now_ms: int) -> dict[str, float | None]:
    """Funding realizado de los últimos 12 meses, sumado y llevado a un año (tasa anual simple)."""
    from eim.data.providers.binance_arb import BinanceArbData

    prov = BinanceArbData()
    out: dict[str, float | None] = {}
    for sym in symbols:
        try:
            rows = prov.funding_history(sym, now_ms - YEAR_MS, now_ms)
        except Exception:                   # noqa: BLE001 — sin red = sin medir, no un fallo
            out[sym] = None
            continue
        if len(rows) < 2:
            out[sym] = None
            continue
        span = (rows[-1][0] - rows[0][0]) / YEAR_MS
        out[sym] = sum(r for _, r in rows) / span if span > 0 else None
    return out


def previous(out_dir: Path, today: str) -> dict | None:
    """La auditoría anterior más reciente (no la de hoy, si se repite el mismo día)."""
    files = sorted(p for p in out_dir.glob("audit_*.json") if today not in p.name)
    if not files:
        return None
    try:
        return json.loads(files[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def previous_composition(out_dir: Path, today: str) -> dict | None:
    """T219: la composición anterior más reciente, la del informe diario o la de una auditoría."""
    best: tuple[str, dict] | None = None
    for p in out_dir.glob("*.json"):
        if today in p.name or not p.name.startswith(("composicion_", "audit_")):
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        c = d.get("composition") if p.name.startswith("audit_") else d
        if isinstance(c, dict) and c.get("profile") and (
                best is None or str(c.get("generated_at")) > best[0]):
            best = (str(c.get("generated_at")), c)
    return best[1] if best else None


def literature(folder: Path) -> dict:
    """Última re-medición de la biblioteca (T232, `reports/literature/aprende_*.json`)."""
    from eim.data.library_learn import latest_report
    d = latest_report(Path(folder))
    return {k: d.get(k) for k in ("date", "line", "decisions")} if d else {}


def nursery(path: Path) -> dict:
    """Resumen de la cantera que deja el informe de T172 (`reports/nursery/latest.json`)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
