import './style.css'
import './setup.css'
import { maps } from './field.js'
import { lootNames } from './loot.js'
import { boosts, isBoost } from './boosts.js'
import { battle, cancelOrder, command, tick } from './battle.js'
import { orderMessage, replica } from './multiplayer.js'
import { createLobby } from './lobby.js'
import { canJump, clickOrder, durations } from './commander.js'
import { createView } from './renderer.js'
import { factions } from './factions.js'
import { DEFAULT_SKIN, outfits } from './skins.js'
import { createRoster } from './roster.js'
import night from '../Models/stalker/Stalker.png'
import feral from '../Models/trihorn/Trihorn.png'
import redline from '../Models/bastion/Bastion-card.png'

const $ = (s) => document.querySelector(s)
const field = $('#field'),
  modal = $('#battle-menu'),
  start = $('#start')
const movementCodes = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE'])
const axes = () => ({
  forward: Number(held.has('KeyW')) - Number(held.has('KeyS')),
  turn: Number(held.has('KeyA')) - Number(held.has('KeyD')),
  strafe: Number(held.has('KeyE')) - Number(held.has('KeyQ')),
})
const held = new Set()
window.addEventListener('keyup', (e) => {
  if (held.delete(e.code)) steerOnline()
})
window.addEventListener('blur', clearMovement)

const orders = [...document.querySelectorAll('[data-mode]')]
const hints = {
  advance: 'Move in and attack nearby enemies',
  hold: 'Stand ground and take 26% less damage',
  speed: 'Place a Speed beacon · +60% movement speed',
  power: 'Place a Power beacon · +50% damage and size',
  shield: 'Place a Shield beacon · 40% less incoming damage',
  rally: 'Choose where your Hacker should deploy the dish',
  focus: 'Pick an enemy for your Hacker to tag with a beacon',
  hack: 'Pick a robot to plant a device and take control for 9s or reclaim it',
}
let game,
  running = false,
  view,
  pending,
  hover,
  hint
let audio,
  sound = true,
  message = '',
  messageUntil = 0

const opponent = $('#opponent')
const panels = [...document.querySelectorAll('.side')]
const portraits = { night, feral, redline }
const rosterView = createRoster()
const skinNames = Object.keys(outfits)
const skinKey = 'laserbattle.hacker.outfit'
let outfit = DEFAULT_SKIN.outfit
try {
  const saved = localStorage.getItem(skinKey)
  if (skinNames.includes(saved)) outfit = saved
} catch { /* Storage can be unavailable in private browsing. */ }

