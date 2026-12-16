"""Registro único de los movimientos automáticos (T205): qué corre solo, dónde y cómo se sabe.

Cada fila dice nombre, tarea, equipo (`laptop`, `juanpablo-cpu` o `todos`), disparador, cómo se
sabe que corrió (`beat`), qué efecto debe dejar (`effect`), si puede reintentar y si tiene vuelta
atrás. El orquestador (`orchestrator.py`) lo vuelca en `data/operation/orchestrator.json` en cada
pasada: el archivo es la foto legible; la fuente es esta tabla, versionada con el código.

Disparadores (`Trigger.kind`): `interval` (cada `every_s`), `daily` (`at` HH:MM UTC), `weekly`
(`weekday` 0 = lunes, `at` UTC), `date` (`date` ISO UTC, una vez) y `event` (p. ej. «avanzó
`main`»: no se le exige hora, solo que lo último que corrió saliera bien).

Sondas (`Probe.kind`), todas de solo lectura y relativas a la carpeta `v2/`:
- `log`: registro de una línea por pasada de los guiones (`<ISO> bien: …` / `<ISO> FALLO: …`).
- `json_at`: JSON con `at` (ISO) y, si lo hay, `status` (`error` = fallo).
- `jsonl_at`: última línea de un JSONL con `at` (ms o ISO).
- `newest`: el archivo más nuevo de un patrón glob (su fecha de modificación).
- `journal`: solo las marcas propias (`mark`) del diario del orquestador.
Además de su sonda, toda fila lee las marcas del diario (`orch_journal.mark`): lo que se construya
de nuevo (T197–T204) anota inicio y fin ahí directamente.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from eim.operation.jobs_proc import console_python

HOSTS = ("laptop", "juanpablo-cpu", "todos")
DAY = 86_400
HOUR = 3_600
WEEKDAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


@dataclass(frozen=True)
class Trigger:
    kind: str                       # interval | daily | weekly | date | event
    every_s: int = 0
    at: str = ""                    # HH:MM UTC (daily / weekly)
    weekday: int = 0                # 0 = lunes (weekly)
    date: str = ""                  # AAAA-MM-DDTHH:MM:SSZ (date)
    event: str = ""                 # texto llano (event)
    grace_s: int = 2 * HOUR         # margen tras la hora antes de dar «no corrió»

    def text(self) -> str:
        if self.kind == "interval":
            return f"cada {self.every_s // 60} min" if self.every_s < HOUR else \
                f"cada {self.every_s // HOUR} h"
        if self.kind == "daily":
            return f"cada día {self.at} UTC"
        if self.kind == "weekly":
            return f"cada {WEEKDAYS[self.weekday]} {self.at} UTC"
        if self.kind == "date":
            return f"una vez, {self.date}"
        return f"al ocurrir: {self.event}"


@dataclass(frozen=True)
class Probe:
    kind: str                       # log | json_at | jsonl_at | newest | journal
    path: str = ""                  # relativo a v2/ (glob en `newest`)
    max_age_s: int = 0              # `effect`: el efecto no puede ser más viejo que esto


@dataclass(frozen=True)
class Entry:
    id: str
    name: str
    task: str
    host: str
    trigger: Trigger
    beat: Probe
    effect: Probe | None = None
    check: str = ""                 # qué comprueba al terminar, en llano
    retries: int = 0                # reintentos acotados (solo con EIM_ORCH_ACT=1 y `command`)
    rollback: str = ""              # vuelta atrás (texto); vacío = no tiene
    rollback_command: tuple[str, ...] = ()  # se lanza una vez si se agotan los reintentos
    command: tuple[str, ...] = ()   # cómo relanzarlo (relativo a v2/)
    heavy: bool = False             # va por la cola de trabajos pesados (T126/T127): uno a la vez
    queued: bool = False            # su orden ya encola sola (el gate): no se mete en la cola
    launched: bool = False          # la lanza el orquestador a su hora (`orch_schedule.py`)
    restarts: bool = False          # reinicia/para/reconfigura servicios: respeta el freno de T31
    after: tuple[str, ...] = ()     # se lanza solo con estos en verde (orden entre dependientes)
    timeout_s: int = 6 * HOUR       # un inicio sin fin pasado esto = colgado
    state: str = "activo"           # activo | solo_avisa | planeado
    notes: str = ""

    def to_json(self) -> dict:
        d = asdict(self)
        d["trigger_text"] = self.trigger.text()
        return d


def _ps(script: str, *args: str) -> tuple[str, ...]:
    return ("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
            "-File", f"scripts/{script}", *args)


def _py(*args: str) -> tuple[str, ...]:
    return (console_python(), "-m", *args)


def _log(name: str) -> Probe:
    return Probe("log", f"data/operation/logs/{name}")


def _planned(id: str, name: str, task: str, check: str, *, after: tuple[str, ...] = (),
             event: str = "", every_s: int = 0) -> Entry:
    trig = Trigger("event", event=event) if event else \
        Trigger("interval", every_s=every_s, grace_s=every_s)
    return Entry(id, name, task, "todos", trig, Probe("journal"), check=check, after=after,
                 state="planeado",
                 notes="Dado de alta antes de construirse: al construirse anota inicio y fin con "
                       "`python -m eim.operation.orchestrator mark`.")


REGISTRY: tuple[Entry, ...] = (
    # --- lo que ya existe (lista «Hoy» de PLAN/T205.md y tareas programadas encontradas) -------
    Entry("sync_main", "Sincronizar con main (icono de la bandeja)", "T120", "todos",
          Trigger("interval", every_s=300, grace_s=15 * 60),
          Probe("json_at", "data/operation/sync_main.json"),
          check="main igual a GitHub y hoja de ruta publicada; `status` distinto de «error»",
          notes="Lo lanza el icono cada 5 min; sin icono no corre."),
    Entry("copia_externa", "Copia externa diaria", "T125", "todos",
          Trigger("daily", at="01:30", grace_s=8 * HOUR), _log("copia_externa.log"),
          Probe("newest", "data/continuity/publish.jsonl", max_age_s=DAY + 8 * HOUR),
          check="el resumen de la publicación (`data/continuity/publish.jsonl`) es de hoy",
          heavy=True, retries=1, command=_ps("copia_externa.ps1"),
          notes="Tarea de Windows «EIM - copia externa diaria» (20:30 hora local)."),
    Entry("backup_diario", "Copia diaria del servicio", "T32", "todos",
          Trigger("daily", at="00:00", grace_s=3 * HOUR), Probe("newest", "backups/eim_*"),
          check="hay una copia `backups/eim_*` de las últimas 27 h",
          notes="La hace la API a las 00:00 UTC; sin API no hay copia."),
    # El informe semanal del A/B de M8 (T135) no está: su tarea de los lunes se quitó el
    # 2026-12-09 al cerrarse T135 sin adoptar M8; con la fila activa daba «no corrió» en falso.
    Entry("cantera_informe", "Informe de la cantera (revisión diaria)", "T172", "juanpablo-cpu",
          Trigger("daily", at="01:30", grace_s=6 * HOUR), _log("cantera_informe.log"),
          check="la pasada deja su línea; el informe solo sale en las fechas pre-registradas",
          retries=1, command=_ps("cantera_informe_mensual.ps1")),
    # El seguimiento del patrón de apertura (T211) no está: su tarea quedó desactivada el
    # 2026-11-28 al cerrarse T211 por T225; lo marcó el primer estado de `juanpablo-cpu`.
    Entry("retencion_lideres", "Retención de la base de líderes", "T178", "todos",
          Trigger("interval", every_s=DAY, grace_s=6 * HOUR), Probe("journal"),
          check="la pasada de poda y retención termina sin error",
          notes="Corre dentro del servicio de líderes y anota su pasada en el diario."),
    Entry("escaner_diario", "Escáner global diario", "T95", "laptop",
          Trigger("daily", at="00:45", grace_s=8 * HOUR), _log("escaner_diario.log"),
          Probe("newest", "data/scanner/view.json", max_age_s=DAY + 8 * HOUR),
          check="vista del escáner publicada hoy (el guion ya reintenta una vez)", heavy=True),
    Entry("revision_t96", "Revisión para decidir T96", "T96", "laptop",
          Trigger("date", date="2026-12-29T14:00:00Z", grace_s=DAY),
          _log("revision_t96.log"), Probe("newest", "data/scanner/revision_t96.json"),
          check="escribe `revision_t96.json` y `_revision_t96.md`; la decisión sigue siendo ◆"),
    Entry("dvol", "Colector DVOL de Deribit", "T165", "juanpablo-cpu",
          Trigger("interval", every_s=HOUR, grace_s=2 * HOUR), _log("dvol.log"),
          check="la pasada horaria deja «bien» con sus filas", retries=1,
          command=_ps("dvol_colector.ps1")),
    # T213 instaló su tarea solo en la portátil (PLAN/STATUS.md T213; T214: «en `juanpablo-cpu`
    # no hay tomas»). Con la fila en `juanpablo-cpu` daba «no corrió» allí cada hora y la
    # portátil, que sí la corre, no la vigilaba (visto el 2026-12-12).
    Entry("opciones", "Colector de opciones de Deribit", "T213", "laptop",
          Trigger("interval", every_s=HOUR, grace_s=2 * HOUR), _log("opciones.log"),
          Probe("newest", "data/options/*/*/*.jsonl.gz", max_age_s=3 * HOUR),
          check="una toma nueva en `data/options/` cada hora", retries=1,
          command=_ps("opciones_colector.ps1"),
          notes="Tarea de Windows «EIM - colector de opciones de Deribit (T213)», solo en la "
                "portátil."),
    Entry("fase2_fecha", "Encendido por fecha de la fase 2", "T194", "todos",
          Trigger("date", date="2026-11-28T00:00:00Z", grace_s=DAY), Probe("journal"),
          check="cumplido y verificado en vivo el 2026-11-28 (PLAN/T194.md §Verificación)"),
    Entry("libro_central_fecha", "Encendido por fecha del libro central", "T196", "todos",
          Trigger("date", date="2026-11-28T00:00:00Z", grace_s=DAY), Probe("journal"),
          check="cumplido el 2026-11-28 en los dos equipos (PLAN/T196.md)"),
    Entry("vigia_calibracion", "Vigía de calibración", "T184", "todos",
          Trigger("interval", every_s=6 * HOUR, grace_s=2 * HOUR),
          Probe("jsonl_at", "data/calibration/watch.jsonl"),
          check="una revisión nueva en `data/calibration/watch.jsonl` cada 6 h",
          notes="Gancho del bróker dentro de la API."),
    Entry("vigia_asimetria", "Vigía de asimetría", "T187", "todos",
          Trigger("interval", every_s=HOUR, grace_s=HOUR),
          Probe("jsonl_at", "data/paper/asym/reviews.jsonl"),
          check="una revisión nueva en `data/paper/asym/reviews.jsonl` cada hora"),
    Entry("vigia_direccion", "Vigía de dirección", "T191", "todos",
          Trigger("interval", every_s=6 * HOUR, grace_s=2 * HOUR),
          Probe("jsonl_at", "data/direction/watch.jsonl"),
          check="una revisión nueva en `data/direction/watch.jsonl` cada 6 h"),
    # --- T232: la biblioteca aprende sola (ganchos del bróker en la API; inicio y fin al diario)
    Entry("lib_trazas", "Trazas diarias de la biblioteca", "T232", "todos",
          Trigger("daily", at="00:20", grace_s=6 * HOUR), Probe("journal"),
          Probe("jsonl_at", "data/library/learning/trazas.jsonl"),
          check="trazas = cierres: toda operación cerrada que cuenta tiene su traza en "
                "`data/library/digital/trace.jsonl` (solo adición) y la pasada deja su línea en "
                "`data/library/learning/trazas.jsonl`; si falta alguna, la pasada falla",
          notes="`trace.jsonl` no crece los días sin cierres: el efecto se lee en la línea de "
                "cada pasada (cierres de 24 h, añadidas, sin traza)."),
    Entry("lib_remedicion", "Re-medición semanal de la biblioteca", "T232", "todos",
          Trigger("weekly", weekday=0, at="02:00", grace_s=12 * HOUR), Probe("journal"),
          Probe("newest", "reports/literature/aprende_*.json"),
          check="informe `reports/literature/aprende_<fecha>` con M1–M3 del pre-registro; una ◆ "
                "solo si una mirada cumple (IC que excluye 0 y nulidad pasada)"),
    Entry("lib_investigacion", "Investigación mensual de la biblioteca digital", "T232", "todos",
          Trigger("interval", every_s=31 * DAY, grace_s=3 * DAY), Probe("journal"),
          Probe("newest", "data/library/learning/investigacion_*.json"),
          check="pasada por la cola de `research` sin `--full`; las posturas nuevas quedan como "
                "hipótesis (no tocan `cards.json`)",
          notes="El día 1 de cada mes a las 05:00 UTC; en un hilo aparte del de los ganchos."),
    # --- fase 32 ya construida -------------------------------------------------------------
    Entry("despliegue", "Despliegue automático al fusionar", "T197", "todos",
          Trigger("event", event="avanzó main"), Probe("json_at", "data/operation/deploy.json"),
          check="tras avanzar main: web compilada si cambió, archivos de `v2/deploy/` aplicados, "
                "API reiniciada si cambió Python y `/v2/health` y las comprobaciones declaradas "
                "en verde (`data/operation/deploy.json`)",
          retries=1, command=_ps("sincronizar_main.ps1"), restarts=True,
          rollback="lo desplegado se queda en el último commit bueno y en rojo hasta el arreglo; "
                   "la interfaz en marcha no se toca si el build falla; si la API no vuelve a "
                   "responder, `main` vuelve a la versión anterior (T198)",
          timeout_s=HOUR,
          notes="Lo lanza `sincronizar_main.ps1` en cada vuelta del icono; el propio despliegue "
                "reintenta una vez por commit. Simulacro: `python -m eim.operation.deploy drill`."),
    Entry("config_equipo", "Configuración por equipo al sincronizar", "T199", "todos",
          Trigger("event", event="avanzó main"), Probe("json_at", "data/operation/config.json"),
          Probe("json_at", "data/operation/config/cumple.json"), after=("despliegue",),
          check="las variables `EIM_*` y las tareas de Windows del equipo son las de su ficha",
          rollback="si un servicio no vuelve, las variables de antes", restarts=True),
    Entry("reinicio_escalonado", "Reinicio completo y escalonado", "T198", "todos",
          Trigger("event", event="lo pide el despliegue"),
          Probe("json_at", "data/operation/restart.json"), restarts=True, after=("despliegue",),
          check="en ventana tranquila, cada servicio vuelve a latir antes de tocar el siguiente",
          rollback="`main` y `.venv` vuelven a la última versión buena y se relanza lo tocado",
          timeout_s=2 * HOUR, notes="`python -m eim.operation.restart status | drill`."),
    Entry("gate_nocturno", "Gate nocturno por trozos", "T201", "juanpablo-cpu",
          Trigger("daily", at="04:00", grace_s=6 * HOUR), Probe("journal"),
          Probe("json_at", "data/operation/gate.json"),
          check="gate verde: `ruff` y todos los trozos de las pruebas, con su recuento, sobre un "
                "mismo commit (`data/operation/gate.json`; detalle en `data/jobs/gate/`)",
          retries=1, command=_py("eim.operation.jobs", "gate", "--scheduled"),
          heavy=True, queued=True, launched=True,
          notes="De 04:00 a 10:00 UTC, en `juanpablo-cpu`: la portátil está apagada a esa hora. "
                "Simulacro: `python -m eim.operation.jobs gate --drill`."),
    Entry("cierres_fecha", "Cierres por fecha con informe", "T202", "todos",
          Trigger("daily", at="03:00", grace_s=23 * HOUR), Probe("journal"),
          Probe("json_at", "data/operation/closings.json"),
          check="cada cierre cuya fecha ya llegó tiene su informe en `reports/cierres/`; si a uno "
                "le falta su dato más de 24 h, la pasada falla",
          retries=1, command=_py("eim.operation.closings", "run"), launched=True,
          rollback="no hace falta: solo escribe informes, nunca rehace uno",
          timeout_s=HOUR,
          notes="Una vez al día desde las 03:00 UTC (la portátil, al encenderse). Plantea las ◆, "
                "no las toma. Simulacro: `python -m eim.operation.closings drill`."),
    Entry("composicion_diaria", "Composición del libro con sus avisos", "T219", "todos",
          Trigger("daily", at="03:20", grace_s=20 * HOUR), Probe("journal"),
          Probe("newest", "reports/audit/composicion_*.json", max_age_s=2 * DAY), retries=1,
          check="informe del día; un aviso no es un fallo", rollback="no hace falta: solo lee",
          command=_py("eim.analytics.audit", "--composicion"), launched=True, timeout_s=HOUR),
    Entry("hoja_ruta_sola", "Hoja de ruta y condicionantes solos", "T203", "todos",
          Trigger("interval", every_s=300, grace_s=25 * 60),
          Probe("json_at", "data/operation/roadmap.json"),
          check="la hoja de ruta viva (`data/roadmap_live/`) se rehace desde STATUS.md y, "
                "releída, coincide con él sin ningún condicionante cumplido a la vista; lo que "
                "cumple su comprobación queda en `data/operation/conditions.json` y en su bitácora",
          retries=1, command=_py("eim.operation.roadmap", "run"),
          rollback="no hace falta: no toca archivos versionados y cada vuelta rehace la carpeta "
                   "viva desde main",
          timeout_s=HOUR,
          notes="La lanza `sincronizar_main.ps1` en cada vuelta del icono (cada 5 min y al "
                "avanzar main, antes del despliegue). Lo cumplido en el otro equipo llega por el "
                "espejo del orquestador. Simulacro: `python -m eim.operation.roadmap drill`."),
    # --- fase 32: se dan de alta ya, planeados; se registran aquí al construirse -------------
    _planned("autochequeo", "Autochequeo tras cada encendido", "T200",
             "API, bróker, cantera y vigías responden tras arrancar",
             event="tras cada encendido", after=("reinicio_escalonado", "config_equipo")),
    _planned("diagnosticos_raiz", "Diagnósticos al registro y raíz limpia", "T204",
             "la raíz del repo queda limpia y los diagnósticos en el registro del vigilante",
             every_s=DAY, after=("autochequeo",)),
)

BY_ID: dict[str, Entry] = {e.id: e for e in REGISTRY}


def problems(entries: tuple[Entry, ...] = REGISTRY) -> list[str]:
    """Incoherencias del registro (las comprueba una prueba)."""
    out, ids = [], [e.id for e in entries]
    if len(ids) != len(set(ids)):
        out.append("ids repetidos")
    for e in entries:
        if e.host not in HOSTS:
            out.append(f"{e.id}: equipo {e.host!r}")
        if e.state not in ("activo", "solo_avisa", "planeado"):
            out.append(f"{e.id}: estado {e.state!r}")
        if e.trigger.kind not in ("interval", "daily", "weekly", "date", "event"):
            out.append(f"{e.id}: disparador {e.trigger.kind!r}")
        if e.trigger.kind == "interval" and e.trigger.every_s <= 0:
            out.append(f"{e.id}: intervalo sin `every_s`")
        if e.trigger.kind in ("daily", "weekly") and len(e.trigger.at) != 5:
            out.append(f"{e.id}: hora {e.trigger.at!r}")
        if e.beat.kind not in ("log", "json_at", "jsonl_at", "newest", "journal"):
            out.append(f"{e.id}: sonda {e.beat.kind!r}")
        if not e.check:
            out.append(f"{e.id}: sin comprobación")
        out += [f"{e.id}: depende de {a!r}, que no existe" for a in e.after if a not in ids]
    return out
