import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { createHacker, createProp } from '../src/player.js'

// The exported asset, through the real loader, through the runtime module.
const file = readFileSync(new URL('../public/players/hacker.glb', import.meta.url))
const gltf = await new GLTFLoader().parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength), '')
const teams = [new T.Color('#20ebff'), new T.Color('#ff3458')]

test('the exported hacker plays every body clip', () => {
  const h = createHacker(gltf, { teams })
  for (const clip of ['idle', 'run', 'dodge_l', 'dodge_r', 'plant', 'aim', 'deploy']) {
    h.play(clip)
    h.update(0.3)
  }
  h.layer('aim')
  h.update(0.3)
  assert.deepEqual(Object.values(h.sockets).map((s) => s?.name), ['socket_head', 'socket_torso', 'socket_legs', 'socket_back'])
})

test('the exported hacker is about 1.1 units tall and faces -Z', () => {
  const h = createHacker(gltf, { teams })
  h.mesh.updateMatrixWorld(true)
  const size = new T.Box3().setFromObject(h.mesh).getSize(new T.Vector3())
  assert.ok(size.y > 1.05 && size.y < 1.15, 'height ' + size.y)
  let z = 0,
    parts = 0
  h.mesh.traverse((o) => {
    if (o.isMesh && o.material === h.materials.visor) {
      z += new T.Box3().setFromObject(o).getCenter(new T.Vector3()).z
      parts++
    }
  })
  assert.ok(parts > 0 && z / parts < 0, 'visor z ' + z / parts)
})

test('the exported props play their clips', () => {
  const device = createProp(gltf, 'device', 1, teams)
  device.play('device_blink')
  device.update(0.2)
  const dish = createProp(gltf, 'dish', 1, teams)
  dish.play('dish_unfold')
  dish.update(0.2)
  dish.play('dish_sweep')
  dish.update(0.2)
})
