"""`detener_servicio.ps1` juzga por lo que sigue vivo al final, no a los 0,5 s (2026-12-22).

Un proceso parado tarda en desaparecer mientras Windows libera su memoria y cierra sus archivos;
con DuckDB abierto en el disco USB, segundos. Contarlo a los 0,5 s dio dos falsos «no se deja
parar» al reinicio escalonado (T198), que dejó a líderes con el código viejo. Aquí el rezagado es
un proceso que el guion ve (su lista de permisos deja consultarlo y leer su línea de órdenes) pero
no puede parar; la prueba lo termina con el identificador que le dio al crearlo, que conserva
todos los permisos, cuando el guion ya lo ha contado una vez."""

import ctypes
import shutil
import subprocess
import sys
import time
import uuid
from ctypes import wintypes
from pathlib import Path

import pytest

pytestmark = [pytest.mark.skipif(sys.platform != "win32", reason="permisos de procesos de Windows"),
              pytest.mark.skipif(not shutil.which("powershell"), reason="PowerShell")]

V2 = Path(__file__).resolve().parents[2]
STOP = V2 / "scripts" / "detener_servicio.ps1"
QUERY, TERMINATE = 0x0400, 0x0001

# SYSTEM, todo; el usuario: consultar, leer memoria, leer permisos y esperar, pero no TERMINATE.
CHILD = r'''
import ctypes, subprocess, sys
from ctypes import wintypes
who = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True)
sid = who.stdout.strip().split(",")[-1].strip('"')
a = ctypes.WinDLL("advapi32", use_last_error=True)
k = ctypes.WinDLL("kernel32")
k.GetCurrentProcess.restype = wintypes.HANDLE
a.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
a.GetSecurityDescriptorDacl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL),
                                        ctypes.POINTER(ctypes.c_void_p),
                                        ctypes.POINTER(wintypes.BOOL)]
a.SetSecurityInfo.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p,
                              ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
sd, dacl, p, d = ctypes.c_void_p(), ctypes.c_void_p(), wintypes.BOOL(), wintypes.BOOL()
sddl = f"D:(A;;0x1fffff;;;SY)(A;;0x121410;;;{sid})"
assert a.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, ctypes.byref(sd), None)
assert a.GetSecurityDescriptorDacl(sd, ctypes.byref(p), ctypes.byref(dacl), ctypes.byref(d))
assert a.SetSecurityInfo(k.GetCurrentProcess(), 6, 4, None, None, dacl, None) == 0
print("listo", flush=True)
sys.stdin.readline()
'''


def can(pid: int, access: int) -> bool:
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    h = k.OpenProcess(access, False, pid)
    if h:
        k.CloseHandle(h)
    return bool(h)


def straggler(mark: str, data: Path) -> subprocess.Popen:
    """Un «vigilante» de esta carpeta de datos que el guion ve pero no puede parar. Con el Python
    base: el `python.exe` del venv es un lanzador que crea otro proceso, y el identificador de la
    prueba sería el del lanzador, no el del que se protege."""
    exe = getattr(sys, "_base_executable", sys.executable)
    proc = subprocess.Popen([exe, "-c", CHILD, mark, "-m", "eim.operation", "run",
                             "--data-dir", str(data)], text=True, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)
    assert proc.stdout.readline().strip() == "listo"
    assert can(proc.pid, QUERY) and not can(proc.pid, TERMINATE)
    return proc


def stop(mark: str, data: Path, wait_s: int) -> subprocess.Popen:
    return subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                             str(STOP), "-SoloCon", mark, "-Solo", "vigilante", "-DataDir",
                             str(data), "-Puerto", "8019", "-EsperaFin", str(wait_s)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def test_a_process_that_dies_late_is_not_taken_for_one_that_cannot_be_stopped(tmp_path):
    mark = f"EIM_PRUEBA_{uuid.uuid4().hex}"
    proc = straggler(mark, tmp_path)
    try:
        run = stop(mark, tmp_path, wait_s=20)
        seen = run.stdout.readline()                  # «Vigilantes: <pid>», ya intentó pararlo
        assert seen.startswith("Vigilantes:") and str(proc.pid) in seen, seen
        time.sleep(1.5)                                # el guion de antes lo contaba aquí, a 0,5 s
        proc.kill()                                    # muere tarde, pero muere
        rest = run.communicate(timeout=120)[0]
        assert run.returncode == 0, seen + rest
        assert "sin permiso" not in rest
    finally:
        proc.kill()


def test_a_process_still_alive_at_the_end_is_reported(tmp_path):
    mark = f"EIM_PRUEBA_{uuid.uuid4().hex}"
    proc = straggler(mark, tmp_path)
    try:
        t0 = time.monotonic()
        run = stop(mark, tmp_path, wait_s=2)
        out = run.communicate(timeout=120)[0]
        assert run.returncode == 2 and proc.poll() is None, out
        assert f"sin permiso para parar {proc.pid}" in out, out
        assert time.monotonic() - t0 >= 2
    finally:
        proc.kill()
    run = stop(mark, tmp_path, wait_s=2)
    assert run.communicate(timeout=120)[0] and run.returncode == 0     # ya no queda ninguno
