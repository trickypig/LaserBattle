import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { weaponEffects } from '../src/weapon-effects.js'
import { factions, unitProfile } from '../src/factions.js'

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
