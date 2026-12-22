"""Cuándo reintenta compartir la experiencia un agente que falló (T61).

La espera empieza al TERMINAR el intento y se dobla con cada fallo seguido (10 min, 20, 40…
hasta la cadencia normal). Vive en el estado del agente, en disco: un intento que se lleva por
delante a su proceso también cuenta como fallo, y el proceso nuevo espera en vez de repetirlo nada
más arrancar. El 2026-12-11 el servicio de líderes lo repitió 15 veces en un día: la espera se
contaba desde el principio del intento, que duraba más que ella, y al arrancar no había ninguna.
"""

from __future__ import annotations

from collections.abc import Callable

FIRST_S = 600.0


class Retry:
    def __init__(self, state: dict, clock: Callable[[], float], max_s: float) -> None:
        self.state, self.clock, self.max_s = state, clock, max(max_s, FIRST_S)

    def pending(self) -> float:
        """Al arrancar: no antes de esta hora (0.0 = ya)."""
        if "trying" in self.state:              # el proceso anterior murió a mitad del intento
            return self.failed()
        return min(float(self.state.get("retry_at", 0.0)), self.clock() + self.max_s)

    def begin(self) -> None:
        self.state["trying"] = int(self.clock())

    def ok(self) -> None:
        for k in ("trying", "fails", "retry_at"):
            self.state.pop(k, None)

    def failed(self) -> float:
        self.state.pop("trying", None)
        n = self.state["fails"] = int(self.state.get("fails", 0)) + 1
        wait = min(FIRST_S * 2 ** min(n - 1, 20), self.max_s)
        self.state["retry_at"] = self.clock() + wait
        return self.state["retry_at"]
