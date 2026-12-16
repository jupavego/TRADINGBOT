"""Despliegue automático al avanzar `main` (T197): fuera los guiones `aplicar_*.cmd`.

Lo lanza `v2/scripts/sincronizar_main.ps1` en cada vuelta (el icono de la bandeja, cada 5 min),
con `main` igual a GitHub. Compara lo desplegado en este equipo (`deployed` de
`data/operation/deploy.json`) con `HEAD` y aplica lo que falte, en este orden:

1. `npm install` si cambió `v2/eim/web/package-lock.json`, y `npm run build` (tipos + Vite) si
   cambió algo de `v2/eim/web/` o un archivo de despliegue lo pide (la interfaz sigue servida por
   Vite en modo dev: el build es la comprobación de que compila).
2. Los archivos de despliegue nuevos de `v2/deploy/` (`deploy_manifest.py`), una vez por equipo.
3. Reinicio: la API, si cambió Python de `v2/eim/` (fuera de `web/`) o un archivo lo pide. Si
   además cambió el código del vigilante, los líderes o los recolectores, o las dependencias, lo
   deja pedido al reinicio escalonado (`restart.py`, T198), que corre a continuación en cuanto la
   ventana sea tranquila; si va a entrar ya el vigilante, la API va con él y no se reinicia dos
   veces, y con dependencias nuevas espera al entorno que las tenga.
4. Comprobaciones: `/v2/health` tras reiniciar la API y las que declaren los archivos. Con la API
   parada, las de HTTP quedan pendientes y se repiten en las vueltas siguientes (autochequeo
   completo: T200).

Resultado en `data/operation/deploy.json` (lo lee el orquestador: fila `despliegue`), historial en
`data/operation/deploy/history.jsonl`, inicio y fin en el diario del orquestador y latido en el
mapa (`operation.deploy`). Si falla, `deployed` no avanza y se reintenta una vez; luego se queda en
rojo hasta que llegue a `main` un cambio nuevo (el arreglo). No retrocede `main`: la vuelta
siguiente lo volvería a avanzar; la interfaz que ya corre no se toca si el build falla.
"""

from __future__ import annotations

import re
from pathlib import Path

from eim.operation import deploy_manifest as M
from eim.operation import deploy_steps as S
from eim.operation import orch_journal as J
from eim.operation import restart as R
from eim.operation.restart_services import wanted

STATE = S.STATE
APPLIED = "operation/deploy/applied.json"
HISTORY = "operation/deploy/history.jsonl"
JOURNAL_ID = "despliegue"
COMPONENT = "operation.deploy"
MAX_ATTEMPTS = 2                       # el primero y un reintento por cada HEAD
HEALTH = M.Action("http", path="/v2/health", timeout_s=300)
_PY = re.compile(r"^v2/eim/.*\.py$")
_SYNC = re.compile(r"\(([0-9a-f]{7,40}) -> [0-9a-f]{7,40}\)")
_DEPS = re.compile(r"^v2/(pyproject\.toml|requirements[^/]*\.txt)$")


def plan(changed: list[str], manifests: list[M.Manifest]) -> dict:
    """Qué hay que hacer por los archivos cambiados y los archivos de despliegue nuevos."""
    web = [c for c in changed if c.startswith("v2/eim/web/")]
    py = [c for c in changed if _PY.match(c) and not c.startswith("v2/eim/web/")]
    asks = {m.restart for m in manifests}
    restart = "all" if "all" in asks else "api" if py or asks & {"api", "vigilante"} else "none"
    return {"npm_install": "v2/eim/web/package-lock.json" in changed,
            "build_web": bool(web) or any(m.build_web for m in manifests),
            "python_deps": any(_DEPS.match(c) for c in changed),
            "restart": restart, "python_changed": len(py), "web_changed": len(web)}


class _Run:
    """Una pasada de despliegue: acumula pasos y decide el estado final."""

    def __init__(self, h: S.Host):
        self.h, self.steps, self.fail, self.warn = h, [], False, False

    def add(self, name: str, ok: bool | None, text: str) -> bool:
        level = "ok" if ok else "aviso" if ok is None else "fallo"
        self.steps.append({"step": name, "level": level, "text": text[:400]})
        self.fail = self.fail or ok is False
        self.warn = self.warn or ok is None
        return ok is not False

    @property
    def status(self) -> str:
        return "error" if self.fail else "aviso" if self.warn else "ok"


