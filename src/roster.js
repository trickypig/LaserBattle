import * as T from 'three'
import { unitProfile } from './factions.js'
import { actions, framePreview, previewPose } from './preview.js'

const statRows = [
  ['Armor', 'max', ''],
  ['Damage', 'damage', ''],
  ['Range', 'reach', ''],
  ['Speed', 'speed', '/s'],
  ['Windup', 'windup', ' s'],
  ['Attack interval', 'interval', ' s'],
]

function unitCard(unit) {
  const card = document.createElement('article')
  const name = unit.type[0].toUpperCase() + unit.type.slice(1)
  card.innerHTML = `
    <h4>${name}<span>${unit.heavy ? 'Heavy' : 'Light'}</span></h4>
    <div class="turntable" tabindex="0" role="slider" aria-label="Rotate ${name}" aria-valuemin="0" aria-valuemax="359" aria-valuenow="0"></div>
    <div class="signature"><strong>${unit.role}</strong> <span>${actions[unit.type]}</span></div>
    <dl>${statRows.map(([label, key, suffix]) => `<div><dt>${label}</dt><dd>${unit[key]}${suffix}</dd></div>`).join('')}</dl>`
  return card
}

function turntable(unit, card) {
  const panel = card.querySelector('.turntable')
  const initial = ['raptor', 'trihorn', 'stegosaur', 'centipede', 'viper'].includes(unit.type)
    ? 2.06
    : 2.55
  let angle = 0,
    drag = null
  function rotate(degrees) {
    angle = ((degrees % 360) + 360) % 360
    panel.setAttribute('aria-valuenow', String(Math.floor(angle)))
  }
  panel.onpointerdown = (e) => {
    if (!e.isPrimary || e.button !== 0) return
    drag = { x: e.clientX, angle }
    panel.setPointerCapture(e.pointerId)
  }
  panel.onpointermove = (e) => {
    if (drag && panel.hasPointerCapture(e.pointerId))
      rotate(drag.angle + ((e.clientX - drag.x) * 180) / panel.clientWidth)
  }
  panel.onlostpointercapture = () => (drag = null)
  panel.ondblclick = () => rotate(0)
  panel.onkeydown = (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') rotate(angle - 15)
    else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') rotate(angle + 15)
    else if (e.key === 'Home') rotate(0)
    else if (e.key === 'End') rotate(359)
    else return
    e.preventDefault()
  }
  return {
    unit,
    card,
    panel,
    get yaw() {
      return initial + T.MathUtils.degToRad(angle)
    },
  }
}

export function createRoster() {
  const container = document.querySelector('#roster')
  const lineup = document.querySelector('#lineup')
  const canvas = document.querySelector('#previews')
  const controls = [...container.querySelectorAll('[data-clip]')]
  let entries = [],
    faction,
    renderer,
    mode = 'auto',
    elapsed = 0
  for (const button of controls)
    button.onclick = () => {
      mode = button.dataset.clip
      elapsed = 0
      controls.forEach((b) => b.setAttribute('aria-pressed', String(b === button)))
    }

  function select(next) {
    container.hidden = false
    document.querySelector('#setup').classList.add('inspecting')
    if (faction === next) return
    faction = next
    elapsed = 0
    document.querySelector('#roster-title').textContent = faction.name + ' roster'
    for (const entry of entries) {
      entry.bot?.mesh.material.dispose()
      entry.card.remove()
    }
    entries = faction.roster.map((_, slot) => {
      const unit = { ...unitProfile(faction, slot), team: 0, home: 0, index: slot, x: 0, z: 0, hit: 0 }
      const card = unitCard(unit)
      lineup.append(card)
      return turntable(unit, card)
    })
  }

  // One transparent surface for all four models, including the mobile 2x2 layout.
  function draw(view, dt) {
    if (!faction || !lineup.clientWidth) return
    if (!renderer) {
      renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true })
      renderer.autoClear = false
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    }
    const width = lineup.clientWidth,
      height = lineup.clientHeight
    const scale = renderer.getPixelRatio()
    if (canvas.width !== Math.floor(width * scale) || canvas.height !== Math.floor(height * scale))
      renderer.setSize(width, height, false)
    renderer.setScissorTest(false)
    renderer.clear()
    renderer.setScissorTest(true)
    elapsed += dt
    let motion
    for (const entry of entries) {
      const { panel, unit, yaw } = entry
      if (!entry.bot) {
        entry.bot = view.previewRobot(unit, faction)
        entry.bot.mesh.scale.setScalar(1)
        entry.bot.mesh.frustumCulled = false
        entry.camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 80)
      }
      const { bot, camera } = entry
      const pose = previewPose(unit, mode, elapsed)
      motion = pose.motion
      unit.attack = pose.attack
      unit.angle = yaw
      bot.update(unit, dt, elapsed, pose.phase)
      bot.mesh.position.set(0, 0.045 * Math.sin(3 * elapsed + unit.index), 0)
      const w = panel.offsetWidth,
        h = panel.offsetHeight
      if (!w || !h) continue
      if (yaw !== entry.lastYaw || w / h !== entry.aspect) {
        framePreview(camera, bot.mesh, yaw, w / h)
        entry.lastYaw = yaw
        entry.aspect = w / h
      }
      const x = panel.offsetLeft,
        y = height - panel.offsetTop - h
      renderer.setScissor(x, y, w, h)
      renderer.setViewport(x, y, w, h)
      renderer.render(bot.mesh, camera)
    }
    if (container.dataset.motion !== motion) container.dataset.motion = motion
  }
  return { select, draw }
}
