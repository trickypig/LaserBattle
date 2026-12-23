import { randomInt } from 'node:crypto'
import { WebSocketServer, WebSocket } from 'ws'
import { battle, tick } from '../src/battle.js'
import { factions } from '../src/factions.js'
import { maps } from '../src/field.js'
import { applyInput, createStream, UPDATE_TICKS } from './sync.js'

const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
const roomCode = () => Array.from({ length: 6 }, () => alphabet[randomInt(alphabet.length)]).join('')
const send = (socket, message) => {
  if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message))
}

export function attachRooms(server, { allowed = null } = {}) {
  const rooms = new Map()
  const sockets = new WebSocketServer({ noServer: true, maxPayload: 512 })
  function upgrade(req, socket, head) {
    if (req.url !== '/match') {
      if (allowed) socket.destroy()
      return // Leave Vite's HMR socket alone.
    }
    if (allowed && !allowed.has(req.headers.origin)) {
      return socket.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
    }
    if (sockets.clients.size >= 128) return socket.destroy()
    sockets.handleUpgrade(req, socket, head, ws => sockets.emit('connection', ws))
  }
  server.on('upgrade', upgrade)

  function finish(room, reason) {
    if (!rooms.delete(room.code)) return
    for (const peer of [...room.peers, ...room.watchers]) {
      if (reason) send(peer, { error: reason })
      peer.close()
    }
  }
  function broadcast(room) {
    const packet = room.stream.packet()
    for (const peer of room.peers) {
      if (peer.bufferedAmount > 65536) peer.terminate()
      else if (peer.readyState === WebSocket.OPEN) peer.send(packet)
    }
    if (room.game.winner !== null) finish(room)
  }

  sockets.on('connection', socket => {
    let room, side, watching
    const handshake = setTimeout(() => socket.close(), 10000)
    socket.alive = true
    socket.on('pong', () => { socket.alive = true })
    socket.on('error', () => socket.terminate())
    socket.on('close', () => {
      clearTimeout(handshake)
      watching?.watchers.delete(socket)
      if (!room || rooms.get(room.code) !== room) return
      if (!room.running) return finish(room, 'Opponent left the room.')
      room.game.winner = 1 - side
      send(room.peers[1 - side], { forfeit: true })
      broadcast(room)
    })
    function reject(error) {
      send(socket, { error })
      socket.close()
    }
    let windowStart = performance.now(), count = 0
    socket.on('message', (data, binary) => {
      if (socket.readyState !== WebSocket.OPEN) return
      const now = performance.now()
      if (now - windowStart >= 1000) {
        windowStart = now
        count = 0
      }
      if (binary || ++count > 60) return reject('Invalid input or too many commands.')
      let msg
      try { msg = JSON.parse(data) } catch { return reject('Invalid message.') }
      if (!msg || typeof msg !== 'object') return reject('Invalid message.')
      if (!room) {
        clearTimeout(handshake)
        const host = msg.type === 'join' && rooms.get(msg.code)
        if (msg.type === 'join' && !host) return reject('Room not found. Check the code and try again.')
        // A join without a team looks up the room first, so the guest can
        // choose from the teams the host left open. The socket stays open
        // until the guest picks a team or the room closes.
        if (host && msg.team === undefined && !watching && !host.game) {
          if (host.watchers.size >= 4) return reject('This room is busy. Try again shortly.')
          watching = host
          host.watchers.add(socket)
          return send(socket, { taken: host.teams[0], map: host.map })
        }
        if (typeof msg.team !== 'string' || !Object.hasOwn(factions, msg.team)) return reject('Choose a team.')
        if (msg.type === 'host' && !watching && Number.isInteger(msg.map) && maps[msg.map]) {
          let code = roomCode()
          while (rooms.has(code)) code = roomCode()
          side = 0
          room = { code, peers: [socket], watchers: new Set(), teams: [msg.team], map: msg.map, created: now, steps: 0 }
          rooms.set(code, room)
          return send(socket, { code })
        }
        if (!host || (watching && watching !== host)) return reject('Room not found. Check the code and try again.')
        if (host.game) return reject('This room is full.')
        if (msg.team === host.teams[0]) return reject(factions[msg.team].name + ' is taken. Choose another team.')
        watching = null
        host.watchers.delete(socket)
        room = host
        side = 1
        room.peers.push(socket)
        room.teams.push(msg.team)
        room.game = battle(...room.teams, maps[room.map], { multiplayer: true })
        room.stream = createStream(room.game)
        for (const other of room.watchers) {
          send(other, { error: 'This room is full.' })
          other.close()
        }
        room.watchers.clear()
        room.peers.forEach((peer, local) => send(peer, { teams: room.teams, map: room.map, local }))
        return
      }
      if (!room.game || !rooms.has(room.code)) return
      if (msg.type === 'ready' && !room.running) {
        socket.ready = true
        if (room.peers.every(peer => peer.ready)) {
          room.running = true
          room.started = now
          for (const peer of room.peers) send(peer, { start: true })
          broadcast(room)
        } else send(room.peers[1 - side], { opponentReady: true })
      } else if (!applyInput(room.game, side, msg, room.running)) {
        send(socket, { rejected: true })
      }
    })
  })

  const clock = setInterval(() => {
    const now = performance.now()
    for (const room of rooms.values()) {
      if (!room.running) {
        if (now - room.created > 300000) finish(room, 'Room expired. Create a new room.')
        continue
      }
      const due = Math.floor((now - room.started) * 60 / 1000)
      // Bound catch-up work per room so other matches still get a turn.
      for (let n = 0; n < 12 && room.steps < due && room.game.winner === null; n++) {
        tick(room.game, 1 / 60, room.stream.emit)
        room.steps++
        if (room.steps % UPDATE_TICKS === 0 || room.game.winner !== null) broadcast(room)
      }
    }
  }, 1000 / 60)
  const heartbeat = setInterval(() => {
    for (const peer of sockets.clients) {
      if (!peer.alive) peer.terminate()
      else {
        peer.alive = false
        peer.ping()
      }
    }
  }, 10000)
  server.once('close', () => {
    clearInterval(clock)
    clearInterval(heartbeat)
    for (const peer of sockets.clients) peer.terminate()
    sockets.close()
  })
  // Railway sends SIGTERM on replacement. Stop admitting new players while
  // giving already running two-minute battles time to finish on this process.
  return function drain() {
    server.close()
    const playing = new Set()
    for (const room of rooms.values()) {
      if (room.running) room.peers.forEach(peer => playing.add(peer))
      else finish(room, 'Server updating. Please create a new room.')
    }
    for (const peer of sockets.clients) if (!playing.has(peer)) peer.close()
  }
}
