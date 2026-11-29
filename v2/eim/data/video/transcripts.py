"""Transcripciones (T65) en `data/video/transcripts.duckdb`, fuera de git y fuera de la mezcla
entre equipos (T61) y de las copias: es contenido de terceros (postura de YouTube, punto 1).

Base propia por lo mismo que T66: el servicio de T64 abre `data/video.duckdb` en cada pasada y
DuckDB admite un solo proceso escritor. Todo es solo-añadir y point-in-time (`recorded_at`):
- `video_segments`: un tramo de texto con tiempo, clave `(run_id, seg_id)` (repetir no duplica).
- `video_transcript_chunks`: el checkpoint de cada tramo de audio hecho (se guarda en la misma
  transacción que sus segmentos: un corte a mitad no deja un tramo a medias).
- `video_transcripts`: cada cambio de estado de una corrida (`en_curso` → `ok`/`degraded`/
  `fallido`) es una fila nueva; la vigente es la última de cada `run_id`.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from eim.core.video import TranscriptSegment
from eim.data.duck import connect_compat, tune

_RUN = ("run_id, video_id, source, origin, status, duration_s, lang, engine, model, "
        "weights_sha, metrics, reasons, compute_s, audio_deleted, params_version, recorded_at")
_RUN_COLS = tuple(c.strip() for c in _RUN.split(","))
_DDL = """
CREATE TABLE IF NOT EXISTS video_transcripts (
    run_id VARCHAR, video_id VARCHAR, source VARCHAR, origin VARCHAR, status VARCHAR,
    duration_s DOUBLE, lang VARCHAR, engine VARCHAR, model VARCHAR, weights_sha VARCHAR,
    metrics VARCHAR, reasons VARCHAR, compute_s DOUBLE, audio_deleted BOOLEAN,
    params_version VARCHAR, recorded_at BIGINT, seq BIGINT);
CREATE TABLE IF NOT EXISTS video_segments (
    run_id VARCHAR, video_id VARCHAR, seg_id BIGINT, t_ini DOUBLE, t_fin DOUBLE, text VARCHAR,
    source VARCHAR, engine VARCHAR, model VARCHAR, weights_sha VARCHAR, lang VARCHAR,
    quality DOUBLE, no_speech DOUBLE, chunk INTEGER, recorded_at BIGINT,
    PRIMARY KEY (run_id, seg_id));
CREATE TABLE IF NOT EXISTS video_transcript_chunks (
    run_id VARCHAR, video_id VARCHAR, chunk INTEGER, t0 DOUBLE, t1 DOUBLE, n_segments INTEGER,
    weights_sha VARCHAR, compute_s DOUBLE, recorded_at BIGINT, PRIMARY KEY (run_id, chunk));
"""
_LATEST = f"""
SELECT {_RUN} FROM (SELECT *, row_number() OVER (PARTITION BY run_id ORDER BY seq DESC) AS rn
                    FROM video_transcripts WHERE recorded_at <= ?) WHERE rn = 1
