import { isBoost } from './boosts.js'
import { maps, distance } from './field.js'

// Kept outside the robot lists: a commander navigates cover but cannot be
// selected as a target, push a unit, absorb damage or count toward victory.
export function commander(team, navigation = maps[0].hackers) {
  return { team, navigation, x: team ? 19 : -19, z: 0, angle: team ? Math.PI / 2 : -Math.PI / 2,
    task: null, jumpStart: null }
}

export const RUN_SPEED = 6.5
// The authored Hacker faces local -Z. Positive yaw turns that heading left.
// Positive strafe sidesteps to the Hacker's right without changing heading.
export function steer(hacker, forward, turn, dt, strafe = 0) {
  hacker.moving = false
  if (!forward && !turn && !strafe) return
  hacker.task = null
  hacker.angle += turn * Math.PI * 0.8 * dt
  if (!forward && !strafe) return
  // Keep diagonal movement at running speed rather than adding both axes.
  const step = RUN_SPEED * dt / Math.hypot(forward, strafe)
  const sin = Math.sin(hacker.angle), cos = Math.cos(hacker.angle)
  const next = hacker.navigation.fitToField({
    x: hacker.x + (-sin * forward + cos * strafe) * step,
    z: hacker.z + (-cos * forward - sin * strafe) * step,
  })
  hacker.moving = distance(hacker, next) > 1e-6
  hacker.x = next.x
  hacker.z = next.z
}

export const durations = { deploy: 40 / 24, plant: 26 / 24, throw: 0.4, flight: 0.45, jump: 22 / 24 }
export const jumping = (h, time) => h.jumpStart != null && time - h.jumpStart < durations.jump - 1e-8

export const canJump = (h, time) => !jumping(h, time) && (!h.task || h.task.phase === 'run')

const actions = {
  move: { range: 0 },
  rally: { range: 0.6, phase: 'deploy' },
  focus: { range: 5, phase: 'throw' },
  hack: { range: 1.35, phase: 'plant' },
}

export function clickOrder(pending, unit, side = 0) {
  if (pending === 'rally' || isBoost(pending)) return pending
  if (unit) return unit.team !== side ? pending || 'focus' : null
  return pending ? null : 'move'
}

const groundOrder = (mode) => mode === 'move' || mode === 'rally' || isBoost(mode)

export function dispatch(hacker, mode, target) {
  if (groundOrder(mode)) target = hacker.navigation.fitToField({ x: target.x, z: target.z })
  else if (!target || target.hp <= 0 || target.team === hacker.team) return false
  if (hacker.task?.mode === mode && hacker.task.target === target) return true
  hacker.task = { mode, target, phase: 'run', elapsed: 0 }
  return true
}

function transition(task, phase) {
  task.phase = phase
  task.elapsed = 0
}

// A moving robot can round a corner during an approach. Replan each step,
// and keep contact during the plant without snapping to the target.
export function advanceTask(hacker, dt, time) {
  const task = hacker.task
  const { mode, target } = task
  const { range, phase } = isBoost(mode) ? actions.rally : actions[mode]
  if (!groundOrder(mode) && (target.hp <= 0 || target.team === hacker.team)) {
    hacker.task = null
    return 'lost'
  }
  if (task.phase !== 'flight') {
    const dest = hacker.navigation.waypoint(hacker, target)
    const d = distance(hacker, dest)
    const direct = dest === target
    if (d > 0) {
      hacker.angle = Math.atan2(hacker.x - dest.x, hacker.z - dest.z)
      const step = Math.min(RUN_SPEED * dt, direct ? Math.max(0, d - range) : d)
      hacker.x += ((dest.x - hacker.x) * step) / d
      hacker.z += ((dest.z - hacker.z) * step) / d
    }
    if (!direct || distance(hacker, target) > range + 1e-6) {
      transition(task, 'run')
      return
    }
    // Repositioning ends here, without sending a new order to the robots.
    if (mode === 'move') {
      hacker.task = null
      return
    }
    if (task.phase === 'run') {
      // Keep the destination while airborne. Plant, deploy or throw after landing.
      if (jumping(hacker, time)) return
      transition(task, phase)
    }
  } else if (!hacker.navigation.canSee(hacker, target)) {
    // A homing beacon cannot pass through cover. Find another throwing lane.
    transition(task, 'run')
    return
  }
  task.elapsed += dt
  if (task.elapsed + 1e-8 < durations[task.phase]) return
  if (task.phase === 'throw') {
    transition(task, 'flight')
    return
  }
  hacker.task = null
  return mode
}
