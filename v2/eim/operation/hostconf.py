"""Configuración por equipo que se aplica sola al sincronizar (T199).

Corre en cada vuelta del icono, detrás del despliegue (T197) y antes del reinicio escalonado (T198):

1. **Migraciones** que falten en este equipo (`v2/deploy/config/`, formato en `hostconf_files.py`),
   en orden y una sola vez. Si una falla se deshace lo suyo, no se sigue con las demás, se
   reintenta una vez y queda en rojo hasta que llegue un cambio a `main`. Antes de tocar nada se
   anota el valor anterior: un corte a la mitad se retoma en la vuelta siguiente.
2. **Reinicio:** si cambió una variable que lee un servicio en marcha, se pide a T198, que espera su
   ventana tranquila. Si el servicio no vuelve, `undo` devuelve las variables a su valor anterior.
3. **Comprobación:** las variables y las tareas del equipo son las de su ficha
   (`hostconf_ficha.py`). Una puesta a mano sale en ámbar en el mapa y en el icono hasta que se
   declare en una migración o se anote con `python -m eim.operation.hostconf accept --note "por
   qué"`.

Resultado en `data/operation/config.json` (fila `config_equipo` del orquestador), historial en
`data/operation/config/history.jsonl` y latido `operation.config` en el mapa.
"""

from __future__ import annotations

import sys
from pathlib import Path

from eim.operation import hostconf_ficha as C
from eim.operation import hostconf_files as F
from eim.operation import orch_journal as J
from eim.operation import restart as R
from eim.operation import restart_services as V
from eim.operation.deploy_steps import read_json, write_json
from eim.operation.hostconf_win import Machine

STATE = "operation/config.json"
MATCH = "operation/config/cumple.json"     # solo existe mientras el equipo cumple su ficha
JOURNAL_ID, COMPONENT = "config_equipo", "operation.config"
MAX_ATTEMPTS = 2                           # el primero y un reintento por cada HEAD
TASKS_EVERY_MS = 6 * 3_600_000             # leer el Programador cuesta un PowerShell


def _put(m: Machine, values: dict[str, str | None]) -> None:
    """Pone las variables y comprueba que se quedaron."""
    for name, value in values.items():
        m.set_env(name, value)
    live = m.env()
    if bad := [n for n, v in values.items() if live.get(n) != v]:
        raise OSError(f"no se quedó como debía: {', '.join(bad)}")


def _tasks(m: Machine, mig: F.Migration, made: list[F.WinTask]) -> str:
    """Registra y quita las tareas de la migración. Lanza OSError si algo no quedó."""
    if not (mig.tasks or mig.remove_tasks):
        return ""
    if (have := m.tasks()) is None:
        raise OSError("no se pudo leer el Programador de tareas")
    new, gone, text = [], [], ""
    for t in (F.WIN_TASKS[i] for i in mig.tasks):
        row = have.get(t.name)
        if row is None or not m.points_here(t, row):   # la desactivada a mano se respeta
            made += [t] if row is None else []
            text = m.script(t.script, *t.install)[1]
            new.append(t)
    for t in (F.WIN_TASKS[i] for i in mig.remove_tasks if F.WIN_TASKS[i].name in have):
        text = m.script(t.script, *t.remove)[1]
        gone.append(t)
    if new or gone:
        if (have := m.tasks()) is None:
            raise OSError("no se pudo leer el Programador de tareas")
        bad = [t.name for t in new if t.name not in have or not m.points_here(t, have[t.name])]
        if bad := bad + [t.name for t in gone if t.name in have]:
            raise OSError(f"la tarea «{bad[0]}» no quedó como debía: {text}")
    return "; tareas: " + (", ".join([f"+{t.id}" for t in new] + [f"-{t.id}" for t in gone])
                           or "ya estaban")


def _apply(data_dir: Path, m: Machine, mig: F.Migration, f: dict) -> tuple[bool, str]:
    """Aplica una migración y la anota en la ficha, o deshace lo que llegó a poner."""
    prev: dict[str, str | None] = {}
    made: list[F.WinTask] = []
    try:
        live = m.env()
        # Si la vuelta anterior se cortó a la mitad, lo de antes es lo que dejó anotado.
        before = {**live, **(f["doing"].get("prev", {}) if f["doing"].get("id") == mig.id else {})}
        # Una con número menor puede llegar después (dos ramas): manda siempre el número mayor.
        mine = {n: v for n, v in mig.env if f["managed"].get(n, 0) < mig.id}
        prev = {n: before.get(n) for n, v in mine.items() if before.get(n) != v}
        f["doing"] = {"id": mig.id, "prev": prev}
        C.save(data_dir, f)
        _put(m, {n: v for n, v in mine.items() if live.get(n) != v})
        text = "variables: " + (", ".join(
            f"{n} = {mine[n]}" if mine[n] is not None else f"{n} fuera" for n in prev)
            or ("ya estaban" if mine else "ninguna"))
        text += _tasks(m, mig, made)
        for a in mig.steps:
            ok, got = m.python(a.args, a.timeout_s)
            if not ok:
                raise OSError(f"{a.text()}: {got}")
    except OSError as exc:
        why = str(exc)
        try:
            _put(m, prev)
            for t in made:
                m.script(t.script, *t.remove)
            f["doing"] = {}
            C.save(data_dir, f)
        except OSError as exc2:
            why += f"; y no se pudo deshacer: {exc2}"
        return False, why[:400]
    C.set_env(f, mine)
    f["managed"].update({n: mig.id for n in mine})
    f["tasks"] = [t for t in dict.fromkeys([*f["tasks"], *mig.tasks]) if t not in mig.remove_tasks]
    f["done"][str(mig.id)] = {"name": mig.name, "at": J.now_ms(), "prev": prev, "text": text}
    f["doing"] = {}
    if prev and mig.restart:
        ask = f["ask"]
        f["ask"] = {"ids": sorted({*ask.get("ids", []), mig.id}),
                    "services": [s.id for s in V.ordered({*ask.get("services", []), *mig.restart})]}
    C.save(data_dir, f)
    return True, text


