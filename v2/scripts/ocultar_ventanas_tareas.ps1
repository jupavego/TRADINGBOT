<#
.SYNOPSIS
  Quita las pestañas negras de PowerShell que abren las tareas programadas del EIM, sin parar
  ninguna tarea: cada una sigue corriendo igual, pero oculta (2026-12-09).

.DESCRIPTION
  Con Windows Terminal como consola predeterminada (Windows 11), una tarea programada que lanza
  `powershell.exe -WindowStyle Hidden` abre una pestaña negra de Terminal que no se oculta: el
  `-WindowStyle Hidden` llega tarde, cuando Terminal ya tiene la ventana. Pasaba con el vigilante
  (cada 5 min), los colectores de Deribit (cada hora) y el resto de tareas «EIM - …».

  Este script recorre las tareas del usuario cuyo nombre empieza por «EIM» o cuya acción apunta a
  la carpeta del proyecto, y cambia cada acción `powershell.exe … -File "<script>.ps1" <args>` por
  `wscript.exe //B //Nologo "eim_oculto.vbs" /esperar "<script>.ps1" <args>`: wscript no tiene
  consola y crea el PowerShell ya oculto. Con `/esperar` el Programador de tareas sigue viendo la
  duración, el resultado, «no iniciar otra instancia» y el límite de tiempo, como antes.
  Disparadores, ajustes y usuario de cada tarea no se tocan.

  De paso corrige las rutas que quedaron apuntando a la ubicación vieja de la carpeta (el
  2026-12-08 se pasó de C:\…\Trading Bot al disco externo): si el .ps1 de la acción no existe,
  se busca el mismo archivo en esta copia del proyecto.

  Los instaladores (`instalar_inicio_automatico.ps1`, `dvol_colector.ps1 -Instalar`, …) ya
  registran así las tareas nuevas; este script solo arregla las que estaban registradas.
  Se puede correr las veces que haga falta: lo ya arreglado se deja como está.

  La tarea «al encender» (S4U, sin sesión) no abre ventanas, pero si se registró desde una consola
  de administrador puede pedir una para cambiarla; si falla, se informa y las demás siguen.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File v2\scripts\ocultar_ventanas_tareas.ps1 -Simular
  powershell -ExecutionPolicy Bypass -File v2\scripts\ocultar_ventanas_tareas.ps1
#>
param([switch]$Simular)
$ErrorActionPreference = "Stop"
$v2 = Split-Path -Parent $PSScriptRoot
$raiz = Split-Path -Parent $v2
$vbs = Join-Path $PSScriptRoot "eim_oculto.vbs"
$registro = Join-Path $v2 "data\operation\logs\ocultar_ventanas.log"

function Anota([string]$texto) {
  Write-Host $texto
  try {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $registro) | Out-Null
    $ahora = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    Add-Content -LiteralPath $registro -Value "$ahora $texto" -Encoding UTF8
  } catch { }
}

function Reubica([string]$ruta) {
  # La misma ruta si existe; si no, el mismo archivo dentro de esta copia del proyecto.
  if (-not $ruta) { return $ruta }
  if (Test-Path -LiteralPath $ruta) { return $ruta }
  $marca = "\TRADINGBOT\"
  $i = $ruta.IndexOf($marca, [StringComparison]::OrdinalIgnoreCase)
  if ($i -ge 0) {
    $nueva = Join-Path $raiz $ruta.Substring($i + $marca.Length)
    if (Test-Path -LiteralPath $nueva) { return $nueva }
  }
  return $ruta
}

function NuevaAccion($a) {
  # Devuelve la acción oculta equivalente, o $null si esta acción no es un PowerShell visible.
  $exe = [IO.Path]::GetFileName(("" + $a.Execute).Trim('"')).ToLowerInvariant()
  if ($exe -notin @("powershell.exe", "powershell", "pwsh.exe", "pwsh")) { return $null }
  $m = [regex]::Match(("" + $a.Arguments), '(?i)-File\s+(?:"([^"]+)"|(\S+))(.*)$')
  if (-not $m.Success) { return $null }
  $ps1 = if ($m.Groups[1].Success) { $m.Groups[1].Value } else { $m.Groups[2].Value }
  $ps1 = Reubica $ps1
  $resto = $m.Groups[3].Value.Trim()
  $argumentos = "//B //Nologo `"$vbs`" /esperar `"$ps1`""
  if ($resto) { $argumentos += " $resto" }
  $dir = Reubica ("" + $a.WorkingDirectory)
  if ($dir) {
    return New-ScheduledTaskAction -Execute "wscript.exe" -Argument $argumentos -WorkingDirectory $dir
  }
  return New-ScheduledTaskAction -Execute "wscript.exe" -Argument $argumentos
}

if (-not (Test-Path -LiteralPath $vbs)) { throw "no existe $vbs" }
# Sin `/esperar` en el .vbs (copia sin actualizar), las tareas reescritas tomarían «/esperar» por
# la ruta del script y dejarían de correr: mejor no tocar nada.
if (-not (Select-String -LiteralPath $vbs -Pattern "/esperar" -SimpleMatch -Quiet)) {
  throw "eim_oculto.vbs no tiene la opción /esperar: trae main (sincronizar_main.ps1) y repite"
}
Anota ("=== ocultar ventanas de las tareas EIM" + $(if ($Simular) { " (simulacro: no cambia nada)" } else { "" }) + " ===")
$tareas = @(Get-ScheduledTask | Where-Object {
    $_.TaskName -like "EIM*" -or
    @($_.Actions | Where-Object { ("" + $_.Arguments + " " + $_.Execute) -match '(?i)TRADINGBOT|Trading Bot' }).Count -gt 0
  })
if ($tareas.Count -eq 0) { Anota "No hay tareas del EIM registradas en este equipo."; exit 0 }

$cambiadas = 0; $fallos = 0
foreach ($t in $tareas) {
  $nuevas = @(); $cambia = $false
  foreach ($a in $t.Actions) {
    $n = NuevaAccion $a
    if ($n) { $nuevas += $n; $cambia = $true } else { $nuevas += $a }
  }
  if (-not $cambia) { Anota "  ya oculta   $($t.TaskName)"; continue }
  if ($Simular) {
    Anota "  cambiaría   $($t.TaskName) -> wscript $($nuevas[0].Arguments)"
    continue
  }
  try {
    Set-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -Action $nuevas | Out-Null
    $cambiadas++
    Anota "  arreglada   $($t.TaskName) -> wscript $($nuevas[0].Arguments)"
  } catch {
    $fallos++
    Anota "  SIN CAMBIAR $($t.TaskName): $($_.Exception.Message) (si es la tarea 'al encender', repítelo desde una consola de administrador)"
  }
}
Anota "=== $cambiadas arregladas, $fallos sin cambiar, $($tareas.Count) revisadas ==="
if ($fallos -gt 0) { exit 1 }
