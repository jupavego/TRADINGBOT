"""Qué viaja en la experiencia compartida (T61) y con qué regla de unión.

Clasificación (decisión del usuario 2026-10-18, `PLAN/T61.md`):
- `keyed`: clave natural; misma clave y contenido (sin las columnas `volatile`) distinto =
  conflicto (se conserva lo local, se registra, nunca se pisa en silencio).
- `counter`: tiene un contador local (`seq`); se une por contenido y se reasigna el contador.
- `versions`: `val_versions`/`val_windows` (se unen por `(sid, huella)`, ver `share_versions`).
- No viajan: lo reproducible (velas, funding, calendario, biblioteca), lo derivado
  (`val_verdicts`, `forecasts`, tablero de líderes) y el estado de la máquina (kill-switch,
  latidos, `copy_state`, libro de la subcuenta, `op_*`, `risk_decisions`) ni los secretos.

T196 (2026-11-18): el libro fijo del bróker simulado (`paper_ledger`) también viaja. Antes se
daba por derivable de `paper_ctx`, pero lo recalculado al importar queda `retro` (se registra
horas después del cierre) y el universo oficial de T144 lo excluye: lo vivido en otro equipo no
podía contar nunca. Ahora viaja la fila tal como la escribió el equipo que la vivió, con su
`retro` calculado allí. La clave `ledger_id` (alcance|perfil|símbolo|idea, y la idea es
símbolo:marco:vela:estrategia) hace que la misma vela vivida en dos equipos sea UNA operación:
gana la local y la otra queda en `share_conflicts` si su resultado difiere.
"""

from __future__ import annotations

from dataclasses import dataclass

FORMAT = 2              # 2 (T117): una tabla grande viaja en partes (`parts`)
FORMATS = (1, 2)        # los que este código sabe leer
SCHEMA_VERSION = 1      # sube si cambia la forma de lo exportado; se rechazan los mayores
PART_BYTES = 64 * 1024 * 1024   # por encima, la tabla se trocea (GitHub corta en 100 MB)
LOG_DDL = (
    """CREATE TABLE IF NOT EXISTS import_log (
        import_id VARCHAR, at_ms BIGINT, tbl VARCHAR, src_machine VARCHAR, src_created VARCHAR,
        n_new BIGINT, n_dup BIGINT, n_conflict BIGINT, n_incompatible BIGINT,
        by_machine VARCHAR)""",
    """CREATE TABLE IF NOT EXISTS share_origin (
        tbl VARCHAR, key VARCHAR, machine VARCHAR, import_id VARCHAR, PRIMARY KEY (tbl, key))""",
    """CREATE TABLE IF NOT EXISTS share_conflicts (
        import_id VARCHAR, tbl VARCHAR, key VARCHAR, src_machine VARCHAR, differs VARCHAR,
        remote_row VARCHAR)""",
)


@dataclass(frozen=True)
class Spec:
    db: str                       # archivo de la base (sin ruta)
    name: str                     # tabla
    kind: str                     # keyed | counter | versions
    key: tuple[str, ...] = ()     # columnas de la identidad
    volatile: tuple[str, ...] = ()  # no cuentan para decidir «conflicto» (tiempos locales)
    note: str = ""


REPORTS, PAPER, LEADERS = "reports.duckdb", "paper.duckdb", "leaders.duckdb"
SPECS: tuple[Spec, ...] = (
    Spec(REPORTS, "reports", "keyed", ("symbol", "timeframe", "agent_id", "version", "asof_ms")),
    Spec(REPORTS, "sim_trades", "keyed", ("id",)),
    Spec(PAPER, "paper_ctx", "keyed", ("symbol", "timeframe", "asof_ms"),
         ("origin", "created_ms"), "contexto por vela: de él salen, deterministas, las ideas"),
    # T196: el tamaño, el capital y los tiempos de registro dependen del camino de capital de cada
    # equipo (volátiles); el resultado de la operación (precios, salida, R, `retro`) no.
    Spec(PAPER, "paper_ledger", "keyed", ("ledger_id",),
         ("pnl_usdt", "qty", "notional", "leverage", "fees", "slip", "funding", "weight",
          "floor_trade", "recorded_ms", "payload", "capital_before", "capital_after"),
         "libro fijo: la operación tal como la vivió su equipo; una vela = una operación"),
    Spec(PAPER, "val_versions", "versions"),
    Spec(PAPER, "val_windows", "versions"),
    Spec(LEADERS, "leaders", "keyed", ("id",),
         ("label", "status", "discovered_at", "updated_at", "evidence"),
         "registro de líderes; lo local manda en etiqueta y estado"),
    Spec(LEADERS, "leader_funding", "keyed", ("leader_id", "symbol", "t"),
         ("observed_at", "source")),
    Spec(LEADERS, "leader_leverage", "keyed", ("leader_id", "symbol", "t"), ("observed_at",)),
    Spec(LEADERS, "leader_positions", "keyed", ("leader_id", "observed_at"), ("positions",),
         "fotos en vivo: no se reproducen. La misma foto puede estar en dos formatos (T178)"),
    Spec(LEADERS, "leader_follow", "keyed", ("leader_id", "tid", "oid"),
         ("observed_at", "follow_at", "quote_t", "bid", "ask", "mid", "src"),
         "precio del seguidor grabado en vivo; la misma ejecución = la misma fila"),
    Spec(LEADERS, "leader_fills", "keyed", ("leader_id", "tid", "oid"),
         ("observed_at", "channel", "source"),
         "tras sus cotizaciones: una unión a medias no deja ejecuciones sin precio a la poda"),
    Spec(LEADERS, "leader_recon", "keyed", ("machine", "leader_id", "observed_at"),
         ("t", "checked", "skipped", "size_ok", "match", "resynced", "diffs", "clock_offset_ms",
          "retries")),
    Spec(LEADERS, "leader_gaps", "keyed", ("machine", "leader_id", "symbol", "t_from", "t_to",
                                           "cause"), ("detail", "observed_at", "recovered")),
    Spec(LEADERS, "copy_journal", "counter", ("leader_id", "t", "kind", "coin", "code", "text"),
         ("seq", "data")),
)
DB_ORDER = (REPORTS, PAPER, LEADERS)
NOT_SHARED = {
    "candles/funding/calendar/biblioteca": "reproducible: cada máquina lo vuelve a descargar",
    "val_verdicts, forecasts, leader_verdicts, leader_portfolio": "derivado: se recalcula",
    "leader_archive, leader_archive_trips (T128)":
        "lo podado de los rechazados, ya plegado: cada equipo archiva lo suyo",
    "kill_switch.json, operation/, copy_state, op_alerts, op_equity, risk_decisions":
        "estado de la máquina: nunca se mezcla",
    "paper_protection, paper_protection_pass (T110)":
        "diario de la protección de esta máquina: nunca se mezcla",
    "obs.duckdb (observatorio, T73)": "derivado de los JSONL de cada máquina: no viaja",
    ".env, claves": "secretos: nunca se exportan",
}


def specs_of(db: str) -> list[Spec]:
    return [s for s in SPECS if s.db == db]


def parts_of(meta: dict) -> list[dict]:
    """Archivos de una tabla del manifest: `[{file, rows, sha256}…]` (formato 1: uno solo)."""
    if "parts" in meta:
        return list(meta["parts"])
    return [{"file": meta["file"], "rows": meta.get("rows"), "sha256": meta["sha256"]}]
