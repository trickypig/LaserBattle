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

// The formation uses the first two slots for heavy units. Keep combat and
// the team preview on the same profile as individual units gain new stats.
const classes = [
  { max: 110, damage: 4.5, reach: 6.4, speed: 2.28, interval: 1.08, windup: 0.35, recovery: 0.65 },
  { max: 176, damage: 7, reach: 8.5, speed: 1.58, interval: 1.6, windup: 0.5, recovery: 1 },
]

export function unitProfile(faction, slot) {
  const heavy = Number(slot < 2)
  return { type: faction.roster[slot], heavy, ...classes[heavy] }
}