def _checks(r: _Run, h: S.Host, root: Path, checks: list[M.Action], api_up: bool,
            why: str = "la API está parada") -> list[dict]:
    """Corre las comprobaciones; devuelve las de HTTP aplazadas hasta que la API tenga esto."""
    pending = []
    for a in checks:
        if a.kind == "http":
            if not api_up:
                pending.append({"kind": "http", "path": a.path, "timeout_s": a.timeout_s})
                r.add(f"comprobar {a.path}", None, f"aplazada: {why}")
                continue
            r.add(f"comprobar {a.path}", *S.wait_http(h, a.path, a.timeout_s))
        elif a.kind == "file":
            r.add(f"comprobar {a.path}", *S.file_fresh(root, a, h.now()))
        else:
            r.add(f"comprobar {a.text()}", *h.python(a.args, a.timeout_s))
    return pending


def run(root: Path, data_dir: Path, h: S.Host, role: str, machine: str, *, since: str = "",
        no_restart: bool = False, emit: bool = True) -> dict:
    """Una vuelta. Devuelve el estado (también escrito en `deploy.json` si hubo algo que hacer)."""
    st = S.read_json(data_dir / STATE)
    applied = S.read_json(data_dir / APPLIED).get("names", {})
    head = h.head()
    if not head:
        return {"status": "error", "message": "no se pudo leer HEAD del repo"}
    if R.held(data_dir, head):                           # T198: no se despliega otra vez
        return {**st, "status_now": "retenido", "message": f"con {head[:7]} un servicio no volvió "
                "a arrancar: se espera al siguiente commit"}
    last = h.resolve(st.get("deployed", "")) if st.get("deployed") else ""
    if not last and not since:
        since = last_sync_from(data_dir) or "HEAD~1"     # primera vuelta en este equipo
    base = last or (h.resolve(since) if since else "") or head
    files = [p for p in M.available(root) if p.stem not in applied]
    pending = st.get("pending_checks") or []
    if base == head and not files and (not pending or not api_alive(h)):
        msg = "comprobaciones pendientes: la API sigue parada" if pending else \
            "nada que desplegar"
        return {**st, "status_now": "nada", "message": msg}
    if st.get("failed_head") == head and st.get("attempts", 0) >= MAX_ATTEMPTS:
        return {**st, "status_now": "esperando arreglo",
                "message": f"el despliegue de {head[:7]} falló {MAX_ATTEMPTS} veces: espera un "
                           "cambio nuevo en main"}
    started = J.now_ms()
    J.mark(data_dir, JOURNAL_ID, "start", note=f"{base[:7]} -> {head[:7]}", at_ms=started)
    r = _Run(h)
    changed = (h.changed(base, head) if base != head else []) or []
    manifests, drills, ok_names = [], False, []
    for p in files:
        try:
            manifests.append(M.load(p))
        except M.ManifestError as exc:
            r.add(f"leer {p.name}", False, str(exc))
    pl = plan(changed, manifests)
    if not r.fail and pl["npm_install"]:
        r.add("npm install", *h.npm("install", "--no-audit", "--no-fund"))
    if not r.fail and pl["build_web"]:
        r.add("compilar la web", *h.npm("run", "build"))
    stale = h.deps_outdated() if pl["python_deps"] else []
    if pl["python_deps"]:
        r.add("dependencias de Python", True, f"{len(stale)} versiones por cambiar: entorno nuevo "
              f"aparte (T198): {', '.join(stale[:5])}" if stale else "el entorno ya las cumple")
    # Un entorno que aún se prepara: la API nueva no arranca con las dependencias viejas.
    deps = bool(stale) or bool(R.pending(data_dir).get("deps"))
    more = wanted(root, changed, manifests)
    retired: list[str] = []
    for m in manifests:
        if r.fail:
            break
        for a in M.for_host(m.steps, role):
            if a.kind == "drill":
                drills = True
            elif a.kind == "retire_root":
                ok, text, retired = S.retire_root(h, data_dir)
                r.add(f"{m.name}: limpiar la raíz", ok, text)
            elif not r.add(f"{m.name}: {a.text()}", *h.python(a.args, a.timeout_s)):
                break
        if not r.fail:
            ok_names.append(m.name)
    api_up = api_alive(h)
    checks, why = [M.Action(**c) for c in pending], "la API está parada"
    if not r.fail and pl["restart"] != "none":
        if deps or ("vigilante" in more and not no_restart and R.enabled() and not h.window()):
            r.add("reiniciar la API", True, "va con el reinicio escalonado (T198)")
            api_up, why = False, "la API se reinicia con el reinicio escalonado"
        elif no_restart:
            r.add("reiniciar la API", None, "pedido sin reinicio: se aplica al reiniciar el "
                  "servicio")
        else:
            got, text = S.restart_api(h)
            r.add("reiniciar la API", got, text)
            api_up = got is True or (got is None and api_up)
            if got:
                checks.insert(0, HEALTH)
                h.sleep(5)                     # deja que el vigilante la relance
    if not r.fail:
        for m in manifests:
            checks += list(M.for_host(m.checks, role))
        uniq = list({(a.kind, a.path, a.args): a for a in checks}.values())   # sin repetir
        pending = _checks(r, h, root, uniq, api_up, why)
    if not r.fail and (more or stale):
        ask = R.request(data_dir, base=last or base, head=head, services=more, deps=bool(stale))
        r.add("reinicio escalonado", True, "pedido: " + ", ".join(ask.get("services", [])))
    attempts = (st.get("attempts", 0) + 1) if st.get("failed_head") == head else 1
    out = {"version": 1, "at": J.now_ms(), "machine": machine, "role": role,
           "status": r.status, "from": base, "to": head, "commits_range": f"{base[:7]}..{head[:7]}",
           "deployed": head if not r.fail else (last or base),
           "failed_head": head if r.fail else "", "attempts": attempts if r.fail else 0,
           "plan": pl, "changed": len(changed), "manifests": [m.name for m in manifests],
           "steps": r.steps, "pending_checks": pending if not r.fail else [],
           "retired": retired, "duration_ms": J.now_ms() - started,
           "message": summary(r.status, r.steps, base, head)}
    S.write_json(data_dir / STATE, out)
    _append(data_dir / HISTORY, out)
    if ok_names and not r.fail:            # con un fallo se repite entero (pasos idempotentes)
        applied.update({n: {"at": out["at"], "commit": head} for n in ok_names})
        S.write_json(data_dir / APPLIED, {"version": 1, "names": applied})
    J.mark(data_dir, JOURNAL_ID, "end", "fail" if r.fail else "ok", out["message"])
    if emit:
        beat(out)
    if drills and not r.fail:
        from eim.operation.deploy_drill import drill
        out["drill"] = drill(data_dir, root, machine)
        S.write_json(data_dir / STATE, out)
    return out


