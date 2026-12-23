import { createLoot, inventory, updateLoot } from './loot.js'
import { factions, unitProfile } from './factions.js'
import { BEACON_DURATION, boostFor, boosts, isBoost } from './boosts.js'
import { firingPosition } from './positioning.js'
import { updateAttack } from './attack.js'
import { commander, dispatch, advanceTask, steer, canJump } from './commander.js'
import { maps, distance } from './field.js'
export { distance } from './field.js'

export const HACK_TIME = 9,
  COOLDOWN = 16,
  LIMIT = 120
const formationCenter = 17.8
const formation = [
  [22.6, -9, 0],
  [23, 0, 3],
  [22.6, 9, 1],
  [formationCenter, -4.5, 1],
  [formationCenter, 4.5, 3],
  [13.2, -9, 2],
  [12.8, -0.6, 0],
  [13.2, 9, 2],
]

function recruit(home, faction, [col, z, slot], index) {
  const profile = unitProfile(faction, slot)
  const x = home ? col : -col
  return {
    ...profile,
    home,
    team: home,
    index,
    x,
    z,
    start: { x, z },
    hp: profile.max,
    reload: (index * 0.19) % 1,
    until: 0,
    angle: (home ? 1 : -1) * 2.03,
    moving: false,
    hit: 0,
    attack: null,
  }
}

export function battle(player = 'night', opponent = player === 'redline' ? 'night' : 'redline', map = maps[0],
  { multiplayer = false, local = 0 } = {}) {
  const sides = [factions[player], factions[opponent]]
  if (!sides.every(Boolean) || player === opponent) throw new Error('Choose two different factions')
  const units = sides.flatMap((faction, home) => formation.map((p, i) => recruit(home, faction, p, i)))
  const scale = map.field.width / maps[0].field.width
  for (const u of units) {
    u.x *= scale
    u.z *= scale
    map.robots.fitToField(u)
    u.start = { x: u.x, z: u.z }
  }
  const hackers = [commander(0, map.hackers), commander(1, map.hackers)]
  for (const h of hackers) h.x *= scale
  const players = sides.map(() => ({
    mode: 'advance', focus: null, rally: null, boostBeacon: null,
    inventory: inventory(), nextHack: 0, forward: 0, turn: 0, strafe: 0,
  }))
  if (!multiplayer) players[1].nextHack = 14
  const game = {
    map,
    ...createLoot(map),
    sides,
    units,
    hackers,
    time: 0,
    multiplayer, local, players,
    get enemyHack() { return players[1].nextHack },
    set enemyHack(time) { players[1].nextHack = time },
    winner: null,
  }
  // Existing HUD and solo callers use these as the local player's state.
  for (const key of ['mode', 'focus', 'rally', 'boostBeacon', 'inventory', 'nextHack']) {
    Object.defineProperty(game, key, {
      get: () => players[local][key],
      set: value => { players[local][key] = value },
    })
  }
  return game
}

function setOrder(game, mode, target) {
  game.mode = mode
  game.focus = mode === 'focus' ? target : null
  game.rally = mode === 'rally' ? target : null
}

export function cancelOrder(game, side = game.local) {
  game.hackers[side].task = null
}

export function command(game, mode, target, side = game.local) {
  if (game.winner !== null) return false
  const player = game.players[side]
  if (mode === 'jump') {
    const hacker = game.hackers[side]
    if (!canJump(hacker, game.time)) return false
    hacker.jumpStart = game.time
    return true
  }
  if (isBoost(mode) && !player.inventory[mode]) return false
  if (mode === 'hack') return hack(game, target, side)
  if (mode === 'focus' && !game.units.includes(target)) return false
  if (mode === 'focus' || mode === 'rally' || mode === 'move' || isBoost(mode))
    return dispatch(game.hackers[side], mode, target)
  if (mode !== 'advance' && mode !== 'hold') return false
  cancelOrder(game, side)
  setOrder(player, mode)
  return true
}

