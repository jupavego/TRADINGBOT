# Retomar el proyecto tras varios días fuera

Para el colaborador que vuelve después de una pausa (días o semanas) y se encuentra con muchos
commits nuevos. Objetivo: **respaldar primero** su versión local (datos de operación, trabajo sin
confirmar, configuración) y **después** actualizar, sin perder historial ni experiencia.

No es lo mismo que `v2/docs/MIGRACION_EQUIPO.md` (trasladar todo a otro equipo; para alternar
equipos sin disco externo, `v2/docs/CONTINUIDAD.md`) ni que `ONBOARDING.md` en la raíz del repo
(primera instalación, flujo de ramas y PR). Aquí el equipo sigue siendo el mismo: solo cambia el
código. Lo que ya explican esas guías no se repite aquí.

Resumen: un comando, desde la raíz del repo, respalda y actualiza.

```powershell
powershell -ExecutionPolicy Bypass -File v2\scripts\actualizar_colaborador.ps1
```

---

## 1. Antes de nada: respaldo (no opcional)

```powershell
powershell -ExecutionPolicy Bypass -File v2\scripts\actualizar_colaborador.ps1 -SoloRespaldo
```

Deja en `%USERPROFILE%\EIM_respaldos\<fecha-hora>\` todo lo que **no** está en GitHub y no se puede
reconstruir:

| Qué | Dónde queda | Por qué importa |
|---|---|---|
| `v2\data` en frío, verificada (archivos y bytes) | `data\` | Libro simulado, contextos, líderes, sugerencias, puntuaciones de bots: tu historial de operación |
| Copia consistente de `reports.duckdb`, `paper.duckdb` y `leaders.duckdb` (T115) + observatorio + estado + versiones de parámetros | `v2\backups\eim_<fecha>\` (la hace `eim.data.backup`) | Copia con `manifest.json` (SHA-256, filas por tabla de cada base, bases ausentes, commit); es la que sabe restaurar el RUNBOOK |
| Cambios sin confirmar | `cambios_sin_confirmar.patch`, `archivos_nuevos_sin_seguir.txt`, `estado_git.txt` | Tu trabajo a medias, aplicable con `git apply` |
| Todas tus ramas locales | `ramas_locales.bundle` | Ramas que nunca subiste (`git fetch <bundle> <rama>` las recupera) |
| Variables `EIM_*` del usuario | `env_EIM.json` | Claves de testnet, rutas, `EIM_MACHINE` |
| Claude Code: `settings.local.json` y memoria del proyecto | `settings.local.json`, `memory\` | Permisos y preferencias que no se versionan |

Por defecto **no** copia lo regenerable (velas, funding, interés abierto, microestructura,
observatorio, arbitraje): se vuelve a descargar solo. Con `-Todo` lo incluye (son GB).

> El respaldo contiene las variables `EIM_*` **en claro**. Disco propio; nunca a Git ni a una
> carpeta compartida.

Si algo sale mal después, se vuelve atrás con `v2\scripts\importar_equipo.ps1 -Origen <respaldo>
-Forzar` (restaura `data`, variables y configuración de Claude) o, para solo la base,
`RUNBOOK.md` §5.

## 2. Qué hace el script completo (sin `-SoloRespaldo`)

1. Informa del estado: rama, archivos sin confirmar, ramas locales sin subir y cuántos commits
   trae `origin/main`.
2. Detiene los servicios EIM (API, operación, líderes) para que la copia sea en frío. **No** quita
   el inicio automático: vuelven con el icono o al reiniciar.
3. Hace el respaldo de §1.
4. Actualiza: `git pull --ff-only`. Si hay trabajo sin confirmar **se detiene** (ya respaldado) para
   que decidas: confirmarlo en una rama y subirlo, o repetir con `-Forzar`.
5. Reinstala dependencias en `v2\.venv` (lo crea si falta): `pip install -r requirements-lock.txt`,
   `pip install -e . --no-deps` (las herramientas de `[dev]` ya vienen en el lock) y `npm ci`.
6. Corre el gate (`-SinGate` lo salta).

## 3. Dependencias: por qué hay que reinstalar (no es opcional)

- **`scipy` es dependencia obligatoria** desde el 2026-10-22 (`agents/regime/bocpd.py`). Sin ella
  la API no arranca.
- `requirements-lock.txt` quedó **re-fijado** el 2026-10-21 a las versiones probadas: algunos
  paquetes *bajan* de versión (`fastapi`, `numpy`, `pandas`, `pillow`…). Es intencionado; no lo
  "arregles" subiéndolos. Cómo se actualiza: `OPERACION.md` §5.
- Extras opcionales: `[library]` (T52: `pypdf`, `pytesseract`, `Pillow`, ya incluidos en el lock)
  solo si trabajas la biblioteca; `[kronos]` sigue siendo pesado y opcional, y `[video]`/`[localai]`
  van en un entorno aparte (`OPERACION.md` §7). Detalle de la instalación: `ONBOARDING.md` §3.
- `npm ci` (no `npm install`): respeta `package-lock.json`.
- Variables `EIM_*` nuevas, con su defecto: `OPERACION.md` §2 (ninguna es obligatoria).

## 4. Tus datos y tu experiencia: qué sobrevive

Actualizar el código **no borra ni migra** tu almacén: las bases viven en `v2\data`, que no está en
Git. Los cambios de esta semana solo **añaden** tablas nuevas (bots, líderes, sugerencias,
validación, observatorio), que se crean vacías al abrir la base. Tus operaciones y contextos
anteriores siguen ahí.

Dos cosas sí cambian de lectura, no de datos:
- **Contabilidad del capital (T107/T108)**: liquidación aplicada, suelo de cuenta y una sola base de
  capital. Las mismas operaciones pueden mostrar cifras distintas a las que recordabas. No es un
  error: la vista se re-simula desde el almacén en cada consulta (no hay instantánea auditable; está
  anotado en el BACKLOG).
- **Horas en la interfaz**: ahora en Bogotá (COT, UTC−5). Los datos y registros siguen en UTC.

### Unir tu experiencia con la del otro equipo (T61)

El transporte acordado (T117) es el repo **privado** `https://github.com/Santivego/eim-shared-data`
(pide la invitación con permiso de escritura). Configúralo una vez, desde `v2/`, **con la API y el
servicio de líderes detenidos** y sin arrancarlos hasta revisar los simulacros: al arrancar con la
configuración ya puesta, unen solos (detalle en `OPERACION.md` §3.1 y `PLAN/notas/T117_primera_mezcla.md` §7):

