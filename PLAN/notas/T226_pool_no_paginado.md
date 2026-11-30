# T226 — Qué llena el pool no paginado de `juanpablo-cpu` (medido el 2026-11-28)

Medido solo leyendo, sin descargar nada, sin permisos de administrador y sin tocar servicios ni
programas. El equipo llevaba **9 d 5 h** encendido (arranque 2026-11-19 13:26 UTC = 08:26 hora
local).

## 1. Cómo se midió

| Qué | Herramienta (ya viene con Windows 10) |
|---|---|
| Pool no paginado y paginado, RAM libre, memoria comprometida | WMI `Win32_PerfFormattedData_PerfOS_Memory` y `K32GetPerformanceInfo` (dan la misma cifra). `Get-Counter '\Memory\Pool Nonpaged Bytes'` **no funciona** en este Windows en español: los contadores tienen el nombre traducido |
| Qué etiqueta ocupa el pool | `NtQuerySystemInformation(SystemPoolTagInformation)`, la consulta que usa `poolmon`. Ahora `v2/scripts/pool_etiquetas.py`. No hizo falta ni `poolmon` (WDK) ni RAMMap (Sysinternals) |
| De qué controlador es cada etiqueta | Buscar los bytes de la etiqueta en `C:\Windows\System32\drivers\*.sys`, el método `findstr /m /l` que documenta Microsoft (`pool_etiquetas.py --buscar`) |
| Qué proceso retiene esas asignaciones | `Get-Process` (identificadores por proceso) y `Win32_Service` |
| Serie de días anteriores | `data/usage/AAAA-MM-DD.jsonl(.gz)` (T127): no guarda el pool, pero sí la memoria privada de `ICEsoundService64` cuando sale entre los procesos que más consumen |

## 2. Lo que ocupa el pool (19:02–19:09 UTC)

Pool no paginado: **4 132–4 147 MB** (lo normal es 200–500 MB). Paginado: ~1 380 MB. Libres:
900–1 600 MB de 16 346. Las etiquetas suman 2 138 MB; el resto, ~2 GB, no lleva etiqueta
(fragmentación del montón del núcleo y cabeceras). Cuánto de eso se libera lo dirá la
verificación del §6.

| Etiqueta | MB | Asignaciones vivas | Crecen | Controlador |
|---|---:|---:|---:|---|
| `File` | 888,5 | 2 329 167 | | objetos de archivo del núcleo (genérica) |
| `KSoh` | 350,7 | 2 298 478 | +10 269/h | `ks.sys` (Kernel Streaming) |
| `PcCr` | 280,6 | 2 298 460 | +10 269/h | `portcls.sys` (audio, Port Class) |
| `KsoO` | 105,2 | 2 298 445 | +10 269/h | `portcls.sys` |
| `PcIc` | 70,1 | 2 298 445 | +10 269/h | `portcls.sys` |
| `Thre` | 76,3 | 31 233 | | hilos |
| `smNp`, `smCB`, `smBt` | 131 | | | almacén de memoria comprimida (normal) |
| `NVRM` | 51,6 | 28 588 | +88/h | NVIDIA (normal) |
| `AfdB`, `ConT` | 23,7 | 1 757 | | red (normal: 389–405 conexiones TCP) |

Cuatro etiquetas de audio tienen **el mismo número de asignaciones vivas, ~2,298 millones**, y
crecen igual. Es la huella de identificadores abiertos sobre un filtro de audio: cada uno deja
un objeto de archivo (~400 B), su cabecera de Kernel Streaming (160 B) y dos estructuras de
`portcls` (128 + 48 + 32 B), en total ~770 B etiquetados por identificador.

## 3. Quién los retiene

```
Get-Process | Sort-Object HandleCount -Descending | Select -First 2
   Id ProcessName         HandleCount PrivMB
 3696 ICEsoundService64       2296659   1473
 6132 MouseWithoutBorders       27675    110
```

- **`ICEsoundService64.exe`**, servicio `ICEsoundService` («ICEpower ICEsound APO service»,
  ICEpower, versión 1.0.0.35 del 2018-09-06), `LocalSystem`, inicio **automático**, en marcha
  desde el arranque (`C:\WINDOWS\system32\ICEsoundService64.exe`, con `ICEsoundAPO64.dll`).
  Llegó con el controlador **Realtek High Definition Audio 6.0.1.8531 (2018-04-08)** de la placa
  MSI MS-7996.
