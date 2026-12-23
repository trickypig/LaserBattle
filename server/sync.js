import { isBoost } from '../src/boosts.js'
import { cancelOrder, command } from '../src/battle.js'

export const UPDATE_TICKS = 5

// The socket's seat is the only authority for which player may issue an order.
export function applyInput(game, side, input, running) {
  const { mode, target } = input
  if (typeof mode !== 'string') return false
  if (mode === 'jump') return running && command(game, mode, null, side)
  if (mode === 'steer') {
    // Strafe is optional so clients from before Q/E strafing still steer.
    const { forward, turn, strafe = 0 } = input
    const axis = value => [-1, 0, 1].includes(value)
    if (!running || !axis(forward) || !axis(turn) || !axis(strafe)) return false
    Object.assign(game.players[side], { forward, turn, strafe })
    return true
  }
  if (mode === 'cancel') {
    cancelOrder(game, side)
    return true
  }
  if (mode === 'focus' || mode === 'hack') {
    return Number.isInteger(target) && command(game, mode, game.units[target], side)
  }
  if (mode === 'move' || mode === 'rally' || isBoost(mode)) {
    const { width, depth } = game.map.field
    if (!Number.isFinite(target?.x) || !Number.isFinite(target?.z) ||
        Math.abs(target.x) > width / 2 || Math.abs(target.z) > depth / 2) return false
    return command(game, mode, target, side)
  }
  return (mode === 'hold' || mode === 'advance') && command(game, mode, null, side)
}

const centi = n => Math.round(n * 100)
const ticks = time => Math.round(time * 60)

// Both clients start with the same map, formation and profiles. WebSockets
// deliver in order, so unchanged rows can be omitted until the match ends.
export function createStream(game) {
  const previous = new Map()
  const actors = [...game.units, ...game.hackers]
  const id = unit => game.units.indexOf(unit)
  const target = obj => obj.type ? id(obj) : [centi(obj.x), centi(obj.z)]
  let events = []
  function emit(type, a, b) {
    if (type === 'beam') events.push([type, id(a), id(b)])
    else if (type === 'hack' || type === 'intrusion') events.push(['hack', id(a), a.team])
    else if (type === 'destroy' || type === 'restore') events.push([type, id(a)])
    else if (type === 'pickup') events.push([type, a, b])
    else events.push([type, type === 'focus' ? id(a) : null, b])
  }

  function packet() {
    const frame = { t: ticks(game.time) }
    function row(group, index, ...values) {
      const key = group + index
      const value = JSON.stringify(values)
      if (previous.get(key) === value) return
      previous.set(key, value)
      const rows = frame[group] ??= []
      rows.push([index, ...values])
    }
    actors.forEach((a, i) => {
      row('pose', i, centi(a.x), centi(a.z), Math.round(a.angle * 1000))
    })
    game.units.forEach((u, i) => {
      row('units', i, u.hp > 0 ? Math.max(1, centi(u.hp)) : 0, u.team, ticks(u.until))
      // Attack start time, never clip frames, skeleton poses or effect data.
      const attacking = u.attack && u.attack.fade === undefined
      row('attacks', i, attacking ? ticks(game.time - u.attack.age) : null)
    })
    game.players.forEach((p, i) => {
      const { task, jumpStart } = game.hackers[i]
      if (jumpStart != null) row('jumps', i, ticks(jumpStart))
      const b = p.boostBeacon
      row('orders', i, p.mode, p.focus ? id(p.focus) : p.rally && target(p.rally))
      row('tasks', i, task && [task.mode, target(task.target), task.phase,
        task.phase === 'run' ? 0 : ticks(game.time - task.elapsed)])
      row('stocks', i, p.inventory, ticks(p.nextHack))
      row('boosts', i, b && [b.mode, target(b), ticks(b.until)])
    })
    game.crates.forEach((c, i) => row('crates', i, c.item, c.capture))
    if (events.length) frame.events = events
    events = []
    if (game.winner !== null) frame.winner = game.winner
    return JSON.stringify(frame)
  }
  return { emit, packet }
}
