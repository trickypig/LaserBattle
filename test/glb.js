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