export function hack(game, unit, side = game.local) {
  if (
    game.winner !== null ||
    (!game.players[side].inventory.hack && (!side || game.multiplayer)) ||
    !game.units.includes(unit) ||
    game.time < game.players[side].nextHack
  )
    return false
  return dispatch(game.hackers[side], 'hack', unit)
}

function takeControl(game, unit, side) {
  unit.team = side
  unit.attack = null
  unit.until = unit.home === side ? 0 : game.time + HACK_TIME
  unit.reload = 0
  const player = game.players[side]
  player.nextHack = game.time + (side && !game.multiplayer ? 25 : COOLDOWN)
  if (unit === player.focus) setOrder(player, 'advance')
}

function updateCommanders(game, live, dt, emit) {
  if (!game.multiplayer && !game.hackers[1].task && game.time >= game.enemyHack) {
    const target = live.filter((u) => !u.team && !u.until).sort((a, b) => b.x - a.x)[0]
    if (target) hack(game, target, 1)
  }
  for (const hacker of game.hackers) {
    if (!hacker.task) continue
    const player = game.players[hacker.team]
    const { target } = hacker.task
    const result = advanceTask(hacker, dt, game.time)
    if (!result) continue
    if (result === 'lost') {
      if (game.multiplayer) emit('lost', target, hacker.team)
      else if (!hacker.team) emit('lost', target)
    } else if (result === 'hack') {
      if (!hacker.team || game.multiplayer) player.inventory.hack--
      takeControl(game, target, hacker.team)
      emit(hacker.team ? 'intrusion' : 'hack', target)
    } else if (isBoost(result)) {
      player.inventory[result]--
      player.boostBeacon = { ...target, mode: result, team: hacker.team, until: game.time + BEACON_DURATION }
      emit(result, target, hacker.team)
    } else {
      setOrder(player, result, target)
      emit(result, target, hacker.team)
    }
  }
}

function targetFor(nav, u, live, focus, pursuing = false) {
  let enemy,
    best = Infinity
  for (const v of live) {
    if (v.team === u.team) continue
    const d = distance(u, v)
    const visible = nav.canSee(u, v)
    // Fire on a clear target before chasing one behind cover.
    if (v === focus && visible && d <= u.reach) return v
    // Avoid diverting the whole formation to chase a temporarily stolen ally.
    const flankPreference = pursuing && u.positioning === 'flank' && v.positioning === 'support' ? 4 : 0
    const priority =
      d - flankPreference + (v.until ? (pursuing ? 100 : 5) : 0) + (visible ? 0 : 3) + (visible && d <= u.reach ? 0 : 16)
    if (priority < best) {
      best = priority
      enemy = v
    }
  }
  return enemy
}

function move(u, game, enemy, dt, live) {
  const { fitToField, waypoint, canSee } = game.map.robots
  const { mode, rally: site, focus } = game.players[u.team]
  if (mode === 'hold' || !u.speed) return
  const rally = mode === 'rally' && !u.until
  let goal = rally
    ? fitToField({
        x: site.x + (u.start.x + (u.team ? -1 : 1) * formationCenter * game.map.field.width / maps[0].field.width) * 0.76,
        z: site.z + u.start.z * 0.6,
      })
    : mode === 'focus'
      ? focus
      : enemy
  let stop = rally ? 0.1 : u.reach - 0.55
  if (mode === 'advance') {
    // Plan less often than movement so a moving target does not cause indecision at cover.
    const plan = u.positionPlan
    if (!plan || plan.enemy !== enemy || plan.team !== u.team || plan.until <= game.time) {
      u.positionPlan = {
        point: firingPosition(u, enemy, live, game.map),
        enemy, team: u.team, until: game.time + 0.65,
      }
    }
    if (u.positionPlan.point === null) return
    if (u.positionPlan.point) {
      goal = u.positionPlan.point
      stop = 0.15
    }
  }
  const remaining = distance(u, goal)
  if (remaining <= stop && canSee(u, goal)) return
  const next = waypoint(u, goal)
  const d = distance(u, next)
  if (d < 1e-6) return
  const step = Math.min(next === goal ? d - stop : d, u.speed * dt)
  u.x += ((next.x - u.x) * step) / d
  u.z += ((next.z - u.z) * step) / d
  u.moving = true
  return next
}

