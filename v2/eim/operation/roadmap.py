"""Hoja de ruta y condicionantes que se mantienen solos (T203).

Lo lanza `v2/scripts/sincronizar_main.ps1` en cada vuelta del icono, en cada equipo, justo antes
del despliegue de T197 y bajo su mismo cerrojo: cada 5 min y en la vuelta que trae una fusión.

1. Lee PLAN/CONDICIONANTES.md con `PLAN/build_roadmap.py` (el único lector del plan) y evalúa las
   comprobaciones que tocan a este equipo (`conditions.py`). Lo que pasa queda cumplido para
   siempre en `data/operation/conditions.json`, con su línea en la bitácora automática.
2. Le suma lo que comprobó cumplido el otro equipo (llega por el espejo del orquestador).
3. Rehace la hoja de ruta viva `data/roadmap_live/` **desde STATUS.md** (no copia `PLAN/status.js`,
   que va atrasado si una rama no lo regeneró) sin los condicionantes cumplidos, que pasan a
   «cumplido solo» en su tarea. No escribe nunca en archivos versionados: `main` no se ensucia y la
   sincronización sigue. Si el checkout no contiene `origin/main`, no publica (aviso).
4. Comprobación posterior: relee lo publicado; cada tarea con su estado de STATUS.md y ningún
   cumplido a la vista. Si no coincide, la pasada falla.
5. Resultado en `data/operation/roadmap.json` (fila `hoja_ruta_sola` del orquestador, que la juzga
   y reintenta) y latido en el mapa (`operation.roadmap`).

    python -m eim.operation.roadmap run | status | drill | plegar
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from types import ModuleType

from eim.operation import conditions as C

ENTRY_ID = "hoja_ruta_sola"                 # su fila en `orch_registry.REGISTRY`
COMPONENT = "operation.roadmap"             # su pieza en el mapa
RESULT = "operation/roadmap.json"           # relativo a data/
LIVE = "roadmap_live"                       # relativo a data/: lo que sirve el icono (8765)
COPIED = ("roadmap.html", "CONDICIONANTES.md")


class PassError(Exception):
    """La hoja de ruta no se pudo rehacer o lo publicado no es lo que dice el plan."""


def load_builder(plan: Path) -> ModuleType:
    """`PLAN/build_roadmap.py` del checkout, cargado de su archivo (sin tocar `sys.path`)."""
    path = Path(plan) / "build_roadmap.py"
    spec = importlib.util.spec_from_file_location("eim_plan_build_roadmap", path)
    if spec is None or spec.loader is None:
        raise PassError(f"no se encuentra {path}")
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # nada de PLAN/__pycache__
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


def _write(path: Path, data: bytes) -> None:
    """Escritura atómica; reintenta si el servidor de la hoja de ruta tiene el archivo abierto."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    for i in range(6):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i == 5:
                raise
            time.sleep(0.2)


def publish_live(B: ModuleType, live: Path, hidden: dict[str, dict]) -> tuple[bool, int]:
    """Rehace la carpeta viva desde el plan. (¿cambió algo?, tareas publicadas)."""
    tasks, phases, _unnamed, undeclared = B.collect()
    if undeclared:
        raise PassError(", ".join(undeclared[:5]) + " no declaran fase en su PLAN/Txx.md: la hoja "
                        "de ruta no se puede rehacer (la viva sigue como estaba)")
    shown, (backlog, _notices) = B.hide_fulfilled(tasks, hidden), B.backlog()
    changed, cur = False, B.read_payload(live / "status.js") or {}
    if (cur.get("tasks"), cur.get("phases"), cur.get("backlog")) != (shown, phases, backlog):
        payload = {"generated": datetime.now().isoformat(timespec="seconds"), "phases": phases,
                   "tasks": shown, "backlog": backlog}
        _write(live / "status.js", B.render(payload).encode("utf-8"))
        changed = True
    for name in COPIED:
        src, dst = B.PLAN / name, live / name
        if src.exists() and (not dst.exists() or src.read_bytes() != dst.read_bytes()):
            _write(dst, src.read_bytes())
            changed = True
    return changed, len(tasks)


