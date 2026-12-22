"""Cola de trabajos pesados (T127, entregable 2). Ejecuta un trabajo a la vez y solo con margen,
lo pausa si la captura HFT sufre y lo reanuda cuando se recupera.

    python -m eim.operation.jobs submit --name lento -- python -m eim.algo
    python -m eim.operation.jobs gate              # el gate entero, en trozos (T201)
    python -m eim.operation.jobs list
    python -m eim.operation.jobs cancel <id>
    python -m eim.operation.jobs requeue <id>       # otra vez la misma orden (T217)
    python -m eim.operation.jobs verdict [<id>]     # el veredicto firmado (T217)

`submit` encola, espera a que termine su trabajo y devuelve su código de salida (si no terminó,
3; cancelado, 130; rechazado, 2: `jobs_end.py`). Si no hay ejecutor (cerrojo
`data/jobs/runner.lock`), lo hace él y vacía la cola entera; si lo hay, espera su turno y toma el
relevo si aquel muere. El trabajo corre en IDLE (`--tier batch`) o BELOW_NORMAL (`service`), con
todo su árbol en un objeto de Windows (`jobs_proc.py`).

- **Intérprete (T217, `jobs_ident.py`):** `python`, `pytest` y `ruff` corren con los del `.venv`
  del proyecto (también desde un worktree); si no lo encuentra, el encolado se rechaza.
- **Veredicto (T217, `jobs_verdict.py`):** cada trabajo deja `data/jobs/verdict/<id>.json`
  firmado (commit, huella del código, equipo, orden, rc, pruebas, pausas, motivo del final). Lo
  que cuenta es eso, no el código de salida, que se pierde por el camino.

- **Admisión:** RAM libre ≥ 2 GB (o lo que pida `--min-ram-mb`), CPU del equipo ≤ 80 % y
  ninguna presión en la captura. Si pide más RAM de la que tiene el equipo, falla sin esperar.
- **Presión (pausa):** cola de la captura > 1 000 mensajes o escritura atrasada > 200, huecos o
  descartes nuevos, reinicio de la captura, o RAM libre < 1 GB.
- **Reanudación:** tras 90 s sin presión. Si la presión dura más de 15 min con el trabajo
  pausado, no viene de él y se reanuda igual.
- **Memoria propia (T149, `jobs_memory.py`):** si la RAM que falta la retiene el trabajo, pausarlo
  no sirve: se mata y vuelve a la cola pidiendo su pico. El registro dice su memoria y si pidió
  menos de la que usó.
- No cuentan un latido de la captura de más de 2 min (captura parada, o sin captura en este
  equipo: no hay nada que proteger) ni la CPU: con el trabajo en IDLE el equipo siempre parece
  lleno.
- **Carril ligero (opt-in):** si existe `data/jobs/carril_ligero`, un trabajo que pide
  `LIGHT_MB` (2500) o menos corre junto al principal en un segundo ejecutor (`runner_ligero.lock`),
  si hay RAM para él más 1 GB de margen y sin presión en la captura (la CPU no cuenta: ambos van
  en IDLE). Máximo 2 a la vez. Sin ese archivo todo sigue siendo un trabajo a la vez.
- **Repetir tras una pausa** (`--retry-paused N`, T116): en la pausa caducan los plazos de reloj
  del trabajo (120 s de plazo, 185 s congelado); si falla tras pausas se repite (el gate, con 1).
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from pathlib import Path

from eim.operation import jobs_end as end
from eim.operation import jobs_ident as ident
from eim.operation import jobs_memory as mem
from eim.operation import jobs_verdict as V
from eim.operation.jobs_monitor import (  # noqa: F401 - reexportados: la cola se usa desde aquí
    ADMIT_CPU,
    ADMIT_RAM_MB,
    LOW_RAM_MB,
    Monitor,
    capture_pressure,
)
from eim.operation.jobs_proc import JobProcess
from eim.operation.jobs_store import (
    CANCELLED,
    DONE,
    FAILED,
    FINAL,
    INTERRUPTED,
    LANE_LOCK,
    PAUSED,
    PENDING,
    RUNNING,
    WAITING,
    Job,
    Store,
)
from eim.operation.watchdog import instance_lock

POLL_S, RESUME_AFTER_S, MAX_PAUSE_S = 5.0, 90.0, 900.0
LIGHT_MB, LANE_MARGIN_MB = 2500, 1024   # carril ligero: pide hasta 2500 MB y exige 1 GB de más
MEM_EVERY = 6                              # memoria del trabajo cada 30 s, o siempre si falta RAM


def _say(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


class Runner:
    def __init__(self, store: Store, monitor: Monitor, poll_s: float = POLL_S,
                 resume_after_s: float = RESUME_AFTER_S, max_pause_s: float = MAX_PAUSE_S,
                 say: Callable[[str], None] = _say, spawn: type[JobProcess] = JobProcess,
                 light: bool = False) -> None:
        self.store, self.monitor, self.poll_s = store, monitor, poll_s
        self.resume_after_s, self.max_pause_s, self.say = resume_after_s, max_pause_s, say
        self.spawn, self.light = spawn, light
        self.lane = "ligero" if light else "principal"
        self.requeues: dict[str, int] = {}               # por trabajo, mientras viva el ejecutor
        self.peaks: dict[str, float] = {}
        self.stuck: dict[str, int] = {}                  # reencolados seguidos sin pedir más
        self.deadline: dict[str, float] = {}             # tope de espera tras reencolarlo
        self.asked: dict[str, int] = {}                  # lo que pidió al encolarlo
        self.code: dict[str, dict] = {}                  # huella del código al arrancar (T217)

    def mine(self, job: Job) -> bool:
        """Lo que este ejecutor puede tomar: lo libre, lo suyo y, en el principal, lo que reclamó
        un carril ligero que ya murió."""
        return job.lane in ("", self.lane) or (not self.light and not self.store.lane_alive())

    def log(self, job: Job, what: str, **detail) -> None:
        self.store.save(job)
        self.store.event(job, what, **detail)
        extra = "; ".join(f"{k}: {v}" for k, v in detail.items())
        self.say(f"[{time.strftime('%H:%M:%S', time.gmtime())} UTC] {job.name}: {what}"
                 + (f" ({extra})" if extra else ""))

    def drain(self) -> None:
        if self.light:        # segundo carril: solo los ligeros, sin tocar a los del principal
            while self.store.lane_on() and (
                    job := self.store.next_pending(True, LIGHT_MB, self.mine)) is not None:
                self.run_one(job)
            return
        end.orphans(self.store, self.log, end.claim(self.store),   # restos de uno que murió
                    end._of_live_lane(self.store))
        # el principal atiende de todo (un ligero suelto no debe esperar al carril ocupado), menos
        # lo que el carril ligero ya reclamó
        while (job := self.store.next_pending(None, LIGHT_MB, self.mine)) is not None:
            self.run_one(job)

    def finish(self, job: Job, state: str, rc: int | None) -> None:
        job.state, job.rc, job.ended = state, rc, time.time()
        dur = round(job.ended - (job.started or job.ended), 1)
        peak = self.peaks.get(job.id, 0.0)
        self.log(job, "termina", estado=state, rc=rc, dur_s=dur, pausas=job.pauses,
                 pausado_s=round(job.paused_s, 1), pico_ram_mb=peak)
        end.write_verdict(self.store, job, self.code.pop(job.id, None), self.say)
        asked = self.asked.get(job.id, job.min_ram_mb)
        if (hint := mem.over_asked(peak, asked, ADMIT_RAM_MB)) is not None:
            self.log(job, "pidio_menos_ram", pidio_mb=asked, pico_ram_mb=peak,
                     sugerido_mb=hint)

    def admit(self, job: Job) -> bool:
        last = None
        if job.min_ram_mb > (total := self.monitor.ram_total()):
            job.note = f"pide {job.min_ram_mb} MB de RAM y el equipo tiene {total}"
            self.finish(job, FAILED, None)
            return False
        while True:
            if self.store.cancelled(job):
                self.finish(job, CANCELLED, None)
                return False
            if time.time() > self.deadline.get(job.id, float("inf")):
                job.note = (f"sin margen para {job.min_ram_mb} MB en "
                            f"{mem.REQUEUE_WAIT_S / 3600:.0f} h tras reencolarlo")
                self.finish(job, FAILED, None)
                return False
            if not (why := (self.monitor.admission(job, LANE_MARGIN_MB) if self.light
                            else self.monitor.admission(job))):
                return True
            if why != last:
                job.state, last = WAITING, why
                self.log(job, "esperando_margen", motivos=", ".join(why))
            time.sleep(self.poll_s)

    def run_one(self, job: Job) -> None:
        if ((fresh := self.store.get(job.id)) is None or fresh.state not in (PENDING, WAITING)
                or not self.mine(fresh)):
            return                      # el otro carril ya lo tomó
        self.asked.setdefault(job.id, job.min_ram_mb)
        job.lane = self.lane
        self.store.save(job)            # reclamado antes de esperar el margen
        if not self.admit(job):
            return
        if job.id not in self.code:
            self.code[job.id] = ident.identity(Path(job.cwd))
        try:
            proc = self.spawn(job.cmd, Path(job.cwd), self.store.out_path(job), job.tier)
        except (OSError, ValueError) as e:
            job.note = f"{type(e).__name__}: {e}"
            self.finish(job, FAILED, None)
            return
        self.deadline.pop(job.id, None)
        job.state, job.started = RUNNING, job.started or time.time()   # primera vez que arrancó
        self.log(job, "arranca", pid=proc.pid, nivel=job.tier, pide_mb=job.min_ram_mb)
        try:
            rc = self.watch(job, proc)
        except mem.Requeue as rq:
            proc.kill()
            self.requeue(job, rq)
            return
        except BaseException as e:
            proc.kill()
            job.note = (f"se detuvo su ejecutor ({type(e).__name__}); "
                        f"reencolar: jobs requeue {job.id}")
            self.finish(job, INTERRUPTED, None)
            raise
        finally:
            proc.close()
        if rc is not None:
            self.finish(job, DONE if rc == 0 else FAILED, rc)

    def requeue(self, job: Job, rq: mem.Requeue) -> None:
        """Pausarlo no liberaba nada: muerto, vuelve a la cola pidiendo lo que de verdad usa."""
        n = self.requeues[job.id] = self.requeues.get(job.id, 0) + 1
        peak, asked = self.peaks.get(job.id, 0.0), self.asked.get(job.id, job.min_ram_mb)
        need = mem.ask_for(peak, job.min_ram_mb)
        # Muere a mitad de crecer: mientras pida más, aprende; sin crecer, el tope.
        stuck = self.stuck[job.id] = 0 if need > job.min_ram_mb else self.stuck.get(job.id, 0) + 1
        detail = {"motivo": rq.why, "ram_trabajo_mb": rq.job_ram_mb,
                  "ram_libre_mb": rq.ram_free_mb, "pico_ram_mb": peak, "pidio_mb": asked}
        total = self.monitor.ram_total()
        if stuck >= mem.MAX_REQUEUES or need > total:
            job.note = (f"cancelado {n} veces por retener la RAM que lo pausaba; pide "
                        f"--min-ram-mb {need}" + (f" (el equipo tiene {total})"
                                                  if need > total else ""))
            self.log(job, "cancelado_por_memoria", **detail)
            self.finish(job, FAILED, None)
            return
        job.state, job.min_ram_mb, job.created = PENDING, need, time.time()   # al final de la cola
        job.lane = ""                        # lo toma el carril que primero pueda
        self.deadline[job.id] = time.time() + mem.REQUEUE_WAIT_S
        self.log(job, "reencolado_por_memoria", **detail, pide_mb=need, reencolado=n)

    def watch(self, job: Job, proc: JobProcess) -> int | None:
        """Vigila el trabajo hasta que termina; None si se canceló. Lanza `Requeue` si pausarlo
        no sirve porque la RAM que falta la retiene él (T149)."""
        paused_at = calm_since = None
        guard, polls, own = mem.Guard(LOW_RAM_MB, self.resume_after_s), 0, 0.0
        while (rc := proc.poll()) is None:
            if self.store.cancelled(job):
                proc.kill()
                self.finish(job, CANCELLED, proc.poll())
                return None
            why, now = self.monitor.pressure(), time.monotonic()
            low, free = self.monitor.ram_low, self.monitor.ram_free
            if low or polls % MEM_EVERY == 0:      # medirlo enumera todos los procesos
                own = proc.memory_mb()
            polls += 1
            guard.observe(own, low, paused_at is not None, now)
            self.peaks[job.id] = max(self.peaks.get(job.id, 0.0), guard.peak)
            if low and (verdict := guard.verdict(free, own, paused_at is not None)):
                if paused_at is not None:
                    job.paused_s += now - paused_at
                raise mem.Requeue(verdict, own, free)
            calm_since = None if why else (calm_since or now)
            if why and paused_at is None:
                proc.suspend()
                paused_at, job.state, job.pauses = now, PAUSED, job.pauses + 1
                if low:
                    guard.paused_for_memory()
                self.log(job, "pausa", motivos=", ".join(why), ram_trabajo_mb=own)
            elif paused_at is not None and (
                    (calm_since is not None and now - calm_since >= self.resume_after_s)
                    or now - paused_at >= self.max_pause_s):
                proc.resume()
                job.paused_s, job.state = job.paused_s + now - paused_at, RUNNING
                self.log(job, "reanuda", tras_s=round(now - paused_at, 1), motivo=(
                    "sin presión" if calm_since is not None else
                    "la presión sigue con el trabajo pausado: no viene de él"))
                paused_at = None
            time.sleep(self.poll_s)
        return rc


def submit(data_dir: Path, name: str, cmd: list[str], cwd: Path, tier: str = "batch",
           min_ram_mb: int = 0, monitor: Monitor | None = None, poll_s: float = POLL_S,
           say: Callable[[str], None] = _say, retry_paused: int = 0,
           resume_after_s: float = RESUME_AFTER_S) -> int:
    try:
        cmd = ident.resolve_cmd(cmd, cwd)
    except ident.Unresolved as e:
        say(f"Encolado rechazado: {e}")
        V.echo(f"VEREDICTO: ninguno · {name} · encolado rechazado (rc={end.REJECTED})")
        return end.REJECTED
    for attempt in range(retry_paused + 1):
        rc, j = submit_once(data_dir, name, cmd, cwd, tier, min_ram_mb, monitor, poll_s, say,
                            resume_after_s)
        if rc == 0 or j is None or not j.pauses or attempt == retry_paused:
            return rc
        say(f"{name} falló tras {j.pauses} pausa(s) de la cola ({j.paused_s:.0f} s congelado): "
            "un plazo de reloj pudo caducar durante la pausa; se repite.")
    return rc


def submit_once(data_dir: Path, name: str, cmd: list[str], cwd: Path, tier: str = "batch",
                min_ram_mb: int = 0, monitor: Monitor | None = None, poll_s: float = POLL_S,
                say: Callable[[str], None] = _say,
                resume_after_s: float = RESUME_AFTER_S) -> tuple[int, Job | None]:
    store = Store(data_dir)
    store.prune(time.time())
    V.prune(data_dir, time.time())
    job = store.new(name, cmd, cwd, tier, min_ram_mb)
    say(f"Trabajo {job.id} en cola; salida en {store.out_path(job)}")
    while True:
        if (lock := instance_lock(store.root / "runner.lock")) is not None:
            try:
                Runner(store, monitor or Monitor(data_dir), poll_s, resume_after_s, say=say).drain()
            finally:
                lock.close()
        elif (job.min_ram_mb <= LIGHT_MB and store.lane_on()
              and (lane := instance_lock(store.root / LANE_LOCK)) is not None):
            try:
                Runner(store, monitor or Monitor(data_dir), poll_s, resume_after_s, say=say,
                       light=True).drain()
            finally:
                lane.close()
        if (j := store.get(job.id)) is None or j.state in FINAL:
            break
        time.sleep(min(poll_s, 2.0))
    if j is None:
        say("El trabajo desapareció de la cola.")
        V.echo(V.line(None))
        return end.UNFINISHED, None
    tail = store.out_path(j).read_text("utf-8", errors="replace").splitlines()[-15:]
    say("\n".join(tail))
    path = Path(data_dir) / V.DIR / f"{j.id}.json"
    V.echo(V.line(V.read(data_dir, path), path))          # al final y por stdout (T217)
    return end.exit_code(j), j


def main(argv: list[str] | None = None) -> int:
    from eim.operation.jobs_cli import main as cli
    return cli(argv)


if __name__ == "__main__":
    raise SystemExit(main())
