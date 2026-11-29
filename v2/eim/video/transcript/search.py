"""Búsqueda local sobre los segmentos (T65, puro): BM25 propio de T52, sin embeddings (solo si
T71 los aprueba). Cada acierto lleva su enlace al segundo exacto.

El documento de cada segmento incluye el texto de sus vecinos inmediatos (frases cortadas a
mitad de idea), pero el acierto apunta al segmento y su segundo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from eim.library.bm25 import BM25, snippet, tokenize

_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def link(video_id: str, t: float) -> str | None:
    """`https://youtu.be/<id>?t=<s>` (segundo entero hacia abajo: el enlace nunca salta por
    delante de lo dicho). `None` si el id no es de YouTube (archivo local sin id conocido)."""
    if not _YT_ID.match(video_id):
        return None
    return f"https://youtu.be/{video_id}?t={int(max(0.0, t))}"


@dataclass(frozen=True)
class Hit:
    video_id: str
    seg_id: int
    t_ini: float
    t_fin: float
    score: float
    text: str
    source: str
    status: str
    link: str | None


def find(rows: list[dict], query: str, k: int = 10) -> list[Hit]:
    """`rows` = segmentos (`video_id, seg_id, t_ini, t_fin, text, source, status`) ordenados
    por video y tiempo."""
    docs = []
    for i, r in enumerate(rows):
        ctx = [rows[j]["text"] for j in (i - 1, i + 1)
               if 0 <= j < len(rows) and rows[j]["video_id"] == r["video_id"]]
        docs.append(tokenize(r["text"]) * 2 + tokenize(" ".join(ctx)))
    q = tokenize(query)
    out = []
    for i, s in BM25(docs).top(q, k):
        r = rows[i]
        out.append(Hit(r["video_id"], r["seg_id"], r["t_ini"], r["t_fin"], round(s, 3),
                       snippet(r["text"], q), r["source"], r.get("status", "ok"),
                       link(r["video_id"], r["t_ini"])))
    return out


def clock(t: float) -> str:
    t = int(t)
    if t >= 3600:
        return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}"
    return f"{t // 60}:{t % 60:02d}"