def post_check(B: ModuleType, live: Path, hidden: dict[str, dict]) -> str:
    """Relee lo publicado y lo compara con STATUS.md. Lanza PassError si no coincide."""
    got = B.read_payload(live / "status.js")
    if got is None:
        raise PassError("la hoja de ruta publicada no se puede leer")
    want = {m.group(1): B.STATE[m.group(4)]
            for ln in (B.PLAN / "STATUS.md").read_text(encoding="utf-8").splitlines()
            if (m := B.ROW.match(ln.strip()))}
    have = {t.get("id"): t.get("state") for t in got["tasks"]}
    if have != want:
        diff = sorted(f"{k}: {have.get(k, 'falta')} ≠ {want.get(k, 'no está en STATUS.md')}"
                      for k in set(have) | set(want) if have.get(k) != want.get(k))
        raise PassError(f"lo publicado no coincide con STATUS.md ({len(diff)}): "
                        + "; ".join(diff[:3]))
    if seen := [c["key"] for t in got["tasks"] for c in t.get("where") or []
                if c.get("key") in hidden]:
        raise PassError(f"un condicionante cumplido sigue a la vista: {seen[0]}")
    return f"{len(have)} tareas como en STATUS.md; ningún cumplido a la vista"


def _message(items: list[dict], published: str) -> str:
    bits = [f"comprobación mal escrita en {i['task']} ({i['detail']})"
            for i in items if i["state"] == C.BROKEN]
    bits += [f"{i['task']} cumplido solo ({i['detail']})" for i in items if i["new"]]
    checked = [i for i in items if i["check"]]
    if not bits:
        done = sum(i["state"] == C.DONE for i in checked)
        bits = [f"{len(checked)} condicionantes se comprueban solos, {done} cumplidos"]
    return "; ".join(bits + [published])


def run_pass(root: Path, data_dir: Path, machine: str, now_ms: int, env: C.Env,
             builder: ModuleType | None = None) -> dict:
    from eim.operation.orchestrator import role_of
    B = builder or load_builder(Path(root).resolve().parent / "PLAN")
    fulfilled, peers = C.local_fulfilled(data_dir), C.peers_fulfilled(data_dir)
    items = C.evaluate(B.conditions(), role_of(machine), env, now_ms, {**peers, **fulfilled})
    new = []
    for i in (i for i in items if i["new"]):
        new.append(C.record(i, machine, now_ms))
        fulfilled[i["key"]] = new[-1]
    hidden = {**peers, **fulfilled}
    C.save(data_dir, fulfilled, hidden, now_ms, new)
    doc = {"version": 1, "at": C.iso(now_ms), "machine": machine, "status": "ok",
           "published": False, "changed": False, "tasks": 0, "postcheck": "",
           "conditions": {"total": len(items), "with_check": sum(1 for i in items if i["check"]),
                          "fulfilled": sum(1 for i in items if i["state"] == C.DONE),
                          "new": len(new), "hidden": len(hidden)},
           "items": items}
    if B.behind_main():
        doc.update(status="aviso", message=_message(items, "hoja de ruta NO publicada: este "
                                                           "checkout no contiene origin/main"))
    else:
        live = Path(data_dir) / LIVE
        doc["changed"], doc["tasks"] = publish_live(B, live, hidden)
        doc["postcheck"] = post_check(B, live, hidden)
        doc.update(published=True, message=_message(
            items, "hoja de ruta publicada" if doc["changed"] else "hoja de ruta al día"))
    if any(i["state"] == C.BROKEN for i in items):
        doc["status"] = "error"
    return doc


def run(root: Path, data_dir: Path, machine: str, now_ms: int, env: C.Env | None = None,
        builder: ModuleType | None = None, emit: bool = True) -> dict:
    """Una pasada. Nunca lanza: un fallo queda en `roadmap.json` como «error» (rojo)."""
    try:
        doc = run_pass(Path(root), Path(data_dir), machine, now_ms, env or C.Env(root), builder)
    except Exception as exc:                  # noqa: BLE001 — el fallo se ve, no tumba la vuelta
        text = str(exc) if isinstance(exc, PassError) else f"{type(exc).__name__}: {exc}"
        doc = {"version": 1, "at": C.iso(now_ms), "machine": machine, "status": "error",
               "published": False, "changed": False, "message": f"FALLO: {text}"[:400]}
    p = Path(data_dir) / RESULT
    try:
        _write(p, json.dumps(doc, ensure_ascii=False, indent=1).encode("utf-8"))
    except OSError as exc:
        doc.update(status="error", message=f"FALLO: no se pudo escribir {RESULT}: {exc}"[:400])
    if emit:
        beat(doc)
    return doc


def beat(doc: dict) -> None:
    """Latido en el mapa: verde, ámbar si no pudo publicar por ir atrasado, rojo si falló."""
    from eim.observability import hooks_service
    status = {"ok": "ok", "aviso": "degraded"}.get(doc["status"], "error")
    hooks_service.beat(COMPONENT, status=status, detail={
        "state": doc["message"], "machine": doc.get("machine", ""),
        "tareas": doc.get("tasks", 0), "condicionantes": doc.get("conditions", {})})


if __name__ == "__main__":
    from eim.operation.roadmap_cli import main
    sys.exit(main())
