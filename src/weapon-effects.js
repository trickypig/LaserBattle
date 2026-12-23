import * as T from 'three'
import { explosion } from './explosion.js'

const weapons = {
  bastion: 'cannon', cyclops: 'cannon', trihorn: 'cannon',
  stalker: 'rail', reaper: 'rail', viper: 'rail',
  enforcer: 'burst', dragonfly: 'burst', mantis: 'burst',
  centipede: 'lance', stegosaur: 'lance', raptor: 'lance',
}
const styles = {
  cannon: { width: 0.22, length: 2.8, travel: 0.12, sparks: 16 },
  rail:   { width: 0.065, length: Infinity, travel: 0, sparks: 10 },
  burst:  { width: 0.095, length: 0.95, travel: 0.085, sparks: 5 },
  lance:  { width: 0.13, length: 2, travel: 0.08, sparks: 8 },
}
const up = new T.Vector3(0, 1, 0)
const white = new T.Color(2.2, 2.2, 2.2)
const hot = new T.Color(1.8, 0.54, 0.09)
const electric = new T.Color(0.28, 0.86, 2)
const gold = new T.Color(2, 1.15, 0.14)

// Two instanced draws cover every bolt and ember, including simultaneous volleys.
export function weaponEffects(scene) {
  const transform = new T.Object3D()
  const color = new T.Color()
  const path = new T.Vector3()
  function batch(geometry, capacity) {
    const mesh = new T.InstancedMesh(geometry, new T.MeshBasicMaterial({
      transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    }), capacity)
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    mesh.count = 0
    mesh.frustumCulled = false
    scene.add(mesh)
    return mesh
  }
  const beams = batch(new T.CylinderGeometry(1, 1, 1, 8), 192)
  const embers = batch(new T.OctahedronGeometry(1), 768)
  const shots = [], particles = [], blasts = []
  function destroy(origin, tint, size) {
    let blast = blasts.find(b => !b.group.visible)
    if (!blast) {
      blast = explosion(scene)
      blasts.push(blast)
    }
    blast.start(origin, tint, size)
    for (let i = 0; i < 32; i++) {
      const velocity = new T.Vector3().randomDirection().multiplyScalar((4 + Math.random() * 6) * size)
      velocity.y = Math.abs(velocity.y) * 0.7 + 1
      particles.push({ pos: origin.clone(), velocity, age: 0, duration: 0.32 + Math.random() * 0.46,
        width: 0.05 + Math.random() * 0.045, tint: i % 3 ? hot : tint, arc: true })
    }
  }
  function stamp(mesh, tint) {
    if (mesh.count >= mesh.instanceMatrix.count) return
    transform.updateMatrix()
    mesh.setMatrixAt(mesh.count, transform.matrix)
    mesh.setColorAt(mesh.count++, tint)
    mesh.instanceMatrix.needsUpdate = true
    mesh.instanceColor.needsUpdate = true
  }
  function fire(unit, origin, target, tint, scale = 1, targetScale = 1) {
    const style = styles[weapons[unit.type]]
    const aim = target.clone().sub(origin)
    const distance = aim.length()
    if (distance < 0.001) return
    aim.divideScalar(distance)
    const twin = weapons[unit.type] === 'burst'
    for (let i = 0; i < (twin ? 2 : 1); i++) {
      const start = origin.clone()
      let direction = aim, length = distance
      if (unit.type === 'enforcer') {
        // Recoiled muzzle centers at the two shot markers, in world units.
        const yaw = unit.angle ?? Math.atan2(-aim.x, -aim.z)
        start.set(i ? -0.6 : 0.6, 0.07, -1.28).multiplyScalar(scale).applyAxisAngle(up, yaw).add(origin)
        direction = target.clone().sub(start)
        length = direction.length()
        if (length < 0.001) continue
        direction.divideScalar(length)
      } else if (twin) start.addScaledVector(path.crossVectors(up, direction), (i ? 0.15 : -0.15) * scale)
      const orientation = new T.Quaternion().setFromUnitVectors(up, direction)
      // A short approach to the near armor face keeps the flash outside the body.
      const range = Math.max(length * 0.6, length - 0.48 * targetScale)
      shots.push({ start, direction, orientation, range, style, tint: tint.clone(),
        width: style.width * scale * Math.sqrt(unit.damage / 7), age: -i * 0.07, impacted: false })
    }
  }
  function shortCircuit(unit, height) {
    const side = Math.random() * Math.PI
    for (let i = 0; i < 14; i++) {
      const angle = side + (i % 2) * Math.PI + (Math.random() - 0.5) * 2.4
      const dx = Math.sin(angle), dz = Math.cos(angle)
      const speed = 4 + Math.random() * 5
      const pos = new T.Vector3(unit.x + dx * 0.58, height * 0.76, unit.z + dz * 0.58)
      const velocity = new T.Vector3(dx * speed, 1 + Math.random() * 6, dz * speed)
      particles.push({ pos, velocity, age: 0, duration: 0.36 + Math.random() * 0.18,
        width: 0.074 + Math.random() * 0.045, tint: i % 3 ? gold : electric, arc: true })
    }
  }
  function impact(shot) {
    const point = shot.start.clone().addScaledVector(shot.direction, shot.range)
    for (let i = 0; i < shot.style.sparks; i++) {
      const velocity = new T.Vector3().randomDirection().multiplyScalar(3 + Math.random() * 5)
      velocity.addScaledVector(shot.direction, -2.4)
      velocity.y = Math.abs(velocity.y) + 1.5
      const duration = 0.24 + Math.random() * 0.28
      particles.push({ pos: point.clone(), velocity, age: 0, duration,
        width: 0.028 + Math.random() * 0.035, tint: i % 3 ? hot : shot.tint })
    }
  }
  function update(dt) {
    for (const blast of blasts) blast.update(dt)
    beams.count = embers.count = 0
    for (let i = shots.length - 1; i >= 0; i--) {
      const shot = shots[i]
      shot.age += dt
      if (shot.age < 0) continue
      const { style, range, width } = shot
      const after = shot.age - style.travel
      if (after >= 0 && !shot.impacted) {
        impact(shot)
        shot.impacted = true
      }
      const fade = 1 - Math.max(0, after) / (style.travel ? 0.075 : 0.16)
      if (fade <= 0) { shots.splice(i, 1); continue }
      const head = style.travel ? range * Math.min(1, shot.age / style.travel) : range
      const length = Math.min(head, style.length) * fade
      transform.position.copy(shot.start).addScaledVector(shot.direction, head - length / 2)
      transform.quaternion.copy(shot.orientation)
      transform.scale.set(width * 1.8, length, width * 1.8)
      stamp(beams, color.copy(shot.tint).multiplyScalar(0.65 * fade))
      transform.scale.set(width * 0.58, length, width * 0.58)
      stamp(beams, color.copy(white).multiplyScalar(fade))
    }
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i]
      p.age += dt
      if (p.age >= p.duration || p.pos.y <= 0) { particles.splice(i, 1); continue }
      const remaining = 1 - p.age / p.duration
      const life = p.arc ? Math.sqrt(remaining) : remaining
      p.velocity.y -= 19 * dt
      p.pos.addScaledVector(p.velocity, dt)
      transform.position.copy(p.pos)
      transform.quaternion.setFromUnitVectors(up, path.copy(p.velocity).normalize())
      const length = 0.035 + p.velocity.length() * (p.arc ? 0.057 : 0.031) * life
      transform.scale.set(p.width * life, length, p.width * life)
      stamp(embers, color.copy(p.tint).lerp(white, life ** 3).multiplyScalar(life))
    }
  }
  function clear() {
    for (const blast of blasts) blast.group.visible = false
    shots.length = particles.length = 0
    beams.count = embers.count = 0
  }
  return { fire, destroy, shortCircuit, update, clear,
    get exploding() { return blasts.some(b => b.group.visible) },
  }
}
