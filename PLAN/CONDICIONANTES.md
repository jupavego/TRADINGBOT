# Condicionantes de las tareas en curso: qué se hace desde qué equipo

Lo que **solo puede hacerse en un equipo concreto** porque allí viven sus datos, su corrida o su
tarea programada (`ESTADO_PROYECTO.md` §0: «Lo que vive solo en `juanpablo-cpu`»). La hoja de ruta
(`roadmap.html`, sección «Vigía», que es el Vigía de tareas EIM desde el 2026-11-19) lo lee de aquí por
`python PLAN/build_roadmap.py` → `status.js` (campo `where` de cada tarea).

Es información compartida: al fusionarse en `main`, el icono de la bandeja de cada equipo la trae
en ≤ 5 min (`v2/scripts/sincronizar_main.ps1`) y la publica en la hoja de ruta, así que los dos
colaboradores ven lo mismo. Para añadir o quitar un condicionante, se edita aquí y se fusiona: la
hoja de ruta viva se rehace sola desde este archivo y `STATUS.md` en cada vuelta del icono (T203;
`python PLAN/build_roadmap.py` sigue siendo lo que refresca `PLAN/status.js` en la rama).

Una fila por condicionante. Al cumplirse, se borra la fila (queda en la BITÁCORA). Columnas:
tarea · equipo · qué hay que hacer allí · fecha (desde cuándo se puede, o «ya») · comprobación.

**Comprobación (T203, opcional; «—» si no hay):** si la lleva, cada vuelta del icono la mira en su
equipo (`cualquiera`: en los dos) desde su fecha. La primera vez que pasa, el condicionante queda
cumplido, sale del Vigía en los dos equipos y deja su línea en la bitácora automática
(`v2/data/operation/conditions_log.jsonl`); `python -m eim.operation.roadmap plegar`, en una rama,
borra su fila de aquí y la anota en `BITACORA.md`. Formas (varias separadas por « ; », todas deben
pasar), solo de lectura: `http /v2/RUTA` (la API local responde) o `http /v2/RUTA CAMPO OP VALOR`
(CAMPO con puntos, OP `== != >= <= > <`, VALOR un literal JSON: `""`, `null`, `40`, `"texto"`) ·
`archivo PATRÓN` (un archivo nuevo desde la fecha; patrón relativo a `v2/`) · `cuenta PATRÓN OP N`
· `python -m eim.…` (sale con 0). Estado: `python -m eim.operation.roadmap status`.

| Tarea | Equipo | Condicionante | Fecha | Comprobación |
|---|---|---|---|---|
| T172 | juanpablo-cpu | Comprobar el primer informe real (`v2/reports/nursery/`) y que los hechos se ven en la Biblioteca (tras reiniciar la API) | 2026-12-18 | `archivo reports/nursery/cantera_*.md ; http /v2/library/digital/learning/nursery n > 0` |
| T66 | juanpablo-cpu | Medir la muestra etiquetada (`python -m eim.video.visual eval`): RapidOCR y el entorno de motores (`C:\eim-localai`) solo están allí | cuando haya ≥ 40 etiquetas | — |
| T171 | juanpablo-cpu | Traer `main` y reiniciar la API: la pestaña «Cantera» muestra allí el balance de ganadas y perdidas y el capital por agente, y la API empieza a publicar el **espejo en vivo** que ve la portátil (rama `cantera/espejo` de `Santivego/eim-shared-data`; esa cuenta de git necesita permiso de escritura en ese repo). Comprobar `mirror_publish.error` vacío en `GET /v2/nursery` | ya | `http /v2/nursery mirror_publish.error == "" ; http /v2/nursery mirror_publish.last_ok_ms > 0` |
| T96 | laptop | En pausa por tu decisión en T95: no empezar antes de la revisión automática de ese día (tarea «EIM - revision para decidir T96», informe en `TRADINGBOT/_revision_t96.md`); arranca solo si dice «ARRANCAR T96» | 2026-12-29 | — |
| T97 | laptop | En pausa por tu decisión del 2026-11-26 (sin proveedor de acciones aprobado, ◆2 de T88): se decide con el informe de la revisión de T96 de ese día (`TRADINGBOT/_revision_t96.md`). Si dice «ARRANCAR T96», se te pregunta el proveedor y T97 arranca; si no, sigue en pausa con T96 (`PLAN/notas/T97_pausa.md`) | 2026-12-29 | — |
| T198 | laptop | Ver el primer reinicio escalonado en vivo: al fusionar, el despliegue lo pide solo y el vigilante toma el código nuevo en la primera ventana tranquila, con la captura HFT en la misma corrida. Si falla o espera, `python -m eim.operation.restart status` dice por qué (`RUNBOOK.md` §24) | ya | `python -m eim.operation.restart verify` |
| T198 | juanpablo-cpu | Ver el primer reinicio escalonado en vivo: al fusionar, el despliegue lo pide solo y el vigilante toma el código nuevo en la primera ventana tranquila, con la captura HFT en la misma corrida. Si falla o espera, `python -m eim.operation.restart status` dice por qué (`RUNBOOK.md` §24) | ya | `python -m eim.operation.restart verify` |

