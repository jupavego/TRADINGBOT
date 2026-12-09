<#
.SYNOPSIS
  Mantiene el checkout principal al día con `origin/main`, para que la interfaz del icono del
  escritorio muestre lo que se fusiona en GitHub (p. ej. los PR que hace Claude). Lo llaman el
  acceso del escritorio (`abrir_interfaz.ps1`, al abrir) y el icono de la bandeja (cada 5 min y
  con «Actualizar desde GitHub»).

.DESCRIPTION
  Seguro por diseño: solo avanza con fast-forward y nunca descarta trabajo.
  - En `main` sin cambios sin confirmar y sin commits propios: `git merge --ff-only origin/main`.
  - En otra rama: solo pasa a `main` si esa rama ya está entera dentro de `origin/main` (fusionada)
    y no hay cambios sin confirmar; si no, no toca nada y lo dice.
  - Con cambios sin confirmar en archivos del repo: no toca nada y lo dice (los archivos nuevos sin
    rastrear no cuentan; si el avance los pisara, git se niega solo).
  Con main igual a GitHub (al día o recién avanzado), lanza el despliegue automático (T197,
  `python -m eim.operation.deploy run`, con el Python de `v2\.venv`): aplica lo que falte desde el
  último despliegue de este equipo, sin ningún guion `aplicar_*.cmd`:
  - La web (Vite en modo dev) recarga sola; si cambió `v2/eim/web/` se compila para comprobarla y
    si cambió `package-lock.json` corre antes `npm install`.
  - Los archivos de despliegue nuevos de `v2/deploy/` (pasos y comprobaciones declarados).
  - Si cambió código de Python de `v2/eim/` (fuera de `web/`), reinicia SOLO la API (uvicorn): el
    vigilante la relanza al momento con el código nuevo (-SinReiniciar lo evita) y se comprueba
    `/v2/health`. El vigilante y los recolectores siguen con el código anterior hasta «Parar» +
    «Arrancar servicio» (reinicio completo: T198).
  - Si cambiaron las dependencias de Python, lo avisa: hay que correr `actualizar_colaborador.ps1`.
  Resultado del despliegue en `v2/data/operation/deploy.json` (fila «despliegue» del orquestador).
  - Con main igual a GitHub (al día o recién avanzado), deja `v2/data/roadmap_live/` idéntica a
    `PLAN/roadmap.html`, `status.js` y `CONDICIONANTES.md`: así los dos colaboradores ven la misma
    hoja de ruta, como mucho 5 min después de fusionar en GitHub.
  Deja el resultado en `v2/data/operation/sync_main.json` (lo lee el icono de la bandeja para
  avisar) y una línea por vuelta en `v2/data/operation/logs/sync_main.log`. Git va sin preguntas:
  si pide credenciales, falla y lo registra en vez de quedarse esperando.

  Termina con `exit`: lánzalo siempre como proceso aparte (`powershell -File ...`), no con `&`.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File v2\scripts\sincronizar_main.ps1
  powershell -ExecutionPolicy Bypass -File v2\scripts\sincronizar_main.ps1 -SinReiniciar
#>
param([switch]$SinReiniciar, [int]$PuertoApi = 8000)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Una sola sincronización a la vez (acceso del escritorio + icono de la bandeja).
$nuevo = $false
$cerrojo = New-Object System.Threading.Mutex($true, "Local\EIM_sincronizar_main", [ref]$nuevo)
if (-not $nuevo) { Write-Host "Ya hay una sincronización en curso."; return }

# Nada de diálogos de credenciales ni prompts en una ejecución oculta.
$env:GIT_TERMINAL_PROMPT = "0"
$env:GCM_INTERACTIVE = "never"

$v2 = Split-Path -Parent $PSScriptRoot
$common = (git -C $v2 rev-parse --path-format=absolute --git-common-dir).Trim()
$raiz = (Resolve-Path (Split-Path -Parent $common)).Path     # checkout principal, aunque se llame desde un worktree
$opDir = Join-Path $raiz "v2\data\operation"
$logDir = Join-Path $opDir "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$res = [ordered]@{
  at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
  status = "error"; branch = ""; from = ""; to = ""; commits = 0
  deploy = ""; roadmap = $false; message = ""
}

function G {
  # git sin excepciones: devuelve la salida y deja el código en $LASTEXITCODE.
  $ErrorActionPreference = "Continue"
  $out = & git -C $raiz @args 2>&1
  $out | ForEach-Object { "$_" }
}

function Terminar([string]$estado, [string]$mensaje) {
  $res.status = $estado; $res.message = $mensaje
  $json = $res | ConvertTo-Json -Compress
  [System.IO.File]::WriteAllText((Join-Path $opDir "sync_main.json"), $json, (New-Object System.Text.UTF8Encoding($false)))
  Add-Content -Path (Join-Path $logDir "sync_main.log") -Value "$($res.at) [$estado] $mensaje" -Encoding utf8
  Write-Host "[$estado] $mensaje"
  $cerrojo.ReleaseMutex(); $cerrojo.Dispose()
  exit 0
}

