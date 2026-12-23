export function orderMessage(game, mode, target) {
  if (mode === 'hack' || mode === 'focus') return { mode, target: game.units.indexOf(target) }
  return { mode, target: target && { x: target.x, z: target.z } }
}

// Update objects in place. Hover, task targets and the renderer all rely on
// stable robot identities, even after a robot changes sides.
export function replica(game, emit) {
  const actors = [...game.units, ...game.hackers]
  const goals = new Map()
  const target = value => Array.isArray(value)
    ? { x: value[0] / 100, z: value[1] / 100 }
    : game.units[value]
  let remaining = 0
  function animate(dt) {
    const step = Math.min(dt, remaining)
    if (!step) return
    const weight = step / remaining
    remaining -= step
    game.time += step
    for (const [actor, to] of goals) {
      actor.x += (to.x - actor.x) * weight
      actor.z += (to.z - actor.z) * weight
      const diff = to.angle - actor.angle
      actor.angle += Math.atan2(Math.sin(diff), Math.cos(diff)) * weight
    }
    for (const u of game.units) {
      u.hit = Math.max(0, u.hit - step)
      if (u.attack) u.attack.age = Math.max(0, game.time - u.attack.start)
    }
    for (const h of game.hackers) {
      if (h.task && h.task.phase !== 'run') h.task.elapsed = Math.max(0, game.time - h.task.start)
    }
  }
  function receive(frame) {
    animate(remaining)
    remaining = Math.max(0, frame.t / 60 - game.time)
    goals.clear()
    for (const actor of actors) actor.moving = false
    for (const [i, x, z, yaw] of frame.pose ?? []) {
      const actor = actors[i]
      const to = { x: x / 100, z: z / 100, angle: yaw / 1000 }
      actor.moving = Math.hypot(actor.x - to.x, actor.z - to.z) > 0.005
      if (remaining) goals.set(actor, to)
      else Object.assign(actor, to)
    }
    for (const [i, hp, team, until] of frame.units ?? []) {
      Object.assign(game.units[i], { hp: hp / 100, team, until: until / 60 })
    }
    for (const [i, start] of frame.attacks ?? []) {
      game.units[i].attack = start === null ? null : { start: start / 60, age: 0 }
    }
    for (const [i, mode, value] of frame.orders ?? []) {
      Object.assign(game.players[i], {
        mode, focus: mode === 'focus' ? target(value) : null, rally: mode === 'rally' ? target(value) : null,
      })
    }
    for (const [i, start] of frame.jumps ?? []) game.hackers[i].jumpStart = start / 60
    for (const [i, task] of frame.tasks ?? []) {
      game.hackers[i].task = task && {
        mode: task[0], target: target(task[1]), phase: task[2], start: task[3] / 60, elapsed: 0,
      }
    }
    for (const [i, inventory, next] of frame.stocks ?? []) {
      Object.assign(game.players[i], { inventory, nextHack: next / 60 })
    }
    for (const [i, b] of frame.boosts ?? []) {
      game.players[i].boostBeacon = b && { mode: b[0], ...target(b[1]), team: i, until: b[2] / 60 }
    }
    for (const [i, item, capture] of frame.crates ?? []) Object.assign(game.crates[i], { item, capture })
    if (frame.winner !== undefined) {
      animate(remaining)
      game.winner = frame.winner
    }
    for (const [type, a, b] of frame.events ?? []) {
      if (type === 'beam') {
        game.units[b].hit = 0.15
        emit(type, game.units[a], game.units[b])
      } else if (type === 'hack') emit(b === game.local ? 'hack' : 'intrusion', game.units[a])
      else if (type === 'destroy' || type === 'restore') emit(type, game.units[a])
      else if (b === game.local) emit(type, type === 'pickup' ? a : game.units[a])
    }
  }
  return { receive, animate }
}
