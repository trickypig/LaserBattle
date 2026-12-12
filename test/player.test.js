import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { createHacker, createProp } from '../src/player.js'
import { outfits, tones } from '../src/skins.js'

// Same conversion the robots use (renderer.js paint): the shaders work in raw sRGB values.
const paint = (hex) => new T.Color(hex).convertLinearToSRGB()
const teams = [paint('#20ebff'), paint('#ff3458')]

function part(name, slot) {
  const mesh = new T.Mesh(new T.BufferGeometry(), new T.MeshStandardMaterial())
  mesh.name = name
  mesh.material.userData.slot = slot
  return mesh
}

function node(name, ...children) {
  const object = new T.Object3D()
  object.name = name
  object.add(...children)
  return object
}

// A tiny stand-in for the GLTFLoader result of public/players/hacker.glb.
function fakeAsset() {
  const carriedDish = node('carried_dish', part('carried_dish_1', 'trim'), part('carried_dish_2', 'gear'))
  const hacker = node('hacker',
    node('hips',
      node('spine',
        node('socket_torso', part('torso', 'jacket'),
          node('chest',
            node('neck', node('socket_head', part('face', 'skin'), part('visor', 'visor'), part('line', 'accent'))),
            node('socket_back', part('pack', 'gear'), node('prop_back_dish', carriedDish)),
            node('upper_arm_r', node('forearm_r', node('hand_r', node('prop_hand_r',
              node('carried_device', part('puck', 'trim'), part('ring', 'accent')))))),
          ),
        ),
      ),
      node('socket_legs', part('trousers', 'trousers')),
    ),
  )
  const device = node('prop_device', node('base', part('device_body', 'trim'), node('light', part('device_light', 'accent'))))
  const dish = node('prop_dish', node('head', part('dish_petal', 'trim')))
  const scene = node('Scene', hacker, device, dish)
  const track = (target, times, values) => new T.NumberKeyframeTrack(target + '.rotation[x]', times, values)
  const animations = [
    new T.AnimationClip('idle', 2, [track('spine', [0, 2], [0, 0.1])]),
    new T.AnimationClip('run', 0.6, [track('spine', [0, 0.6], [0, 0.3])]),
    new T.AnimationClip('plant', 1, [track('spine', [0, 1], [0, 0.5])]),
    new T.AnimationClip('aim', 1, [track('upper_arm_r', [0, 1], [0, -1.4])]),
    new T.AnimationClip('device_blink', 1, [new T.NumberKeyframeTrack('light.scale[x]', [0, 1], [1, 1.4])]),
    new T.AnimationClip('dish_unfold', 1, [track('head', [0, 1], [0.8, 0])]),
  ]
  return { scene, animations }
}

const find = (root, name) => root.getObjectByName(name)

test('colours each slot from the skin', () => {
  const h = createHacker(fakeAsset(), { outfit: 'navy', tone: 0, teams })
  assert.ok(h.materials.jacket.uniforms.color.value.equals(paint(outfits.navy.jacket)))
  assert.ok(h.materials.skin.uniforms.color.value.equals(paint(tones[0])))
  assert.equal(find(h.mesh, 'torso').material, h.materials.jacket)
  assert.equal(find(h.mesh, 'puck').material, h.materials.trim)
})

test('accent follows team', () => {
  const h = createHacker(fakeAsset(), { teams })
  assert.ok(h.materials.accent.uniforms.color.value.equals(teams[0]))
  h.setTeam(1)
  assert.ok(h.materials.accent.uniforms.color.value.equals(teams[1]))
  assert.throws(() => h.setTeam(2), /team/)
})

test('partial skins keep other slots', () => {
  const h = createHacker(fakeAsset(), { outfit: 'desert', teams })
  h.setSkin({ jacket: '#112233' })
  assert.ok(h.materials.jacket.uniforms.color.value.equals(paint('#112233')))
  assert.ok(h.materials.trousers.uniforms.color.value.equals(paint(outfits.desert.trousers)))
  assert.throws(() => h.setSkin({ jacket: 'nope' }), /Bad colour for jacket/)
  h.setTone(5)
  assert.ok(h.materials.skin.uniforms.color.value.equals(paint(tones[5])))
  assert.ok(h.materials.trousers.uniforms.color.value.equals(paint(outfits.desert.trousers)))
})

