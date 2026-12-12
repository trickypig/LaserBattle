import { readFileSync } from 'node:fs'

// Parse the JSON chunk of a binary glTF file.
export function readGlb(url) {
  const file = readFileSync(url)
  if (file.readUInt32LE(0) !== 0x46546c67) throw Error('Not a GLB file')
  const length = file.readUInt32LE(12)
  if (file.readUInt32LE(16) !== 0x4e4f534a) throw Error('First GLB chunk is not JSON')
  return JSON.parse(file.subarray(20, 20 + length).toString('utf8'))
}

export function findNode(json, name) {
  const index = json.nodes.findIndex((node) => node.name === name)
  return index < 0 ? null : index
}

// Every node index below (and including) the given node.
export function descendants(json, index) {
  const out = []
  const walk = (i) => {
    out.push(i)
    for (const child of json.nodes[i].children ?? []) walk(child)
  }
  walk(index)
  return out
}

// The binary chunk of a GLB, for reading accessor data.
export function readGlbBinary(url) {
  const file = readFileSync(url)
  const jsonLength = file.readUInt32LE(12)
  const start = 20 + jsonLength
  return file.subarray(start + 8, start + 8 + file.readUInt32LE(start))
}

const WIDTH = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }

// Float accessor values as an array of tuples.
export function readAccessor(json, bin, index) {
  const accessor = json.accessors[index]
  if (accessor.componentType !== 5126) throw Error('Only float accessors are supported')
  const view = json.bufferViews[accessor.bufferView]
  const width = WIDTH[accessor.type]
  const stride = (view.byteStride ?? width * 4) / 4
  const base = (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0)
  const floats = new Float32Array(bin.buffer, bin.byteOffset + base, (accessor.count - 1) * stride + width)
  return Array.from({ length: accessor.count }, (_, i) => Array.from(floats.subarray(i * stride, i * stride + width)))
}
