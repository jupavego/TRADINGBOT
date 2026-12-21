// Servidor de desarrollo de la mesa (puerto 5173). La web habla con la API a través del mismo
// origen: `/v2` (HTTP y WebSocket) se reenvía a la API local del puerto 8000. Así funciona también
// en el navegador integrado de Claude, que bloquea las peticiones de una página a otro puerto
// (ERR_BLOCKED_BY_CLIENT, visto el 2026-11-20). La API sigue escuchando solo en 127.0.0.1.
import { defineConfig, transformWithEsbuild, type Plugin } from 'vite'

const api = { target: 'http://127.0.0.1:8000', changeOrigin: true, ws: true }

// T206 (2026-12-18): Vite puede seguir escuchando con su esbuild muerto. Ese día el disco D: falló,
// esbuild cayó con 0xC0000006 y la mesa daba «The service is no longer running» (error 500) en
// cada archivo durante horas, mientras el vigilante veía el puerto abierto y decía «ok». Este punto
// hace una transformación mínima con el mismo esbuild que usa Vite: 200 si responde, 503 con
// `"eim_web": "rota"` si no. Pedir `src/main.ts` no sirve: Vite guarda lo ya transformado y puede
// contestar 200 con esbuild muerto. Lo leen `eim/operation/fleet_web.py` y `servicio_continuo.ps1`.
const salud: Plugin = {
  name: 'eim-salud',
  configureServer(server) {
    server.middlewares.use('/__eim/salud', (_req, res) => {
      transformWithEsbuild('const n: number = 1', 'salud.ts').then(
        () => [200, { eim_web: 'ok' }] as const,
        (e: unknown) => [503, { eim_web: 'rota', error: String(e).slice(0, 300) }] as const,
      ).then(([code, body]) => {
        res.statusCode = code
        res.setHeader('Content-Type', 'application/json; charset=utf-8')
        res.setHeader('Cache-Control', 'no-store')
        res.end(JSON.stringify(body))
      })
    })
  },
}

export default defineConfig({
  plugins: [salud],
  server: { proxy: { '/v2': api } },
  preview: { proxy: { '/v2': api } },
})
