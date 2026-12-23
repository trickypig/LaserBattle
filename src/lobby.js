import { factions } from './factions.js'
import { maps } from './field.js'

const $ = selector => document.querySelector(selector)
const dialog = $('#lobby')

export function createLobby(onMatch, onMessage, onDisconnect) {
  let socket, team, map, matched
  function leave() {
    socket?.close()
    socket = null
    matched = false
  }
  function status(text, code = '') {
    $('#room-status').textContent = text
    $('#room-code').textContent = code
    $('#room-options').hidden = !!socket
    $('#close-room').textContent = socket ? 'Cancel' : 'Back to teams'
  }
  function open(selected, mapIndex) {
    team = selected
    map = mapIndex
    dialog.style.setProperty('--chosen', factions[team].color)
    $('#room-team').textContent = factions[team].name
    $('#room-map').textContent = 'Host on ' + maps[map].name
    status('')
    dialog.showModal()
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
      const inBattle = matched
      leave()
      if (inBattle) onDisconnect(reason)
      else status(reason)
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
      if (message.code) return status('Share this code. Waiting for another team…', message.code)
      if (message.teams) {
        matched = true
        dialog.close()
        onMatch(message)
      } else onMessage(message)
      if (message.winner !== undefined) leave()
    }
  }
  $('#host-room').onclick = () => connect({ type: 'host', map })
  $('#join-room').onsubmit = e => {
    e.preventDefault()
    connect({ type: 'join', code: $('#join-code').value.trim().toUpperCase() })
  }
  dialog.oncancel = leave
  $('#close-room').onclick = () => {
    leave()
    dialog.close()
  }
  return { open, send, leave }
}
