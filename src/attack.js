// The two weight classes share gameplay timing across factions. Retiming each
// side of the contact frame separately keeps the authored impact pose intact.
const fadeTime = 0.13

export function updateAttack(unit, target, dt) {
  const { interval, windup, recovery } = unit
  const attack = unit.attack
  if (attack) {
    if (attack.fade !== undefined || (!attack.struck && attack.target !== target)) {
      // Interrupt the windup if the victim dies, changes sides or reaches cover.
      attack.fade = (attack.fade ?? 1) - dt / fadeTime
      if (attack.fade <= 0) unit.attack = null
      return false
    }
    attack.age += dt
    if (!attack.struck && attack.age + 1e-8 >= windup) {
      attack.struck = true
      attack.age = windup
      unit.reload = interval
      return true
    }
    if (attack.age >= windup + recovery) unit.attack = null
  } else if (target && unit.reload <= windup + 1e-8) {
    unit.attack = { target, age: 0, struck: false }
  }
  return false
}

export function attackPose(unit, clip) {
  const attack = unit.attack
  if (!attack) return null
  const { windup, recovery } = unit
  const { age } = attack
  const frame =
    age <= windup
      ? clip.strike * (age / windup)
      : clip.strike + ((clip.attackFrames - 1 - clip.strike) * (age - windup)) / recovery
  const weight = Math.min(1, age / fadeTime, (windup + recovery - age) / fadeTime)
  return { frame, weight: weight * (attack.fade ?? 1) }
}