```powershell
git ls-remote https://github.com/Santivego/eim-shared-data.git   # tu alias no debe existir ya
python -m eim.data.share setup --git-url https://github.com/Santivego/eim-shared-data.git --machine <alias-unico>
python -m eim.data.share export          # publica tu rama machine/<alias-unico>
python -m eim.data.share import          # simulacro: qué traería (envía la salida completa)
python -m eim.data.share import --apply  # solo cuando se hayan revisado los dos simulacros
```

`laptop-i6pf9ovp-fce8d9` es el alias del otro equipo: elige otro.

Viaja la experiencia (reportes, operaciones simuladas, contextos, líderes, versiones de
validación); **no** viaja el estado de tu máquina (kill-switch, latidos, `risk_decisions`, libro de
la subcuenta) ni las claves. Importar es idempotente y la unión conmutativa: repetirlo no infla la
evidencia. Usa un `--machine` **distinto** del otro colaborador o los historiales chocan.

## 5. Si el gate falla

```powershell
cd v2
.venv\Scripts\Activate.ps1      # el python del sistema no tiene las dependencias
python -m ruff check eim tests
python -m pytest -q
```

Desde T116 la suite no depende de tu equipo (`tests/conftest.py`): retira todas tus variables
`EIM_*` (alias, LLM local, carpetas…), fija DuckDB en 1 GB y 2 hilos, apaga los avisos de escritorio
y **corta la red** (solo el bucle local). Tus variables, tu conexión y los servicios en marcha no
cambian el resultado, solo el tiempo. En `juanpablo-cpu`, con unas 4 950 pruebas y por la cola en
IDLE (2026-11-30), tarda ~23–24 min con el equipo descargado y ~27–34 min con los servicios en
marcha (`PLAN/notas/T116_gate.md`). Las únicas variables que
cuentan son las que activan pruebas opcionales a propósito (`tests/opt_in.py`: motores reales de
Freqtrade/Passivbot y `EIM_LEGACY_DIR`).

