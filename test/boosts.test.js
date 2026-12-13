import test from 'node:test'
import assert from 'node:assert/strict'
import { battle, command, cancelOrder, tick } from '../src/battle.js'
import { clickOrder } from '../src/commander.js'
import { boostFor, BEACON_DURATION, BEACON_RADIUS } from '../src/boosts.js'

const dt = 1 / 60
function advance(g, seconds) {
  for (let i = 0; i < seconds * 60; i++) tick(g, dt)
}

test('boost dishes deploy, replace, cancel and expire independently of army orders', () => {
  const g = battle()
  Object.assign(g.inventory, { power: 1, shield: 1, speed: 1 })
  command(g, 'hold')
  const site = { x: -18, z: 1 }
  assert.equal(clickOrder('power', g.units[8]), 'power')
  command(g, 'power', site)
  assert.equal(g.boostBeacon, null)
  advance(g, 2)
  const first = g.boostBeacon
  assert.equal(first.mode, 'power')
  command(g, 'shield', site)
  advance(g, 0.5)
  cancelOrder(g)
  assert.equal(g.boostBeacon, first)
  assert.equal(g.inventory.shield, 1)
  assert.equal(g.inventory.power, 0)
  command(g, 'speed', site)
  advance(g, 2)
  assert.equal(g.boostBeacon.mode, 'speed')
  assert.equal(g.mode, 'hold')
  advance(g, BEACON_DURATION)
  assert.equal(g.boostBeacon, null)
})

test('boost eligibility follows current control and the exact ring boundary', () => {
  const g = battle()
  g.boostBeacon = { x: 0, z: 0, mode: 'speed', team: 0, until: 12 }
  const u = { home: 1, team: 0, x: BEACON_RADIUS, z: 0 }
  assert.equal(boostFor(g, u), 'speed')
  u.team = 1
  assert.equal(boostFor(g, u), null)
  u.team = 0
  u.z = 0.01
  assert.equal(boostFor(g, u), null)
})

test('speed increases travel distance while power and shield modify actual hits', () => {
  function duel(mode) {
    const g = battle()
    const [a, b] = [g.units[0], g.units[8]]
    Object.assign(a, { x: -1, z: 6, angle: -Math.PI / 2, reload: 0 })
    Object.assign(b, { x: 3, z: 6, angle: Math.PI / 2, reload: 0, speed: 0 })
    g.units = [a, b]
    if (mode) g.boostBeacon = { x: -1, z: 6, team: 0, mode, until: 12 }
    return { g, a, b }
  }
  const travel = mode => {
    const { g, a } = duel(mode)
    tick(g, dt)
    return Math.hypot(a.x + 1, a.z - 6)
  }
  assert.ok(travel(null) > 0)
  assert.ok(Math.abs(travel('speed') / travel(null) - 1.4) < 1e-6)
  for (const mode of ['power', 'shield']) {
    const { g, a, b } = duel(mode)
    command(g, 'hold')
    advance(g, 1)
    assert.ok(Math.abs(b.max - b.hp - a.damage * (mode === 'power' ? 1.3 : 1)) < 1e-6)
    assert.ok(Math.abs(a.max - a.hp - b.damage * 0.74 * (mode === 'shield' ? 0.7 : 1)) < 1e-6)
  }
})
