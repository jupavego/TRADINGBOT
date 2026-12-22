"""Carril ligero de la cola: un segundo trabajo que pide poca RAM corre junto al principal si
cabe; apagado por defecto (`data/jobs/carril_ligero`)."""

import sys
import threading
import time
from pathlib import Path

from eim.operation import jobs
from eim.operation.jobs_store import DONE, PENDING, RUNNING, Store
from eim.operation.watchdog import instance_lock

OK = [sys.executable, "-c", "pass"]


def monitor(tmp_path: Path, ram: int = 8000) -> jobs.Monitor:
    return jobs.Monitor(tmp_path, ram=lambda: ram, cpu=lambda: 5.0)


def switch_on(tmp_path: Path) -> None:
    (tmp_path / "jobs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "jobs" / "carril_ligero").write_text("on")


def submit_in_thread(tmp_path: Path, name: str, ram: int, mon: jobs.Monitor, res: list):
    t = threading.Thread(target=lambda: res.append(jobs.submit(
        tmp_path, name, OK, tmp_path, min_ram_mb=ram, monitor=mon, poll_s=0.05,
        say=lambda s: None)))
    t.start()
    return t


def test_with_the_switch_off_a_light_job_waits_for_the_main_runner(tmp_path):
    main = instance_lock(tmp_path / "jobs" / "runner.lock")     # el principal está ocupado
    res: list[int] = []
    t = submit_in_thread(tmp_path, "ligero", 800, monitor(tmp_path), res)
    time.sleep(0.6)
    assert [j.state for j in Store(tmp_path).all()] == [PENDING]
    main.close()
    t.join(30)
    assert res == [0]


def test_with_the_switch_on_a_light_job_runs_beside_the_main_one(tmp_path):
    switch_on(tmp_path)
    main = instance_lock(tmp_path / "jobs" / "runner.lock")
    res: list[int] = []
    t = submit_in_thread(tmp_path, "ligero", 800, monitor(tmp_path), res)
    t.join(30)
    main.close()
    [job] = Store(tmp_path).all()
    assert res == [0] and job.state == DONE and job.lane == "ligero"


def test_a_heavy_job_never_takes_the_light_lane(tmp_path):
    switch_on(tmp_path)
    main = instance_lock(tmp_path / "jobs" / "runner.lock")
    res: list[int] = []
    t = submit_in_thread(tmp_path, "pesado", 4000, monitor(tmp_path), res)
    time.sleep(0.6)
    assert [j.state for j in Store(tmp_path).all()] == [PENDING]
    main.close()
    t.join(30)
    assert res == [0] and Store(tmp_path).all()[0].lane == "principal"   # nunca el ligero


def test_the_light_lane_asks_for_one_gb_more_than_the_job(tmp_path):
    switch_on(tmp_path)
    store = Store(tmp_path)
    # pide 2000 (se admite con 2048) + 1024 de margen = 3072 > 3000 libres: espera
    job = store.new("justo", OK, tmp_path, min_ram_mb=2000)
    runner = jobs.Runner(store, monitor(tmp_path, ram=3000), poll_s=0.05,
                         say=lambda s: None, light=True)
    t = threading.Thread(target=runner.drain)
    t.start()
    time.sleep(0.6)
    assert store.get(job.id).state == "esperando_margen"
    store.cancel(job.id)
    t.join(10)
    assert store.get(job.id).state == "cancelado" and store.get(job.id).started is None


def test_the_main_runner_respects_what_a_live_lane_claimed(tmp_path):
    store = Store(tmp_path)
    switch_on(tmp_path)
    job = store.new("ligero", OK, tmp_path, min_ram_mb=500)
    job.state, job.lane = "esperando_margen", "ligero"                 # el carril ya lo reclamó
    store.save(job)
    lane = instance_lock(tmp_path / "jobs" / "runner_ligero.lock")     # y está vivo
    jobs.Runner(store, monitor(tmp_path), say=lambda s: None).drain()
    assert store.get(job.id).state == "esperando_margen"
    lane.close()                                                       # el carril murió
    jobs.Runner(store, monitor(tmp_path), say=lambda s: None).drain()
    assert store.get(job.id).state == DONE and store.get(job.id).lane == "principal"


def test_an_idle_main_runner_takes_an_unclaimed_light_job_even_with_a_live_lane(tmp_path):
    store = Store(tmp_path)
    switch_on(tmp_path)
    job = store.new("ligero", OK, tmp_path, min_ram_mb=500)
    lane = instance_lock(tmp_path / "jobs" / "runner_ligero.lock")     # el carril está ocupado
    jobs.Runner(store, monitor(tmp_path), say=lambda s: None).drain()
    lane.close()
    assert store.get(job.id).state == DONE


def test_the_main_runner_does_not_orphan_a_job_of_a_live_lane(tmp_path):
    store = Store(tmp_path)
    job = store.new("ligero", OK, tmp_path, min_ram_mb=500)
    job.state, job.lane = RUNNING, "ligero"
    store.save(job)
    lane = instance_lock(tmp_path / "jobs" / "runner_ligero.lock")
    jobs.Runner(store, monitor(tmp_path), say=lambda s: None).drain()
    assert store.get(job.id).state == RUNNING                  # su ejecutor sigue vivo
    lane.close()
    jobs.Runner(store, monitor(tmp_path), say=lambda s: None).drain()
    assert store.get(job.id).state == "interrumpido"           # murió con su carril


def test_the_light_lane_ignores_a_full_cpu_but_the_main_one_does_not(tmp_path):
    # el principal en IDLE llena la CPU
    full = jobs.Monitor(tmp_path, ram=lambda: 8000, cpu=lambda: 100.0)
    job = Store(tmp_path).new("ligero", OK, tmp_path, min_ram_mb=800)
    assert full.admission(job) == ["CPU del equipo al 100 %"]
    assert full.admission(job, jobs.LANE_MARGIN_MB) == []
