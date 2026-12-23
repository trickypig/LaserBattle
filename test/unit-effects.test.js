import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as T from 'three'
import { battle } from '../src/battle.js'
import { boostFor } from '../src/boosts.js'
import { decodeUnit, robot, sizes } from '../src/renderer.js'
import { unitEffects } from '../src/unit-effects.js'
import { weaponEffects } from '../src/weapon-effects.js'

test('Power scales once and resets on leaving the field or expiry', () => {
  const game = battle('redline')
  const u = game.units[0]
  const file = readFileSync(new URL('../public/units/' + u.type + '.bin', import.meta.url))
  const asset = decodeUnit(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength))
  const bot = robot(u, asset, game.sides[0])
  game.boostBeacon = { ...u.start, team: 0, mode: 'power', until: 12 }
  for (const [t, offset, factor] of [[0, 0, 1.5], [1, 0, 1.5], [2, 8, 1], [3, 0, 1.5], [12, 0, 1]]) {
    game.time = t
    u.x = u.start.x + offset
    bot.update(u, 1 / 60, t, undefined, boostFor(game, u))
    const expected = sizes[u.type] * factor
    assert.deepEqual(bot.mesh.scale.toArray(), [expected, expected, expected])
  }
})

test('shields respond to hits and streaks follow travel, fade at rest and reset on redeployment', () => {
  const scene = new T.Scene()
  const fx = unitEffects(scene)
  const [shield, trails] = scene.children
  const u = battle().units[0]
  const mesh = new T.Mesh(new T.BoxGeometry(2, 2, 4))
  mesh.geometry.computeBoundingBox()
  mesh.position.set(u.x, 1, u.z)
  u.hit = 0.15
  fx.update(u, mesh, 2, 'shield', 0)
  assert.equal(shield.visible, true)
  assert.equal(shield.material.uniforms.hit.value, 1)
  assert.ok(shield.scale.z > shield.scale.x)
  assert.ok(shield.position.equals(mesh.position))
  u.x += 0.1
  fx.update(u, mesh, 2, 'speed', 0.05)
  assert.equal(shield.visible, false)
  assert.equal(trails.visible, true)
  assert.equal(trails.rotation.y, -Math.PI / 2)
  fx.update(u, mesh, 2, 'speed', 0.5)
  assert.equal(trails.visible, false)
  fx.update(u, mesh, 2, 'shield', 1)
  fx.reset()
  assert.equal(shield.visible, false)
})

test('hack sparks recur alongside a boost and stop when control returns', () => {
  const scene = new T.Scene()
  const weapons = weaponEffects(scene)
  const fx = unitEffects(scene, weapons)
  const sparks = scene.children[1]
  const u = battle().units[0]
  u.until = 9
  for (const time of [0, 1, 8]) {
    fx.update(u, null, 3, 'power', time)
    weapons.update(1 / 60)
    assert.ok(sparks.count > 0)
    weapons.update(0.6)
    assert.equal(sparks.count, 0)
  }
  u.until = 0
  fx.update(u, null, 3, 'power', 8.5)
  weapons.update(1 / 60)
  assert.equal(sparks.count, 0)
})
