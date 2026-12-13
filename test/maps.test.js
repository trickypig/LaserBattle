import test from 'node:test'
import assert from 'node:assert/strict'
import { maps, distance } from '../src/field.js'
import { battle, command, tick } from '../src/battle.js'

const district = maps[1]
test('both alley blocks allow the Hacker and force robots to route around the towers', () => {
  for (const z of [-9, 9]) {
    const from = { x: 0, z: z - 5.5 }
    const to = { x: 0, z: z + 5.5 }
    assert.equal(district.hackers.waypoint(from, to), to)
    assert.equal(district.robots.canWalk(from, to), false)
    let p = from
    for (let i = 0; i < 12 && p !== to; i++) {
      const next = district.robots.waypoint(p, to)
      assert.notEqual(next, p)
      assert.ok(district.robots.canWalk(p, next))
      p = next
    }
    assert.equal(p, to)
    assert.ok(district.robots.canSee(from, to))
  }
})

test('Hacker can enter the alley on an order and back out manually during a district battle', () => {
  const game = battle('night', 'redline', district)
  assert.ok(game.units.every(u => district.robots.canWalk(u, u)))
  assert.ok(game.crates.every(c => district.hackers.canWalk(c, c)))
  const h = game.hackers[0]
  Object.assign(h, { x: 0, z: 3.5 })
  const target = { x: 0, z: 9 }
  command(game, 'move', target)
  for (let i = 0; i < 80; i++) tick(game, 1 / 60)
  assert.ok(distance(h, target) < 0.01)
  for (let i = 0; i < 55; i++) tick(game, 1 / 60, undefined, -1)
  assert.ok(h.z < 4)
  for (let i = 0; i < 7201 && game.winner === null; i++) {
    tick(game, 1 / 60)
    for (const u of game.units) assert.ok(district.robots.canWalk(u, u))
  }
  assert.notEqual(game.winner, null)
})

test('Lantern Grid has four robot streets and reachable loot in its service passages', () => {
  const grid = maps.find(map => map.name === 'Lantern Grid')
  const game = battle('feral', 'night', grid)
  for (const z of [-20, -7, 7, 20])
    assert.ok(grid.robots.canWalk({ x: -35, z }, { x: 35, z }))
  assert.ok(!grid.robots.canSee({ x: 0, z: -7 }, { x: 0, z: 7 }))
  assert.ok(grid.hackers.canWalk({ x: -35, z: 0 }, { x: 35, z: 0 }))
  assert.ok(!grid.robots.canWalk({ x: -35, z: 0 }, { x: 35, z: 0 }))
  assert.ok(game.units.every(u => grid.robots.canWalk(u, u)))
  for (const h of game.hackers) {
    for (const crate of game.crates) {
      let p = h
      for (let i = 0; i < 24 && p !== crate; i++) {
        const next = grid.hackers.waypoint(p, crate)
        assert.notEqual(next, p)
        assert.ok(grid.hackers.canWalk(p, next))
        p = next
      }
      assert.equal(p, crate)
    }
  }
})
