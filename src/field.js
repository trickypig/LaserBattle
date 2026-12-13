export const field = { width: 56, depth: 34, limitX: 24, limitZ: 13 }
export const clearance = 1.65
export const obstacles = [-1, 1].flatMap((side) => [
  { x: side * 6, z: 0, width: 2.4, depth: 5.6 },
  { x: side * 8.2, z: -9.4, width: 4.2, depth: 2.4, height: 8.4 },
  { x: side * 8.2, z: 9.4, width: 4.2, depth: 2.4, height: 6.8 },
  { x: side * 17, z: -8, width: 3.6, depth: 3, height: 9.8 },
  { x: side * 17, z: 8, width: 3.6, depth: 3, height: 8.1 },
])

export const distance = (a, b) => Math.hypot(a.x - b.x, a.z - b.z)

function navigation(field, obstacles, clearance) {
  // Separating axes for a segment and an axis-aligned box: X, Z and the
  // segment normal. Touching a corner blocks the beam, even for parallel rays.
  function clear(a, b, padding) {
    const dx = (b.x - a.x) / 2,
      dz = (b.z - a.z) / 2
    for (const block of obstacles) {
      const x = a.x + dx - block.x,
        z = a.z + dz - block.z
      const w = block.width / 2 + padding,
        h = block.depth / 2 + padding
      if (Math.abs(x) > w + Math.abs(dx) + 1e-9 || Math.abs(z) > h + Math.abs(dz) + 1e-9) continue
      if (Math.abs(x * dz - z * dx) <= w * Math.abs(dz) + h * Math.abs(dx) + 1e-9) return false
    }
    return true
  }

  const canSee = (a, b) => clear(a, b, 0)
  const canWalk = (a, b) => clear(a, b, clearance)
  // Project formation slots and crowd displacement onto open ground. The
  // expanded footprints are disjoint and inside the playable perimeter.
  function fitToField(p) {
    p.x = Math.max(-field.limitX, Math.min(p.x, field.limitX))
    p.z = Math.max(-field.limitZ, Math.min(p.z, field.limitZ))
    for (const block of obstacles) {
      const dx = p.x - block.x,
        dz = p.z - block.z
      const overlapX = block.width / 2 + clearance + 0.001 - Math.abs(dx)
      const overlapZ = block.depth / 2 + clearance + 0.001 - Math.abs(dz)
      if (overlapX <= 0 || overlapZ <= 0) continue
      if (overlapX < overlapZ) p.x += dx < 0 ? -overlapX : overlapX
      else p.z += dz < 0 ? -overlapZ : overlapZ
    }
    return p
  }

  // Static cover lets every robot share a small graph of walkable corners.
  // Bake shortest distances once, then attach the moving endpoints per query.
  const corners = obstacles.flatMap((block) =>
    [-1, 1].flatMap((sx) =>
      [-1, 1].map((sz) => ({
        x: block.x + sx * (block.width / 2 + clearance + 0.1),
        z: block.z + sz * (block.depth / 2 + clearance + 0.1),
      })),
    ),
  )
  const costs = corners.map((a) => corners.map((b) => (canWalk(a, b) ? distance(a, b) : Infinity)))
  for (let k = 0; k < corners.length; k++)
    for (const row of costs)
      for (let j = 0; j < row.length; j++) row[j] = Math.min(row[j], row[k] + costs[k][j])

  function waypoint(from, to) {
    if (canWalk(from, to)) return to
    const finish = corners.map((c) => (canWalk(c, to) ? distance(c, to) : Infinity))
    let next = from,
      best = Infinity
    for (let i = 0; i < corners.length; i++) {
      const c = corners[i]
      if (!canWalk(from, c)) continue
      const start = distance(from, c)
      if (start < 0.001) continue
      for (let j = 0; j < corners.length; j++) {
        const cost = start + costs[i][j] + finish[j]
        if (cost < best) {
          next = c
          best = cost
        }
      }
    }
    return next
  }
  return { canSee, canWalk, fitToField, waypoint }
}

const boulevard = navigation(field, obstacles, clearance)
export const { canSee, canWalk, fitToField, waypoint } = boulevard

// Gaps between the paired towers are 2 units wide. Robots route around the
// combined block, while shots and Hackers use the individual tower footprints.
const district = { width: 70, depth: 44, limitX: 31, limitZ: 19 }
const blocks = [-9, 9].map(z => ({ x: 0, z, width: 10, depth: 7 }))
const towers = blocks.flatMap(({ z, depth }) => [-3, 3].map(x => ({
  x, z, width: 4, depth, height: x * z > 0 ? 9.2 : 7,
})))
const outlying = [-1, 1].flatMap(side => [
  { x: side * 12, z: 0, width: 2.4, depth: 5.6 },
  { x: side * 18, z: -13, width: 4.6, depth: 3.5, height: 9.8 },
  { x: side * 18, z: 13, width: 4.6, depth: 3.5, height: 7.8 },
])
const districtCover = [...outlying, ...towers]
const footpaths = navigation(district, districtCover, 0.42)
const streets = navigation(district, [...outlying, ...blocks], clearance)

// Parallel avenues run between three staggered rows of blocks. The central
// blocks have east-west service passages too narrow for a robot to turn into.
const grid = { width: 80, depth: 52, limitX: 37, limitZ: 23 }
const spine = [-19, 0, 19].map(x => ({ x, z: 0, width: 11, depth: 8 }))
const gatehouses = spine.flatMap(({ x, width }) => [-2.5, 2.5].map(z => ({
  x, z, width, depth: 3, height: z < 0 ? 8.8 : 6.5,
})))
const frontage = [-13, 13].flatMap(z => [-27, -9, 9, 27].map(x => ({
  x, z, width: 11.5, depth: 6.8, height: Math.abs(x) === 9 ? 10.2 : 7.4,
})))
const gridCover = [...frontage, ...gatehouses]
const gridFootpaths = navigation(grid, gridCover, 0.42)
const gridStreets = navigation(grid, [...frontage, ...spine], clearance)

export const maps = [
  { name: 'Neon Boulevard', field, obstacles, robots: boulevard, hackers: boulevard },
  { name: 'Switchback District', field: district, obstacles: districtCover,
    robots: { ...streets, canSee: footpaths.canSee }, hackers: footpaths },
  { name: 'Lantern Grid', field: grid, obstacles: gridCover,
    robots: { ...gridStreets, canSee: gridFootpaths.canSee }, hackers: gridFootpaths,
    crateSites: [[-34, 5], [-18, -13], [-9, 7], [-9, -20], [-19, 0],
      [19, 0], [9, 20], [9, -7], [18, 13], [34, -5]] },
]