"""
_SEG = ("video_id", "seg_id", "t_ini", "t_fin", "text", "source", "engine", "model",
        "weights_sha", "lang", "quality", "no_speech", "chunk")
FINAL = ("ok", "degraded", "fallido")
FAR = 2**62


def transcripts_path(data_dir: str | Path | None = None) -> Path:
    base = data_dir if data_dir is not None else os.environ.get("EIM_DATA_DIR", "data")
    return Path(base) / "video" / "transcripts.duckdb"


class TranscriptStore:
    def __init__(self, path: str | Path) -> None:
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._con = connect_compat(self._path)   # la escribe el entorno de motores
        tune(self._con)
        self._con.execute(_DDL)
        self._lock = threading.Lock()

    def close(self) -> None:
        with self._lock:
            self._con.close()

    def _q(self, sql: str, params: list | tuple = ()) -> list[tuple]:
        with self._lock:
            return self._con.execute(sql, list(params)).fetchall()

    # --- corridas ---------------------------------------------------------------------
    def runs(self, video_id: str | None = None, asof: int = FAR) -> list[dict]:
        sql, params = f"SELECT * FROM ({_LATEST})", [asof]
        if video_id:
            sql, params = sql + " WHERE video_id = ?", [*params, video_id]
        out = []
        for r in self._q(sql + " ORDER BY run_id", params):
            d = dict(zip(_RUN_COLS, r, strict=True))
            d["metrics"] = json.loads(d["metrics"] or "{}")
            d["reasons"] = json.loads(d["reasons"] or "[]")
            out.append(d)
        return sorted(out, key=lambda d: (d["run_id"].rsplit(":", 1)[-1].zfill(20), d["run_id"]))

    def record_run(self, run: dict, now: int) -> None:
        row = {**{c: None for c in _RUN_COLS}, **run, "recorded_at": now}
        row["metrics"] = json.dumps(row["metrics"] or {}, ensure_ascii=False, default=str)
        row["reasons"] = json.dumps(list(row["reasons"] or []), ensure_ascii=False)
        with self._lock:
            (seq,) = self._con.execute("SELECT coalesce(max(seq), 0) + 1 FROM "
                                       "video_transcripts").fetchone()
            self._con.execute(f"INSERT INTO video_transcripts VALUES "
                              f"({','.join('?' * (len(_RUN_COLS) + 1))})",
                              [*(row[c] for c in _RUN_COLS), seq])

    def open_run(self, video_id: str, source: str, origin: str, params_version: str,
                 now: int, **info) -> tuple[str, bool]:
        """Reanuda la última corrida de este video y fuente que no terminó bien (`en_curso` si
        el proceso murió, `fallido` si falló un tramo): sus tramos hechos no se repiten. Si la
        última terminó `ok`/`degraded`, o no hay ninguna, abre una nueva."""
        mine = [r for r in self.runs(video_id)
                if r["source"] == source and r["params_version"] == params_version]
        if (mine and mine[-1]["status"] in ("en_curso", "fallido")
                and not mine[-1]["metrics"].get("abandoned")):
            last = mine[-1]
            if last["status"] == "fallido":
                self.record_run({**last, **info, "status": "en_curso"}, now)
            return last["run_id"], True
        taken = {r["run_id"] for r in self.runs(video_id)}
        stamp = now
        while f"{video_id}:{source}:{stamp}" in taken:   # mismo milisegundo: id único
            stamp += 1
        run_id = f"{video_id}:{source}:{stamp}"
        self.record_run({"run_id": run_id, "video_id": video_id, "source": source,
                         "origin": origin, "status": "en_curso",
                         "params_version": params_version, **info}, now)
        return run_id, False

    def finish(self, run_id: str, status: str, now: int, **info) -> None:
        if status not in FINAL:
            raise ValueError(f"estado final desconocido: {status}")
        last = next(r for r in self.runs() if r["run_id"] == run_id)
        self.record_run({**last, **info, "status": status}, now)

    # --- tramos y segmentos -----------------------------------------------------------
    def done_chunks(self, run_id: str) -> dict[int, str]:
        """Tramos ya hechos de la corrida → SHA de los pesos con que se hicieron."""
        return dict(self._q("SELECT chunk, weights_sha FROM video_transcript_chunks "
                            "WHERE run_id = ?", [run_id]))

    def save_chunk(self, run_id: str, chunk: int, t0: float, t1: float,
                   segs: list[TranscriptSegment], weights_sha: str, compute_s: float,
                   now: int, video_id: str) -> int:
        """Segmentos + checkpoint del tramo en una sola transacción. Devuelve los nuevos."""
        rows = [(run_id, s.video_id, s.seg_id, s.t_ini, s.t_fin, s.text, s.source, s.engine,
                 s.model, s.weights_sha, s.lang, s.quality, s.no_speech, s.chunk, now)
                for s in segs]
        count = "SELECT count(*) FROM video_segments WHERE run_id = ?"
        with self._lock:
            before = self._con.execute(count, [run_id]).fetchone()[0]
            self._con.execute("BEGIN TRANSACTION")
            try:
                if rows:
                    self._con.executemany("INSERT OR IGNORE INTO video_segments VALUES "
                                          f"({','.join('?' * 15)})", rows)
                self._con.execute("INSERT OR IGNORE INTO video_transcript_chunks VALUES "
                                  "(?,?,?,?,?,?,?,?,?)", [run_id, video_id, chunk, t0, t1,
                                                          len(rows), weights_sha, compute_s,
                                                          now])
                self._con.execute("COMMIT")
            except Exception:
                self._con.execute("ROLLBACK")
                raise
            after = self._con.execute(count, [run_id]).fetchone()[0]
        return int(after - before)

    def chunk_compute(self, run_id: str) -> float:
        """Cómputo de todos los tramos de la corrida, también de intentos anteriores."""
        (v,) = self._q("SELECT coalesce(sum(compute_s), 0) FROM video_transcript_chunks "
                       "WHERE run_id = ?", [run_id])[0]
        return float(v)

    def segments(self, run_id: str) -> list[dict]:
        rows = self._q(f"SELECT {', '.join(_SEG)} FROM video_segments WHERE run_id = ? "
                       "ORDER BY t_ini, seg_id", [run_id])
        return [dict(zip(_SEG, r, strict=True)) for r in rows]

    def current(self, video_id: str, asof: int = FAR) -> dict | None:
        """Transcripción vigente a `asof`: la última `ok`; si no hay, la última `degraded`."""
        done = [r for r in self.runs(video_id, asof) if r["status"] in ("ok", "degraded")]
        ok = [r for r in done if r["status"] == "ok"]
        return (ok or done or [None])[-1]

    def search_rows(self, asof: int = FAR, video_id: str | None = None,
                    include_degraded: bool = False) -> list[dict]:
        """Segmentos de la transcripción vigente de cada video, conocidos a `asof`."""
        vids = sorted({r["video_id"] for r in self.runs(video_id, asof)})
        out: list[dict] = []
        for v in vids:
            cur = self.current(v, asof)
            if cur is None or (cur["status"] == "degraded" and not include_degraded):
                continue
            out += [s | {"status": cur["status"]} for s in self.segments(cur["run_id"])]
        return out

    def failures(self, video_id: str) -> tuple[int, int | None, str]:
        """Intentos fallidos (filas `fallido`, también de una corrida reanudada) desde la última
        corrida buena: cuántos, cuándo el último y su motivo."""
        n, last, why = 0, None, ""
        for status, at, reasons in self._q(
                "SELECT status, recorded_at, reasons FROM video_transcripts WHERE video_id = ? "
                "ORDER BY seq", [video_id]):
            if status in ("ok", "degraded"):
                n, last, why = 0, None, ""
            elif status == "fallido":
                n, last, why = n + 1, at, "; ".join(json.loads(reasons or "[]"))
        return n, last, why