## El contrapeso del plan (T220)

**Tope de tareas en curso (◐): 8.** Abrir la novena exige antes cerrar una o devolverla a ☐ (lo
hecho no se pierde: queda en su ficha y en la BITÁCORA). Cuentan todas, también las que solo esperan
una fecha. El número se cambia en esta línea, que es la que leen `python -m eim.continuity check` y
`python PLAN/build_roadmap.py`: los dos avisan al pasarse, ninguno bloquea.

**Un diagnóstico acaba en una tarea o en una línea con fecha, nunca en una lista suelta** (regla del
usuario). Vale para auditorías, retrospectivas, revisiones de código y lo visto de paso: o una ficha
`PLAN/Txx.md`, o una línea de `PLAN/BACKLOG.md` con su estado delante (`[→ Txx]` o
`[caduca AAAA-MM-DD · reabre: …]`). `python -m eim.continuity backlog` falla si una línea no lo tiene
y lista las vencidas; `build_roadmap.py`, que se corre al cerrar, lo avisa nombrando la línea.
Lo que toca una decisión vinculante no se archiva sin el usuario: queda como `◆ archivar`.

## Seguimiento de las tareas en curso

Lo que muestra la sección «Vigía» de cada tarea en curso: avance, fechas, requisitos, equipo y qué
necesita. Con inicio y fin (UTC), el avance se calcula en vivo por fechas en la página; si no, se
muestra el texto de «Avance». Requisitos, separados por comas (p. ej. «PC encendido, API en
marcha, tu decisión ◆»). Equipo: dónde se hace lo que falta («cualquiera» si da igual). Al cerrar
una tarea (☑), se borra su fila.

| Tarea | Inicio | Fin | Hito del fin | Avance | Requisitos | Equipo | Necesita |
|---|---|---|---|---|---|---|---|
| T172 | 2026-11-17T03:25Z | 2026-12-17T03:25Z | 1.ª revisión de la cantera (el informe sale el 18) | Tarea diaria instalada el 2026-11-20; falta el primer informe con datos reales | PC encendido, API en marcha | juanpablo-cpu | Nada hasta el 18-dic. La tarea escribirá el informe sola; para que pueda leer el libro con el servicio en marcha hace falta el PR #333 (el libro de la cantera no entraba en la copia diaria) |
| T187 | 2026-11-19T00:00Z | 2026-12-17T00:00Z | 1.ª mirada (luego 14-ene y 11-feb) | — | PC encendido, API en marcha, tu decisión ◆ si algo pasa | cualquiera | Mide sola en la API (vigía cada hora); desde el 2026-12-11 solo avisa de lo que pase (`por_decidir` en `GET /v2/paper/asymmetry`): adoptarlo es tu decisión |
| T188 | 2026-11-19T00:00Z | 2026-12-17T00:00Z | 1.ª mirada (luego 14-ene y 11-feb) | — | PC encendido, API en marcha, tu decisión ◆ | cualquiera | Corredor en sombra; aunque pase no se adopta solo: tu decisión |
| T189 | 2026-11-19T00:00Z | 2026-12-17T00:00Z | 1.ª mirada (luego 14-ene y 11-feb) | — | PC encendido, API en marcha, tu decisión ◆ si algo pasa | cualquiera | Entrada límite medida en vivo por marco; desde el 2026-12-11 solo avisa: adoptarla es tu decisión |
| T66 | 2026-11-20T15:00Z | — | — | Código y pruebas 100 % · muestra etiquetada 0 de 40 fotogramas | tu decisión ◆, material de video permitido | juanpablo-cpu | Etiquetar a mano ≥ 40 fotogramas de videos propios o aportados (formato en `v2/tests/fixtures/video/labels/README.md`); luego `eval` allí y decides si la lectura visual es fiel |
| T45 | — | — | — | Código 100 % · prueba real 0 % (aparcada) | claves de testnet | cualquiera | Se retoma si creas claves de Binance testnet sin permiso de retiro |
| T222 | 2026-11-28T00:00Z | 2027-05-28T00:00Z | veredicto final (1.ª mirada el 2027-02-28) | ◆ «sí» (2026-11-28) · herramienta hecha y probada en sintético · 0 de 2 miradas | PC encendido, API en marcha | cualquiera | Nada hasta el 2027-02-28: ese día, `python scripts/t222_marco_15m.py --look 1` con la familia de Holm del día y los cambios de régimen anotados (§3.6) |
| T206 | 2026-11-20T15:00Z | — | — | Arreglo fusionado y gate de confirmación verde el 2026-11-26 (5 032 pasadas, 0 fallos) | PC encendido, API en marcha | juanpablo-cpu | Mirar en vivo si la memoria de la API deja de crecer y cerrar los dos criterios que quedan (candado por serie y `/v2/health` que marque una ruta colgada). Lo demás está en BACKLOG |
| T198 | 2026-12-15T17:00Z | — | — | Código, pruebas y ensayo aislado hechos; falta verlo en vivo en los dos equipos | PC encendido, icono de la bandeja en marcha | cualquiera | Fusionar el PR. Cada equipo lo estrena solo; cuando los dos tengan su primer reinicio en verde, se cierra |
