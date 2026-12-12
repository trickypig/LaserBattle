import * as T from 'three'

export const actions = {
  stalker: 'Probe strike',
  centipede: 'Pincer snap',
  mantis: 'Twin slash',
  dragonfly: 'Diving strike',
  trihorn: 'Lance charge',
  stegosaur: 'Tail sweep',
  raptor: 'Pouncing bite',
  viper: 'Cobra strike',
  bastion: 'Siege salvo',
  cyclops: 'Maul slam',
  enforcer: 'Rotary burst',
  reaper: 'Scythe sweep',
}

// Cycle synchronizes the poses for comparison. Attack loops at battle speed.
export function previewPose(unit, mode, seconds) {
  if (mode === 'attack') {
    const age = seconds % unit.interval
    const attack = age < unit.windup + unit.recovery ? { age } : null
    return { motion: 'attack', phase: unit.type === 'dragonfly' ? seconds / 3 : 0, attack }
  }
  let time = seconds % 7
  if (mode === 'idle') time = 0
  if (mode === 'move') time = 2 + (seconds % 3)
  const motion = time < 2 ? 'idle' : time < 5 ? 'move' : 'attack'
  const movingTime = Math.min(3, Math.max(0, time - 2))
  // Dragonfly hovers even when stationary. Speed up its wings during movement.
  const phase =
    unit.type === 'dragonfly'
      ? seconds / 3 + movingTime / 3
      : mode === 'move'
        ? seconds * unit.stridesPerSecond
        : (movingTime * (unit.heavy ? 2 : 3)) / 3
  let attack = null
  if (motion === 'attack') {
    const t = time - 5
    const age = t < 0.8 ? (unit.windup * t) / 0.8 : unit.windup + (unit.recovery * (t - 0.8)) / 1.2
    attack = { age }
  }
  return { motion, phase, attack }
}

// Keep a fixed camera throughout the loop, including extended limbs and tails.
// The same transform texture drives the battle and these four previews.
const envelopes = new WeakMap()
function envelope(mesh) {
  const geometry = mesh.geometry
  if (envelopes.has(geometry)) return envelopes.get(geometry)
  const { data, width, height } = mesh.material.uniforms.poses.value.image
  const boxes = Array.from({ length: width / 4 }, () => new T.Box3())
  const { position, bone } = geometry.attributes
  const v = new T.Vector3()
  for (let i = 0; i < position.count; i++)
    boxes[bone.getX(i)].expandByPoint(v.fromBufferAttribute(position, i))
  const matrix = new T.Matrix4()
  const points = new Float32Array(boxes.length * height * 8 * 3)
  let n = 0
  for (let frame = 0; frame < height; frame++) {
    boxes.forEach(({ min, max }, i) => {
      matrix.fromArray(data, (frame * boxes.length + i) * 16)
      for (let j = 0; j < 8; j++) {
        v.set(j & 1 ? min.x : max.x, j & 2 ? min.y : max.y, j & 4 ? min.z : max.z).applyMatrix4(matrix)
        v.toArray(points, n)
        n += 3
      }
    })
  }
  envelopes.set(geometry, points)
  return points
}

export function framePreview(camera, mesh, yaw, aspect) {
  const points = envelope(mesh)
  const angle = 0.26
  camera.position.set(0, 30 * Math.sin(angle), 30 * Math.cos(angle))
  camera.lookAt(0, 0, 0)
  camera.updateMatrixWorld()
  const projection = new T.Matrix4().multiplyMatrices(
    camera.matrixWorldInverse,
    new T.Matrix4().makeRotationY(yaw),
  )
  const bounds = new T.Box3(),
    v = new T.Vector3()
  for (let i = 0; i < points.length; i += 3)
    bounds.expandByPoint(v.fromArray(points, i).applyMatrix4(projection))
  const size = bounds.getSize(new T.Vector3()),
    center = bounds.getCenter(v)
  const h = Math.max(size.y, size.x / aspect) * 1.1,
    w = h * aspect
  camera.left = center.x - w / 2
  camera.right = center.x + w / 2
  camera.top = center.y + h / 2
  camera.bottom = center.y - h / 2
  camera.updateProjectionMatrix()
}
