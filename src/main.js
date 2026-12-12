import './style.css'
import './setup.css'
import { battle, command, hack, tick } from './battle.js'
import { createView } from './renderer.js'
import { factions } from './factions.js'
import { createRoster } from './roster.js'
import night from '../Models/stalker/Stalker.png'
import feral from '../Models/trihorn/Trihorn.png'
import redline from '../Models/bastion/Bastion-card.png'

const $ = (s) => document.querySelector(s)
const field = $('#field'),
  modal = $('dialog'),
  start = $('#start')
const orders = [...document.querySelectorAll('[data-mode]')]
const hints = {
  advance: 'Move in and attack nearby enemies',
  hold: 'Stand ground and take 26% less damage',
  rally: 'Select a spot on the grid to regroup',
  focus: 'Select an enemy robot to focus fire',
  hack: 'Select an enemy robot to take control for 9s or reclaim an ally',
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
let player = 'night'
function selectFaction(key) {
  const rival = opponent.value || 'redline'
  const previousPlayer = player
  player = key
  opponent.replaceChildren()
  for (const [id, faction] of Object.entries(factions)) {
    $('#choices [data-key="' + id + '"]').setAttribute('aria-pressed', String(id === player))
    if (id !== player) opponent.add(new Option(faction.name, id))
  }
  opponent.value = rival === player ? previousPlayer : rival
  $('#setup').style.setProperty('--chosen', factions[player].color)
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
  button.onclick = () => {
    selectFaction(id)
    rosterView.select(faction)
    $('#setup').scrollTop = 0
  }
  $('#choices').append(button)
}
selectFaction(player)
function showSetup() {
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
  for (const btn of orders) btn.classList.toggle('active', btn.dataset.mode === (pending || game.mode))
  const wait = Math.ceil(game.nextHack - game.time)
  orders[4].disabled = wait > 0
  orders[4].querySelector('span').textContent = wait > 0 ? wait + 's' : 'Hack'
  field.style.cursor = pending ? 'crosshair' : hover ? 'pointer' : 'default'
  const notice = pending
    ? hints[pending] + ' · Esc to cancel'
    : hint
      ? hints[hint]
      : performance.now() < messageUntil
        ? message
        : ''
  if ($('#notice').textContent !== notice) $('#notice').textContent = notice
}
function choose(mode) {
  if (!view || modal.open || (mode === 'hack' && game.nextHack > game.time)) return
  hint = null
  tone(410, 670)
  if (mode === 'advance' || mode === 'hold') {
    command(game, mode)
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
  if (view && game) hover = view.pick(game, e.clientX, e.clientY)
}
field.onpointerleave = () => (hover = null)
field.onclick = (e) => {
  if (!view || modal.open) return
  const unit = view.pick(game, e.clientX, e.clientY)
  if (pending === 'hack') {
    if (!hack(game, unit)) return
    view.effect('hack', unit)
    tone(250, 1500, 0.38)
    notify(unit.until ? 'Link established · ' + unit.type + ' under your control' : 'Ally reclaimed')
  } else if (pending === 'rally') {
    const p = view.point(e.clientX, e.clientY)
    if (!p) return
    command(game, 'rally', p)
    tone(500, 780)
  } else if (unit) {
    command(game, 'focus', unit)
    tone(520, 620)
  } else return
  hover = pending = null
  status()
}
field.oncontextmenu = (e) => {
  e.preventDefault()
  pending = null
}
function begin() {
  if (!view || running) return
  if (window.AudioContext) {
    audio ??= new AudioContext()
    audio.resume()
  }
  tone(310, 940, 0.42)
  running = true
  $('#change').hidden = true
  start.hidden = true
  previous = performance.now()
}
start.onclick = begin
$('#audio').onclick = () => {
  sound = !sound
  $('#audio').setAttribute('aria-pressed', String(sound))
  tone(420, 820)
}
function menu(kind) {
  const end = kind === 'end'
  $('dialog h2').textContent = end
    ? ['Victory', 'Defeat', 'Draw'][game.winner]
    : kind === 'help'
      ? 'How to play'
      : running
        ? 'Battle paused'
        : 'Battle ready'
  $('#guide').hidden = kind !== 'help'
  $('#summary').textContent = end
    ? (game.time >= 120 ? 'Time limit reached' : 'Army eliminated') + ' · ' + $('time').textContent
    : ''
  $('#resume').textContent = end
    ? 'Play again'
    : kind === 'help'
      ? 'Got it'
      : running
        ? 'Resume'
        : 'Back'
  $('#restart').hidden = end || !running
  $('#reselect').hidden = kind === 'help'
  modal.showModal()
}
$('#pause').onclick = () => menu('pause')
$('#help').onclick = () => menu('help')
function reset() {
  game = battle(player, opponent.value)
  panels.forEach((panel, i) => {
    const side = game.sides[i]
    panel.style.setProperty('--team', side.color)
    panel.querySelector('span').textContent = side.name
    panel.querySelector('path').setAttribute('d', side.crest)
  })
  document.body.style.setProperty('--player', game.sides[0].color)
  $('#playerName').textContent = game.sides[0].name
  $('#enemyName').textContent = game.sides[1].name
  field.setAttribute(
    'aria-label',
    game.sides[0].name + ' on the left against ' + game.sides[1].name + ' on the right',
  )
  $('#setup').hidden = true
  document.body.classList.remove('selecting')
  $('#change').hidden = false
  pending = hover = hint = null
  accumulator = 0
  running = false
  start.hidden = false
  messageUntil = 0
  view.deploy(game)
  modal.close()
}
$('#restart').onclick = reset
$('#resume').onclick = () => (game.winner === null ? modal.close() : reset())
modal.oncancel = (e) => {
  if (game.winner !== null) e.preventDefault()
}
modal.onclose = () => (previous = performance.now())
document.addEventListener('visibilitychange', () => {
  if (document.hidden && running && !modal.open) menu('pause')
})
window.addEventListener('keydown', (e) => {
  if (e.repeat || e.ctrlKey || e.altKey || e.metaKey || modal.open || !$('#setup').hidden) return
  const index = '1234h'.indexOf(e.key.toLowerCase())
  if (index !== -1) choose(orders[index].dataset.mode)
  if (e.key === 'Escape' || e.code === 'Space') {
    e.preventDefault()
    if (pending) pending = null
    else if (e.code === 'Space' && !running) begin()
    else menu('pause')
  }
})
function event(type, u, v) {
  view.effect(type, u, v)
  if (type === 'beam') tone(u.team ? 680 : 950, 75, 0.13, 0.021)
  if (type === 'destroy') tone(158, 24, 0.42, 0.08)
  if (type === 'intrusion') {
    notify('Intrusion · ' + game.sides[1].name + ' hacked your ' + u.type)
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
  if ($('#setup').hidden && !modal.open && !document.hidden) {
    clock += dt
    if (running) {
      accumulator += dt
      while (accumulator >= 1 / 60) {
        tick(game, 1 / 60, event)
        accumulator -= 1 / 60
      }
    }
    status()
    view.draw(game, dt, clock, hover, running)
    if (game.winner !== null) {
      tone(300, game.winner === 0 ? 1200 : 90, 0.75)
      menu('end')
    }
  }
  requestAnimationFrame(frame)
}
createView(field)
  .then((result) => {
    view = result
    $('#deploy').disabled = false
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
