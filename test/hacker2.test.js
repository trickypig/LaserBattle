import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { gameHacker } from './game-hacker.js'
import { createHacker, createProp } from '../src/player.js'
import { durations } from '../src/commander.js'

const asset = await gameHacker()
const texture = asset.scene.getObjectByProperty('isSkinnedMesh', true).material.map
const teams = [new T.Color('#20ebff'), new T.Color('#ff3458')]
const bodyOf = h => h.mesh.getObjectByProperty('isSkinnedMesh', true)

test('running pumps each bent arm opposite its leg with wrists close to the torso', () => {
  const h = createHacker(asset, { teams })
  h.play('run')
  const at = name => h.mesh.getObjectByName(name).getWorldPosition(new T.Vector3())
  const stride = h.action('run').getClip().duration
  for (const side of ['l', 'r']) {
    h.update(side === 'l' ? 0 : stride / 2)
    const other = side === 'l' ? 'r' : 'l'
    assert.ok(at('foot_' + side).z < at('foot_' + other).z)
    assert.ok(at('hand_' + side).z > at('hand_' + other).z + 0.22)
    assert.ok(at('upper_arm_' + side).z > at('upper_arm_' + other).z)
    for (const arm of [side, other]) {
      const elbow = at('forearm_' + arm)
      const wrist = at('hand_' + arm)
      assert.ok(Math.abs(wrist.x) < 0.19)
      const angle = wrist.sub(elbow).angleTo(at('upper_arm_' + arm).sub(elbow))
      assert.ok(angle > 1 && angle < 2.2)
    }
  }
  h.dispose()
})

test('jump winds up, reaches into a long split stride and lands on both soles', () => {
  const h = createHacker(asset, { teams })
  h.play('jump')
  assert.ok(Math.abs(h.action('jump').getClip().duration - durations.jump) < 1e-6)
  const hips = h.mesh.getObjectByName('hips')
  const heights = []
  for (let frame = 0; frame <= 22; frame++) {
    h.update(frame ? 1 / 24 : 0)
    h.mesh.updateMatrixWorld(true)
    const floor = new T.Box3().setFromObject(bodyOf(h), true).min.y
    heights.push(hips.getWorldPosition(new T.Vector3()).y)
    if (frame <= 5 || frame >= 18) assert.ok(Math.abs(floor) < 0.01)
    else assert.ok(floor > 0.1)
    if (frame === 11) {
      assert.ok(floor > 0.75)
      const at = name => h.mesh.getObjectByName(name).getWorldPosition(new T.Vector3())
      // Forward is -Z. The right hand reaches over the extended left leg.
      assert.ok(at('foot_r').z - at('foot_l').z > 0.72)
      assert.ok(at('hand_l').z - at('hand_r').z > 0.48)
      assert.ok(at('hand_r').y > at('upper_arm_r').y)
    }
  }
  assert.ok(heights[3] < heights[0] - 0.07 && heights[20] < heights[0] - 0.07)
  assert.ok(Math.abs(heights[22] - heights[0]) < 0.01)
  h.dispose()
})

test('the portrait can cycle all outfits independently of a deployed Hacker', () => {
  const portrait = createHacker(asset, { teams })
  const player = createHacker(asset, { teams, outfit: 'navy' })
  const fabric = h => bodyOf(h).material.uniforms.albedo.value
  for (const name of ['urban', 'desert', 'navy', 'forest', 'crimson']) {
    portrait.setSkin(name)
    const map = fabric(portrait)
    assert.equal(map, asset.outfitTextures[name])
    assert.equal(map.image.readUInt16BE(0), 0xffd8)
    assert.equal(map.colorSpace, T.SRGBColorSpace)
    assert.equal(map.flipY, false)
    assert.equal(fabric(player), asset.outfitTextures.navy)
  }
  portrait.setSkin('charcoal')
  assert.equal(fabric(portrait), texture)
  portrait.dispose()
  player.dispose()
})

test('Hacker 2 instances animate independently and carry their own equipment', () => {
  const a = createHacker(asset, { teams })
  const b = createHacker(asset, { teams })
  const body = bodyOf(a)
  assert.equal(body.geometry.index.count / 3, 3600)
  assert.equal(body.material.uniforms.albedo.value, texture)
  assert.notEqual(body.skeleton, bodyOf(b).skeleton)
  assert.equal(body.skeleton.getBoneByName('socket_head'), a.sockets.head)
  a.play('run')
  a.layer('aim')
  a.update(.25)
  for (const name of ['thigh_l', 'upper_arm_l']) {
    assert.ok(body.skeleton.getBoneByName(name).quaternion.angleTo(bodyOf(b).skeleton.getBoneByName(name).quaternion) > .1)
  }
  a.setTeam(1)
  assert.equal(body.material.uniforms.team.value, teams[1])
  assert.equal(bodyOf(b).material.uniforms.team.value, teams[0])
  for (const kind of ['device', 'dish']) {
    a.showProp(kind, false)
    assert.equal(a.mesh.getObjectByName('carried_' + kind).visible, false)
    assert.equal(b.mesh.getObjectByName('carried_' + kind).visible, true)
    const prop = createProp(asset, kind, 1, teams)
    prop.play(kind === 'device' ? 'device_blink' : 'dish_unfold')
    prop.update(.2)
    prop.dispose()
  }
  a.dispose()
  b.dispose()
})

test('Hacker 2 clips keep the mesh together and crouching feet on the floor', () => {
  for (const name of ['idle', 'run', 'aim', 'plant', 'deploy', 'dodge_l', 'dodge_r']) {
    const h = createHacker(asset, { teams })
    const body = bodyOf(h)
    const vertices = Array.from({ length: body.geometry.attributes.position.count }, () => new T.Vector3())
    const indices = body.geometry.index.array
    h.play(name)
    const dt = h.action(name).getClip().duration / 12
    for (let frame = 0; frame <= 12; frame++) {
      h.update(frame ? dt : 0)
      h.mesh.updateMatrixWorld(true)
      let floor = Infinity, longest = 0
      for (const [i, p] of vertices.entries()) {
        body.getVertexPosition(i, p).applyMatrix4(body.matrixWorld)
        floor = Math.min(floor, p.y)
      }
      // A fingertip bound to the hips (or a toe bound to a hand) forms long spikes.
      for (let i = 0; i < indices.length; i++) {
        const next = i % 3 === 2 ? i - 2 : i + 1
        longest = Math.max(longest, vertices[indices[i]].distanceTo(vertices[indices[next]]))
      }
      assert.ok(longest < .2, name + ' longest edge ' + longest)
      if (name !== 'run') assert.ok(Math.abs(floor) < .01, name + ' floor ' + floor)
    }
    h.dispose()
  }
})
