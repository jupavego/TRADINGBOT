"""Cierres por fecha en la Biblioteca (T202): `GET /v2/library/closings`. Solo lectura.

Sirve el resumen de la última pasada de este equipo (`data/operation/closings.json`, que escribe
`eim/operation/closings.py` una vez al día): cada cierre con su fecha, su estado, lo que dice su
informe y la ◆ que plantea, si plantea alguna.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

from eim.operation.closings import ELSEWHERE, RESULT, open_decisions, read_json


def build_closings_router(data_dir: Path | str) -> APIRouter:
    r = APIRouter(prefix="/v2/library", tags=["library"])

    @r.get("/closings")
    def closings() -> dict:
        """T202: los cierres por fecha de este equipo y sus informes."""
        doc = read_json(Path(data_dir) / RESULT)
        items = [i for i in doc.get("items") or [] if i["state"] != ELSEWHERE]
        return {"mode": "SIMULADO", "at": doc.get("at"), "machine": doc.get("machine"),
                "status": doc.get("status"), "items": items,
                "open_decisions": len(open_decisions(items)),
                "note": doc.get("message") or "Aún sin ninguna pasada en este equipo.",
                "source": "data/operation/closings.json (pasada diaria del orquestador)"}

    return r
