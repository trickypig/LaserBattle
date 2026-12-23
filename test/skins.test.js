import test from 'node:test'
import assert from 'node:assert/strict'
import { OUTFIT_SLOTS, outfits, tones, DEFAULT_SKIN, skinColors } from '../src/skins.js'

const HEX = /^#[0-9a-f]{6}$/i

function hsl(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
  const max = Math.max(r, g, b),
    min = Math.min(r, g, b),
    l = (max + min) / 2
  const s = max === min ? 0 : (max - min) / (1 - Math.abs(2 * l - 1))
  return { s, l }
}

test('every outfit defines every outfit slot as a hex colour', () => {
  for (const [name, outfit] of Object.entries(outfits)) {
    assert.deepEqual(Object.keys(outfit).sort(), [...OUTFIT_SLOTS].sort(), name)
    for (const slot of OUTFIT_SLOTS) assert.match(outfit[slot], HEX, name + '.' + slot)
  }
  assert.deepEqual(Object.keys(outfits).sort(), ['charcoal', 'crimson', 'desert', 'forest', 'navy', 'urban'])
})

test('outfits are muted', () => {
  for (const [name, outfit] of Object.entries(outfits))
    for (const slot of OUTFIT_SLOTS) {
      const { s, l } = hsl(outfit[slot])
      assert.ok(l <= 0.45 && s <= 0.45, `${name}.${slot} ${outfit[slot]} too bright (s=${s.toFixed(2)} l=${l.toFixed(2)})`)
    }
})

test('there are 8 valid tones', () => {
  assert.equal(tones.length, 8)
  for (const tone of tones) assert.match(tone, HEX)
  assert.ok(DEFAULT_SKIN.outfit in outfits && tones[DEFAULT_SKIN.tone])
})

test('skinColors resolves a preset with a tone', () => {
  assert.deepEqual(skinColors('navy', 0), { ...outfits.navy, skin: tones[0] })
})

test('skinColors merges a partial outfit over charcoal', () => {
  const colors = skinColors({ jacket: '#112233' }, 2)
  assert.equal(colors.jacket, '#112233')
  assert.equal(colors.trousers, outfits.charcoal.trousers)
  assert.equal(colors.skin, tones[2])
})

test('skinColors rejects bad input', () => {
  assert.throws(() => skinColors('neon', 0), /Unknown outfit/)
  assert.throws(() => skinColors({ jacket: 'red' }, 0), /Bad colour for jacket/)
  for (const tone of [8, -1, 1.5]) assert.throws(() => skinColors('navy', tone), /Unknown tone/)
})