Antes de dar por mala la actualización, descarta las causas conocidas:

| Síntoma | Causa | Qué hacer |
|---|---|---|
| `ModuleNotFoundError: scipy` (o `eim`) | Entorno virtual sin reinstalar | Repetir el paso 5 del script con el entorno activo |
| Falla una prueba `perf` (mide tiempo de reloj contra un umbral fijo) | Una regresión de rendimiento real (desde 2026-11-02 se miden en prioridad NORMAL y con la mediana de 3 rondas, así que la carga del equipo ya no basta para tumbarlas) | El mensaje trae la cifra medida (p50/p95/p99/máx). Aíslala con `python -m pytest -q -m perf` y repite; para seguir diagnosticando lo demás, `-m "not perf"`. **No subas el umbral**: es requisito de su tarea |
| Falla al leer `PLAN/roadmap.html` | Falta regenerarlo | `python PLAN\build_roadmap.py` |
| Falla `tests/docs/test_env_vars.py` o `tests/plan/test_build_roadmap.py` | Una variable `EIM_*` nueva sin fila en `OPERACION.md` §2, o un `PLAN/Txx.md` sin `Fase N` en su segunda línea (o una fase sin fila en `PLAN/00_MASTER.md`) | Añadir la fila o la cabecera que nombra el mensaje (T121) |
| Falla `tests/repo/test_hygiene.py` | Hay en el árbol algo que `git add -A` subiría: una base `.duckdb`, un `.env`, un volcado de variables o una clave en claro (p. ej. un paquete de traslado en una carpeta que no está en `.gitignore`) | Moverlo fuera del repo o ignorarlo; el mensaje dice qué archivo |

Si falla otra cosa, no lo arregles en `main`: abre rama y PR como siempre (`ONBOARDING.md` §6).

## 6. Arrancar y comprobar

Primero (T125): `python -m eim.continuity check` desde `v2/` y con el entorno activo
(`.venv\Scripts\Activate.ps1`). Dice si el código y los datos de este equipo están al día frente a
GitHub y a la copia externa, y bloquea si no lo están (`docs/CONTINUIDAD.md`).

Si este equipo corre el servicio continuo (el script lo detuvo en §2), vuelve a lanzarlo con el
icono del escritorio o con `powershell -ExecutionPolicy Bypass -File v2\scripts\servicio_continuo.ps1 -ConWeb`
(API en papel, bróker simulado, líderes e interfaz) y no lances las dos órdenes de abajo: chocarían
en el puerto 8000. Si no, en dos terminales:

```powershell
# API (desde v2/, con el entorno activo)
python -m uvicorn eim.api.main:app --port 8000 --reload
# Web (desde la raíz del repo)
cd v2\eim\web; npm run dev
```

- Interfaz: `http://127.0.0.1:5173` (con `127.0.0.1`, no `localhost`).
- Salud: `GET http://127.0.0.1:8000/v2/health`; experiencia compartida: `GET /v2/share/status`.
- Comprueba a ojo: precio en vivo cambiando por tick, el libro simulado con tus operaciones
  anteriores, y que las esferas que te interesen no digan «sin datos» (si lo dicen, la skill
  `eim-diagnose-agent` las diagnostica).
- Icono de escritorio y arranque con Windows (nuevos esta semana):
  `v2\scripts\crear_acceso_escritorio.ps1` y `v2\scripts\instalar_inicio_automatico.ps1`.

## 7. Qué cambió mientras estabas fuera

Estado actual del proyecto (qué corre, qué está en curso y su siguiente paso):
`PLAN/ESTADO_PROYECTO.md`; sesión a sesión, las últimas entradas de `PLAN/BITACORA.md`. Resumen
por temas de la semana del 15 al 22 de octubre: `PLAN/notas/CAMBIOS_2026-10-15_a_2026-10-22.md`.

Antes de tomar tarea: `PLAN/STATUS.md` (reclama la tarea ☐ → ◐ con tu nombre) y `PLAN/BACKLOG.md`.
