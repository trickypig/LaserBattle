// Dev-only preview of the player hacker: npm run dev, then open /hacker.html.
// Shows the hacker next to an Enforcer for scale, at the game's overhead camera or a
// close follow camera, with keys to cycle clips, outfits, tones and team.
import * as T from 'three'
import { arena } from './arena.js'
import { factions } from './factions.js'
import { loadUnit, pad, paint, post, sizes } from './renderer.js'
import { createHacker, createProp, hackerMaterial, loadHackerAsset } from './player.js'
import { outfits, tones } from './skins.js'

const CLIPS = ['idle', 'run', 'dodge_l', 'dodge_r', 'plant', 'deploy']
const params = new URLSearchParams(location.search)
const classic = params.get('model') === '1'
if (!classic) CLIPS.push('jump')
const swatches = {
  charcoal: '#30333a', urban: '#b9c7d0', desert: '#ba8a56',
  navy: '#325f99', forest: '#61754a', crimson: '#b32538',
}
const OUTFITS = Object.keys(outfits)
const HELP = `M model · 1–${CLIPS.length} or C clip · A aim · Y team · P props · V camera · R turntable · O outfit` +
  (classic ? ' · K tone' : '')

const canvas = document.querySelector('#view')
const hud = document.querySelector('#hud')
const renderer = new T.WebGLRenderer({ canvas, antialias: false })
const stage = new T.Scene(),
  actors = new T.Scene()
const camera = new T.PerspectiveCamera(34, 1, 0.1, 180)
const reflection = new T.WebGLRenderTarget(1, 1)
const bloom = post(renderer)
const { horizon, setColors } = arena(stage, reflection.texture)
const sides = [factions.night, factions.redline]
const teams = sides.map((side) => paint(side.color))
setColors(sides.map((side) => side.color))

const url = classic ? import.meta.env.BASE_URL + 'players/hacker.glb' : undefined
const [asset, enforcerAsset] = await Promise.all([loadHackerAsset(url), loadUnit('enforcer')])

const cameras = ['overhead', 'follow', 'close']
const state = { clip: 0, aim: false, outfit: 0, tone: 3, team: 0, props: true, camera: classic ? 0 : 2, spin: false }
const home = new T.Vector3(0, 0, 3)
const hacker = createHacker(asset, { outfit: OUTFITS[0], tone: state.tone, team: 0, teams })
hacker.mesh.position.copy(home)
hacker.mesh.rotation.y = Math.PI - 0.5 // face the overhead camera, three-quarter
actors.add(hacker.mesh)
hacker.play('idle')

const picker = document.querySelector('#outfits')
function selectOutfit(index) {
  state.outfit = index
  hacker.setSkin(OUTFITS[index], state.tone)
  if (!classic) {
    for (const [i, button] of Array.from(picker.children).entries())
      button.setAttribute('aria-pressed', String(i === index))
    params.set('outfit', OUTFITS[index])
    history.replaceState(null, '', '?' + params)
  }
  show()
}
if (!classic) {
  OUTFITS.forEach((name, index) => {
    const button = document.createElement('button')
    button.textContent = name
    button.style.setProperty('--swatch', swatches[name])
    button.addEventListener('click', () => selectOutfit(index))
    picker.append(button)
  })
  selectOutfit(Math.max(0, OUTFITS.indexOf(params.get('outfit'))))
}

const ring = pad()
ring.scale.setScalar(1.2)
ring.position.set(home.x, 0.02, home.z)
stage.add(ring)

// The Enforcer's first walk frame, lit like the hacker, purely for scale.
const enforcer = new T.Mesh(enforcerAsset.geo, hackerMaterial(paint(factions.redline.armor), false, teams[1], 0.3))
enforcer.scale.setScalar(sizes.enforcer)
enforcer.position.set(home.x + 2.6, 0, home.z)
enforcer.rotation.y = Math.PI + 0.35
actors.add(enforcer)
const enforcerRing = pad()
enforcerRing.scale.setScalar(4.52)
enforcerRing.position.set(enforcer.position.x, 0.02, enforcer.position.z)
enforcerRing.material.uniforms.color.value = teams[1]
stage.add(enforcerRing)

// A planted device under the Enforcer's scanner, facing the camera (+Z), and a deployed dish.
const device = createProp(asset, 'device', 0, teams)
device.mesh.position.set(enforcer.position.x + 0.29, 1.7, enforcer.position.z + 0.8)
device.mesh.rotation.y = Math.PI
device.play('device_blink')
actors.add(device.mesh)
const dish = createProp(asset, 'dish', 0, teams)
dish.mesh.position.set(home.x - 1.5, 0, home.z + 0.3)
dish.mesh.rotation.y = Math.PI - 0.3
dish.play('dish_unfold')
actors.add(dish.mesh)
let dishTimer = 1.2

