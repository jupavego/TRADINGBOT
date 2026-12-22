"""La interfaz también se vigila (T206, 2026-11-26).

Cuando T148 montó el vigilante del conjunto, el usuario decidió vigilar **solo los cinco servicios
de datos**, sin `-ConWeb`: son los que pierden información si se paran. La interfaz no pierde nada,
así que se quedó fuera.

Lo que enseñó el 2026-11-25: Vite murió a las 16:27 UTC arrastrado por uno de los cuelgues de la
API y **nadie la levantó en siete horas**. Los cinco servicios estaban vivos, el vigilante decía
«ok» en cada pasada y el icono del escritorio no abría nada. Para quien usa el EIM eso es
exactamente estar caído, y ya había pasado igual el 2026-11-20 (`PLAN/T206.md` §1). No pierde
datos, pero deja al usuario sin forma de verlos, y levantarla cuesta lo mismo que no hacerlo:
`servicio_continuo.ps1 -ConWeb` es idempotente y no toca lo que ya corre.

Va aparte de los cinco a propósito: su propia cuenta, su propia espera creciente y su propio
aviso, para que una interfaz que no arranque no gaste los intentos de la captura ni del bróker.
Se apaga con `EIM_FLEET_WEB=0`.

**Escuchar no basta (2026-12-18).** El disco D: falló a las 09:13 hora local, esbuild cayó con
0xC0000006 y Vite siguió escuchando en 5173 sin él: cada archivo daba error 500 («The service is
no longer running») y la mesa no abría, con el vigilante diciendo «ok». Por eso, con el puerto
abierto, `probe` pregunta además al punto de salud de `web/vite.config.ts`. Solo un 503 con la
marca `"eim_web": "rota"` cuenta como caída: un Vite anterior a ese punto contesta con la página
(200) y uno que no contesta a tiempo es «no se sabe», porque pararlo podría ser parar uno lento.
"""

from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from eim.operation import port_watch
from eim.operation.alerts import CRITICAL, INFO, SERVICE, WARN, Alert
from eim.operation.fleet_state import State

PORT = 5173
DOWN_S = 600.0                            # lo mismo que los cinco: dos pasadas sin escuchar
MAX_TRIES = 4
BACKOFF_S = (0.0, 300.0, 900.0, 3600.0)
GIVE_UP_S = 21_600.0
ENV = "EIM_FLEET_WEB"
HEALTH = "/__eim/salud"                   # lo sirve `web/vite.config.ts`
ROTA = "rota"                             # escucha, pero su esbuild no transforma
WHY_ROTA = "esbuild caído"                # cómo se dice en el registro
PROBE_TIMEOUT_S = 20.0

Fetch = Callable[[str, float], "tuple[int, str] | None"]


def enabled() -> bool:
    return os.environ.get(ENV, "") != "0"


