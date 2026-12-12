import test from 'node:test'
import assert from 'node:assert/strict'
import { readGlb, findNode, descendants } from './glb.js'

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