test('instances are independent', () => {
  const asset = fakeAsset()
  const a = createHacker(asset, { teams }),
    b = createHacker(asset, { teams })
  assert.notEqual(a.mesh, b.mesh)
  a.setSkin('forest')
  assert.ok(b.materials.jacket.uniforms.color.value.equals(paint(outfits.charcoal.jacket)))
  a.play('run')
  a.update(0.3)
  assert.ok(Math.abs(find(b.mesh, 'spine').rotation.x) < 1e-9)
  assert.ok(Math.abs(find(a.mesh, 'spine').rotation.x) > 0.01)
  assert.equal(find(asset.scene, 'torso').material.type, 'MeshStandardMaterial')
})

test('unknown clip throws with the list', () => {
  const h = createHacker(fakeAsset(), { teams })
  assert.throws(() => h.play('fly'), (error) => /fly/.test(error.message) && /idle/.test(error.message))
  assert.throws(() => h.layer('fly'), /idle/)
})

test("loops don't restart, one-shots do and report once", () => {
  const h = createHacker(fakeAsset(), { teams })
  h.play('run')
  h.update(0.3)
  h.play('run')
  assert.ok(h.action('run').time >= 0.29)
  let done = 0
  h.play('plant', () => done++)
  h.update(5)
  h.update(1)
  assert.equal(done, 1)
  assert.ok(h.action('plant').clampWhenFinished)
  assert.equal(h.action('plant').loop, T.LoopOnce)
  h.play('plant', () => done++)
  assert.ok(h.action('plant').time < 0.01)
  h.update(2)
  assert.equal(done, 2)
})

test('aim layers over the body clip', () => {
  const h = createHacker(fakeAsset(), { teams })
  h.play('run')
  h.layer('aim')
  h.update(0.5)
  assert.ok(h.action('run').isRunning() && h.action('aim').isRunning())
  assert.ok(find(h.mesh, 'upper_arm_r').rotation.x < -0.1)
  h.layer(null)
  h.update(1)
  assert.ok(!h.action('aim').isRunning() || h.action('aim').getEffectiveWeight() === 0)
  assert.ok(h.action('run').isRunning())
})

test('showProp hides the carried copy', () => {
  const h = createHacker(fakeAsset(), { teams })
  h.showProp('dish', false)
  assert.equal(find(h.mesh, 'carried_dish').visible, false)
  assert.equal(find(h.mesh, 'carried_device').visible, true)
  assert.throws(() => h.showProp('laser', false), /prop/)
})

test('sockets are found', () => {
  const h = createHacker(fakeAsset(), { teams })
  assert.equal(h.sockets.back.name, 'socket_back')
  assert.equal(h.sockets.head.name, 'socket_head')
  assert.equal(h.sockets.torso.name, 'socket_torso')
  assert.equal(h.sockets.legs.name, 'socket_legs')
})

test('heading turns a wrapper, not the authored root', () => {
  const asset = fakeAsset()
  find(asset.scene, 'hacker').rotation.y = Math.PI
  const h = createHacker(asset, { teams })
  h.mesh.rotation.y = 0.5
  h.mesh.updateMatrixWorld()
  assert.ok(find(h.mesh, 'hacker').quaternion.angleTo(find(asset.scene, 'hacker').quaternion) < 1e-6)
  assert.notEqual(find(h.mesh, 'hacker'), h.mesh)
})

test('dispose frees materials', () => {
  const h = createHacker(fakeAsset(), { teams })
  let freed = 0
  for (const material of Object.values(h.materials)) material.addEventListener('dispose', () => freed++)
  h.dispose()
  assert.equal(freed, 7)
})

test('props play their own clips in team colours', () => {
  const asset = fakeAsset()
  const dish = createProp(asset, 'dish', 1, teams)
  assert.ok(find(dish.mesh, 'prop_dish'))
  assert.ok(dish.materials.accent.uniforms.color.value.equals(teams[1]))
  dish.play('dish_unfold')
  dish.update(0.5)
  assert.ok(find(dish.mesh, 'head').rotation.x > 0.1)
  assert.throws(() => dish.play('device_blink'), /dish_unfold/)
  assert.throws(() => createProp(asset, 'laser', 0, teams), /prop/)
})

test("an interrupted one-shot never reports, even if it ends during the crossfade", () => {
  const h = createHacker(fakeAsset(), { teams })
  let stale = 0,
    planted = 0
  h.play('plant', () => {
    stale++
    h.play('idle')
  })
  h.update(0.9) // 0.1 s before plant ends: the crossfade outlasts it
  h.play('run', () => planted++)
  h.update(0.2)
  assert.equal(stale, 0)
  assert.ok(h.action('run').isRunning())
})
