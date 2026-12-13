import test from 'node:test'
import assert from 'node:assert/strict'
import { battle, command, hack, tick, HACK_TIME, COOLDOWN, LIMIT } from '../src/battle.js'
import { factions, types } from '../src/factions.js'

function play(g, seconds, event) {
  for (let i = 0; i < seconds * 60 && g.winner === null; i++) tick(g, 1 / 60, event)
}

function finishOrder(game) {
  for (let i = 0; i < 12 * 60 && game.hackers[0].task; i++) tick(game, 1 / 60)
  assert.equal(game.hackers[0].task, null)
}

test('units have distinct combat profiles and teams start with equal armor', () => {
  const profiles = new Set()
  for (const name of Object.keys(factions)) {
    const army = battle(name).units.filter((u) => !u.home)
    assert.equal(
      army.reduce((total, u) => total + u.hp, 0),
      1144,
    )
    for (const u of army) {
      const stats = [u.max, u.damage, u.reach, u.speed, u.interval, u.windup]
      assert.ok(u.role && stats.every((value) => value > 0) && u.recovery > 0, u.type)
      profiles.add(stats.join(','))
    }
  }
  assert.equal(profiles.size, types.length)
})

test('each model deals its listed damage at its own windup and interval', () => {
  for (const name of Object.keys(factions)) {
    for (const type of factions[name].roster) {
      const game = battle(name)
      const attacker = game.units.find((u) => u.type === type)
      const target = game.units[8]
      game.units = [attacker, target]
      Object.assign(attacker, { x: -2, z: 0, angle: -Math.PI / 2, reload: 0 })
      Object.assign(target, { x: 2, z: 0, speed: 0, reload: Infinity })
      const hits = []
      play(game, attacker.windup + 2 * attacker.interval + 0.1, (event, unit) => {
        if (event === 'beam' && unit === attacker) hits.push(Math.round(game.time * 60))
      })
      // The first simulation tick locks on and starts the windup.
      const expected = [0, 1, 2].map(
        (i) => 1 + Math.round((attacker.windup + i * attacker.interval) * 60),
      )
      assert.deepEqual(hits, expected, type)
      assert.equal(target.hp, target.max - 3 * attacker.damage, type)
    }
  }
})

test('each faction can command its full roster against either opponent', () => {
  assert.equal(new Set(types).size, 12)
  for (const player of Object.keys(factions))
    for (const enemy of Object.keys(factions)) {
      if (player === enemy) {
        assert.throws(() => battle(player, enemy))
        continue
      }
      const game = battle(player, enemy)
      assert.deepEqual(game.sides, [factions[player], factions[enemy]])
      game.sides.forEach((side, i) => {
        const team = game.units.filter((u) => u.team === i)
        assert.equal(team.length, 8)
        for (const type of side.roster) assert.equal(team.filter((u) => u.type === type).length, 2)
      })
      const unit = game.units[8]
      assert.ok(hack(game, unit))
      assert.equal(unit.team, 1)
      finishOrder(game)
      assert.equal(game.sides[unit.team], factions[player])
      play(game, HACK_TIME + 0.5)
      assert.equal(game.sides[unit.team], factions[enemy])
      play(game, LIMIT)
      assert.notEqual(game.winner, null)
    }
})

test('hack changes allegiance and targets, expires, then recharges', () => {
  const g = battle(),
    bot = g.units[8]
  assert.equal(hack(g, g.units[0]), false)
  assert.equal(hack(g, bot), true)
  assert.equal(bot.type, 'bastion')
  assert.equal(bot.team, 1)
  assert.equal(g.nextHack, 0)
  finishOrder(g)
  assert.equal(bot.team, 0)
  assert.equal(g.nextHack, g.time + COOLDOWN)
  let shots = 0
  play(g, HACK_TIME - 0.5, (type, u, v) => {
    if (type === 'beam' && u === bot) {
      assert.equal(v.home, 1)
      shots++
    }
  })
  assert.ok(shots > 0)
  play(g, 1)
  assert.equal(bot.team, 1)
  assert.equal(bot.until, 0)
  g.inventory.hack = 1 // A second chip is still subject to the cooldown.
  assert.equal(hack(g, g.units[9]), false)
  play(g, COOLDOWN - HACK_TIME)
  assert.equal(hack(g, g.units[9]), true)
})