function playClip() {
  const name = CLIPS[state.clip]
  hacker.play(name, () => {
    // Preview only: the game would spawn the world copy here and keep it hidden.
    if (name === 'plant') hacker.showProp('device', false)
    if (name === 'deploy') hacker.showProp('dish', false)
    setTimeout(() => {
      hacker.showProp('device', state.props)
      hacker.showProp('dish', state.props)
    }, 1200)
    if (CLIPS[state.clip] === name) {
      state.clip = 0
      hacker.play('idle')
      show()
    }
  })
}

const keys = {
  m() {
    location.search = classic ? '?model=2' : '?model=1'
  },
  c() {
    state.clip = (state.clip + 1) % CLIPS.length
    playClip()
  },
  a() {
    state.aim = !state.aim
    hacker.layer(state.aim ? 'aim' : null)
  },
  o() {
    selectOutfit((state.outfit + 1) % OUTFITS.length)
  },
  k() {
    if (!classic) return
    state.tone = (state.tone + 1) % tones.length
    hacker.setTone(state.tone)
  },
  y() {
    state.team = 1 - state.team
    hacker.setTeam(state.team)
    device.setTeam(state.team)
    dish.setTeam(state.team)
  },
  p() {
    state.props = !state.props
    hacker.showProp('device', state.props)
    hacker.showProp('dish', state.props)
  },
  v() {
    state.camera = (state.camera + 1) % cameras.length
    resize()
  },
  r() {
    state.spin = !state.spin
  },
}
CLIPS.forEach((_, i) => {
  keys[i + 1] = () => {
    state.clip = i
    playClip()
  }
})
addEventListener('keydown', (event) => {
  if (!classic && event.code === 'Space') {
    event.preventDefault()
    if (event.repeat || CLIPS[state.clip] === 'jump') return
    state.clip = CLIPS.indexOf('jump')
    playClip()
    show()
    return
  }
  const action = keys[event.key.toLowerCase()]
  if (!action || event.repeat) return
  action()
  show()
})

function show() {
  hud.textContent =
    (classic ? `Classic · ${OUTFITS[state.outfit]} · tone ${state.tone + 1}/8` : `Hacker 2 · ${OUTFITS[state.outfit]}`) +
    ` · ${CLIPS[state.clip]}${state.aim ? ' + aim' : ''} · team ${sides[state.team].name} · camera ${cameras[state.camera]}\n${HELP}`
}

function project(x, y, z) {
  return ((1 - new T.Vector3(x, y, z).project(camera).y) / 2) * innerHeight
}

function placeCamera() {
  if (cameras[state.camera] === 'close') {
    camera.position.set(home.x, .8, home.z + 2.55)
    camera.lookAt(home.x, .53, home.z)
  } else if (cameras[state.camera] === 'follow') {
    // Behind and above the hacker, looking at their shoulders.
    const back = new T.Vector3(0, 0, 3.5).applyAxisAngle(new T.Vector3(0, 1, 0), hacker.mesh.rotation.y)
    camera.position.copy(hacker.mesh.position).add(back).setY(2)
    camera.lookAt(hacker.mesh.position.x, 0.8, hacker.mesh.position.z)
  } else {
    // The game's framing (renderer.js resize).
    const aspect = innerWidth / innerHeight
    const width = Math.max(42, 24.5 * aspect)
    const dist = width / (2 * Math.tan((0.5 * camera.fov * Math.PI) / 180) * aspect)
    const pitch = T.MathUtils.degToRad(Math.min(52, (32 * 1.7) / aspect))
    camera.position.set(0, dist * Math.sin(pitch), dist * Math.cos(pitch))
    camera.lookAt(0, 0, 0)
  }
  camera.updateMatrixWorld()
  horizon.value = project(0, 0, -11.7) / innerHeight
}

function resize() {
  renderer.setPixelRatio(Math.min(1.6, devicePixelRatio))
  renderer.setSize(innerWidth, innerHeight, false)
  const { width: w, height: h } = canvas
  bloom.resize(w, h)
  reflection.setSize(w >> 1, h >> 1)
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
  placeCamera()
}
addEventListener('resize', resize)
resize()
show()

ring.material.uniforms.color.value = teams[0]
const clock = new T.Clock()
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.1)
  if (state.spin) hacker.mesh.rotation.y += dt * 0.6
  ring.material.uniforms.color.value = teams[state.team]
  hacker.update(dt)
  device.update(dt)
  dish.update(dt)
  if (dishTimer > 0 && (dishTimer -= dt) <= 0) dish.play('dish_sweep')
  if (cameras[state.camera] === 'follow') placeCamera()
  // Same passes as the game: mirrored actors for the floor reflection, then stage, actors, bloom.
  renderer.setRenderTarget(reflection)
  actors.scale.y = -1
  renderer.render(actors, camera)
  actors.scale.y = 1
  renderer.setRenderTarget(bloom.src)
  renderer.render(stage, camera)
  renderer.autoClear = false
  renderer.render(actors, camera)
  renderer.autoClear = true
  bloom.finish()
})
