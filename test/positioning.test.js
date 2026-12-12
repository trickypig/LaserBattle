import assert from 'node:assert/strict'
import test from 'node:test'
import { battle, tick } from '../src/battle.js'
import { canSee, distance } from '../src/field.js'
import { firingPosition } from '../src/positioning.js'

test('a rushed sniper seeks a clear shot behind its frontline while a bruiser closes', () => {
  const { units } = battle('redline', 'feral')
  const sniper = units.find(u => u.type === 'reaper')
  const bruiser = units.find(u => u.type === 'cyclops')
  const enemy = units[8]
  Object.assign(sniper, { x: -2, z: 6 })
  Object.assign(bruiser, { x: -3, z: 6 })
  Object.assign(enemy, { x: 2, z: 6 })
  const live = [sniper, bruiser, enemy]
  const back = firingPosition(sniper, enemy, live)
  const front = firingPosition(bruiser, enemy, live)
  assert.ok(back.x < bruiser.x && distance(back, enemy) > distance(sniper, enemy))
  assert.ok(canSee(back, enemy) && distance(back, enemy) <= sniper.reach)
  assert.ok(distance(front, enemy) < distance(bruiser, enemy))
})

test('raptors approach on opposite wings and pursue a nearby backline target', () => {
  const g = battle('feral', 'redline')
  const hunters = g.units.filter(u => u.type === 'raptor')
  const guard = g.units.find(u => u.team && u.type === 'cyclops')
  const sniper = g.units.find(u => u.team && u.type === 'reaper')
  Object.assign(guard, { x: 10, z: 6 })
  Object.assign(sniper, { x: 12, z: 6 })
  for (const u of hunters) Object.assign(u, { x: -13, z: 6 })
  g.units = [...hunters, guard, sniper]
  tick(g, 1 / 60)
  for (const u of hunters) {
    assert.equal(u.positionPlan.enemy, sniper)
    assert.ok(u.positionPlan.point.z * Math.sign(u.start.z) > 10)
  }
})