let mapIndex = 0
function cycleMap() {
  if (online || guest) return
  mapIndex = (mapIndex + 1) % maps.length
  for (const button of document.querySelectorAll('[data-map]')) button.textContent = maps[mapIndex].name + ' (M)'
  if ($('#setup').hidden) reset()
}
for (const button of document.querySelectorAll('[data-map]')) button.onclick = cycleMap
let player = 'night'
function refreshAvatar() {
  if (!view) return
  view.portrait(outfit, factions[player].color, $('#skin-preview'), $('#avatar-image'))
  $('#skin-name').textContent = outfit
}
function cycleSkin(step) {
  outfit = skinNames[(skinNames.indexOf(outfit) + step + skinNames.length) % skinNames.length]
  refreshAvatar()
  try { localStorage.setItem(skinKey, outfit) } catch { /* Keep the session selection. */ }
}
$('#avatar').onclick = () => $('#customizer').showModal()
$('#previous-skin').onclick = () => cycleSkin(-1)
$('#next-skin').onclick = () => cycleSkin(1)
function selectFaction(key) {
  const rival = opponent.value || 'redline'
  const previousPlayer = player
  player = key
  refreshAvatar()
  opponent.replaceChildren()
  for (const [id, faction] of Object.entries(factions)) {
    $('#choices [data-key="' + id + '"]').setAttribute('aria-pressed', String(id === player))
    if (id !== player) opponent.add(new Option(faction.name, id))
  }
  opponent.value = rival === player ? previousPlayer : rival
  $('#setup').style.setProperty('--chosen', factions[player].color)
  $('#join-team').textContent = 'Join as ' + factions[player].name
}
function pickTeam(id) {
  selectFaction(id)
  rosterView.select(factions[id])
  $('#setup').scrollTop = 0
}
for (const [id, faction] of Object.entries(factions)) {
  const button = document.createElement('button')
  button.dataset.key = id
  button.setAttribute('aria-controls', 'roster')
  button.style.setProperty('--team', faction.color)
  const roster = faction.roster.map((name) => name[0].toUpperCase() + name.slice(1))
  button.innerHTML = `
    <img src="${portraits[id]}" alt="">
    <svg class="crest" viewBox="0 0 42 42" aria-hidden="true"><path d="${faction.crest}"/></svg>
    <svg class="check" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 5 5L20 7"/></svg>
    <span class="identity">
      <strong>${faction.name}</strong>
      <span>${roster.join(' · ')}</span>
    </span>`
  button.onclick = () => pickTeam(id)
  $('#choices').append(button)
}
selectFaction(player)
let online, ready, forfeit, guest
const setupText = { title: $('#team-title').textContent, hint: $('.preview-hint').textContent }
// After entering a room code the guest picks from the teams the host left.
function enterGuest({ taken, map }) {
  guest = { taken, map }
  document.body.classList.add('guest')
  for (const button of document.querySelectorAll('#choices button')) {
    button.disabled = button.dataset.key === taken
    button.title = button.disabled ? 'Taken by the host' : ''
  }
  $('#team-title').textContent = 'Choose your team'
  $('.preview-hint').textContent =
    'The host commands ' + factions[taken].name + ' on ' + maps[map].name + '. Pick one of the remaining teams.'
  $('#join-team').disabled = false
  $('#load-error').textContent = ''
  if (player === taken) pickTeam(Object.keys(factions).find(id => id !== taken))
  else selectFaction(player)
  $('#join-team').focus()
}
function exitGuest() {
  if (!guest) return
  guest = null
  document.body.classList.remove('guest')
  for (const button of document.querySelectorAll('#choices button')) {
    button.disabled = false
    button.title = ''
  }
  $('#team-title').textContent = setupText.title
  $('.preview-hint').textContent = setupText.hint
}
const lobby = createLobby({
  onRoom: enterGuest,
  onMatch({ teams, map, local }) {
    exitGuest()
    const match = battle(...teams, maps[map], { multiplayer: true, local })
    online = replica(match, (...args) => {
      // Avoid replaying a backlog of shots and sounds after a hidden tab resumes.
      if (!document.hidden && !modal.open) event(...args)
    })
    ready = forfeit = false
    deploy(match)
    notify(maps[map].name + ' · You command the ' + (local ? 'right' : 'left') + ' team')
  },
  onMessage(message) {
    if (message.start) {
      modal.close()
      begin()
    } else if (message.opponentReady) notify('Opponent ready')
    else if (message.rejected) notify('Order unavailable')
    else if (message.forfeit) forfeit = true
    else if (message.t !== undefined) {
      online.receive(message)
      if (game.winner !== null) {
        status()
        if (!document.hidden) {
          view.draw(game, 0, clock, null, true)
          tone(300, game.winner === game.local ? 1200 : 90, 0.75)
        }
        menu('end')
      }
    }
  },
  onDisconnect(reason) {
    showSetup()
    $('#load-error').textContent = reason
  },
})
$('#host-match').onclick = () => {
  $('#load-error').textContent = ''
  lobby.host(player, mapIndex)
}
$('#join-game').onclick = () => {
  $('#load-error').textContent = ''
  lobby.join(factions[player].color)
}
$('#join-team').onclick = () => {
  if (!lobby.choose(player)) return
  $('#join-team').disabled = true
  $('#join-team').textContent = 'Joining…'
}
$('#leave-room').onclick = showSetup
function steerOnline() {
  if (!online || !running || game.winner !== null) return
  lobby.send({ mode: 'steer', ...axes() })
}
function clearMovement() {
  if (!held.size) return
  held.clear()
  steerOnline()
}
function issue(mode, target) {
  // Preview opening orders immediately. Once started only the server changes the match.
  if ((!online || !running) && !command(game, mode, target)) return false
  return !online || lobby.send(orderMessage(game, mode, target))
}
function showSetup() {
  lobby.leave()
  exitGuest()
  online = null
  modal.close()
  running = false
  document.body.classList.add('selecting')
  $('#setup').hidden = false
  $('#choices [aria-pressed=true]').focus()
}
$('#change').onclick = showSetup
$('#reselect').onclick = showSetup
$('#deploy').onclick = reset