function Publicar-HojaDeRuta {
  # Hoja de ruta compartida: con main igual a GitHub, la carpeta viva que sirve el icono
  # (roadmap.html, status.js y CONDICIONANTES.md) queda idéntica en todos los equipos. Copia solo
  # lo que difiere, así que se repara sola aunque la vuelta que trajo el cambio fuera de otra versión.
  $vivo = Join-Path $raiz "v2\data\roadmap_live"
  $copiados = 0
  try {
    New-Item -ItemType Directory -Force -Path $vivo | Out-Null
    foreach ($f in "roadmap.html", "status.js", "CONDICIONANTES.md") {
      $src = Join-Path $raiz "PLAN\$f"
      $dst = Join-Path $vivo $f
      if (-not (Test-Path $src)) { continue }
      if ((Test-Path $dst) -and ((Get-FileHash $src).Hash -eq (Get-FileHash $dst).Hash)) { continue }
      Copy-Item -LiteralPath $src -Destination $dst -Force
      $copiados++
    }
  } catch { return $false }
  if ($copiados -gt 0) { $res.roadmap = $true }
  return ($copiados -gt 0)
}

function Desplegar([string]$desde) {
  # T197: despliegue automático de lo que falte en este equipo (deploy.json). Corre aquí mismo, en
  # este proceso oculto y bajo el mismo cerrojo: nunca se solapan dos despliegues.
  $py = Join-Path $raiz "v2\.venv\Scripts\python.exe"
  if (-not (Test-Path $py)) { $res.deploy = "error"; return "sin desplegar: falta v2\.venv (corre v2\scripts\actualizar_colaborador.ps1)" }
  $argv = @("-m", "eim.operation.deploy", "run")
  if ($desde) { $argv += @("--since", $desde) }
  if ($SinReiniciar) { $argv += "--no-restart" }
  $ErrorActionPreference = "Continue"
  $env:PYTHONIOENCODING = "utf-8"
  try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch { }
  Push-Location (Join-Path $raiz "v2")
  try { $out = @(& $py @argv 2>&1 | ForEach-Object { "$_" }) } catch { $out = @("despliegue: $_") } finally { Pop-Location }
  $linea = ("" + ($out | Where-Object { $_ -match '^\[' } | Select-Object -Last 1)).Trim()
  if (-not $linea) { $linea = ("" + ($out | Select-Object -Last 1)).Trim() }
  $res.deploy = if ($linea -match '^\[(\w[^\]]*)\]') { $Matches[1] } else { "error" }
  return $linea
}

try {
  G -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30 fetch --quiet origin main | Out-Null
  if ($LASTEXITCODE -ne 0) { Terminar "error" "No se pudo consultar GitHub (sin red o sin credenciales)." }

  $rama = ((G rev-parse --abbrev-ref HEAD) -join "").Trim()
  $res.branch = $rama
  $antes = ((G rev-parse HEAD) -join "").Trim()
  $remoto = ((G rev-parse origin/main) -join "").Trim()
  $res.from = $antes.Substring(0, 7); $res.to = $remoto.Substring(0, 7)

  $sucio = @(G status --porcelain --untracked-files=no | Where-Object { $_ })
  if ($sucio.Count -gt 0) {
    Terminar "skipped" "Hay $($sucio.Count) archivos con cambios sin confirmar en '$rama': no se actualiza para no pisarlos."
  }

  G merge-base --is-ancestor HEAD origin/main | Out-Null
  $incluida = ($LASTEXITCODE -eq 0)
  if ($rama -ne "main") {
    if (-not $incluida) {
      Terminar "skipped" "Estás en la rama '$rama' con trabajo que no está en main: no se cambia de rama."
    }
    G switch main | Out-Null
    if ($LASTEXITCODE -ne 0) { Terminar "error" "No se pudo pasar de '$rama' a main." }
    $res.branch = "main"
    $antes = ((G rev-parse HEAD) -join "").Trim()
    $res.from = $antes.Substring(0, 7)
    G merge-base --is-ancestor HEAD origin/main | Out-Null
    $incluida = ($LASTEXITCODE -eq 0)
  }
  if (-not $incluida) {
    Terminar "skipped" "main tiene commits locales que no están en GitHub: no se actualiza (súbelos o resuélvelo a mano)."
  }
  if ($antes -eq $remoto) {
    $res.to = $res.from
    $hr = if (Publicar-HojaDeRuta) { " Hoja de ruta actualizada." } else { "" }
    $dep = Desplegar ""
    $dp = if ($res.deploy -and $res.deploy -ne "nada") { " Despliegue: $dep" } else { "" }
    Terminar "up_to_date" "Al día con GitHub (main $($res.from)).$hr$dp"
  }

  $res.commits = [int](((G rev-list --count "$antes..$remoto") -join "").Trim())
  G merge --ff-only --quiet origin/main | Out-Null
  if ($LASTEXITCODE -ne 0) { Terminar "error" "git no pudo avanzar main (¿archivos sin rastrear que se pisarían?). Revisa con 'git status'." }

  $extra = @()
  if (Publicar-HojaDeRuta) { $extra += "hoja de ruta actualizada" }
  $extra += "despliegue: " + (Desplegar $antes)

  $msg = "main actualizado: $($res.commits) commits nuevos ($($res.from) -> $($res.to))."
  if ($extra.Count -gt 0) { $msg += " " + ($extra -join "; ") + "." }
  Terminar "updated" $msg
} catch {
  Terminar "error" "Fallo inesperado: $_"
}
