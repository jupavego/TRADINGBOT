<#
.SYNOPSIS
  T228 en el equipo de la captura (juanpablo-cpu): enciende EIM_MICRO_IGNORE_LIQ_GAPS=1 (T150),
  reinicia la operacion en papel y comprueba el estado de microstructure y liquidations.

.DESCRIPTION
  1. Comprueba que esta carpeta ya tiene el codigo de T228 (si no: trae main con el icono).
  2. Estado de los dos agentes ANTES (lo que diria el proximo ciclo, en 1h y 4h).
  3. Te pide confirmacion. Con "s": deja la variable en las del usuario (las que
     servicio_continuo.ps1 pasa a los servicios), para la operacion en papel con
     detener_servicio.ps1 (la API, su vigilante, lideres, interfaz; la captura HFT y el
     recolector de liquidaciones siguen) y la relanza con servicio_continuo.ps1 -ConWeb.
  4. Espera a la API y repite el estado DESPUES (4h: incomplete_fraction ~0,34, y los dos agentes
     en "ok" salvo un corte real).
  5. Recuento retro de 30 dias por la cola de trabajos (reports\t228_recuento.md y .json).
  Todo queda en _t228_cpu.txt, en la carpeta del repositorio: pasaselo a Claude para cerrar T228.

  -SoloComprobar (despues del siguiente cierre de 4h): no cambia nada; muestra los ultimos
  informes de los dos agentes que guardo la API en 1h y 4h y las ultimas decisiones de riesgo
  (deja _t228_comprobar.txt). Es la verificacion en vivo: el plan de 4h ya no se veta por ellos.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File v2\scripts\t228_interruptor.ps1
  powershell -ExecutionPolicy Bypass -File v2\scripts\t228_interruptor.ps1 -SoloComprobar
#>
param([string]$DataDir = "", [int]$Puerto = 8000, [switch]$SoloComprobar)
$ErrorActionPreference = "Continue"
$v2 = Split-Path -Parent $PSScriptRoot
$raiz = Split-Path -Parent $v2
$py = Join-Path $v2 ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
if (-not $DataDir) { $DataDir = if ($env:EIM_DATA_DIR) { $env:EIM_DATA_DIR } else { Join-Path $v2 "data" } }
$log = Join-Path $raiz $(if ($SoloComprobar) { "_t228_comprobar.txt" } else { "_t228_cpu.txt" })
Start-Transcript -Path $log -Force | Out-Null
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
function Paso([string]$t) { Write-Host ""; Write-Host "== $t ==  $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" }
function Fin([string]$motivo, [int]$rc) {
  Write-Host ""; Write-Host "FIN: $motivo (codigo $rc)"
  Set-Location $raiz
  Stop-Transcript | Out-Null
  Read-Host "Pulsa Enter para cerrar"
  exit $rc
}
$api = "http://127.0.0.1:$Puerto"
function Informes {
  foreach ($tf in @("1h", "4h")) {
    foreach ($ag in @("microstructure", "liquidations")) {
      try {
        $rows = Invoke-RestMethod -Uri "$api/v2/reports?symbol=BTCUSDT&tf=$tf&agent=$ag&limit=3" -TimeoutSec 30
        foreach ($r in $rows) {
          $m = $r.metrics
          $hora = [DateTimeOffset]::FromUnixTimeMilliseconds([int64]$r.asof).UtcDateTime.ToString("yyyy-MM-dd HH:mm")
          Write-Host ("{0} {1,-14} {2} UTC  {3,-9} regla={4}{5}  t_sin_datos={6}  velas_incompl={7}  cobertura={8} (velas {9})" -f `
            $tf, $ag, $hora, $r.status, $m.degraded_rule, $m.coverage_rule, $m.missing_time_fraction, `
            $m.incomplete_fraction, $m.coverage, $m.coverage_bars)
        }
      } catch { Write-Host "$tf $ag : no se pudo leer /v2/reports ($($_.Exception.Message))" }
    }
  }
  try {
    $d = Invoke-RestMethod -Uri "$api/v2/risk/decisions" -TimeoutSec 30
    $d | Select-Object -Last 8 | ConvertTo-Json -Depth 4 -Compress | Write-Host
  } catch { Write-Host "no se pudo leer /v2/risk/decisions ($($_.Exception.Message))" }
}
$equipo = ""
$mid = Join-Path $DataDir "machine_id"
if (Test-Path $mid) { $equipo = (Get-Content $mid -Raw -Encoding UTF8).Trim() }
Write-Host "Equipo: $equipo  Datos: $DataDir  Python: $py"
Set-Location $v2

