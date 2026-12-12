import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { types } from '../src/factions.js'
import { attackPose, updateAttack } from '../src/attack.js'
import { battle } from '../src/battle.js'

for (const type of types) {
  test(type + ' has valid animation data and faces forward', () => {
    const file = readFileSync(new URL('../public/units/' + type + '.bin', import.meta.url))
    const [vertices, indices, bones, frames, attackFrames, strike] = new Uint32Array(
      file.buffer,
      file.byteOffset,
      6,
    )
    assert.ok(bones > 0 && frames > 1 && bones * 4 <= 2048 && frames + attackFrames <= 2048)
    assert.ok(strike > 0 && strike < attackFrames - 1)
    const matrices = bones * (frames + attackFrames) * 16
    const size = 24 + matrices * 4 + vertices * 20 + indices * 2
    assert.equal(file.length, size)
    const data = new Float32Array(file.buffer, file.byteOffset + 24, matrices + vertices * 5)
    assert.ok(data.every(Number.isFinite))
    const tri = new Uint16Array(file.buffer, file.byteOffset + size - indices * 2, indices)
    assert.ok(tri.every((i) => i < vertices))
    assert.ok(
      data
        .slice(bones * 16, frames * bones * 16)
        .some((v, i) => Math.abs(v - data[i % (bones * 16)]) > 0.001),
    )
    const clipStart = frames * bones * 16
    const contact = clipStart + strike * bones * 16
    assert.ok(
      data
        .subarray(contact, contact + bones * 16)
        .some((v, i) => Math.abs(v - data[clipStart + i]) > 0.05),
      'strike moves parts',
    )
    // The optic slot sits at the front. Forward is -Z.
    let opticZ = 0
    for (let i = matrices; i < data.length; i += 5) {
      assert.ok(data[i + 4] < bones)
      if (data[i + 3] === 6) opticZ += data[i + 2]
    }
    assert.ok(opticZ < 0)

    const u = [...battle().units, ...battle('feral').units].find((u) => u.type === type)
    const target = {}
    u.reload = 0
    let hits = 0
    for (let i = 0; i < Math.round(u.interval * 60); i++) {
      const hit = updateAttack(u, target, 1 / 60)
      const pose = attackPose(u, { attackFrames, strike })
      if (hit) {
        hits++
        assert.equal(pose.frame, strike)
        assert.equal(pose.weight, 1)
      }
      if (pose) {
        assert.ok(pose.frame >= 0 && pose.frame <= attackFrames - 1)
        assert.ok(pose.weight >= 0 && pose.weight <= 1)
      }
    }
    assert.equal(hits, 1)
    assert.equal(u.attack, null)
  })
}
