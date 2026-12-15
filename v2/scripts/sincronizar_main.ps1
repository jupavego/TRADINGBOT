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
    `/v2/health`.
  - Si el código recién traído no arranca (ni el despliegue ni el vigilante se pueden importar),
    main vuelve a donde estaba sin tocar ningún servicio y queda en rojo (T198).
  - Reinicio escalonado (T198): si cambió el código del vigilante, los líderes o los recolectores,
    o las dependencias de Python, queda pendiente y se aplica en la primera vuelta con ventana
    tranquila (`v2/data/operation/restart.json`). Si algo no vuelve, la versión anterior vuelve a
    su sitio y `v2/data/operation/restart/hold.json` impide traer otra vez el mismo commit: se
    avanza cuando llegue uno nuevo a `main`.
  Resultado del despliegue en `v2/data/operation/deploy.json` (fila «despliegue» del orquestador).
  - Con main igual a GitHub (al día o recién avanzado), y antes del despliegue, rehace
    `v2/data/roadmap_live/` desde `PLAN/STATUS.md` y `CONDICIONANTES.md` (T203, `python -m
    eim.operation.roadmap run`): los dos colaboradores ven la misma hoja de ruta, como mucho 5 min
    después de fusionar en GitHub, y los condicionantes que cumplen su comprobación salen solos
    del Vigía.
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
  # Hoja de ruta compartida: con main igual a GitHub, la carpeta viva que sirve el icono queda
  # igual en todos los equipos. Devuelve el texto para el mensaje ("" si no cambió nada).
  # T203: la rehace `python -m eim.operation.roadmap run` desde PLAN/STATUS.md (no copia un
  # status.js que una rama pudo dejar atrasado): evalúa las comprobaciones de CONDICIONANTES.md,
  # quita del Vigía lo ya cumplido (aquí o en el otro equipo) y relee lo publicado para comprobar
  # que coincide con STATUS.md (`v2/data/operation/roadmap.json`, fila «hoja_ruta_sola» del
  # orquestador). Sin el Python del EIM, copia como antes solo lo que difiere.
  $py = Join-Path $raiz "v2\.venv\Scripts\python.exe"
  if (Test-Path $py) {
    $ErrorActionPreference = "Continue"
    $env:PYTHONIOENCODING = "utf-8"
    Push-Location (Join-Path $raiz "v2")
    try { $out = @(& $py -m eim.operation.roadmap run 2>&1 | ForEach-Object { "$_" }) } catch { $out = @("[error] $_") } finally { Pop-Location }
    $linea = ("" + ($out | Where-Object { $_ -match '^\[' } | Select-Object -Last 1)).Trim()
    if ($linea -match '^\[publicada\]') { $res.roadmap = $true; return "hoja de ruta actualizada" }
    if ($linea -match '^\[(error|aviso)\]') { return "hoja de ruta: $linea" }
    return ""
  }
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
  } catch { return "" }
  if ($copiados -gt 0) { $res.roadmap = $true; return "hoja de ruta actualizada" }
  return ""
}

function Escribir-Json([string]$ruta, $datos) {
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ruta) | Out-Null
  [System.IO.File]::WriteAllText($ruta, ($datos | ConvertTo-Json -Depth 12), (New-Object System.Text.UTF8Encoding($false)))
}

function No-Arranca {
  # T198: el despliegue corre con el código recién traído. Si ni él ni el vigilante se pueden
  # importar, no hay quien despliegue ni quien deshaga: devuelve el motivo ("" = arranca). Se
  # repite una vez, por si fue un tropiezo del equipo y no del código.
  $py = Join-Path $raiz "v2\.venv\Scripts\python.exe"
  if (-not (Test-Path $py)) { return "" }
  $ErrorActionPreference = "Continue"
  $env:PYTHONIOENCODING = "utf-8"
  $modulos = "import eim.operation.deploy_cli, eim.operation.restart_window, eim.operation.restart_env, eim.operation.__main__"
  foreach ($vez in 1, 2) {
    Push-Location (Join-Path $raiz "v2")
    try { $out = @(& $py -c $modulos 2>&1 | ForEach-Object { "$_" }) } catch { $out = @("$_") } finally { Pop-Location }
    if ($LASTEXITCODE -eq 0) { return "" }
    if ($vez -eq 1) { Start-Sleep -Seconds 10 }
  }
  return ("" + ($out | Where-Object { $_.Trim() } | Select-Object -Last 1)).Trim()
}

