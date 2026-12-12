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
const OUTFITS = Object.keys(outfits)
const HELP = 'C clip · A aim · O outfit · K tone · Y team · P props · V camera · R turntable'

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

const [asset, enforcerAsset] = await Promise.all([loadHackerAsset(), loadUnit('enforcer')])

const state = { clip: 0, aim: false, outfit: 0, tone: 3, team: 0, props: true, follow: false, spin: false }
const home = new T.Vector3(0, 0, 3)
const hacker = createHacker(asset, { outfit: OUTFITS[0], tone: state.tone, team: 0, teams })
hacker.mesh.position.copy(home)
hacker.mesh.rotation.y = Math.PI - 0.5 // face the overhead camera, three-quarter
actors.add(hacker.mesh)
hacker.play('idle')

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

// A planted device on the Enforcer's thigh, facing the camera (+Z), and a deployed dish.
const device = createProp(asset, 'device', 0, teams)
device.mesh.position.set(enforcer.position.x - 0.25, 1.05, enforcer.position.z + 0.62)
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
  c() {
    state.clip = (state.clip + 1) % CLIPS.length
    playClip()
  },
  a() {
    state.aim = !state.aim
    hacker.layer(state.aim ? 'aim' : null)
  },
  o() {
    state.outfit = (state.outfit + 1) % OUTFITS.length
    hacker.setSkin(OUTFITS[state.outfit], state.tone)
  },
  k() {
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
    state.follow = !state.follow
    resize()
  },
  r() {
    state.spin = !state.spin
  },
}
addEventListener('keydown', (event) => {
  const action = keys[event.key.toLowerCase()]
  if (!action || event.repeat) return
  action()
  show()
})

function show() {
  hud.textContent =
    `clip ${CLIPS[state.clip]}${state.aim ? ' + aim' : ''} · outfit ${OUTFITS[state.outfit]} · tone ${state.tone + 1}/8 · ` +
    `team ${sides[state.team].name} · camera ${state.follow ? 'follow' : 'overhead'}\n${HELP}`
}

function project(x, y, z) {
  return ((1 - new T.Vector3(x, y, z).project(camera).y) / 2) * innerHeight
}

function placeCamera() {
  if (state.follow) {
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
  if (state.follow) placeCamera()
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
