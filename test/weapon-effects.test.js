import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { weaponEffects } from '../src/weapon-effects.js'
import { factions, unitProfile } from '../src/factions.js'

test('destruction throws debris, expands a shockwave and recycles simultaneous blasts', () => {
  const scene = new T.Scene()
  const effects = weaponEffects(scene)
  const origin = new T.Vector3(2, 1.5, 4)
  const tint = new T.Color('cyan')
  effects.destroy(origin, tint, 1)
  effects.destroy(new T.Vector3(-4, 2, 1), tint, 1.15)
  effects.update(0.05)
  assert.equal(effects.exploding, true)
  const [, embers, first, second] = scene.children
  const [flash, ring, debris] = first.children
  assert.ok(first.visible && second.visible && flash.visible && ring.visible)
  assert.equal(first.position.x, origin.x)
  assert.equal(second.position.x, -4)
  assert.ok(embers.count > 0)
  const start = ring.scale.x
  const matrix = new T.Matrix4()
  debris.getMatrixAt(0, matrix)
  assert.ok(matrix.elements[13] > origin.y)
  effects.update(0.15)
  assert.ok(ring.scale.x > start)
  for (let i = 0; i < 14; i++) effects.update(0.05)
  assert.ok(!flash.visible && !ring.visible && first.visible)
  assert.equal(embers.count, 0)
  effects.update(0.4)
  assert.equal(effects.exploding, false)
  assert.ok(!first.visible && !second.visible)
  effects.destroy(origin, tint, 1)
  effects.update(0)
  assert.ok(first.visible && flash.visible && ring.visible)
  assert.equal(scene.children.length, 4)
  effects.clear()
  assert.ok(!first.visible && !second.visible)
  assert.equal(embers.count, 0)
})

test('Enforcer fires from opposite rotary mounts 70 ms apart, following its heading', () => {
  const scene = new T.Scene()
  const effects = weaponEffects(scene)
  const beams = scene.children[0]
  const origin = new T.Vector3(2, 1.6, 1)
  const unit = { ...unitProfile(factions.redline, 2), angle: Math.PI / 2 }
  effects.fire(unit, origin, new T.Vector3(-4, 1, 1), new T.Color('red'))
  const matrix = new T.Matrix4()
  for (const [i, z] of [0.4, 1.6].entries()) {
    effects.update(i * 0.07)
    assert.equal(beams.count, (i + 1) * 2)
    const muzzle = new T.Vector3(0.72, 1.67, z)
    const starts = Array.from({ length: beams.count }, (_, index) => {
      beams.getMatrixAt(index, matrix)
      return new T.Vector3().setFromMatrixPosition(matrix)
    })
    assert.ok(starts.some(start => start.distanceTo(muzzle) < 0.001))
  }
})

test('every weapon renders bolts and target sparks, then clears its batches', () => {
  const scene = new T.Scene()
  const effects = weaponEffects(scene)
  const [beams, sparks] = scene.children
  const origin = new T.Vector3(-4, 1, 0), target = new T.Vector3(4, 1, 0)
  for (const faction of Object.values(factions)) {
    for (const slot of faction.roster.keys()) {
      const unit = unitProfile(faction, slot)
      effects.fire(unit, origin, target, new T.Color('cyan'))
      effects.update(1 / 60)
      assert.ok(beams.count > 0, unit.type)
      let hit = false
      for (let frame = 0; frame < 60; frame++) {
        effects.update(1 / 60)
        if (!hit && sparks.count) {
          const matrix = new T.Matrix4()
          sparks.getMatrixAt(0, matrix)
          const first = new T.Vector3().setFromMatrixPosition(matrix)
          assert.ok(first.distanceTo(target) < 1, unit.type)
          hit = true
        }
      }
      assert.ok(hit, unit.type)
      assert.equal(beams.count + sparks.count, 0)
    }
  }
})
