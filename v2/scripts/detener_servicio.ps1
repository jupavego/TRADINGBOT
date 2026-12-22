<#
.SYNOPSIS
  Para los servicios del EIM en cualquier sesión de Windows: primero los vigilantes, para que no
  relancen a sus hijos, y después los servicios (T127).

.DESCRIPTION
  Sin -Todo para lo mismo que «Parar servicio» del icono: la operación en papel (vigilante y API),
  los líderes, la interfaz y «equipo despierto». La captura (microestructura, HFT y liquidaciones),
  el registro de consumo y la hoja de ruta siguen. Con -Todo para también todo eso.

  No hace falta administrador: cada servicio Python del EIM da permiso a su usuario al arrancar
  (`eim/operation/proc_access.py`), también si lo lanzó la tarea al encender en la sesión 0. Al
  final lista lo que, en otra sesión, no se deja ver: servicios arrancados antes de T127, la
  interfaz (Vite), la hoja de ruta y «equipo despierto», que se va solo a los 3 min sin API. Para
  esos, reiniciar el equipo o usar una consola de administrador.

  -SoloCon <texto> limita a los procesos cuya línea de órdenes contiene ese texto (pruebas).

  -Solo <a,b> (T198, reinicio escalonado) para solo esos servicios: vigilante (con su API),
  lideres, consumo, video, liquidaciones, captura. Con él, además, solo los de ESTE equipo de datos:
  su línea de órdenes nombra -DataDir, y la API es la del puerto -Puerto (no toca una API de
  desarrollo en otro puerto ni los servicios de otra carpeta).

  Sale con 0 si al final no queda vivo ninguno de los procesos que intentó parar, 2 si alguno
  sigue vivo pasados $EsperaFin segundos (otra sesión sin permiso) y 3 con un servicio desconocido.
  Un proceso parado tarda en desaparecer mientras Windows libera su memoria y cierra sus archivos:
  con DuckDB abierto en el disco USB, segundos. El 2026-12-22 contarlo a los 0,5 s dio dos falsos
  «no se deja parar» al reinicio escalonado (T198), que dejó a líderes con el código viejo.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File v2\scripts\detener_servicio.ps1
  powershell -ExecutionPolicy Bypass -File v2\scripts\detener_servicio.ps1 -Todo
  powershell -ExecutionPolicy Bypass -File v2\scripts\detener_servicio.ps1 -Solo vigilante
#>
param([switch]$Todo, [string]$SoloCon = "", [string]$Solo = "", [string]$DataDir = "",
      [int]$Puerto = 8000, [int]$EsperaFin = 20)
$ErrorActionPreference = "Continue"
if (-not $DataDir) { $DataDir = Join-Path (Split-Path -Parent $PSScriptRoot) "data" }

$vigilantes = @('-m\s+eim\.operation\s+run(\s|$)', '-m\s+eim\.leaders\s.*\ssupervise(\s|$)')
$servicios = @('-m\s+uvicorn\s+eim\.api\.main:app', '-m\s+eim\.leaders\s.*\srun(\s|$)',
               # `npm run dev` lo lanza por `node_modules\.bin\\..\vite` (T116)
               'eim[\\/]web[\\/]node_modules[\\/](\.bin[\\/]+\.\.[\\/]+)?vite', 'mantener_despierto\.ps1')
if ($Todo) {
  $vigilantes += 'eim\.data\.collectors\.(hft_)?supervise\s'
  $servicios += @('eim\.data\.collectors\.(binance_ws|hft_ws|liq_ws)\s', '-m\s+eim\.operation\.usage\s',
                  '-m\s+http\.server\s+8765', '-m\s+eim\.video\s.*\srun(\s|$)')
}
if ($Solo) {
  $porServicio = @{
    vigilante     = @('-m\s+eim\.operation\s+run(\s|$)', "-m\s+uvicorn\s+eim\.api\.main:app\s(.*\s)?--port\s+$Puerto(\s|$)")
    lideres       = @('-m\s+eim\.leaders\s.*\ssupervise(\s|$)', '-m\s+eim\.leaders\s.*\srun(\s|$)')
    captura       = @('eim\.data\.collectors\.hft_supervise\s', 'eim\.data\.collectors\.hft_ws\s')
    liquidaciones = @($null, 'eim\.data\.collectors\.liq_ws\s')
    consumo       = @($null, '-m\s+eim\.operation\.usage\s+run(\s|$)')
    video         = @($null, '-m\s+eim\.video\s.*\srun(\s|$)')
  }
  $vigilantes = @(); $servicios = @()
  foreach ($s in $Solo.Split(",")) {
    $par = $porServicio[$s.Trim()]
    if (-not $par) { Write-Host "Servicio desconocido: $s"; exit 3 }
    if ($par[0]) { $vigilantes += $par[0] }
    $servicios += $par[1]
  }
}

function Procesos([string[]]$patrones) {
  @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
      $c = $_.CommandLine
      $_.Name -match '^(python|pythonw|node|powershell)\.exe$' -and $c -and $_.ProcessId -ne $PID -and
      (-not $SoloCon -or $c.Contains($SoloCon)) -and
      (-not $Solo -or $c -match 'uvicorn\s' -or
       $c.IndexOf($DataDir, [StringComparison]::OrdinalIgnoreCase) -ge 0) -and
      ($patrones | Where-Object { $c -match $_ })
  })
}

$intentados = @{}
function Parar([string]$que, [object[]]$lista) {
  foreach ($p in $lista) {
    $intentados[$p.ProcessId] = $p
    Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
  }
  Write-Host ("{0}: {1}" -f $que, $(if ($lista) { ($lista.ProcessId -join ', ') } else { 'ninguno' }))
}

Parar "Vigilantes" (Procesos $vigilantes)
Start-Sleep -Seconds 2
Parar "Servicios" (Procesos ($vigilantes + $servicios))
Start-Sleep -Seconds 3
$quedan = Procesos ($vigilantes + $servicios)
if ($quedan) { Parar "Reintento" $quedan }

# Lo que cuenta es lo que sigue vivo al final, no a los 0,5 s (ver la ayuda de arriba).
$fin = (Get-Date).AddSeconds($EsperaFin)
do {
  $vivos = @($intentados.Values | Where-Object { Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue })
  if (-not $vivos) { break }
  Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $fin)
foreach ($p in $vivos) { Write-Host "  sin permiso para parar $($p.ProcessId) (sesión $($p.SessionId))" }

if (-not $SoloCon -and -not $Solo) {
  $mia = (Get-Process -Id $PID).SessionId
  $ocultos = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
      $_.SessionId -ne $mia -and $_.Name -match '^(python|pythonw|node)\.exe$' -and -not $_.CommandLine })
  if ($ocultos) {
    Write-Host (("En otra sesión quedan {0} procesos que no se dejan ver (PID {1}): servicios " +
                 "arrancados antes de T127, la interfaz o la hoja de ruta. Para ellos: reiniciar el " +
                 "equipo o una consola de administrador.") -f $ocultos.Count, ($ocultos.ProcessId -join ', '))
  }
}
exit $(if ($vivos) { 2 } else { 0 })
