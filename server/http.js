import { createServer } from 'node:http'
import { attachRooms } from './rooms.js'

const productionOrigins = 'https://laser.trickypig.com'

export function createGameServer({ serveFiles, origins = productionOrigins } = {}) {
  const server = createServer((req, res) => {
    if (req.url === '/health' && (req.method === 'GET' || req.method === 'HEAD')) {
      res.writeHead(200, { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store' })
      return res.end('ok\n')
    }
    if (serveFiles) return serveFiles(req, res)
    res.writeHead(404).end()
  })
  // The production endpoint accepts browser connections from the IONOS site.
  // Local game hosting and Vite also need to work over LAN addresses.
  const allowed = serveFiles ? null : new Set(origins.split(',').map(s => s.trim()).filter(Boolean))
  const drain = attachRooms(server, { allowed })
  return { server, drain }
}