function tone(from, to, length = 0.12, volume = 0.04) {
  if (!sound || !audio) return
  const osc = audio.createOscillator(),
    gain = audio.createGain()
  const t = audio.currentTime
  osc.frequency.value = from
  osc.frequency.exponentialRampToValueAtTime(to, t + length)
  gain.gain.setValueAtTime(volume, t)
  gain.gain.exponentialRampToValueAtTime(0.0001, t + length)
  osc.connect(gain).connect(audio.destination)
  osc.start()
  osc.stop(t + length)
}
function notify(text) {
  message = text
  messageUntil = performance.now() + 2100
}
const pad = (n) => String(n).padStart(2, '0')
const activity = {
  deploy: 'Deploying dish',
  throw: 'Throwing beacon',
  flight: 'Beacon in flight',
  plant: 'Planting device',
}
function taskText(task) {
  const name = task.target.type ?? (isBoost(task.mode) ? 'beacon site' : task.mode === 'move' ? 'destination' : 'rally point')
  const action = !running
    ? 'Queued'
    : task.phase === 'run'
      ? 'Running to ' + name
      : activity[task.phase] + ' · ' + Math.floor((100 * task.elapsed) / durations[task.phase]) + '%'
  return task.mode.toUpperCase() + ' · ' + action + ' · Esc to cancel'
}
function status() {
  const time = Math.floor(game.time)
  $('time').textContent = pad(Math.floor(time / 60)) + ':' + pad(time % 60)
  for (const [side, panel] of panels.entries()) {
    const allies = game.units.filter((u) => u.team === side && u.hp > 0)
    panel.querySelector('b').textContent = pad(allies.length)
    const roster = game.units.filter((u) => u.home === side)
    const hp = roster.reduce((n, u) => n + Math.max(0, u.hp), 0)
    const max = roster.reduce((n, u) => n + u.max, 0)
    panel.querySelector('i').style.setProperty('--hp', (100 * hp) / max + '%')
  }
  const task = game.hackers[game.local].task
  for (const btn of orders) {
    const mode = btn.dataset.mode
    if (Object.hasOwn(lootNames, mode)) {
      const count = game.inventory[mode]
      btn.disabled = !count || (mode === 'hack' && game.time < game.nextHack)
      btn.querySelector('.quantity').textContent = count
      btn.title = lootNames[mode] + ' ? ' + count
    }
    btn.classList.toggle('active', btn.dataset.mode === (pending || game.mode))
    btn.classList.toggle('underway', btn.dataset.mode === task?.mode)
  }
  const wait = Math.ceil(game.nextHack - game.time)
  const beacon = game.boostBeacon
  $('#beacon-time').textContent = beacon ? boosts[beacon.mode].label + ' ' + Math.ceil(beacon.until - game.time) + 's' : ''
  $('[data-mode=hack] span').textContent = wait > 0 ? wait + 's' : 'Hack'
  field.style.cursor = pending ? 'crosshair' : hover ? 'pointer' : 'default'
  const notice = pending
    ? hints[pending] + ' · Esc to cancel'
    : hint
      ? hints[hint]
      : task
        ? taskText(task)
        : performance.now() < messageUntil
          ? message
          : ''
  if ($('#notice').textContent !== notice) $('#notice').textContent = notice
}
function choose(mode) {
  if (!view || modal.open || game.inventory[mode] === 0 || (mode === 'hack' && game.nextHack > game.time)) return
  hint = null
  tone(410, 670)
  if (mode === 'advance' || mode === 'hold') {
    issue(mode)
    pending = null
    notify(hints[mode])
  } else pending = pending === mode ? null : mode
  status()
}
orders.forEach((btn) => {
  btn.onclick = () => choose(btn.dataset.mode)
  btn.onpointerenter = (e) => {
    if (e.pointerType === 'mouse') hint = btn.dataset.mode
  }
  btn.onpointerleave = () => (hint = null)
})
field.onpointermove = (e) => {
  if (!view || !game) return
  const unit = view.pick(game, e.clientX, e.clientY, !!pending)
  hover = unit && unit.team !== game.local ? unit : null
}
field.onpointerleave = () => (hover = null)
field.onclick = (e) => {
  if (!view || modal.open) return
  const unit = view.pick(game, e.clientX, e.clientY, !!pending)
  const crate = !pending && view.pickCrate(game, e.clientX, e.clientY)
  const mode = crate ? 'move' : clickOrder(pending, unit, game.local)
  if (mode === 'hack') {
    if (!issue('hack', unit)) return
    tone(390, 560)
  } else if (mode === 'rally' || mode === 'move' || isBoost(mode)) {
    const p = crate || view.point(e.clientX, e.clientY)
    if (!p) return
    issue(mode, p)
    tone(500, mode === 'move' ? 600 : 780)
  } else if (mode === 'focus') {
    issue('focus', unit)
    tone(520, 620)
  } else return
  hover = pending = null
  status()
}
function cancel() {
  if (pending) pending = null
  else if (game.hackers[game.local].task) {
    if (online) lobby.send({ mode: 'cancel' })
    if (!online || !running) cancelOrder(game)
    notify('Hacker order canceled')
  } else return false
  return true
}
field.oncontextmenu = (e) => {
  e.preventDefault()
  cancel()
}
function unlockAudio() {
  if (window.AudioContext) {
    audio ??= new AudioContext()
    audio.resume()
  }
}
function requestStart() {
  if (!view || running || (online && ready)) return
  unlockAudio()
  if (!online) return begin()
  ready = lobby.send({ type: 'ready' })
  start.disabled = ready
  start.querySelector('span').textContent = 'Waiting…'
}
function begin() {
  tone(310, 940, 0.42)
  running = true
  $('#change').hidden = true
  start.hidden = true
  $('#battle-map').hidden = true
  previous = performance.now()
}
start.onclick = requestStart
function toggleCamera() {
  if (!view || !game) return
  const following = view.toggleCamera(game)
  $('#camera').setAttribute('aria-pressed', String(following))
  $('#camera').title = following ? 'Switch to battlefield view (V)' : 'Switch to Hacker view (V)'
  hover = null
}
$('#camera').onclick = toggleCamera
$('#audio').onclick = () => {
  sound = !sound
  $('#audio').setAttribute('aria-pressed', String(sound))
  tone(420, 820)
}
function menu(kind) {
  clearMovement()
  const end = kind === 'end'
  const result = game.winner === 2 ? 'Draw' : game.winner === game.local ? 'Victory' : 'Defeat'
  $('#battle-menu h2').textContent = end
    ? result
    : kind === 'help'
      ? 'How to play'
      : running
        ? online ? 'Battle in progress' : 'Battle paused'
        : 'Battle ready'
  $('#guide').hidden = kind !== 'help'
  $('#summary').textContent = end
    ? (online && forfeit ? 'Opponent left' : game.time >= 120 ? 'Time limit reached' : 'Army eliminated') + ' · ' + $('time').textContent
    : online && running ? 'The match continues while this menu is open. Leaving forfeits the match.' : ''
  $('#resume').textContent = end
    ? 'Play again'
    : kind === 'help'
      ? 'Got it'
      : running
        ? 'Resume'
        : 'Back'
  $('#resume').hidden = !!online && end
  $('#restart').hidden = !!online || end || !running
  $('#reselect').textContent = online && !end ? 'Leave room' : 'Change teams'
  $('#reselect').hidden = kind === 'help'
  if (!modal.open) modal.showModal()
  if (kind === 'pause') $('#resume').focus()
}
$('#pause').onclick = () => menu('pause')
$('#help').onclick = () => menu('help')
function reset() {
  deploy(battle(player, opponent.value, maps[mapIndex]))
}
function deploy(match) {
  held.clear()
  game = match
  $('#load-error').textContent = ''
  $('#battle-map').hidden = !!online
  $('#pause').title = online ? 'Match menu (Enter)' : 'Pause (Enter)'
  $('#pause').setAttribute('aria-label', online ? 'Match menu' : 'Pause menu')
  panels.forEach((panel, i) => {
    const side = game.sides[i]
    panel.style.setProperty('--team', side.color)
    panel.querySelector('span').textContent = side.name
    panel.querySelector('path').setAttribute('d', side.crest)
  })
  document.body.style.setProperty('--player', game.sides[game.local].color)
  $('#playerName').textContent = game.sides[game.local].name
  $('#enemyName').textContent = game.sides[1 - game.local].name
  field.setAttribute(
    'aria-label',
    game.sides[0].name + ' against ' + game.sides[1].name,
  )
  $('#setup').hidden = true
  document.body.classList.remove('selecting')
  $('#change').hidden = false
  pending = hover = hint = null
  accumulator = 0
  running = false
  start.hidden = false
  start.disabled = false
  start.querySelector('span').textContent = online ? 'Ready' : 'Start battle'
  messageUntil = 0
  view.deploy(game, outfit)
  modal.close()
}
$('#restart').onclick = reset
$('#resume').onclick = () => (game.winner === null ? modal.close() : reset())
modal.oncancel = (e) => {
  if (game.winner !== null) e.preventDefault()
}
modal.onclose = () => (previous = performance.now())
document.addEventListener('visibilitychange', () => {
  if (document.hidden) clearMovement()
  if (document.hidden && running && !online && !modal.open) menu('pause')
})
window.addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey) return
  if (e.repeat) {
    if ((e.key === 'Enter' || e.code === 'Space') && $('#setup').hidden) e.preventDefault()
    return
  }
  if (modal.open && e.key === 'Enter' && document.activeElement === $('#resume') && game.winner === null) {
    e.preventDefault()
    modal.close()
    return
  }
  if (document.querySelector('dialog[open]')) return
  if (e.code === 'KeyM' && (!running || !$('#setup').hidden)) {
    cycleMap()
    return
  }
  if (!$('#setup').hidden) return
  if (running && movementCodes.has(e.code)) {
    e.preventDefault()
    held.add(e.code)
    steerOnline()
    return
  }
  if (e.key.toLowerCase() === 'v') toggleCamera()
  const shortcut = { 1: 'advance', 2: 'hold', 3: 'rally', 4: 'focus', h: 'hack', 5: 'speed', 6: 'power', 7: 'shield' }[e.key.toLowerCase()]
  if (shortcut) choose(shortcut)
  if (e.code === 'Space') {
    e.preventDefault()
    if (!running) return requestStart()
    if (canJump(game.hackers[game.local], game.time)) issue('jump')
  } else if (e.key === 'Enter') {
    e.preventDefault()
    menu('pause')
  } else if (e.key === 'Escape') {
    e.preventDefault()
    cancel()
  }
})
function event(type, u, v) {
  if (type === 'pickup') {
    tone(620, 1250)
    return notify('Collected ' + lootNames[u])
  }
  if (isBoost(type)) {
    tone(520, 950)
    return notify(boosts[type].label + ' beacon online')
  }
  if (type === 'lost') return notify('Target lost · Order canceled')
  if (type === 'rally' || type === 'focus') {
    tone(520, 1050)
    return notify(type === 'rally' ? 'Dish online · Regrouping' : 'Beacon attached · Focusing ' + u.type)
  }
  view.effect(game, type, u, v)
  if (type === 'hack') {
    if (pending === 'hack') pending = null
    tone(250, 1500, 0.38)
    notify(u.until ? 'Link established · ' + u.type + ' under your control' : 'Ally reclaimed')
  }
  if (type === 'beam') tone(u.team !== game.local ? 680 : 950, 75, 0.13, 0.021)
  if (type === 'destroy') tone(158, 24, 0.42, 0.08)
  if (type === 'intrusion') {
    notify('Intrusion · ' + game.sides[1 - game.local].name + ' hacked your ' + u.type)
    tone(970, 230, 0.45)
  }
}
let previous = performance.now(),
  clock = 0,
  accumulator = 0