- Tiene **2,30 millones de identificadores abiertos**: el siguiente proceso tiene 27 675, y en
  todo el equipo hay 2,45 millones. Sus identificadores coinciden con las asignaciones vivas de las
  etiquetas de audio.
- **No es un controlador defectuoso.** `ks.sys` y `portcls.sys` son de Microsoft y guardan lo que
  se les pide. El servicio abre el dispositivo de audio y nunca cierra el identificador, así que
  el pool queda retenido mientras el proceso viva. Por eso **reiniciar el servicio debería
  liberarlo sin reiniciar el equipo**: al terminar un proceso, Windows cierra todos sus
  identificadores.

## 4. Ritmo

- **2,86 identificadores por segundo**, constantes. En 61 muestras de 10 s (19:03:39–19:13:44
  UTC, de 2 296 800 a 2 298 534) salieron de 2,65 a 2,98 por segundo, y ningún tramo bajó. Desde el arranque la media es 2 297 493 / 798 064 s =
  **2,88/s**: el mismo ritmo con el equipo en uso o en reposo. Es el patrón de un sondeo, ~1
  cada 0,35 s, que abre el filtro y no lo cierra (hipótesis: el binario no se ha analizado).
- **≈ 248 000 identificadores al día**, ≈ 185 MB/día de pool etiquetado. Contando el pool sin
  etiqueta, el contador sube unos 400 MB al día ((4 140 − ~450) MB / 9,2 d). A eso se suman
  ≈ 160 MB/día de memoria privada del servicio, que se va al archivo de paginación (su conjunto
  de trabajo es de 24 MB) y gasta la memoria comprometida.
- El contador del pool tiene ruido de ±10 MB entre muestras de 2 min (otros controladores
  asignan y liberan), así que el ritmo se mide con los identificadores, no con el contador.

## 5. Días anteriores (`data/usage`, memoria privada del servicio)

| Arranque | Primera muestra | Última antes de reiniciar | Ritmo |
|---|---|---|---|
| ~2026-11-05 | 11-05 10:17 UTC: 11,5 MB | 11-18 07:13 UTC: **1 592 MB** | ≈ 123 MB/día |
| 2026-11-19 13:26 UTC | 11-20 06:19 UTC: 119 MB | 11-28 19:10 UTC: **1 473 MB** | ≈ 163 MB/día |

Con la relación de hoy (≈ 670 B privados por identificador), el 18-nov el servicio tenía unos
2,5 millones de identificadores, así que el pool no paginado estaba también cerca de 4 GB. Son
los mismos días en que T176 y BACKLOG «Memoria ajena otra vez (2026-11-26)» vieron el equipo
con 19–433 MB libres y la API en apuros. Antes de este diagnóstico, `ICEsoundService64` se
anotaba como «1,1–1,5 GB privados». Esa cifra era lo menos grave: lo que ocupa RAM física es el
pool que retiene, de 3,7 a 4 GB, y no se ve en ningún proceso.

## 6. Propuesta (◆ resuelta el mismo día: la opción 2, aplicada en el §9)

Todo se hace desde un PowerShell **como administrador**, porque el servicio es de `LocalSystem`.
No toca la API, la captura ni ningún servicio del EIM.

1. **Alivio inmediato, sin reiniciar el equipo:** `Restart-Service ICEsoundService` (unos
   segundos; puede cortar el sonido un instante). Lo esperado es que el servicio baje de 2,3
   millones de identificadores a unos cientos y el pool no paginado de ~4,1 GB a menos de 1 GB,
   lo que devuelve ~3 GB de RAM física y ~1,5 GB de memoria comprometida. Con eso solo, la fuga
   vuelve a empezar desde cero: ~0,4 GB al día de pool, y en diez días se llega al mismo punto.
2. **Arreglo permanente recomendado: desactivar el servicio.**
   `Stop-Service ICEsoundService; Set-Service ICEsoundService -StartupType Disabled`. Es un
   efecto de sonido (ICEpower) de un paquete de 2018, en un equipo de sobremesa que suena por
   Realtek, NVIDIA HDMI y USB. Después hay que comprobar escuchando que el altavoz o los
   auriculares de siempre siguen sonando. Se deshace con
   `Set-Service ICEsoundService -StartupType Automatic; Start-Service ICEsoundService`.
   - Alternativa A, más trabajo: cambiar el paquete Realtek 6.0.1.8531 por uno sin ICEsound (el
     de la página de soporte de MSI para MS-7996, o el genérico de Realtek o de Windows Update).
     Exige reiniciar el equipo y no garantiza el arreglo si el paquete nuevo trae el mismo
     servicio.
   - Alternativa B, un parche: una tarea programada que reinicie el servicio cada noche. Esto
     también cambia la configuración del sistema y deja la fuga ahí.
