"""Equipo de mentira para las pruebas del reinicio escalonado (T198)."""

from __future__ import annotations

from pathlib import Path

from eim.operation import orch_journal as J
from eim.operation import restart_services as V
from eim.operation.restart_drill import BAD, DrillHost
from eim.operation.restart_env import READY


class FakeHost(DrillHost):
    """Equipo de mentira: `broken` no vuelve con la versión nueva; `stuck` no se deja parar."""

    def __init__(self, root: Path, data: Path, *, on=V.ALL, broken=(), stuck=(), why=(),
                 net=True, env=READY, api=True, changed=(), back=True):
        super().__init__(root, data)
        self.on, self.broken, self.stuck = set(on), set(broken), set(stuck)
        self.why, self.net, self._env, self.api = list(why), net, env, api
        self._changed, self._back, self.run_id, self.http = list(changed), back, {}, True
        self.deps: list[str] = []

    def stop_services(self, ids):
        self.calls.append(("parar", *ids))
        self.on -= set(ids) - self.stuck
        return not self.stuck & set(ids), ""

    def launch(self, ids):
        new = [i for i in ids if i not in self.on]
        self.on |= set(ids)
        self.calls.append(("lanzar", *ids))
        self.run_id |= {i: J.now_ms() for i in new}
        return True, ""

    def beat(self, rel):
        s = next(x for x in V.SERVICES if x.beat == rel)
        if s.id in self.broken and self.version == BAD and s.id in self.run_id:
            return {}
        return {"last_heartbeat": J.now_ms(), "proc_started_at": self.run_id.get(s.id, 1)}

    def window(self):
        return self.why

    def network_ok(self):
        return self.net

    def env_state(self):
        return self._env, "motivo"

    def build_env(self, since):
        self.calls.append(("preparar", since))
        return True, ""

    def back_to(self, good):
        return super().back_to(good) if self._back else (False, "hay cambios sin confirmar")

    # --- lo que usa el despliegue (T197)
    def head(self):
        return self.version

    def resolve(self, ref):
        return ref if len(ref) == 40 else ""

    def changed(self, old, new):
        return self._changed

    def deps_outdated(self):
        return self.deps

    def api_pids(self):
        return [42] if self.api else []

    def stop(self, pid):
        self.calls.append(("stop", pid))
        return True

    def http_ok(self, path):
        return self.http, "HTTP 200" if self.http else "sin respuesta"