test('the AI can hack and the commander can counter it', () => {
  const g = battle()
  play(g, 15)
  assert.equal(g.hackers[1].task.mode, 'hack')
  // If the first target dies on approach, the AI can pick a new one.
  for (let i = 0; i < 600 && g.enemyHack === 14; i++) tick(g, 1 / 60)
  const ally = g.units.find((u) => u.home === 0 && u.team === 1)
  assert.ok(ally)
  const expires = ally.until
  assert.ok(hack(g, ally))
  assert.equal(ally.team, 1)
  finishOrder(g)
  assert.ok(g.time < expires)
  assert.equal(ally.until, 0)
  assert.equal(ally.team, 0)
})

test('hacking during windup cancels both sides of a pending exchange', () => {
  const game = battle()
  const a = game.units[0],
    b = game.units[8]
  game.units = [a, b]
  Object.assign(a, { x: -2, z: 0, angle: -Math.PI / 2 })
  Object.assign(b, { x: 2, z: 0, angle: Math.PI / 2 })
  // Both robots start winding up during the second half of the plant.
  Object.assign(game.hackers[0], { x: 1, z: 0 })
  a.reload = b.reload = 1.1
  assert.ok(hack(game, b))
  for (let i = 0; i < 64; i++) tick(game, 1 / 60)
  assert.equal(a.attack.target, b)
  assert.equal(b.attack.target, a)
  tick(game, 1 / 60)
  assert.equal(b.team, 0)
  assert.equal(b.attack, null)
  for (let i = 0; i < 60; i++) tick(game, 1 / 60, () => assert.fail('fired after hack'))
  assert.equal(a.attack, null)
  assert.equal(a.hp, a.max)
  assert.equal(b.hp, b.max)
})

test('hold stops the advance, rally moves the formation, hacking cancels focus fire', () => {
  const g = battle(),
    u = g.units[0]
  command(g, 'hold')
  play(g, 1)
  assert.equal(u.x, u.start.x)
  command(g, 'rally', { x: -2, z: 1 })
  play(g, 1)
  assert.equal(u.x, u.start.x)
  assert.equal(g.mode, 'hold')
  finishOrder(g)
  assert.equal(g.mode, 'rally')
  play(g, 1)
  assert.ok(u.x > u.start.x)
  const target = g.units[13]
  command(g, 'focus', target)
  finishOrder(g)
  assert.equal(g.focus, target)
  assert.ok(hack(g, target))
  finishOrder(g)
  assert.equal(target.team, 0)
  assert.equal(g.focus, null)
  assert.equal(g.mode, 'advance')
})

test('borrowing the last opponent does not end a match', () => {
  const g = battle()
  g.units.slice(9).forEach((u) => (u.hp = 0))
  assert.ok(hack(g, g.units[8]))
  finishOrder(g)
  assert.equal(g.units[8].team, 0)
  play(g, 2)
  assert.equal(g.winner, null)
  g.units[8].hp = 0
  tick(g, 1 / 60)
  assert.equal(g.winner, 0)
})

test('time limit compares surviving original armor, including borrowed units', () => {
  const g = battle()
  g.units.forEach((u) => (u.reload = Infinity))
  hack(g, g.units[8])
  finishOrder(g)
  assert.equal(g.units[8].team, 0)
  g.time = LIMIT - 0.01
  g.units[8].until = LIMIT + 1
  g.enemyHack = Infinity
  g.units[0].hp -= 1
  for (const u of g.units) u.reload = 1
  tick(g, 1 / 60)
  assert.equal(g.winner, 1)
})

test('an unattended match ends and well-timed hacks change the outcome', () => {
  const g = battle(),
    player = battle()
  player.inventory.hack = 8 // Exercise a match with enough chips for repeated hacks.
  play(g, LIMIT)
  assert.equal(g.winner, 1)
  for (let i = 0; i < LIMIT && player.winner === null; i++) {
    hack(
      player,
      player.units.find((u) => u.team && u.hp > 0),
    )
    play(player, 1)
  }
  assert.equal(player.winner, 0)
})
