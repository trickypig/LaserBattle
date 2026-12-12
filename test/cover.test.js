import test from 'node:test'
import assert from 'node:assert/strict'
import { battle, command, hack, tick } from '../src/battle.js'
import { canSee, canWalk, field, obstacles, waypoint, fitToField, distance } from '../src/field.js'
import { barricades } from '../src/arena.js'
import { Raycaster, Vector3 } from 'three'

const point = (x, z) => ({ x, z })

function duel() {
  const game = battle()
  const a = game.units[0],
    b = game.units[8]
  game.units = [a, b]
  game.enemyHack = Infinity
  Object.assign(a, { x: 2, z: 0, angle: -Math.PI / 2 })
  Object.assign(b, { x: 10, z: 0, angle: Math.PI / 2, speed: 0 })
  return { game, a, b }
}

test('every rendered barrier occupies a blocking footprint, with open lanes outside it', () => {
  const mesh = barricades()
  mesh.updateMatrixWorld()
  const ray = new Raycaster()
  for (const wall of obstacles) {
    const { x, z, width, depth } = wall
    ray.set(new Vector3(x, 8, z), new Vector3(0, -1, 0))
    assert.ok(ray.intersectObject(mesh).length)
    assert.ok(!canSee(point(x - 4, z), point(x + 4, z)))
    assert.ok(!canSee(point(x, z - 4), point(x, z + 4)))
    assert.ok(!canSee(point(x - 4, z - 2), point(x + 4, z + 2)))
    assert.ok(!canSee(point(x - width / 2, z - 4), point(x - width / 2, z + 4)))
    assert.ok(canSee(point(x - 4, z + depth / 2 + 0.01), point(x + 4, z + depth / 2 + 0.01)))
    assert.ok(canSee(point(x + width / 2 + 0.01, z - 4), point(x + width / 2 + 0.01, z + 4)))
  }
})

test('a grazing corner blocks in either direction, a block past the target does not', () => {
  const a = point(2, 0),
    b = point(7.6, 5.6)
  assert.equal(canSee(a, b), false)
  assert.equal(canSee(b, a), false)
  assert.ok(canSee(a, point(7.6, 5.61)))
  assert.ok(canSee(a, point(4, 0)))
})

test('hold cannot shoot through cover, then winds up when the lane clears', () => {
  const { game, a, b } = duel()
  command(game, 'hold')
  for (let i = 0; i < 120; i++) tick(game, 1 / 60, () => assert.fail('shot through cover'))
  assert.equal(a.hp, a.max)
  assert.equal(b.hp, b.max)
  assert.ok(a.reload <= 0)
  a.z = b.z = 5
  tick(game, 1 / 60)
  assert.equal(a.attack.target, b)
  assert.equal(a.hp, a.max)
  assert.equal(b.hp, b.max)
  for (let i = 0; i < 30; i++) tick(game, 1 / 60)
  assert.ok(a.hp < a.max && b.hp < b.max)
})

test('target moving behind cover in the firing tick cancels a ready shot', () => {
  const { game, a, b } = duel()
  Object.assign(a, { x: 10, z: 2.805 })
  Object.assign(b, { x: 2, z: 2.805, angle: -Math.PI / 2, speed: 2 })
  game.units = [b, a]
  a.z = b.z = 5
  command(game, 'hold')
  for (let i = 0; i < 30; i++) tick(game, 1 / 60)
  assert.equal(b.attack.target, a)
  assert.equal(b.attack.struck, false)
  a.z = b.z = 2.805
  // A completed deployment makes the target step behind cover on this tick.
  game.mode = 'rally'
  game.rally = point(12, -6)
  assert.ok(canSee(a, b))
  tick(game, 1 / 60)
  assert.ok(!canSee(a, b))
  assert.ok(b.attack.fade < 1)
  assert.equal(a.hp, a.max)
  assert.equal(b.hp, b.max)
})

for (const mode of ['advance', 'focus']) {
  test(mode + ' routes around a wall before firing on an in-range opponent', () => {
    const { game, a, b } = duel()
    if (mode === 'focus') command(game, 'hold')
    command(game, mode, b)
    let fired = false
    for (let i = 0; i < 900 && !fired; i++) {
      tick(game, 1 / 60, (type, u, v) => {
        if (type !== 'beam') return
        assert.ok(canSee(u, v))
        if (u === a) fired = true
      })
      assert.ok(canWalk(a, a))
    }
    assert.ok(fired && b.hp < b.max)
    assert.equal(game.mode, mode)
    assert.ok(Math.abs(a.z) > 2.8)
  })
}

test('a clear enemy is attacked when the nearest target is hidden', () => {
  const { game, a, b } = duel()
  const c = { ...b, x: 2.8, z: -8.25 }
  Object.assign(a, { x: 2.8, angle: 0 })
  game.units.push(c)
  command(game, 'hold')
  tick(game, 1 / 60)
  assert.ok(distance(a, b) < distance(a, c))
  assert.equal(a.attack.target, c)
  for (let i = 0; i < 30; i++) tick(game, 1 / 60)
  assert.ok(c.hp < c.max)
  assert.equal(b.hp, b.max)
})

test('rally destinations snap to open ground and routes connect across several walls', () => {
  const game = battle()
  command(game, 'rally', point(-6, 0))
  assert.equal(game.rally, null)
  for (let i = 0; i < 600 && !game.rally; i++) tick(game, 1 / 60)
  assert.ok(canWalk(game.rally, game.rally))
  for (const z of [-12, -9.4, 0, 9.4, 12]) {
    let p = point(-23, z)
    const goal = point(23, z)
    for (let i = 0; i < 12 && p !== goal; i++) {
      const next = waypoint(p, goal)
      assert.ok(canWalk(p, next))
      p = next
    }
    assert.equal(p, goal)
  }
  assert.deepEqual(fitToField(point(99, -99)), point(field.limitX, -field.limitZ))
})

test('a full battle with hacking and rally never crosses cover or emits a blocked beam', () => {
  const game = battle('feral', 'night')
  let beams = 0
  for (let i = 0; i < 7300 && game.winner === null; i++) {
    if (i === 0) command(game, 'rally', point(12, 0))
    if (i === 230) assert.ok(hack(game, game.units[8]))
    if (i === 900) command(game, 'advance')
    tick(game, 1 / 60, (type, u, v) => {
      if (type === 'beam') {
        beams++
        assert.ok(canSee(u, v))
        assert.ok(distance(u, v) <= u.reach)
      }
    })
    for (const u of game.units) assert.ok(canWalk(u, u))
  }
  assert.ok(beams > 0)
  assert.notEqual(game.winner, null)
})
