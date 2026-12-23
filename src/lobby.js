import { factions } from './factions.js'
import { maps } from './field.js'

const $ = selector => document.querySelector(selector)
const dialog = $('#lobby')

// Hosts go straight to a share code. Guests enter a code, learn which team the
// host took, then choose their own team on the setup screen before joining.
export function createLobby({ onRoom, onMatch, onMessage, onDisconnect }) {
  let socket, team, code, stage
  function leave() {
    socket?.close()
    socket = null
    stage = null
  }
  function status(text, shared = '') {
    $('#room-status').textContent = text
    $('#room-code').textContent = shared
    $('#join-room').hidden = !!socket || stage !== 'code'
    $('#join-room button').disabled = false
  }
  function show(title, detail) {
    $('#room-title').textContent = title
    $('#room-team').textContent = detail
    $('#room-team').hidden = !detail
    status('')
    dialog.showModal()
  }
  function host(selected, map) {
    leave()
    team = selected
    stage = 'host'
    dialog.style.setProperty('--chosen', factions[team].color)
    show('Host a match', factions[team].name + ' · ' + maps[map].name)
    connect({ type: 'host', map })
  }
  function join(color) {
    leave()
    team = undefined
    stage = 'code'
    dialog.style.setProperty('--chosen', color)
    $('#join-code').value = ''
    show('Join a game', '')
    $('#join-code').focus()
  }
  function choose(selected) {
    team = selected
    return send({ type: 'join', code, team })
  }
  function send(message) {
    if (socket?.readyState !== WebSocket.OPEN) return false
    socket.send(JSON.stringify(message))
    return true
  }
  function connect(request) {
    if (socket) return
    const url = new URL('match', location.href)
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    let ws
    try {
      ws = new WebSocket(import.meta.env.VITE_MATCH_URL || url)
    } catch {
      return status('Unable to open the match server. Check the server address.')
    }
    socket = ws
    status('Connecting…')
    function fail(reason) {
      if (socket !== ws) return
      const away = stage === 'choosing' || stage === 'battle'
      socket = null
      ws.close()
      if (away) {
        stage = null
        onDisconnect(reason)
      } else status(reason)
    }
    const watch = () => setTimeout(() => fail('Connection timed out. Try again.'), 10000)
    let timeout = watch()
    ws.onopen = () => {
      if (socket === ws) send({ ...request, team })
    }
    ws.onclose = () => {
      clearTimeout(timeout)
      fail('Match server disconnected. Check your connection and try again.')
    }
    ws.onmessage = ({ data }) => {
      clearTimeout(timeout)
      if (socket !== ws) return
      const message = JSON.parse(data)
      if (message.t !== undefined && message.winner === undefined) timeout = watch()
      if (message.error) return fail(message.error)
      if (message.code) return status('Share this code with your opponent. Waiting for them to join…', message.code)
      if (message.taken) {
        stage = 'choosing'
        dialog.close()
        onRoom(message)
      } else if (message.teams) {
        stage = 'battle'
        dialog.close()
        onMatch(message)
      } else onMessage(message)
      if (message.winner !== undefined) leave()
    }
  }
  $('#join-room').onsubmit = e => {
    e.preventDefault()
    code = $('#join-code').value.trim().toUpperCase()
    connect({ type: 'join', code })
  }
  dialog.oncancel = leave
  $('#close-room').onclick = () => {
    leave()
    dialog.close()
  }
  return { host, join, choose, send, leave }
}
