import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { gameHacker } from './game-hacker.js'
import { battle, command, cancelOrder, hack, tick } from '../src/battle.js'
import { canWalk, canSee, distance } from '../src/field.js'
import { commanderView } from '../src/commander-view.js'
import { clickOrder, durations, jumping, RUN_SPEED } from '../src/commander.js'

const dt = 1 / 60
function fixture() {
  const g = battle()
  g.enemyHack = Infinity
  const h = g.hackers[0],
    target = g.units[8]
  g.units = [g.units[0], target]
  Object.assign(target, { x: 12, z: 0, speed: 0, reload: Infinity })
  command(g, 'hold')
  return { g, h, target }
}

test('manual steering backs up without turning, rotates in place, and respects cover', () => {
  const { g, h, target } = fixture()
  const start = { ...h }
  hack(g, target)
  tick(g, dt, undefined, 1, 0)
  assert.equal(h.task, null)
  assert.equal(g.mode, 'hold')
  assert.ok(h.x > start.x)
  tick(g, dt, undefined, -1, 0)
  assert.ok(distance(h, start) < 1e-8)
  assert.equal(h.angle, start.angle)
  tick(g, dt, undefined, 0, 1)
  assert.ok(h.angle > start.angle)
  assert.ok(distance(h, start) < 1e-8)
  tick(g, dt, undefined, 0, -1)
  for (let i = 0; i < 180; i++) tick(g, dt, undefined, 1, 0)
  assert.ok(h.x < -6 && h.x > start.x)
  assert.ok(canWalk(start, h))
  assert.equal(h.moving, false)
})

test('Q/E strafing sidesteps without turning and keeps diagonal speed', () => {
  const { g, h } = fixture()
  const start = { ...h }
  // The left Hacker faces +X, so its right-hand side is +Z.
  tick(g, dt, undefined, 0, 0, 1)
  assert.equal(h.task, null)
  assert.equal(h.angle, start.angle)
  assert.ok(Math.abs(h.x - start.x) < 1e-8)
  assert.ok(Math.abs(h.z - start.z - RUN_SPEED * dt) < 1e-8)
  assert.equal(h.moving, true)
  tick(g, dt, undefined, 0, 0, -1)
  assert.ok(distance(h, start) < 1e-8)
  tick(g, dt, undefined, 1, 0, 1)
  assert.ok(Math.abs(distance(h, start) - RUN_SPEED * dt) < 1e-8)
  assert.ok(h.x > start.x && h.z > start.z)
})

test('jump keeps steering, prevents double jumps and resumes running on landing', async () => {
  const { g, h } = fixture()
  const view = commanderView(await gameHacker(), 0, g.sides.map(s => new T.Color(s.color)), {})
  const start = { ...h }
  view.update(g, 0)
  assert.ok(command(g, 'jump'))
  for (let i = 1; i <= 55; i++) {
    tick(g, dt, undefined, 1, 0)
    view.update(g, dt)
    if (i === 28) {
      assert.equal(command(g, 'jump'), false)
      assert.ok(view.labelHeight() > 2)
    }
  }
  assert.ok(Math.abs(distance(h, start) - durations.jump * RUN_SPEED) < 1e-6)
  assert.equal(jumping(h, g.time), false)
  assert.equal(view.labelHeight(), 1.5)
  assert.ok(command(g, 'jump'))
})

test('a jump preserves an approach and the Hacker waits to deploy until landing', () => {
  const { g, h } = fixture()
  command(g, 'rally', { x: h.x + 1, z: h.z })
  assert.ok(command(g, 'jump'))
  for (let i = 0; i < 54; i++) tick(g, dt)
  assert.equal(h.task.phase, 'run')
  tick(g, dt)
  assert.equal(h.task.phase, 'deploy')
  assert.equal(command(g, 'jump'), false)
})

test('only unoccupied ground sends the Hacker on a free move', () => {
  const { g, target } = fixture()
  assert.equal(clickOrder(null, null), 'move')
  assert.equal(clickOrder(null, g.units[0]), null)
  assert.equal(clickOrder(null, target), 'focus')
  assert.equal(clickOrder('rally', null), 'rally')
  assert.equal(clickOrder('hack', target), 'hack')
  assert.equal(clickOrder('hack', null), null)
  assert.equal(clickOrder('focus', null), null)
})

test('moving the Hacker routes around cover and leaves the active rally in place', () => {
  const { g, h } = fixture()
  command(g, 'rally', { x: h.x, z: h.z })
  for (let i = 0; i < 120; i++) tick(g, dt)
  const rally = g.rally
  assert.ok(rally)
  const dest = { x: 14, z: 0 }
  command(g, 'move', dest)
  for (let i = 0; i < 600 && h.task; i++) {
    const from = { x: h.x, z: h.z }
    tick(g, dt)
    assert.ok(canWalk(from, h))
    assert.ok(distance(from, h) <= RUN_SPEED * dt + 1e-6)
    assert.equal(g.mode, 'rally')
    assert.equal(g.rally, rally)
  }
  assert.equal(h.task, null)
  assert.ok(distance(h, dest) < 1e-6)
})

test('a new destination replaces a pending hack without spending its cooldown', () => {
  const { g, h, target } = fixture()
  hack(g, target)
  tick(g, dt)
  command(g, 'move', { x: -6, z: 0 })
  const destination = h.task.target
  assert.ok(canWalk(destination, destination))
  for (let i = 0; i < 300 && h.task; i++) tick(g, dt)
  assert.ok(distance(h, destination) < 1e-6)
  assert.equal(g.mode, 'hold')
  assert.equal(g.nextHack, 0)
  assert.equal(target.team, 1)
})

