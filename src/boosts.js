import { distance } from './field.js'

export const BEACON_RADIUS = 7
export const BEACON_DURATION = 12
export const boosts = {
  speed: { label: 'Speed', color: '#42e8ff', multiplier: 1.6 },
  power: { label: 'Power', color: '#ff9862', multiplier: 1.5, scale: 1.5 },
  shield: { label: 'Shield', color: '#ab9cff', multiplier: 0.6 },
}
export const modelScale = boost => boost === 'power' ? boosts.power.scale : 1
export const isBoost = mode => Object.hasOwn(boosts, mode)
export function boostFor(game, unit) {
  const b = game.players[unit.team].boostBeacon
  return b && b.until > game.time && unit.team === b.team && distance(unit, b) <= BEACON_RADIUS ? b.mode : null
}
