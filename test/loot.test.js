import test from 'node:test'
import assert from 'node:assert/strict'
import { battle, command, hack, tick } from '../src/battle.js'
import { updateLoot } from '../src/loot.js'
import { canWalk } from '../src/field.js'

test('a fresh match has only one chip and empty crates in walkable locations', () => {
  const game = battle()
  assert.deepEqual(game.inventory, { hack: 1, speed: 0, power: 0, shield: 0 })
  for (const crate of game.crates) assert.ok(!crate.item && canWalk(crate, crate))
  for (const type of ['speed', 'power', 'shield'])
    assert.equal(command(game, type, game.hackers[0]), false)
  game.inventory.hack = 0
  assert.equal(hack(game, game.units[8]), false)
})

test('lit crates award each loot type once and expired crates award nothing', () => {
  for (const [index, item] of ['hack', 'speed', 'power', 'shield'].entries()) {
    const g = battle()
    g.time = g.nextCrate
    const rolls = [0, index / 4, 0]
    updateLoot(g, assert.fail, () => rolls.shift())
    const crate = g.crates[0]
    assert.equal(crate.item, item)
    const before = g.inventory[item]
    const events = []
    Object.assign(g.hackers[0], { x: crate.x, z: crate.z })
    tick(g, 1 / 60, (...args) => events.push(args))
    tick(g, 1 / 60)
    assert.deepEqual(events, [['pickup', item]])
    assert.equal(g.inventory[item], before + 1)
    assert.equal(crate.item, null)
    Object.assign(crate, { item, until: g.time })
    tick(g, 1 / 60)
    assert.equal(g.inventory[item], before + 1)
  }
})

test('a capture keeps the crate out of rotation until its lid closes', () => {
  const g = battle()
  const crate = g.crates[0]
  Object.assign(g.hackers[0], { x: crate.x, z: crate.z })
  crate.item = 'shield'
  crate.until = 20
  g.nextCrate = g.time
  updateLoot(g, () => {}, () => 0)
  assert.deepEqual(crate.capture, { item: 'shield', start: 0 })
  assert.equal(crate.item, null)
  assert.equal(g.inventory.shield, 1)
  g.time = 2
  updateLoot(g, assert.fail)
  assert.equal(crate.capture, null)
})
