import * as T from 'three'
import { createHacker, createProp } from './player.js'
import { durations, jumping } from './commander.js'
import { distance } from './field.js'
import { boostFor, modelScale } from './boosts.js'

// Keep the dashed route on the same corner graph the commander follows.
function routeLine(color) {
  const geometry = new T.BufferGeometry()
  const points = new T.BufferAttribute(new Float32Array(26 * 3), 3)
  const lengths = new T.BufferAttribute(new Float32Array(26), 1)
  geometry.setAttribute('position', points)
  geometry.setAttribute('lineDistance', lengths)
  const line = new T.Line(
    geometry,
    new T.LineDashedMaterial({
      dashSize: 0.38,
      gapSize: 0.26,
      transparent: true,
      opacity: 0.85,
    }),
  )
  line.material.color = color
  line.frustumCulled = false
  function update(from, to) {
    line.visible = !!to
    if (!to) return
    let count = 0,
      length = 0
    for (let p = from; count < points.count; ) {
      points.setXYZ(count, p.x, 0.085, p.z)
      lengths.setX(count++, length)
      if (p === to) break
      const next = from.navigation.waypoint(p, to)
      if (next === p) break
      length += distance(p, next)
      p = next
    }
    geometry.setDrawRange(0, count)
    points.needsUpdate = lengths.needsUpdate = true
  }
  return { line, update }
}

function taggedDevice(asset, team, teams) {
  const device = createProp(asset, 'device', team, teams)
  device.play('device_blink')
  device.mesh.scale.setScalar(1.5)
  // A luminous halo keeps the small physical puck legible at arena scale.
  const halo = new T.Mesh(new T.TorusGeometry(0.16, 0.023, 6, 24), new T.MeshBasicMaterial())
  halo.material.color = teams[team]
  device.mesh.add(halo)
  return device
}

export function commanderView(asset, team, teams, heights) {
  const actor = createHacker(asset, { team, teams })
  const implant = taggedDevice(asset, team, teams)
  const beacon = taggedDevice(asset, team, teams)
  const dish = createProp(asset, 'dish', team, teams)
  const satellite = createProp(asset, 'dish', team, teams)
  let lastBoost
  const group = new T.Group()
  group.add(actor.mesh, implant.mesh)
  group.add(beacon.mesh, dish.mesh, satellite.mesh)
  const route = routeLine(teams[team])
  group.add(route.line)
  const arm = actor.mesh.getObjectByName('upper_arm_r')
  const elbow = actor.mesh.getObjectByName('forearm_r')
  const hand = actor.mesh.getObjectByName('prop_hand_r')
  const origin = new T.Vector3()
  const dishDuration = asset.animations.find((c) => c.name === 'dish_unfold').duration
  let lastTask,
    lastPhase,
    lastJump,
    lastRally,
    dishTime = 0

  function update(game, dt) {
    const h = game.hackers[team]
    const { focus, rally, boostBeacon: boost } = game.players[team]
    const task = h.task
    const phase = jumping(h, game.time) ? 'jump' : task?.phase ?? (h.moving ? 'run' : 'idle')
    const throwing = phase === 'throw' || phase === 'flight'
    actor.mesh.position.set(h.x, 0, h.z)
    actor.mesh.rotation.y = h.angle
    const changed = phase !== lastPhase || (phase === 'jump' ? lastJump !== h.jumpStart : task !== lastTask)
    if (changed) {
      const clip = throwing ? 'idle' : phase
      actor.layer(throwing ? 'aim' : null)
      actor.play(clip)
      lastJump = h.jumpStart
      lastPhase = phase
      lastTask = task
    }
    // Follow match time even if a network update arrives partway through the jump.
    if (phase === 'jump') actor.action('jump').time = Math.max(0, game.time - h.jumpStart - dt)
    actor.update(dt)
    // Draw the throwing arm back over the aim pose, then extend it on release.
    if (throwing) {
      const pull = phase === 'flight' ? 1 : task.elapsed / durations.throw
      const follow = phase === 'flight' ? Math.max(0, 1 - task.elapsed / durations.flight) : 1
      arm.rotation.x = -0.37 - follow * pull
      elbow.rotation.x = 1.55 + follow * (0.75 * Math.sin(Math.PI * pull) - pull)
      if (phase === 'flight' && changed) hand.getWorldPosition(origin)
    }
    route.update(h, task?.phase === 'run' && (team === game.local || !game.multiplayer) ? task.target : null)
    const stolen = game.units.find((u) => u.hp > 0 && u.team === team && u.until)
    implant.mesh.visible = !!stolen
    if (stolen) {
      const scale = modelScale(boostFor(game, stolen))
      implant.mesh.position.set(stolen.x, heights[stolen.type] * 0.65 * scale, stolen.z + 0.85 * scale)
      implant.update(dt)
    }
    const carrying = !stolen && !focus
    actor.showProp('device', phase === 'throw' || phase === 'plant' || (carrying && phase !== 'flight'))
    satellite.mesh.visible = !!boost
    if (boost) {
      if (boost !== lastBoost) {
        satellite.mesh.position.set(boost.x, 0, boost.z)
        satellite.mesh.rotation.y = h.angle
        satellite.mesh.scale.setScalar(1.5)
        satellite.play('dish_sweep')
      }
      satellite.update(dt)
    }
    lastBoost = boost
    actor.showProp('dish', !rally || phase === 'deploy')
    dish.mesh.visible = !!rally
    if (rally && lastRally !== rally) {
      dish.mesh.position.set(rally.x, 0, rally.z)
      dish.mesh.rotation.y = h.angle
      dish.play('dish_unfold')
      dishTime = dishDuration
    }
    lastRally = rally
    if (rally) {
      if (dishTime > 0 && (dishTime -= dt) <= 0) dish.play('dish_sweep')
      dish.update(dt)
    }

    const flying = phase === 'flight'
    const target = flying ? task.target : focus
    beacon.mesh.visible = !!target && target.hp > 0
    if (beacon.mesh.visible) {
      const pos = beacon.mesh.position
      pos.set(target.x, heights[target.type] * modelScale(boostFor(game, target)) + 0.12, target.z)
      if (flying) {
        const t = task.elapsed / durations.flight
        pos.lerp(origin, 1 - t)
        pos.y += 4 * t * (1 - t) * 1.65
      }
      beacon.update(dt)
    }
  }
  const head = new T.Vector3()
  function labelHeight() {
    return lastPhase === 'jump' ? actor.sockets.head.getWorldPosition(head).y + 0.56 : 1.5
  }
  return { group, update, labelHeight, setSkin: actor.setSkin }
}