def run(root: Path, data_dir: Path, m: Machine, role: str, machine: str, head: str, *,
        emit: bool = True) -> dict:
    """Una vuelta. `status_now` = «nada» si todo sigue igual. Un fallo del equipo no se lanza."""
    st = read_json(data_dir / STATE)
    steps: list[dict] = []
    work, off, applied, f = False, [], [], {}

    def add(step: str, ok: bool, text: str) -> None:
        steps.append({"step": step, "level": "ok" if ok else "fallo", "text": text[:400]})

    try:
        f = C.load(data_dir)
        if not f or f.get("pc") != m.pc():
            f = C.baseline(m)
            C.log(data_dir, baseline=f["env"], pc=f["pc"])
        migs, bad = F.available(root)
        todo = [x for x in migs if x.host in ("todos", role) and str(x.id) not in f["done"]]
        if (todo or bad) and st.get("failed_head") == head \
                and st.get("attempts", 0) >= MAX_ATTEMPTS:
            return {**st, "status_now": "esperando arreglo"}
        work = bool(todo or bad)
        if work:
            J.mark(data_dir, JOURNAL_ID, "start", note=", ".join(x.label for x in todo))
        for b in bad:
            add("leer las migraciones", False, b)
        for mig in todo if not bad else []:
            ok, text = _apply(data_dir, m, mig, f)
            add(mig.name, ok, text)
            C.log(data_dir, migration=mig.name, ok=ok, text=text)
            if not ok:
                break
            applied.append(mig.label)
        if f["ask"]:
            m.announce()
            if R.request(data_dir, base=head, head=head, services=f["ask"]["services"],
                         config=f["ask"]["ids"]):
                f["ask"] = {}
            C.save(data_dir, f)
        if work or J.now_ms() - f["tasks_at"] > TASKS_EVERY_MS:
            f["tasks_at"], f["tasks_wrong"] = J.now_ms(), C.wrong_tasks(f, m)
            C.save(data_dir, f)
        off = [C.drift_text(d) for d in C.drift(f, m.env())] + f["tasks_wrong"]
    except Exception as exc:                   # noqa: BLE001 — detrás va el reinicio de T198
        add("ficha del equipo", False, f"{type(exc).__name__}: {exc}")
    why = next((f"{s['step']}: {s['text']}" for s in steps if s["level"] == "fallo"), "")
    failed = bool(why)
    if not why and (u := C.undone(f)):
        why = f"se deshizo la última migración ({u}): hace falta otra"
    done = sorted(f.get("done", {}), key=int)
    msg = why or "; ".join(off[:4]) or (f"aplicadas {', '.join(applied)}" if applied else
                                        f"configuración al día ({len(done)} migraciones)")
    status = "error" if why else "aviso" if off else "ok"
    if not work and st.get("status") == status and (status == "ok" or st["message"] == msg[:600]):
        return {**st, "status_now": "nada"}
    tries = (st.get("attempts", 0) if st.get("failed_head") == head else 0) + 1
    out = {"version": 1, "at": J.now_ms(), "machine": machine, "role": role, "status": status,
           "message": msg[:600], "steps": steps, "applied": done, "drift": off,
           "failed_head": head if failed and work else "",
           "attempts": tries if failed and work else 0}
    _save(data_dir, out)
    if work:
        J.mark(data_dir, JOURNAL_ID, "end", "fail" if failed else "ok", out["message"])
    if emit:
        beat(out)
    return out


def _save(data_dir: Path, out: dict) -> None:
    write_json(data_dir / STATE, out)
    if out["status"] == "ok":
        write_json(data_dir / MATCH, {"at": out["at"], "message": out["message"]})
    else:
        (data_dir / MATCH).unlink(missing_ok=True)     # la fila pasa a «no dejó su efecto»


def undo(data_dir: Path, ids: list[int], why: str, m: Machine) -> tuple[bool, str]:
    """Devuelve las variables de esas migraciones a su valor anterior: con ellas un servicio no
    volvió a arrancar (T198). Quedan hechas y deshechas: las sustituye una migración nueva."""
    back: list[str] = []
    try:
        f = C.load(data_dir)
        for d in (f["done"][str(i)] for i in sorted(ids, reverse=True) if str(i) in f["done"]):
            _put(m, d["prev"])
            C.set_env(f, d["prev"])                    # sigue en `managed`: se relee al lanzar
            d["undone"] = why[:200]
            back += d["prev"]
        C.save(data_dir, f)
    except (OSError, KeyError) as exc:
        return False, f"no se pudo deshacer la configuración: {exc}"
    m.announce()
    C.log(data_dir, undo=ids, why=why[:300])
    return True, "vuelven a su valor anterior: " + ", ".join(dict.fromkeys(back))


def beat(out: dict, *, simulacro: bool = False) -> None:
    """Latido en el mapa: verde, ámbar si el equipo no cumple su ficha, rojo si algo falló."""
    from eim.observability import hooks_service
    status = {"ok": "ok", "aviso": "degraded", "error": "error"}[out["status"]]
    hooks_service.beat(COMPONENT, status=status, detail={
        "state": out["message"], "machine": out.get("machine", ""),
        "applied": len(out.get("applied", [])), "drift": len(out.get("drift", [])),
        "simulacro": simulacro})


if __name__ == "__main__":
    from eim.operation.hostconf_cli import main
    sys.exit(main())