function Volver-Atras([string]$bueno, [string]$malo, [string]$motivo) {
  # Aún no se ha tocado ningún servicio: basta con devolver main y dejarlo dicho (hold.json para no
  # traer otra vez el mismo commit; deploy.json en error para el orquestador, el mapa y el icono).
  G reset --keep --quiet $bueno | Out-Null
  $vuelto = ($LASTEXITCODE -eq 0)
  $ms = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
  $msg = "$($malo.Substring(0, 7)) no arranca ($motivo): " + $(if ($vuelto) { "main vuelve a $($bueno.Substring(0, 7)), sin tocar ningún servicio. Se avanza cuando llegue el arreglo." } else { "y main no se pudo devolver a $($bueno.Substring(0, 7))." })
  if ($vuelto) { Escribir-Json (Join-Path $opDir "restart\hold.json") ([ordered]@{ bad = $malo; good = $bueno; at = $ms; why = $motivo }) }
  $ruta = Join-Path $opDir "deploy.json"
  $d = $null
  try { $d = Get-Content $ruta -Raw -Encoding UTF8 | ConvertFrom-Json } catch { }
  if (-not $d) { $d = New-Object psobject -Property @{ version = 1; deployed = $bueno } }
  foreach ($par in @(@("at", $ms), @("status", "error"), @("message", $msg))) {
    $d | Add-Member -NotePropertyName $par[0] -NotePropertyValue $par[1] -Force
  }
  Escribir-Json $ruta $d
  $res.deploy = "error"
  Terminar "error" $msg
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

  # T198: el commit que no arrancó aquí no se vuelve a traer; el siguiente, sí.
  $retenido = Join-Path $opDir "restart\hold.json"
  if ((Test-Path $retenido) -and $antes -ne $remoto) {
    $h = $null
    try { $h = Get-Content $retenido -Raw -Encoding UTF8 | ConvertFrom-Json } catch { }
    if ($h -and $h.bad -eq $remoto) {
      Terminar "skipped" "main se queda en $($res.from): con $($res.to) algo no arrancó y se restauró la versión anterior. Se avanza cuando llegue el arreglo."
    }
    Remove-Item -LiteralPath $retenido -Force
  }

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
    $hr = Publicar-HojaDeRuta
    $hr = if ($hr) { " " + $hr.Substring(0, 1).ToUpper() + $hr.Substring(1) + "." } else { "" }
    $dep = Desplegar ""
    $dp = if ($res.deploy -and $res.deploy -ne "nada") { " Despliegue: $dep" } else { "" }
    Terminar "up_to_date" "Al día con GitHub (main $($res.from)).$hr$dp"
  }

  $res.commits = [int](((G rev-list --count "$antes..$remoto") -join "").Trim())
  G merge --ff-only --quiet origin/main | Out-Null
  if ($LASTEXITCODE -ne 0) { Terminar "error" "git no pudo avanzar main (¿archivos sin rastrear que se pisarían?). Revisa con 'git status'." }

  $roto = No-Arranca
  if ($roto) { Volver-Atras $antes $remoto $roto }

  $extra = @()
  $hr = Publicar-HojaDeRuta
  if ($hr) { $extra += $hr }
  $extra += "despliegue: " + (Desplegar $antes)

  $msg = "main actualizado: $($res.commits) commits nuevos ($($res.from) -> $($res.to))."
  if ($extra.Count -gt 0) { $msg += " " + ($extra -join "; ") + "." }
  Terminar "updated" $msg
} catch {
  Terminar "error" "Fallo inesperado: $_"
}