3. **Ventana de reinicio del equipo: solo si hace falta.** Si tras el punto 1 el pool no baja de
   ~1 GB, lo que queda es fragmentación, y eso solo lo libera reiniciar el equipo. En ese caso,
   en una hora tranquila que elija el usuario: (a) `jobs list` sin trabajos corriendo; (b) copia
   con `python -m eim.data.backup create` y `v2\scripts\copia_externa.ps1`; (c) reiniciar
   (los servicios vuelven con la tarea al encender; el hueco se lee como en `RUNBOOK.md` §18);
   (d) después, `python -m eim.continuity check`, `usage incidents --days 1` y la captura HFT sin
   horas perdidas. Un reinicio también suelta la memoria del `NVIDIA Overlay` (BACKLOG
   2026-11-26), pero no arregla nada: sin el punto 2, la fuga vuelve en días.

## 7. Cómo se verifica

Desde `v2/`, antes y 24 h después del arreglo:

```
python -I scripts/pool_etiquetas.py -n 8
python -c "from eim.operation import usage_win as u; print(u.kernel_pools())"
```

Hecho = `KSoh`, `PcCr`, `KsoO` y `PcIc` sin crecer, el pool no paginado por debajo de ~1 GB y
estable durante 24 h, y ningún proceso por encima de 100 000 identificadores. Cuando el servicio
`usage` arranque con este código (lo hace solo al reiniciarse), `data/usage` guardará
`machine.pool_nonpaged_mb`, `pool_paged_mb` y `handles` cada 30 s, y la comprobación se podrá
hacer sobre la serie.

## 8. Muestreo del contador antes del arreglo (cada 2 min)

Del 19:01:40 al 19:44:17 UTC, el pool no paginado subió de 4 132,4 a 4 150,1 MB. El paginado se
quedó en 1 370–1 395 MB. Los identificadores del equipo pasaron de 2 454 094 a 2 462 323, que son
+8 229 en 42,6 min (3,2/s: los 2,86/s del servicio más el ruido del resto). La tendencia
coincide con los ~0,4 GB/día del §4, pero en una ventana tan corta el ruido de ±10 MB pesa tanto
como la tendencia.

## 9. Aplicado: ◆ «Desactivarlo» (2026-11-28 19:45:07 UTC)

El usuario eligió la opción 2 del §6. Se ejecutó
`Set-Service ICEsoundService -StartupType Disabled; Stop-Service ICEsoundService` en un
PowerShell elevado cuyo aviso UAC aceptó el usuario. La parada tardó 0,3 s. No se tocó nada más:
ni la API, ni la captura, ni otros servicios.

| | Antes (19:44:40) | Después (19:45:16) |
|---|---:|---:|
| Identificadores abiertos en el equipo | 2 463 194 | 157 711 |
| `ICEsoundService64`: identificadores / privada | 2 303 862 / 1 476 MB | (no corre) |
| `KSoh` · `PcCr` · `KsoO` · `PcIc`, asignaciones vivas | 2 304 555 · 2 304 535 · 2 304 520 · 2 304 520 | 868 · 855 · 840 · 840 |
| `File` | 888,5 MB | 10,4 MB |
| Pool no paginado etiquetado | 2 124,5 MB | 444,3 MB |
| Pool no paginado (contador) | 4 129 MB | 2 059 MB (`K32GetPerformanceInfo`), 1 983 MB (WMI) |
| Pool paginado | 1 367 MB | 1 258 MB |

**La RAM libre y la memoria comprometida no sirven aquí para medir el arreglo.** La API se
reinició sola entre las 19:44:12 y las 19:44:44 UTC, con PID nuevos. Fue la sincronización de
`main` tras fusionarse el #394, no este cambio. Así que la referencia «antes» ya era sin API, y al
volver la API subió a 4 GB en cuatro minutos (T206). Lo que liberó el servicio, por cuenta: unos
2,1 GB de pool no paginado (RAM física) y sus 1 476 MB privados (casi todos en el archivo de
paginación). Juntos son ≈ 3,6 GB menos de memoria comprometida.

