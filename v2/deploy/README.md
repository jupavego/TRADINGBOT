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

Resultado en `v2/data/operation/deploy.json`, fila «despliegue» del orquestador (T205) y componente
`operation.deploy` del mapa. Formato y reglas: `v2/eim/operation/deploy_manifest.py`.

- Solo se ejecuta `python -m eim.…` (con el Python del EIM); rutas relativas a `v2/`.
- Los pasos deben poder repetirse sin daño: un equipo nuevo aplica todos los archivos.
- `"host": "laptop" | "juanpablo-cpu"` limita un paso o comprobación a un equipo.
- Validar antes de fusionar: `python -m eim.operation.deploy check` (también lo hace el gate).
- Estado en un equipo: `python -m eim.operation.deploy status`; simulacro de fallo:
  `python -m eim.operation.deploy drill`.
