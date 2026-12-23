import { distance, maps } from './field.js'
import { boosts } from './boosts.js'

export const lootNames = {
  hack: 'Override Chip',
  speed: 'Speed satellite',
  power: 'Power satellite',
  shield: 'Shield satellite',
}
export const CAPTURE_DURATION = 1.45
const items = Object.keys(lootNames)
export const lootColor = item => boosts[item]?.color ?? '#ffcf62'
const sites = [[-20, -4], [-18, 4], [-12, -12], [-10, 5], [-2, -7], [1, 11],
  [5, 5.5], [12, -5], [19, 1], [22, 11]]

export const inventory = () => ({ hack: 1, speed: 0, power: 0, shield: 0 })

export function createLoot(map = maps[0]) {
  return {
    crates: (map.crateSites ?? sites).map(([x, z], i) => {
      const scale = map.field.width / maps[0].field.width
      const site = map.crateSites ? { x, z } : map === maps[1] && (i === 4 || i === 5)
        ? { x: 0, z: i === 4 ? -9 : 9 }
        : map.hackers.fitToField({ x: x * scale, z: z * scale })
      return { ...site, item: null, until: 0, capture: null }
    }),
    nextCrate: 3,
  }
}

export function updateLoot(game, emit, random = Math.random) {
  for (const crate of game.crates) {
    if (crate.capture && game.time - crate.capture.start >= CAPTURE_DURATION) crate.capture = null
    if (!crate.item) continue
    if (game.time >= crate.until) crate.item = null
    else {
      const side = game.hackers.findIndex(h => (game.multiplayer || !h.team) && distance(h, crate) <= 1.15)
      if (side < 0) continue
      const item = crate.item
      crate.capture = { item, start: game.time }
      crate.item = null
      game.players[side].inventory[item]++
      if (game.multiplayer) emit('pickup', item, side)
      else emit('pickup', item)
    }
  }
  if (game.time < game.nextCrate) return
  const inactive = game.crates.filter(c => !c.item && !c.capture)
  if (inactive.length) {
    const crate = inactive[Math.floor(random() * inactive.length)]
    crate.item = items[Math.floor(random() * items.length)]
    crate.until = game.time + 18
  }
  game.nextCrate = game.time + 4 + random() * 3
}
