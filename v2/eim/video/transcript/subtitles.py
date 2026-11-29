"""Subtítulos → tramos limpios (T65, puro): WebVTT, SRT o la lista de `youtube-transcript-api`.

Los subtítulos automáticos de YouTube en VTT «ruedan»: cada tramo repite la línea anterior y
añade la nueva, con tramos de transición de 10 ms. Eso es formato, no error: se pliega antes de
medir. Lo que sí se mide (sobre lo plegado) son los vacíos, las repeticiones reales y el desfase
(sobre lo crudo). El texto es dato: se limpia de etiquetas, nunca se interpreta.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from eim.library.bm25 import words

_TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")
_TAG = re.compile(r"<[^>]*>")
_ANNOTATION = re.compile(r"^(\[[^\]]*\]|\([^)]*\)|♪+)$")
_INLINE_NOTE = re.compile(r"\[[^\]]*\]|♪+")   # [Música], [Aplausos], ♪ dentro de una línea
TRANSITION_S = 0.05   # tramos más cortos = transición del VTT que rueda


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


@dataclass
class SubCounts:
    raw: int = 0           # tramos crudos
    empty: int = 0         # vacíos o solo anotación ([Música], ♪)
    desync: int = 0        # fuera de orden, fin < inicio o fuera de la duración
    dup: int = 0           # repetición real (no el rodar del formato)
    kept: int = 0
    notes: list[str] = field(default_factory=list)


def _secs(m: re.Match) -> float:
    h, mi, s, ms = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_timed_text(text: str) -> list[Cue]:
    """WebVTT o SRT: bloques separados por línea en blanco con `inicio --> fin`."""
    out: list[Cue] = []
    for block in re.split(r"\r?\n\s*\r?\n", text.replace("﻿", "")):
        lines = [x for x in block.splitlines() if x.strip()]
        for i, line in enumerate(lines):
            if "-->" not in line:
                continue
            left, right = line.split("-->", 1)
            a, b = _TS.search(left), _TS.search(right)
            if a and b:
                out.append(Cue(_secs(a), _secs(b), "\n".join(lines[i + 1:])))
            break
    return out


def from_items(items: Iterable[dict]) -> list[Cue]:
    """Lista `{text, start, duration}` (forma de `youtube-transcript-api`)."""
    out = []
    for it in items:
        start = float(it.get("start", 0.0))
        out.append(Cue(start, start + float(it.get("duration", 0.0)), str(it.get("text", ""))))
    return out


def clean(text: str) -> str:
    """Sin etiquetas ni anotaciones de sonido: una línea que solo era «[Música]» queda vacía."""
    return " ".join(_INLINE_NOTE.sub(" ", html.unescape(_TAG.sub(" ", text))).split())


def _toks(text: str) -> list[str]:
    """Una ficha por palabra visible (normalizada), para comparar sin tildes ni signos."""
    return ["".join(words(t)) for t in text.split()]


def _overlap(prev: list[str], cur: list[str]) -> int:
    """Palabras del final de `prev` con que empieza `cur` (el rodar del VTT automático)."""
    for k in range(min(len(prev), len(cur)), 0, -1):
        if prev[-k:] == cur[:k]:
            return k
    return 0


def prepare(cues: list[Cue], duration_s: float | None) -> tuple[list[Cue], SubCounts]:
    """Limpia, pliega el rodar del formato y cuenta vacíos, repeticiones y desfase."""
    c = SubCounts(raw=len(cues))
    prev_start = -1.0
    for q in cues:   # el desfase se mide sobre lo crudo
        late = duration_s is not None and q.start > duration_s + 1.0
        if q.end < q.start or q.start < prev_start - 0.5 or late:
            c.desync += 1
        prev_start = max(prev_start, q.start)
    kept: list[Cue] = []
    for q in sorted(cues, key=lambda x: (x.start, x.end)):
        txt = clean(q.text)
        if not txt or _ANNOTATION.match(txt):
            c.empty += 1
            continue
        if (q.end - q.start < TRANSITION_S and kept
                and _overlap(_toks(kept[-1].text), _toks(txt)) == len(_toks(txt))):
            continue   # transición del formato (repite lo que ya está en pantalla)
        if kept:
            pw, cw = _toks(kept[-1].text), _toks(txt)
            k = _overlap(pw, cw)
            if k == len(cw):   # nada nuevo: se pliega. Si era un tramo de una sola línea
                # (no el «rodar» de dos líneas del formato) es una repetición real
                kept[-1] = Cue(kept[-1].start, max(kept[-1].end, q.end), kept[-1].text)
                c.dup += len(cw) >= 3 and "\n" not in q.text.strip()
                continue
            if k:
                txt = " ".join(txt.split()[k:]) or txt
        kept.append(Cue(q.start, max(q.start, q.end), txt))
    for i, q in enumerate(kept):   # repetición real: el mismo texto vuelve en los 3 anteriores
        w = words(q.text)
        if len(w) >= 3 and any(words(p.text) == w for p in kept[max(0, i - 3):i]):
            c.dup += 1
    c.kept = len(kept)
    return kept, c