function separate(live, fitToField) {
  for (let i = 0; i < live.length; i++) {
    const u = live[i]
    for (let j = i + 1; j < live.length; j++) {
      const v = live[j]
      const d = distance(u, v)
      const push = (2.3 + 0.52 * (u.heavy + v.heavy) - d) * 0.5
      if (push <= 0) continue
      const dx = d ? ((u.x - v.x) * push) / d : push,
        dz = d ? ((u.z - v.z) * push) / d : 0
      u.x += dx
      u.z += dz
      v.x -= dx
      v.z -= dz
    }
    fitToField(u)
  }
}

export function tick(
  game, dt, emit = () => {},
  forward = game.players[0].forward, turn = game.players[0].turn, strafe = game.players[0].strafe,
) {
  if (game.winner !== null) return
  game.time += dt
  const live = game.units.filter((u) => u.hp > 0)
  for (const u of live) {
    if (u.until && game.time >= u.until) {
      u.team = u.home
      u.attack = null
      u.until = 0
      emit('restore', u)
    }
  }
  for (const [side, player] of game.players.entries()) {
    if (player.boostBeacon?.until <= game.time) player.boostBeacon = null
    if (player.focus && (player.focus.hp <= 0 || player.focus.team === side)) setOrder(player, 'advance')
  }
  steer(game.hackers[0], forward, turn, dt, strafe)
  if (game.multiplayer) steer(game.hackers[1], game.players[1].forward, game.players[1].turn, dt, game.players[1].strafe)
  updateCommanders(game, live, dt, emit)
  updateLoot(game, emit)
  const destinations = new Map()
  for (const u of live) {
    u.moving = false
    u.hit = Math.max(0, u.hit - dt)
    u.reload -= dt
    const enemy = targetFor(game.map.robots, u, live, null, true)
    const stride = boostFor(game, u) === 'speed' ? boosts.speed.multiplier : 1
    if (enemy) destinations.set(u, move(u, game, enemy, dt * stride, live))
  }
  separate(live, game.map.robots.fitToField)
  // Check the final positions of both endpoints, including crowd displacement.
  const hits = []
  for (const u of live) {
    // Track one target during windup instead of switching between nearby units.
    const locked = u.attack?.target
    const focus = game.players[u.team].focus
    const aim = targetFor(game.map.robots, u, live, focus || (!u.attack?.struck && locked))
    if (!aim) {
      updateAttack(u, null, dt)
      continue
    }
    const firing = distance(u, aim) <= u.reach && game.map.robots.canSee(u, aim)
    const face = firing ? aim : (destinations.get(u) ?? aim)
    const angle = Math.atan2(u.x - face.x, u.z - face.z) - u.angle
    u.angle += Math.atan2(Math.sin(angle), Math.cos(angle)) * Math.min(1, dt * 9)
    const target = firing && Math.cos(angle) > 0.82 ? aim : null
    if (updateAttack(u, target, dt)) hits.push([u, target])
  }
  // Resolve volleys together so iteration order confers no first-shot advantage.
  for (const [u, v] of hits) {
    const guarded = game.players[v.team].mode === 'hold'
    const damage = u.damage * (boostFor(game, u) === 'power' ? boosts.power.multiplier : 1)
    const shield = boostFor(game, v) === 'shield' ? boosts.shield.multiplier : 1
    v.hp -= damage * shield * (guarded ? 0.74 : 1)
    v.hit = 0.15
    emit('beam', u, v)
  }
  for (const u of live) if (u.hp <= 0) emit('destroy', u)
  // A borrowed robot still belongs to its original roster until destroyed.
  const hp = [0, 1].map((side) =>
    live.reduce((sum, u) => sum + (u.home === side ? Math.max(0, u.hp) : 0), 0),
  )
  if (!hp[0] || !hp[1] || game.time >= LIMIT) {
    game.winner = Math.abs(hp[0] - hp[1]) < 0.01 ? 2 : Number(hp[1] > hp[0])
  }
}
