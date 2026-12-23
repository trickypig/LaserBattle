import test from 'node:test'
import assert from 'node:assert/strict'
import { once, on } from 'node:events'
import { WebSocket } from 'ws'
import { battle, command, tick } from '../src/battle.js'
import { boostFor } from '../src/boosts.js'
import { clickOrder } from '../src/commander.js'
import { maps } from '../src/field.js'
import { replica, orderMessage } from '../src/multiplayer.js'
import { createGameServer } from '../server/http.js'
import { applyInput, createStream, UPDATE_TICKS } from '../server/sync.js'

const match = (local = 0) => battle('night', 'feral', maps[0], { multiplayer: true, local })

test('the right seat has independent orders, steering, loot, boosts and hack cooldown', () => {
  const g = match()
  const h = g.hackers[1]
  const p = g.players[1]
  assert.equal(clickOrder(null, g.units[0], 1), 'focus')
  assert.equal(clickOrder('hack', g.units[8], 1), null)
  for (const side of [0, 1]) command(g, 'hold', null, side)
  const advance = seconds => {
    for (let i = 0; i < seconds * 60; i++) tick(g, 1 / 60)
  }
  Object.assign(g.crates[0], { x: h.x, z: h.z, item: 'speed', until: 10 })
  advance(0.1)
  assert.equal(p.inventory.speed, 1)
  assert.equal(g.inventory.speed, 0)
  assert.ok(command(g, 'speed', h, 1))
  advance(2)
  assert.equal(p.inventory.speed, 0)
  assert.equal(boostFor(g, h), 'speed')
  assert.equal(g.boostBeacon, null)
  assert.ok(applyInput(g, 1, { mode: 'steer', forward: 1, turn: 0 }, true))
  advance(0.2)
  assert.ok(h.x < 19)
  assert.equal(g.hackers[0].x, -19)
  assert.ok(applyInput(g, 1, { mode: 'steer', forward: 0, turn: 0, strafe: -1 }, true))
  assert.equal(g.players[1].strafe, -1)
  assert.equal(applyInput(g, 1, { mode: 'steer', forward: 0, turn: 0, strafe: 2 }, true), false)
  applyInput(g, 1, { mode: 'steer', forward: 0, turn: 0 }, true)
  assert.equal(g.players[1].strafe, 0)
  const u = g.units[0]
  Object.assign(h, { x: u.x, z: u.z })
  assert.ok(command(g, 'focus', u, 1))
  advance(1)
  assert.equal(p.focus, u)
  assert.equal(g.mode, 'hold')
  assert.ok(command(g, 'hack', u, 1))
  advance(1.2)
  assert.equal(u.team, 1)
  assert.equal(p.focus, null)
  assert.equal(p.inventory.hack, 0)
  assert.equal(g.inventory.hack, 1)
  assert.ok(p.nextHack - g.time > 15)
  assert.equal(g.nextHack, 0)
  command(g, 'hold', null, 1)
  advance(20)
  assert.equal(u.team, 0)
  assert.equal(h.task, null)
  assert.equal(p.boostBeacon, null)
})

test('a jump is seat-specific and sent once for both clients to animate', () => {
  const g = match()
  const stream = createStream(g)
  const input = { mode: 'jump', side: 0 }
  assert.equal(applyInput(g, 1, input, false), false)
  assert.ok(applyInput(g, 1, input, true))
  assert.equal(applyInput(g, 1, input, true), false)
  const frame = JSON.parse(stream.packet())
  assert.deepEqual(frame.jumps, [[1, 0]])
  assert.equal(JSON.parse(stream.packet()).jumps, undefined)
  for (const local of [0, 1]) {
    const client = match(local)
    replica(client, () => {}).receive(frame)
    assert.equal(client.hackers[0].jumpStart, null)
    assert.equal(client.hackers[1].jumpStart, 0)
  }
})

test('the server accepts only valid commands for the assigned side', () => {
  const g = match()
  for (const input of [
    { mode: 'move', target: { x: Infinity, z: 1 } },
    { mode: 'rally', target: { x: 0, z: 300 } },
    { mode: 'focus', target: 8 }, { mode: 'hack', target: -1 },
    { mode: 'steer', forward: 9, turn: 0 }, { mode: 'power', target: { x: 0, z: 0 } },
    { mode: { toString: null } }, { mode: 'winner', winner: 1 },
  ]) assert.equal(applyInput(g, 1, input, true), false)
  assert.equal(g.winner, null)
  assert.equal(g.hackers[1].task, null)
  const order = orderMessage(g, 'hack', g.units[0])
  assert.deepEqual(order, { mode: 'hack', target: 0 })
  assert.ok(applyInput(g, 1, { ...order, side: 0 }, true))
  assert.equal(g.hackers[1].task.target, g.units[0])
  assert.equal(g.hackers[0].task, null)
  assert.ok(applyInput(g, 1, { mode: 'cancel' }, true))
  assert.equal(g.hackers[1].task, null)
})

