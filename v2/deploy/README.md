# Archivos de despliegue (T197)

Lo que un cambio necesita al llegar a `main`, declarado aquí en lugar de un guion `aplicar_*.cmd`
en la raíz. El icono de la bandeja trae `main` cada 5 min (`v2/scripts/sincronizar_main.ps1`) y
lanza el despliegue automático (`python -m eim.operation.deploy run`) en **cada equipo**:

1. `npm install` si cambió `v2/eim/web/package-lock.json`; `npm run build` si cambió `v2/eim/web/`.
2. Cada `<tarea>.json` nuevo de esta carpeta, **una vez por equipo** (pasos y comprobaciones).
3. Reinicio de la API si cambió Python de `v2/eim/` (o si el archivo pide `"restart": "api"`), y
   del vigilante, los líderes y los recolectores cuyo código cambió, uno a uno y en ventana tranquila
   (T198, `v2/docs/OPERACION.md` §6). Un cambio en código compartido que deban tomar ya se pide con
   `"restart": "vigilante"` o `"all"` (`all` corta la captura HFT unos segundos).
4. Comprobación de `/v2/health` y de lo que declare el archivo.
5. Migraciones de configuración de este equipo (T199, abajo).

Resultado en `v2/data/operation/deploy.json`, fila «despliegue» del orquestador (T205) y componente
`operation.deploy` del mapa. Formato y reglas: `v2/eim/operation/deploy_manifest.py`.

- Solo se ejecuta `python -m eim.…` (con el Python del EIM); rutas relativas a `v2/`.
- Los pasos deben poder repetirse sin daño: un equipo nuevo aplica todos los archivos.
- `"host": "laptop" | "juanpablo-cpu"` limita un paso o comprobación a un equipo.
- Validar antes de fusionar: `python -m eim.operation.deploy check` (también lo hace el gate).
- Estado en un equipo: `python -m eim.operation.deploy status`; simulacro de fallo:
  `python -m eim.operation.deploy drill`.

## Configuración de un equipo: `config/NNNN-nombre.json` (T199)

Para activar algo en un equipo concreto (una variable `EIM_*` de usuario, una tarea de Windows) se
añade una migración aquí, no una fila «correr X en …» en `PLAN/CONDICIONANTES.md`. Se numeran seguidas
y cada equipo aplica las suyas en orden, una sola vez.

```json
{
  "task": "T172",
  "host": "juanpablo-cpu",
  "summary": "Qué cambia y por qué, en llano.",
  "env": {"EIM_NURSERY": "1", "EIM_VIDEO": null},
  "restart": ["vigilante"],
  "tasks": ["cantera"],
  "remove_tasks": [],
  "steps": [{"kind": "python", "args": ["-m", "eim.algo", "sub"]}]
}
```

- `host`: `laptop`, `juanpablo-cpu` o `todos`. `env`: texto, o `null` para quitarla.
- `restart` es obligatorio con `env`: qué servicios leen la variable (`vigilante` incluye la API;
  `[]` si ninguno en marcha). Solo se reinicia si el valor cambió de verdad.
- `tasks` y `remove_tasks`: identificadores de `WIN_TASKS` (`v2/eim/operation/hostconf_files.py`). Una
  tarea nueva se añade allí, con un guion de `v2/scripts/` que la registre (`-Instalar`) y la quite
  (`-Quitar`).
- `steps`: deben poder repetirse sin daño; deshacer una migración no los deshace.
- **No se edita ni se borra una ya fusionada:** se añade otra con el número siguiente.
- No admite claves, modo de ejecución, acceso a la API, identidad del equipo ni carpeta de datos.
- La variable tiene que estar en `v2/docs/OPERACION.md` §2 (lo comprueba el gate).
- Estado en un equipo: `python -m eim.operation.hostconf status`.