test('hackers never enter robot combat, even in the middle of a beam', () => {
  const { g, h, target } = fixture()
  assert.equal(hack(g, g.hackers[1]), false)
  assert.equal(command(g, 'focus', g.hackers[1]), false)
  Object.assign(h, { x: 0, z: 0 })
  Object.assign(g.units[0], { x: -2, z: 0, angle: -Math.PI / 2 })
  Object.assign(target, { x: 2, z: 0 })
  let hits = 0
  for (let i = 0; i < 120; i++)
    tick(g, dt, (event, u, v) => {
      if (event === 'beam') {
        assert.equal(v, target)
        hits++
      }
    })
  assert.ok(hits)
  assert.equal(h.x, 0)
  assert.equal(h.hp, undefined)
  assert.equal(g.winner, null)
})

test('Hacker follows a moving target around cover, then plants at contact', () => {
  const { g, h, target } = fixture()
  hack(g, target)
  let planting = 0
  for (let i = 0; i < 700 && h.task; i++) {
    const prev = { x: h.x, z: h.z }
    target.z = Math.sin(i / 90) * 2
    tick(g, dt)
    assert.ok(canWalk(prev, h))
    assert.ok(distance(prev, h) <= RUN_SPEED * dt + 1e-6)
    if (h.task) {
      assert.equal(g.nextHack, 0)
      assert.equal(target.team, 1)
    }
    if (h.task?.phase === 'plant' || !h.task) {
      assert.ok(canSee(h, target))
      assert.ok(distance(h, target) <= 1.35001)
      planting++
    }
  }
  assert.equal(planting, Math.round(durations.plant / dt))
  assert.equal(target.team, 0)
  assert.equal(g.mode, 'hold')
})

test('cancel, replacement and target loss never complete an obsolete order or spend cooldown', () => {
  const { g, h, target } = fixture()
  command(g, 'rally', { x: 10, z: 4 })
  tick(g, dt)
  command(g, 'focus', target)
  tick(g, dt)
  assert.equal(h.task.mode, 'focus')
  cancelOrder(g)
  assert.equal(h.task, null)
  assert.equal(g.mode, 'hold')
  Object.assign(h, { x: 11, z: 0 })
  hack(g, target)
  tick(g, dt)
  assert.equal(h.task.phase, 'plant')
  command(g, 'advance')
  assert.equal(h.task, null)
  hack(g, target)
  tick(g, dt)
  target.hp = 0
  tick(g, dt)
  assert.equal(h.task, null)
  assert.equal(g.nextHack, 0)
  assert.equal(g.focus, null)
  assert.equal(g.rally, null)
})

test('the real hacker rig deploys the dish, throws a tracking beacon and plants a device', async () => {
  const asset = await gameHacker()
  const { g, h, target } = fixture()
  const teams = g.sides.map((side) => new T.Color(side.color))
  const view = commanderView(asset, 0, teams, { bastion: 3.6 })
  const enemy = commanderView(asset, 1, teams, { bastion: 3.6 })
  view.setSkin('crimson')
  const fabric = actor => actor.group.getObjectByProperty('isSkinnedMesh', true).material.uniforms.albedo.value
  assert.equal(fabric(view), asset.outfitTextures.crimson)
  assert.notEqual(fabric(enemy), fabric(view))
  const root = view.group
  const dish = root.getObjectByName('prop_dish instance')
  const devices = root.children.filter((o) => o.name === 'prop_device instance')
  const phases = new Set()
  function finish(check) {
    for (let i = 0; i < 720 && h.task; i++) {
      tick(g, dt)
      view.update(g, dt)
      if (!h.task) break
      phases.add(h.task.phase)
      check(h.task.phase)
    }
    assert.equal(h.task, null)
  }
  enemy.update(g, dt)
  command(g, 'rally', { x: -5, z: 5 })
  finish(() => {
    assert.equal(g.mode, 'hold')
    assert.equal(dish.visible, false)
  })
  assert.ok(distance(h, g.rally) <= 0.601)
  assert.equal(dish.visible, true)
  assert.equal(root.getObjectByName('carried_dish').visible, false)
  assert.equal(distance(dish.position, g.rally), 0)
  command(g, 'focus', target)
  let peak = 0
  finish((phase) => {
    assert.equal(g.mode, 'rally')
    assert.equal(g.focus, null)
    if (phase === 'throw') assert.ok(distance(h, target) <= 5.001 && canSee(h, target))
    if (phase === 'flight') {
      const puck = devices.find((d) => d.visible)
      peak = Math.max(peak, puck.position.y)
      target.z += 0.02
    }
  })
  assert.ok(peak > 3.8)
  assert.equal(g.focus, target)
  assert.equal(dish.visible, false)
  assert.equal(distance(devices.find((d) => d.visible).position, target), 0)
  hack(g, target)
  finish(() => assert.equal(target.team, 1))
  assert.equal(g.focus, null)
  assert.equal(target.team, 0)
  assert.equal(devices.filter((d) => d.visible).length, 1)
  assert.deepEqual([...phases], ['run', 'deploy', 'throw', 'flight', 'plant'])
  root.updateMatrixWorld(true)
  root.traverse((o) => assert.ok(o.matrixWorld.elements.every(Number.isFinite), o.name))
})