test('sparse updates reproduce a complete match on both clients without transmitting assets', () => {
  const g = match()
  const stream = createStream(g)
  const clients = [match(), match(1)]
  const events = [[], []]
  const views = clients.map((c, side) => replica(c, type => events[side].push(type)))
  command(g, 'hack', g.units[6], 1)
  let bytes = 0
  function sync() {
    const packet = stream.packet()
    bytes += packet.length
    assert.doesNotMatch(packet, /navigation|roster|texture|strides|skeleton|material|frames|positionPlan/)
    for (const view of views) {
      view.receive(JSON.parse(packet))
      view.animate(1)
    }
  }
  sync()
  assert.deepEqual(JSON.parse(stream.packet()), { t: 0 })
  assert.equal(clients[1].hackers[1].task.target, clients[1].units[6])
  for (let n = 1; n <= 7210 && g.winner === null; n++) {
    tick(g, 1 / 60, stream.emit)
    if (n % UPDATE_TICKS === 0 || g.winner !== null) sync()
  }
  assert.notEqual(g.winner, null)
  assert.ok(bytes / g.time < 5000)
  assert.ok(events[0].includes('intrusion'))
  assert.ok(events[1].includes('hack'))
  for (const c of clients) {
    assert.equal(c.winner, g.winner)
    assert.ok(Math.abs(c.time - g.time) < 1e-6)
    for (const [i, u] of g.units.entries()) {
      const copy = c.units[i]
      assert.equal(copy.team, u.team)
      assert.ok(Math.abs(copy.hp - Math.max(0, u.hp)) < 0.006)
      assert.ok(Math.abs(copy.x - u.x) < 0.006 && Math.abs(copy.z - u.z) < 0.006)
    }
  }
})

test('match-only service exposes health and restricts WebSocket origins', { timeout: 5000 }, async t => {
  const { server } = createGameServer()
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  t.after(() => server.close())
  const address = '127.0.0.1:' + server.address().port
  const health = await fetch('http://' + address + '/health')
  assert.equal(health.status, 200)
  assert.equal(await health.text(), 'ok\n')
  assert.equal((await fetch('http://' + address + '/')).status, 404)
  for (const origin of [
    undefined, 'http://laser.trickypig.com', 'https://laser.trickypig.com.example.org',
    'https://trickypig.com', 'https://www.trickypig.com',
  ]) {
    const ws = new WebSocket('ws://' + address + '/match', { origin })
    const [error] = await once(ws, 'error')
    assert.match(error.message, /403/)
  }
})

test('two sockets share a room, wait for readiness and continue through server drain', { timeout: 5000 }, async t => {
  const { server, drain } = createGameServer()
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  t.after(() => { if (server.listening) server.close() })
  async function connect(request) {
    const origin = 'https://laser.trickypig.com'
    const ws = new WebSocket('ws://127.0.0.1:' + server.address().port + '/match', { origin })
    t.after(() => ws.terminate())
    const messages = on(ws, 'message')
    await once(ws, 'open')
    const send = value => ws.send(JSON.stringify(value))
    send(request)
    return { send, close: () => ws.close(), next: async () => JSON.parse((await messages.next()).value[0]) }
  }
  const host = await connect({ type: 'host', team: 'night', map: 2 })
  const { code } = await host.next()
  assert.match(code, /^[A-Z2-9]{6}$/)
  const join = team => connect({ type: 'join', team, code })
  const duplicate = await join('night')
  assert.match((await duplicate.next()).error, /taken/)
  const missing = await connect({ type: 'join', code: 'ZZZZZZ' })
  assert.match((await missing.next()).error, /not found/)
  // Guests look the room up first, then choose from the remaining teams.
  const careless = await connect({ type: 'join', code })
  assert.deepEqual(await careless.next(), { taken: 'night', map: 2 })
  careless.send({ type: 'join', code, team: 'night' })
  assert.match((await careless.next()).error, /taken/)
  const rival = await connect({ type: 'join', code })
  assert.deepEqual(await rival.next(), { taken: 'night', map: 2 })
  const guest = await connect({ type: 'join', code })
  assert.deepEqual(await guest.next(), { taken: 'night', map: 2 })
  guest.send({ type: 'join', code, team: 'feral' })
  assert.match((await rival.next()).error, /full/)
  assert.deepEqual(await host.next(), { teams: ['night', 'feral'], map: 2, local: 0 })
  assert.equal((await guest.next()).local, 1)
  const third = await join('redline')
  assert.match((await third.next()).error, /full/)
  guest.send({ mode: 'hold', side: 0 })
  guest.send({ type: 'ready' })
  assert.deepEqual(await host.next(), { opponentReady: true })
  host.send({ type: 'ready' })
  assert.deepEqual(await host.next(), { start: true })
  assert.deepEqual(await guest.next(), { start: true })
  const first = await host.next()
  assert.deepEqual(first, await guest.next())
  assert.deepEqual(first.orders, [[0, 'advance', null], [1, 'hold', null]])
  const waiting = await connect({ type: 'host', team: 'redline', map: 1 })
  assert.ok((await waiting.next()).code)
  drain()
  assert.equal(server.listening, false)
  assert.match((await waiting.next()).error, /updating/)
  const next = await host.next()
  assert.deepEqual(next, await guest.next())
  assert.equal(next.t, UPDATE_TICKS)
  guest.close()
  while (!(await host.next()).forfeit) { /* drain in-flight frames */ }
  assert.equal((await host.next()).winner, 0)
})

test('a guest choosing a team hears when the host leaves', { timeout: 5000 }, async t => {
  const { server } = createGameServer()
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  t.after(() => server.close())
  async function connect(request) {
    const ws = new WebSocket('ws://127.0.0.1:' + server.address().port + '/match', { origin: 'https://laser.trickypig.com' })
    t.after(() => ws.terminate())
    const messages = on(ws, 'message')
    await once(ws, 'open')
    ws.send(JSON.stringify(request))
    return { close: () => ws.close(), next: async () => JSON.parse((await messages.next()).value[0]) }
  }
  const host = await connect({ type: 'host', team: 'redline', map: 0 })
  const { code } = await host.next()
  const guest = await connect({ type: 'join', code })
  assert.deepEqual(await guest.next(), { taken: 'redline', map: 0 })
  host.close()
  assert.match((await guest.next()).error, /left/)
})
