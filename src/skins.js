// Player hacker skins. Outfits are muted on purpose: players are subdued humans,
// and only the team-coloured accent (not choosable) glows. Skin tone is chosen
// separately so picking an outfit never changes the character's skin.

export const OUTFIT_SLOTS = ['jacket', 'trousers', 'gear', 'trim', 'visor']

export const outfits = {
  charcoal: { jacket: '#2c2e33', trousers: '#23262c', gear: '#1b1d1a', trim: '#50535a', visor: '#0c0f13' },
  urban: { jacket: '#4a4d52', trousers: '#2f3237', gear: '#232527', trim: '#6b6e72', visor: '#101316' },
  desert: { jacket: '#6b5d48', trousers: '#4d4436', gear: '#3a3329', trim: '#6e6656', visor: '#14110d' },
  navy: { jacket: '#1d2638', trousers: '#1a1f2b', gear: '#151922', trim: '#4b5466', visor: '#0b0e14' },
  forest: { jacket: '#2f3a2b', trousers: '#262c23', gear: '#1d211a', trim: '#565c4c', visor: '#0d100c' },
}

// Light to dark.
export const tones = ['#f1d3bd', '#e3b799', '#d09a77', '#b97f5c', '#9c6544', '#7d4e33', '#5e3a26', '#40281b']

export const DEFAULT_SKIN = { outfit: 'charcoal', tone: 3 }

const HEX = /^#[0-9a-f]{6}$/i

export function skinColors(outfit, tone) {
  let base
  if (typeof outfit === 'string') {
    if (!Object.hasOwn(outfits, outfit)) throw Error('Unknown outfit: ' + outfit)
    base = outfits[outfit]
  } else base = { ...outfits.charcoal, ...outfit }
  for (const slot of OUTFIT_SLOTS)
    if (!HEX.test(base[slot])) throw Error('Bad colour for ' + slot + ': ' + base[slot])
  if (!Number.isInteger(tone) || tone < 0 || tone >= tones.length) throw Error('Unknown tone: ' + tone)
  const colors = {}
  for (const slot of OUTFIT_SLOTS) colors[slot] = base[slot]
  colors.skin = tones[tone]
  return colors
}