def _fetch(url: str, timeout_s: float) -> tuple[int, str] | None:
    """(código, cuerpo) de un GET local sin proxies; None si no contestó."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout_s) as r:  # noqa: S310 - siempre 127.0.0.1
            return r.status, r.read(4096).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(4096).decode("utf-8", "replace")
    except (OSError, ValueError, http.client.HTTPException):
        return None


def probe(port: int = PORT, listening: Callable[[int], bool | None] = port_watch.listening,
          fetch: Fetch = _fetch, timeout_s: float = PROBE_TIMEOUT_S) -> bool | str | None:
    """True sana, False sin escuchar, `ROTA` si escucha con esbuild muerto, None si no se sabe."""
    up = listening(port)
    if up is not True:
        return up
    got = fetch(f"http://127.0.0.1:{port}{HEALTH}", timeout_s)
    if got is None:
        return None
    code, body = got
    try:
        mark = json.loads(body).get("eim_web")
    except (ValueError, AttributeError):
        mark = None
    return ROTA if code == 503 and mark == ROTA else True


@dataclass(frozen=True)
class WebDecision:
    """Qué hacer con la interfaz en esta pasada."""

    action: str = "ok"        # "ok" | "recuperada" | "levantar" | "esperar" | "rendirse"
    down_s: float = 0.0
    tries: int = 0
    wait_s: float = 0.0
    why: str = ""             # `ROTA` si escucha pero no transforma; "" si no escucha

    @property
    def lift(self) -> bool:
        return self.action == "levantar"

    @property
    def holding(self) -> bool:
        return self.action in ("esperar", "rendirse")

    def fields(self) -> dict:
        """Lo que va al registro y a la salida de la pasada."""
        return {"down_s": self.down_s, "tries": self.tries, "wait_s": self.wait_s,
                **({"motivo": WHY_ROTA} if self.why == ROTA else {})}


def decide(listening: bool | str | None, st: State, now_ms: int, down_s: float = DOWN_S,
           max_tries: int = MAX_TRIES) -> WebDecision:
    """Regla pura: lo que ve la sonda y lo que pasó antes → qué hacer ahora.

    Una sonda que no puede responder (`None`) no cuenta: no se levanta nada por no saber. `ROTA`
    cuenta como caída, con la misma espera y la misma cuenta de intentos que un puerto cerrado.
    """
    if listening is None:
        return WebDecision("ok")
    if listening is True:
        return WebDecision("recuperada", round((now_ms - st.web_down_since_ms) / 1000, 1)
                           ) if st.web_down_since_ms or st.web_tries else WebDecision("ok")
    why = ROTA if listening == ROTA else ""
    since = st.web_down_since_ms or now_ms
    elapsed = round((now_ms - since) / 1000, 1)
    if elapsed < down_s:
        return WebDecision("esperar", elapsed, st.web_tries, round(down_s - elapsed, 1), why)
    tries = st.web_tries
    if st.web_gave_up_ms is not None:
        if now_ms - st.web_gave_up_ms < GIVE_UP_S * 1000:
            return WebDecision("rendirse", elapsed, tries,
                               round(GIVE_UP_S - (now_ms - st.web_gave_up_ms) / 1000, 1), why)
        tries = 0
    if tries >= max_tries:
        return WebDecision("rendirse", elapsed, tries, why=why)
    wait = BACKOFF_S[min(tries, len(BACKOFF_S) - 1)] * 1000
    if tries and st.web_last_try_ms is not None and now_ms - st.web_last_try_ms < wait:
        return WebDecision("esperar", elapsed, tries,
                           round((wait - (now_ms - st.web_last_try_ms)) / 1000, 1), why)
    return WebDecision("levantar", elapsed, tries + 1, why=why)


def remember(st: State, d: WebDecision, now_ms: int, rc: int | None) -> None:
    """Deja en el estado lo que esta pasada tiene que contarle a la siguiente."""
    if d.action == "recuperada":
        st.web_down_since_ms = st.web_last_try_ms = st.web_gave_up_ms = None
        st.web_tries = 0
    elif d.action == "levantar":
        st.web_tries, st.web_last_try_ms = d.tries, now_ms
        st.web_down_since_ms = st.web_down_since_ms or now_ms - int(d.down_s * 1000)
        if d.tries == 1:
            st.web_gave_up_ms = None
        if d.tries >= MAX_TRIES and rc not in (0, None):
            st.web_gave_up_ms = now_ms
    elif d.action == "rendirse" and not d.wait_s:
        st.web_gave_up_ms = now_ms
    elif d.action == "esperar":
        st.web_down_since_ms = st.web_down_since_ms or now_ms - int(d.down_s * 1000)


KEY = "interfaz_caida"


def alert(d: WebDecision, now_ms: int, rc: int | None) -> Alert | None:
    """El aviso de esta pasada, o `None` si no merece ninguno. Misma clave para los tres, así que
    el de vuelta cierra cualquiera de los otros."""
    if d.action == "recuperada":
        return Alert(now_ms, SERVICE, INFO, "Interfaz del EIM, de vuelta",
                     f"Estuvo {d.down_s / 60:.0f} min sin responder.", KEY, True)
    if d.action == "levantar":
        nivel = WARN if rc in (0, None) else CRITICAL
        que = (f"El puerto {PORT} escucha, pero esbuild lleva {d.down_s / 60:.0f} min sin "
               f"responder (la mesa da error 500); se reinicia Vite" if d.why == ROTA else
               f"El puerto {PORT} lleva {d.down_s / 60:.0f} min sin escuchar")
        return Alert(now_ms, SERVICE, nivel,
                     f"Levantando la interfaz del EIM ({d.tries}.º intento)",
                     que + ("." if rc in (0, None) else f"; el arranque devolvió {rc}."), KEY)
    if d.action == "rendirse" and not d.wait_s:
        return Alert(now_ms, SERVICE, CRITICAL, "La interfaz del EIM no arranca",
                     f"{MAX_TRIES} intentos sin conseguirlo. Los datos siguen llegando; lo que "
                     f"falta es la pantalla (`servicio_continuo.ps1 -ConWeb`).", KEY)
    return None