if ($SoloComprobar) {
  Paso "Comprobar en vivo (interruptor de usuario: '$([Environment]::GetEnvironmentVariable('EIM_MICRO_IGNORE_LIQ_GAPS', 'User'))')"
  try { $h = Invoke-RestMethod -Uri "$api/v2/health" -TimeoutSec 15; Write-Host "API arrancada: $([DateTimeOffset]::FromUnixTimeMilliseconds([int64]$h.started_at).UtcDateTime) UTC  checkout: $($h.checkout)" } catch { Write-Host "API sin responder" }
  Informes
  Fin "comprobado (no se cambio nada). Pasale _t228_comprobar.txt a Claude." 0
}

Paso "1. Codigo de T228 en esta carpeta"
if (-not (Test-Path (Join-Path $v2 "eim\data\data_gaps.py"))) {
  Fin "esta carpeta no tiene T228: trae main (icono de la bandeja > Actualizar desde GitHub) y repite" 1
}
git log --oneline -1
if ($equipo -ne "juanpablo-cpu") {
  Write-Warning "Este equipo no es juanpablo-cpu: la captura HFT y la corrida que veta 4h viven alli."
}

Paso "2. Estado ANTES (interruptor: '$([Environment]::GetEnvironmentVariable('EIM_MICRO_IGNORE_LIQ_GAPS', 'User'))')"
& $py scripts\t228_recuento.py --data "$DataDir" --ahora

Paso "3. Encender y reiniciar la operacion en papel"
$r = Read-Host "Encender EIM_MICRO_IGNORE_LIQ_GAPS=1 y reiniciar la API, su vigilante, lideres e interfaz (la captura sigue)? [s/N]"
if ($r -notmatch '^(s|si)$') { Fin "no se cambio nada (respuesta: '$r')" 0 }
$reinicio = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
[Environment]::SetEnvironmentVariable("EIM_MICRO_IGNORE_LIQ_GAPS", "1", "User")
$env:EIM_MICRO_IGNORE_LIQ_GAPS = "1"
Write-Host "Variable de usuario puesta: $([Environment]::GetEnvironmentVariable('EIM_MICRO_IGNORE_LIQ_GAPS', 'User'))"
& (Join-Path $PSScriptRoot "detener_servicio.ps1")
Start-Sleep -Seconds 15
& (Join-Path $PSScriptRoot "servicio_continuo.ps1") -ConWeb -Puerto $Puerto

Paso "4. Esperar a la API y estado DESPUES"
$nueva = $false
foreach ($i in 1..72) {
  try {
    $h = Invoke-RestMethod -Uri "$api/v2/health" -TimeoutSec 5
    if ([int64]$h.started_at -ge $reinicio) { $nueva = $true; break }
  } catch { }
  Start-Sleep -Seconds 5
}
Write-Host "API relanzada despues del cambio: $nueva"
& $py scripts\t228_recuento.py --data "$DataDir" --ahora
if (-not $nueva) {
  Write-Warning "La API que responde arranco ANTES del cambio: no tiene el interruptor. Parala con el icono de la bandeja (Parar servicio) o reinicia el equipo, y luego -SoloComprobar."
}

Paso "5. Recuento retro de 30 dias (por la cola; puede tardar)"
& $py -m eim.operation.jobs submit --name t228-recuento -- $py scripts\t228_recuento.py --data "$DataDir" --out reports\t228_recuento.json
$rc = $LASTEXITCODE
if (Test-Path "reports\t228_recuento.md") { Get-Content "reports\t228_recuento.md" -Encoding UTF8 }
if ($rc -ne 0) { Fin "interruptor encendido y servicios reiniciados, pero el recuento fallo (codigo $rc)" 5 }
Fin "listo: interruptor encendido, servicios reiniciados y recuento hecho. Pasale _t228_cpu.txt a Claude." 0
