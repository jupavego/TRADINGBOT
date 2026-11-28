"""Etiquetas del pool del núcleo de Windows, como `poolmon`, sin instalar nada (T226).

Lee `NtQuerySystemInformation(SystemPoolTagInformation)`, la misma consulta que usa `poolmon` del
WDK, y no pide permisos de administrador. Muestra las etiquetas que más pool no paginado ocupan y,
con `--antes <json>`, cuánto creció cada una desde una instantánea anterior.

    python -I scripts/pool_etiquetas.py [--guardar snap.json] [--antes snap_anterior.json] [-n 25]

Para saber de qué controlador es una etiqueta: `--buscar KSoh PcCr` busca esos bytes en los `.sys`
de `C:\\Windows\\System32\\drivers` (el método `findstr /m /l` que documenta Microsoft).
Solo lee; no escribe nada salvo el JSON que se le pida.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import sys
import time
from pathlib import Path

POOL_TAG_INFO = 22                      # SystemPoolTagInformation
LENGTH_MISMATCH = 0xC0000004
MB = 1 << 20


class PoolTag(ctypes.Structure):        # SYSTEM_POOLTAG (64 bits: 40 bytes)
    _fields_ = [("Tag", ctypes.c_char * 4), ("PagedAllocs", ctypes.c_ulong),
                ("PagedFrees", ctypes.c_ulong), ("PagedUsed", ctypes.c_size_t),
                ("NonPagedAllocs", ctypes.c_ulong), ("NonPagedFrees", ctypes.c_ulong),
                ("NonPagedUsed", ctypes.c_size_t)]


def read_tags() -> list[dict]:
    """Una fila por etiqueta: bytes en uso y asignaciones vivas (allocs − frees), por pool."""
    fn = ctypes.WinDLL("ntdll").NtQuerySystemInformation   # type: ignore[attr-defined]
    fn.restype = ctypes.c_ulong
    fn.argtypes = [ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong,
                   ctypes.POINTER(ctypes.c_ulong)]
    size = 1 << 20
    while True:
        buf, ret = ctypes.create_string_buffer(size), ctypes.c_ulong(0)
        status = fn(POOL_TAG_INFO, buf, size, ctypes.byref(ret))
        if status != LENGTH_MISMATCH:
            break
        size = max(size * 2, ret.value + 4096)
    if status:
        raise OSError(f"NtQuerySystemInformation: 0x{status:08X}")
    count = ctypes.c_ulong.from_buffer(buf, 0).value
    offset = ctypes.sizeof(ctypes.c_size_t)               # ULONG Count + relleno hasta 8
    return [{"tag": bytes(t.Tag).decode("latin-1"), "np_used": t.NonPagedUsed,
             "np_live": t.NonPagedAllocs - t.NonPagedFrees, "p_used": t.PagedUsed,
             "p_live": t.PagedAllocs - t.PagedFrees}
            for t in (PoolTag * count).from_buffer(buf, offset)]


def find_drivers(tags: list[str]) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {t: [] for t in tags}
    for f in sorted(Path(r"C:\Windows\System32\drivers").glob("*.sys")):
        try:
            data = f.read_bytes()
        except OSError:
            continue
        for t in tags:
            if t.encode("latin-1") in data:
                hits[t].append(f.name)
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--guardar", type=Path, help="escribe la instantánea en este JSON")
    ap.add_argument("--antes", type=Path, help="instantánea anterior para calcular el ritmo")
    ap.add_argument("-n", type=int, default=25, help="cuántas etiquetas mostrar")
    ap.add_argument("--buscar", nargs="+", metavar="ETIQUETA",
                    help="busca estas etiquetas en los controladores y termina")
    a = ap.parse_args(argv)
    if sys.platform != "win32":
        print("Solo funciona en Windows.", file=sys.stderr)
        return 2
    if a.buscar:
        missing = r"(no está en System32\drivers)"
        for tag, files in find_drivers(a.buscar).items():
            print(f"{tag!r}: {', '.join(files) or missing}")
        return 0
    snap = {"t": time.time(), "rows": read_tags()}
    if a.guardar:
        a.guardar.write_text(json.dumps(snap), encoding="utf-8")
    prev = json.loads(a.antes.read_text("utf-8")) if a.antes else None
    before = {r["tag"]: r for r in prev["rows"]} if prev else {}
    dt_h = (snap["t"] - prev["t"]) / 3600 if prev else 0.0
    total = sum(r["np_used"] for r in snap["rows"])
    print(f"{len(snap['rows'])} etiquetas · no paginado etiquetado {total / MB:,.1f} MB"
          + (f" · ventana {dt_h * 60:.1f} min" if prev else ""))
    rows = sorted(snap["rows"], key=lambda r: -r["np_used"])[:a.n]
    for r in rows:
        line = f"{r['tag']!r:8} {r['np_used'] / MB:9.1f} MB  vivas {r['np_live']:>10,}"
        if prev and dt_h > 0 and (b := before.get(r["tag"])):
            line += (f"  {(r['np_used'] - b['np_used']) / MB / dt_h:+8.2f} MB/h"
                     f"  {(r['np_live'] - b['np_live']) / dt_h:+9,.0f} vivas/h")
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