def api_alive(h: S.Host) -> bool:
    """La API de este equipo está en marcha: su proceso o, si no se ve, que responda."""
    return bool(h.api_pids()) or h.http_ok("/v2/health")[0]


def last_sync_from(data_dir: Path) -> str:
    """Commit de partida del último avance de `main` según el registro de la sincronización."""
    lines = J._tail_lines(data_dir / "operation" / "logs" / "sync_main.log")
    for ln in reversed(lines):
        if "[updated]" in ln and (m := _SYNC.search(ln)):
            return m.group(1)
    return ""


def summary(status: str, steps: list[dict], base: str, head: str) -> str:
    rng = f"{base[:7]}→{head[:7]}" if base != head else head[:7]
    bad = [s for s in steps if s["level"] == "fallo"]
    if bad:
        return f"despliegue {rng} FALLÓ en «{bad[0]['step']}»: {bad[0]['text'][:160]}"
    warn = [s for s in steps if s["level"] == "aviso"]
    tail = f" ({len(warn)} con aviso: {warn[0]['step']})" if warn else ""
    return f"despliegue {rng} aplicado: {len(steps)} pasos{tail}"


def _append(p: Path, d: dict) -> None:
    import json
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({k: d[k] for k in ("at", "status", "from", "to", "message")},
                                ensure_ascii=False) + "\n")
    except OSError:
        pass


def beat(out: dict, *, simulacro: bool = False) -> None:
    """Latido en el mapa: verde, ámbar con avisos o pendientes, rojo si falló."""
    from eim.observability import hooks_service
    status = {"ok": "ok", "aviso": "degraded", "error": "error"}[out["status"]]
    hooks_service.beat(COMPONENT, status=status, duration_ms=out.get("duration_ms"), detail={
        "state": out["message"], "machine": out.get("machine", ""),
        "range": out.get("commits_range", ""), "steps": len(out.get("steps", [])),
        "pending_checks": len(out.get("pending_checks", [])), "simulacro": simulacro})


if __name__ == "__main__":
    import sys

    from eim.operation.deploy_cli import main
    sys.exit(main())
