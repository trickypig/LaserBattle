import test from 'node:test'
import assert from 'node:assert/strict'
import { readGlb, readGlbBinary, readAccessor, findNode, descendants } from './glb.js'

const SLOTS = ['jacket', 'trousers', 'gear', 'trim', 'skin', 'visor', 'accent']
const json = readGlb(new URL('../public/players/hacker.glb', import.meta.url))
const nodeNames = (indices) => indices.map((i) => json.nodes[i].name)
const hacker = findNode(json, 'hacker')
const under = (name) => descendants(json, findNode(json, name))

test('hacker glb has the three roots', () => {
  const roots = nodeNames(json.scenes[json.scene ?? 0].nodes)
  for (const name of ['hacker', 'prop_device', 'prop_dish']) assert.ok(roots.includes(name), name + ' in ' + roots)
})

test('every material is tagged with a known slot', () => {
  const slots = json.materials.map((m) => m.extras?.slot)
  for (const [i, slot] of slots.entries()) assert.ok(SLOTS.includes(slot), json.materials[i].name + ' slot ' + slot)
  assert.ok(slots.includes('accent'))
})

test('sockets and carried props exist under hacker', () => {
  const names = nodeNames(descendants(json, hacker))
  for (const name of ['socket_head', 'socket_torso', 'socket_legs', 'socket_back', 'prop_hand_r', 'prop_back_dish',
    'carried_device', 'carried_dish'])
    assert.ok(names.includes(name), name)
  assert.ok(nodeNames(under('prop_hand_r')).includes('carried_device'))
  assert.ok(nodeNames(under('prop_back_dish')).includes('carried_dish'))
})

test('hacker stays within budget', () => {
  const meshNodes = descendants(json, hacker).filter((i) => json.nodes[i].mesh !== undefined)
  let triangles = 0
  for (const i of meshNodes)
    for (const primitive of json.meshes[json.nodes[i].mesh].primitives)
      triangles += json.accessors[primitive.indices].count / 3
  assert.ok(triangles < 8000, 'triangles ' + triangles)
  assert.ok(meshNodes.length <= 60, 'mesh nodes ' + meshNodes.length)
})

const BODY_CLIPS = ['idle', 'run', 'dodge_l', 'dodge_r', 'plant', 'aim', 'deploy']
const PROP_CLIPS = ['device_blink', 'dish_unfold', 'dish_sweep']
const clip = (name) => json.animations.find((a) => a.name === name)

test('all clips are exported', () => {
  const names = (json.animations ?? []).map((a) => a.name)
  for (const name of [...BODY_CLIPS, ...PROP_CLIPS]) assert.ok(names.includes(name), name + ' in ' + names)
})

test('aim keys only upper-body nodes', () => {
  const upper = new Set(under('spine'))
  for (const channel of clip('aim').channels)
    assert.ok(upper.has(channel.target.node), 'aim keys ' + json.nodes[channel.target.node].name)
})

test('hacker clips have no root translation', () => {
  const bin = readGlbBinary(new URL('../public/players/hacker.glb', import.meta.url))
  const roots = new Set([hacker, findNode(json, 'hips')])
  for (const name of BODY_CLIPS) {
    const animation = clip(name)
    for (const channel of animation.channels) {
      if (channel.target.path !== 'translation' || !roots.has(channel.target.node)) continue
      const rest = json.nodes[channel.target.node].translation ?? [0, 0, 0]
      for (const [x, , z] of readAccessor(json, bin, animation.samplers[channel.sampler].output)) {
        assert.ok(Math.abs(x - rest[0]) <= 0.02 && Math.abs(z - rest[2]) <= 0.02,
          `${name} moves ${json.nodes[channel.target.node].name} sideways to ${x.toFixed(3)}, ${z.toFixed(3)}`)
      }
    }
  }
})

test('prop clips target their own prop', () => {
  const device = new Set(under('prop_device')),
    dish = new Set(under('prop_dish'))
  for (const name of PROP_CLIPS) {
    const own = name.startsWith('device_') ? device : dish
    for (const channel of clip(name).channels)
      assert.ok(own.has(channel.target.node), name + ' keys ' + json.nodes[channel.target.node].name)
  }
})
