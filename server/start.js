import sirv from 'sirv'
import { createGameServer } from './http.js'

const matchOnly = process.argv.includes('--match-only')
const { server, drain } = createGameServer(matchOnly
  ? { origins: process.env.MATCH_ORIGINS }
  : { serveFiles: sirv('dist', { etag: true }) })
server.listen(Number(process.env.PORT || 3000), process.env.HOST || '0.0.0.0', () => {
  console.log('LaserBattle', matchOnly ? 'match server' : 'game and match server', 'listening on port', server.address().port)
})
process.once('SIGTERM', drain)