function frame(now) {
  const dt = Math.min(0.2, Math.max(0, (now - previous) / 1000))
  previous = now
  if (!$('#setup').hidden && !document.hidden) rosterView.draw(view, dt)
  // Let the final blast finish behind the results without advancing the match.
  if (modal.open && game?.winner != null && !document.hidden) view.finishExplosions(dt)
  if ($('#setup').hidden && !modal.open && !document.hidden) {
    clock += dt
    if (online) online.animate(dt)
    else if (running) {
      accumulator += dt
      const { forward, turn, strafe } = axes()
      while (accumulator >= 1 / 60) {
        tick(game, 1 / 60, event, forward, turn, strafe)
        accumulator -= 1 / 60
      }
    }
    status()
    view.draw(game, dt, clock, hover, running)
    if (game.winner !== null) {
      tone(300, game.winner === game.local ? 1200 : 90, 0.75)
      menu('end')
    }
  }
  requestAnimationFrame(frame)
}
createView(field)
  .then((result) => {
    view = result
    refreshAvatar()
    $('#avatar').disabled = false
    $('#deploy').disabled = false
    $('#host-match').disabled = false
    $('#join-game').disabled = false
    $('#deploy').textContent = 'Deploy team'
    start.disabled = false
    start.querySelector('span').textContent = 'Start battle'
    requestAnimationFrame(frame)
  })
  .catch((error) => {
    $('#deploy').textContent = 'Unavailable'
    $('#load-error').textContent = 'Unable to load the arena. Enable WebGL 2 and reload.'
    console.error(error)
  })
