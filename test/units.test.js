import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { types } from '../src/factions.js'

for (const type of types) {
  test(type + ' has valid animation data and faces forward', () => {
    const file = readFileSync(new URL('../public/units/' + type + '.bin', import.meta.url))
    const [vertices, indices, bones, frames] = new Uint32Array(file.buffer, file.byteOffset, 4)
    assert.ok(bones > 0 && frames > 1 && bones * frames <= 2048)
    const matrices = bones * frames * 16
    const size = 16 + matrices * 4 + vertices * 20 + indices * 2
    assert.equal(file.length, size)
    const data = new Float32Array(file.buffer, file.byteOffset + 16, matrices + vertices * 5)
    assert.ok(data.every(Number.isFinite))
    const tri = new Uint16Array(file.buffer, file.byteOffset + size - indices * 2, indices)
    assert.ok(tri.every((i) => i < vertices))
    assert.ok(
      data.slice(bones * 16, matrices).some((v, i) => Math.abs(v - data[i % (bones * 16)]) > 0.001),
    )
    // The optic slot sits at the front. Forward is -Z.
    let opticZ = 0
    for (let i = matrices; i < data.length; i += 5) {
      assert.ok(data[i + 4] < bones)
      if (data[i + 3] === 6) opticZ += data[i + 2]
    }
    assert.ok(opticZ < 0)
  })
}
