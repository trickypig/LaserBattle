import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as T from 'three'
import { factions, unitProfile } from '../src/factions.js'
import { battle } from '../src/battle.js'
import { actions, framePreview, previewPose } from '../src/preview.js'
import { decodeUnit, robot } from '../src/renderer.js'

test('the automatic preview cycles and each manual clip loops independently', () => {
  const unit = unitProfile(factions.feral, 0)
  const motion = (t) => previewPose(unit, 'auto', t).motion
  assert.deepEqual([0, 2, 5, 7].map(motion), ['idle', 'move', 'attack', 'idle'])
  for (const mode of ['idle', 'move', 'attack']) {
    for (const t of [0, 2.5, 5.8, 7.1]) assert.equal(previewPose(unit, mode, t).motion, mode)
  }
  assert.equal(previewPose(unit, 'idle', 0.25).phase, 0)
  assert.ok(previewPose(unit, 'move', 0.25).phase > 0)
  assert.equal(previewPose(unit, 'move', 0.25).attack, null)
})

test('manual attack previews repeat on the combat clock', () => {
  for (const faction of Object.values(factions)) {
    faction.roster.forEach((type, slot) => {
      const unit = unitProfile(faction, slot)
      for (const start of [0, unit.interval, 2 * unit.interval]) {
        const pose = previewPose(unit, 'attack', start + unit.windup)
        assert.ok(Math.abs(pose.attack.age - unit.windup) < 1e-8, type)
        assert.equal(previewPose(unit, 'attack', start + unit.interval - 0.05).attack, null)
      }
    })
  }
})

// Project the real vertices independently of the bounding boxes used to fit the camera.
function checkFit(mesh, yaw, aspect) {
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 80)
  framePreview(camera, mesh, yaw, aspect)
  const projection = camera.projectionMatrix
    .clone()
    .multiply(camera.matrixWorldInverse)
    .multiply(new T.Matrix4().makeRotationY(yaw))
  const { position, bone } = mesh.geometry.attributes
  const { width, height, data } = mesh.material.uniforms.poses.value.image
  const transforms = Array.from({ length: width / 4 }, () => new T.Matrix4())
  const v = new T.Vector3()
  let extent = 0
  for (let frame = 0; frame < height; frame++) {
    transforms.forEach((matrix, i) =>
      matrix.fromArray(data, (frame * transforms.length + i) * 16).premultiply(projection),
    )
    for (let i = 0; i < position.count; i++) {
      v.fromBufferAttribute(position, i).applyMatrix4(transforms[bone.getX(i)])
      extent = Math.max(extent, Math.abs(v.x), Math.abs(v.y), Math.abs(v.z))
    }
  }
  assert.ok(extent > 0.5 && extent < 0.97, 'projected extent ' + extent)
}

for (const [key, faction] of Object.entries(factions)) {
  const army = battle(key).units.filter((u) => u.home === 0)
  faction.roster.forEach((type, slot) => {
    test(type + ' preview matches both deployed units, hits the strike pose and stays in frame', () => {
      const profile = unitProfile(faction, slot)
      assert.ok(actions[type])
      const copies = army.filter((u) => u.type === type)
      assert.equal(copies.length, 2)
      for (const copy of copies)
        for (const [stat, value] of Object.entries(profile)) assert.equal(copy[stat], value)
      const file = readFileSync(new URL('../public/units/' + type + '.bin', import.meta.url))
      const asset = decodeUnit(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength))
      const unit = { ...copies[0] }
      const bot = robot(unit, asset, faction)
      const pose = previewPose(unit, 'auto', 5.8)
      unit.attack = pose.attack
      bot.update(unit, 0, 5.8, pose.phase)
      const { attack, pulse } = bot.mesh.material.uniforms
      assert.ok(Math.abs(attack.value.x + attack.value.z - asset.frames - asset.strike) < 1e-6)
      assert.equal(attack.value.w, 1)
      assert.ok(pulse.value > 0.99)
      checkFit(bot.mesh, 2.06, 1.6)
      checkFit(bot.mesh, 2.55, 1)
      checkFit(bot.mesh, 0.3, 1.25)
    })
  })
}
