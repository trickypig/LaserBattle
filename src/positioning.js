import { maps, distance } from './field.js'

// Sample a firing arc on our side of the target. The wings keep opposite approach
// lanes, while screening units and ranged units occupy different depths.
export function firingPosition(unit, enemy, live, map = maps[0]) {
  const { canSee, canWalk, fitToField } = map.robots
  const flank = unit.positioning === 'flank'
  const support = unit.positioning === 'support'
  const wing = Math.sign(unit.start.z) || (unit.index % 2 ? 1 : -1)
  const homeward = unit.team ? 1 : -1
  if (flank && (unit.x - enemy.x) * homeward > unit.reach + 5) {
    return fitToField({ x: enemy.x + homeward * unit.reach, z: wing * (map.field.limitZ - 0.3) })
  }

  const currentRange = distance(unit, enemy)
  if (support && currentRange >= unit.reach * 0.82 && currentRange <= unit.reach * 0.96 && canSee(unit, enemy))
    return null // Hold this lane until the next assessment.

  const radius = unit.reach * (support ? 0.9 : flank ? 0.81 : 0.62)
  let best, bestCost = Infinity
  for (const angle of [0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4]) {
    const point = fitToField({
      x: enemy.x + homeward * radius * Math.cos(angle),
      z: enemy.z + radius * Math.sin(angle),
    })
    const range = distance(point, enemy)
    if (range > unit.reach || !canSee(point, enemy)) continue
    let cost = distance(unit, point) * 0.45 + Math.abs(range - radius)
    if (!canWalk(unit, point)) cost += 3
    if (flank) cost += Math.abs(angle - wing * 1.4) * 4
    if (support) cost += Math.abs(angle) * 2
    let screen = Infinity
    for (const ally of live) {
      if (ally.team !== unit.team || ally === unit) continue
      cost += Math.max(0, 4 - distance(point, ally))
      if (support && ally.positioning === 'front' && (point.x - ally.x) * homeward > 0)
        screen = Math.min(screen, distance(point, ally))
    }
    if (support) cost += Math.min(8, screen) * 0.45
    if (cost < bestCost) {
      bestCost = cost
      best = point
    }
  }
  // If every firing point is obstructed, let normal pursuit round the barrier.
  return best
}