**El arreglo libera de inmediato lo que el servicio retenía**, sin reiniciar el equipo. Queda un
hueco de ~1,5 GB entre el contador (~1 970 MB) y lo etiquetado (444 MB). Antes del arreglo había
otro parecido, de 2,0 GB. Lo más probable es fragmentación del montón del núcleo: páginas que
conservan algún bloque vivo entre los millones que se liberaron. El pool las reutiliza para sus
asignaciones nuevas, pero no las devuelve a los procesos. La verificación de las 24 h dirá si
bajan solas. Si no bajan, solo las devuelve reiniciar el equipo (§6.3).
Después del arreglo, el contador se quedó en 1 964–1 973 MB entre las 19:45:37 y las 19:55:45 UTC
(21 muestras cada 30 s): ni sube ni vuelve a bajar.

## 10. Verificación (2026-11-30 14:15–14:19 UTC)

**Lo que cambió antes de medir.** El 2026-11-29 el usuario reactivó `ICEsoundService` (BACKLOG
T226 de ese día). Había notado cortes en el sonido analógico, aunque no se probó que la causa fuera
esa. Ahora una tarea de Windows lo reinicia cada día a las 04:00 hora local (09:00 UTC). La fuga
sigue, pero se corta cada noche, así que lo que se verifica es que quede acotada. El registro de
sucesos del sistema muestra además dos reinicios del equipo el 29-nov:
- 04:55 UTC, pedido por el usuario desde el menú de inicio (suceso 1074);
- 17:35 UTC, un apagado inesperado (suceso 6008), con arranque a las 19:11 UTC.

**Serie de `data/usage`.** Hay 3 766 muestras cada 30 s desde el 29-nov 04:59:58 UTC, cuando el
servicio `usage` arrancó con el código de T226.

| Tramo (UTC) | Pool no paginado | Identificadores del equipo |
|---|---:|---:|
| 29-nov 05:00–17:35 | 289–538 MB | 113 000 → 445 000 |
| 29-nov 19:11 → 30-nov 09:00 | 234–633 MB | 121 000 → 246 000, con un pico de 4,46 M (abajo) |
| 30-nov 09:00–14:15 | 471–620 MB | 104 000 → 169 000 |

**El reinicio nocturno funciona.** A las 09:00:20 UTC del 30-nov, los identificadores del equipo
bajaron de 245 848 a 103 575 y el pool no paginado, de 517 a 478 MB.

**Lecturas puntuales (§7).**
- `kernel_pools()`: 510 MB no paginado, 759 MB paginado y 168 806 identificadores.
- `pool_etiquetas.py`: 357 MB etiquetados. Encabezan `NVRM` (52 MB), `smNp` (37 MB) y `File`
  (28 MB).
- Las cuatro etiquetas de audio (`KSoh` 8,4 MB, `PcCr` 6,8, `KsoO` 2,5 y `PcIc` 1,7) llevan
  ~55 250 asignaciones vivas cada una, y `ICEsoundService64` tiene 55 359 identificadores. Son
  5,4 h de fuga desde el reinicio de las 04:00, al ritmo de siempre (2,86/s).
- Antes de cada reinicio nocturno el servicio llegará a ~250 000 identificadores, es decir,
  ~0,2–0,4 GB de pool según cuánto fragmente.

**El hueco de fragmentación ya no está.** Hoy son 510 MB de contador frente a 357 etiquetados,
cuando el 28-nov eran ~1,5 GB de diferencia. Se fue con los reinicios del 29-nov, así que no se
supo si habría bajado solo. No hace falta la ventana de reinicio del §6.3.

**Veredicto.** El pool no paginado se queda por debajo de ~1 GB:
- en los ~33 h de serie, contando el corte del apagado;
- en las 19 h seguidas desde el último arranque.

El criterio de «ningún proceso por encima de 100 000 identificadores» del §7 no aplica con el
servicio activo. El arreglo de fondo sigue siendo la alternativa A del §6: cambiar el driver
Realtek 6.0.1.8531 por uno sin ICEsound, en una ventana de reinicio.

**Aparte: un `find.exe` de toda la noche (no es la fuga de T226).** Estuvo al 24 % de CPU, un
núcleo de cuatro, en las muestras de 02:33 a 08:26 UTC del 30-nov. Con él, los identificadores
del equipo subieron hasta 4,46 millones y el pool **paginado** hasta 3,1 GB. Hubo bajadas parciales
a las 04:29 y a las 06:33. Cuando terminó, entre las 08:26:47 y las 08:27:17 UTC, todo volvió a
240 000 identificadores y 0,9 GB. El pool no paginado no se movió de 0,5–0,6 GB. `data/usage` no
guarda la orden ni los identificadores por proceso, así que no se sabe quién lo lanzó. Va al
BACKLOG.
