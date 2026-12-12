export const factions = {
  night: {
    name: 'Night Relay',
    color: '#20ebff',
    accent: '#ff56ba',
    armor: '#121b30',
    trim: '#475773',
    crest:
      'M1 4 16 14 20 26 6 17zM41 4 26 14 22 26 36 17zM7 21 18 29 20 39 10 31zM35 21 24 29 22 39 32 31zM21 2 25 10 21 18 17 10z',
    roster: ['stalker', 'centipede', 'mantis', 'dragonfly'],
  },
  feral: {
    name: 'Feral Circuit',
    color: '#86ff50',
    accent: '#ff8b30',
    armor: '#23381c',
    trim: '#86603a',
    crest:
      'M1 4 14 10 19 25 7 17zM41 4 28 10 23 25 35 17zM21 1 26 10 21 21 16 10zM8 21 21 30 34 21 28 35 21 41 14 35z',
    roster: ['trihorn', 'stegosaur', 'raptor', 'viper'],
  },
  redline: {
    name: 'Redline Legion',
    color: '#ff3458',
    accent: '#ffebdf',
    armor: '#212535',
    trim: '#475773',
    crest: 'M1 3 21 11 41 3 37 15 21 22 5 15zM6 19 21 26 36 19 33 28 21 39 9 28z',
    roster: ['bastion', 'cyclops', 'enforcer', 'reaper'],
  },
}

export const types = Object.values(factions).flatMap((faction) => faction.roster)

// Each roster totals 572 armor before doubling up for deployment. Timeouts
// compare remaining armor, so all teams start with the same budget.
const profiles = {
  stalker:   { role: 'Marksman',    positioning: 'support', heavy: 1, max: 164, damage: 7.5, reach: 9.5, speed: 1.55, interval: 1.8, windup: 0.5 },
  centipede: { role: 'Bulwark',     positioning: 'front', heavy: 1, max: 202, damage: 4, reach: 6.8, speed: 1.85, interval: 1.1, windup: 0.35 },
  mantis:    { role: 'Duelist',     positioning: 'flank', heavy: 0, max: 118, damage: 4, reach: 5.3, speed: 2.55, interval: 0.85, windup: 0.25 },
  dragonfly: { role: 'Scout',       positioning: 'flank', heavy: 0, max: 88, damage: 4, reach: 6.9, speed: 3.1, interval: 1, windup: 0.3 },

  trihorn:   { role: 'Linebreaker', positioning: 'front', heavy: 1, max: 196, damage: 9, reach: 5.9, speed: 2, interval: 1.75, windup: 0.55 },
  stegosaur: { role: 'Anchor',      positioning: 'support', heavy: 1, max: 174, damage: 7, reach: 8.1, speed: 1.45, interval: 1.7, windup: 0.6 },
  raptor:    { role: 'Hunter',      positioning: 'flank', heavy: 0, max: 106, damage: 6.5, reach: 4.8, speed: 2.95, interval: 1.2, windup: 0.3 },
  viper:     { role: 'Ambusher',    positioning: 'flank', heavy: 0, max: 96, damage: 5, reach: 8.3, speed: 2.25, interval: 1.35, windup: 0.2 },

  bastion:   { role: 'Siege tank',  positioning: 'support', heavy: 1, max: 214, damage: 9, reach: 9, speed: 1.15, interval: 2.25, windup: 0.5 },
  cyclops:   { role: 'Bruiser',     positioning: 'front', heavy: 1, max: 156, damage: 11, reach: 5.6, speed: 1.9, interval: 2, windup: 0.7 },
  enforcer:  { role: 'Gunner',      positioning: 'front', heavy: 0, max: 124, damage: 3, reach: 6.6, speed: 2.1, interval: 0.75, windup: 0.25 },
  reaper:    { role: 'Sniper',      positioning: 'support', heavy: 0, max: 78, damage: 8.5, reach: 9.8, speed: 1.95, interval: 2.1, windup: 0.65 },
}

export function unitProfile(faction, slot) {
  const type = faction.roster[slot]
  const profile = profiles[type]
  // Leave a short rest after recovery before the next windup.
  return {
    type,
    ...profile,
    recovery: profile.interval - profile.windup - 0.1,
    // Preserve the original ratio of movement speed to gait frequency.
    stridesPerSecond: profile.speed / 1.64,
  }
}
