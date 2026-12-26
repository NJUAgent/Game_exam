// Browser-only adapter for the upstream spectator. The module is spliced
// into render/app.mjs at build time. It never evaluates controller code.
import { Game } from '../sim/game.mjs'
import { UNITS, BUILDINGS, RESOURCES } from '../sim/data.mjs'
import { TICK_HZ } from '../sim/util.mjs'
import { WILD_UNITS } from '../sim/world-data.mjs'
import { feedOf, markersOf } from '../sim/intent.mjs'
import { standingChips } from '../sim/standing.mjs'

const SAY_FRESH_S = 6
const data = JSON.parse(document.getElementById('match').textContent)
const { start, labels, commands, checkpoints, result } = data
const states = new Map(checkpoints)

class Replay {
  constructor() {
    this.game = new Game({
      seed: start.seed, rules: start.rules, numPlayers: 2,
      players: start.bots.map((name, i) => ({ name, team: i + 1 }))
    })
    this.seed = start.seed
    this.mode = 'replay'
    this.simB = { UNITS, BUILDINGS, RESOURCES, standingChips, feedOf, markersOf }
    this.labels = labels.map((name, i) => ({
      name, team: i + 1, color: ['#4d8dff', '#ff7a45'][i],
      model: 'P' + (i + 1) + ' · Duel Ladder', hw: ''
    }))
    this.speed = 4
    this.paused = false
    this.fogPid = 0
    this.snapNo = 0
    this.index = 0
    this.metrics = labels.map(() => ({ cmds: 0, invalid: 0, lastCmd: '' }))
    this.prevIds = new Map()
    this.nodesGone = []
    this.treesGone = []
    this.treeAlive = Uint8Array.from(this.game.wood, n => Number(n > 0))
    this.forest0 = this.treeAlive.slice()
    this.nodeAlive = new Set(this.game.nodes.keys())
    this.nodeMax = new Map([...this.game.nodes.values()].map(n => [n.id, n.amt]))
  }

  apply() {
    const g = this.game
    while (commands[this.index]?.[0] === g.t) {
      const [, p, cmd] = commands[this.index++]
      const response = g.command(p, cmd)
      this.metrics[p-1].cmds++
      if (!response.ok) this.metrics[p-1].invalid++
    }
  }

  advance(target) {
    const g = this.game
    while (g.t < target && !g.over) {
      this.apply()
      if (g.over) break
      g.step()
      if (states.has(g.t) && states.get(g.t) !== g.hash()) throw Error('Checkpoint mismatch at ' + g.t)
    }
    if (g.t !== target) throw Error('Unexpected terminal tick')
    if (target === result.tick) {
      this.apply() // resignation can terminate inside a batch without advancing time
      if (g.hash() !== result.hash || this.index !== commands.length) throw Error('Final state mismatch')
      this.done = true
    }
    const snap = this.snapshot()
    if (this.done) snap.over = {
      winnerTeam: result.winner, reason: result.end, seconds: target / 10,
      players: snap.players.map(({ id, score, alive }) => ({ id, score, alive }))
    }
    return snap
  }

  /* SNAPSHOTS */

const replay = new Replay()
const m = replay.initMsg()
/* INIT */
// Start at the first town, then let the native director follow the action.
const openingTime = performance.now() / 1000
for (const c of [cam, camS]) Object.assign(c, {tx:m.starts[0].tx, tz:m.starts[0].ty, dist:38, pol:1.05})

function control(url) {
  const {pathname, searchParams} = new URL(url, 'https://offline.invalid')
  const x = searchParams.get('x')
  if (x === 'restart') return location.reload()
  if (pathname === '/api/pause') replay.paused = !replay.paused
  if (pathname === '/api/fog') replay.fogPid = Number(searchParams.get('p'))
  if (pathname === '/api/speed') {
    replay.speed = Number(x)
    replay.paused = false
  }
  if (!replay.done) onSnap(replay.snapshot())
}
window.addEventListener('keydown', e => {
  if (e.key.toLowerCase() === 'r') location.reload()
})

let lastWall = performance.now(), ticks = 0, seen = -1
function pump(now) {
  if (!replay.paused && seen >= 0) ticks += Math.min(250, now-lastWall) * replay.speed / 100
  lastWall = now
  const target = Math.min(Math.floor(ticks), result.tick)
  try {
    if (target > seen) {
      onSnap(replay.advance(target))
      seen = target
    }
  } catch (e) {
    document.getElementById('mode').textContent = e.message
    console.error(e)
    return
  }
  if (!replay.done) requestAnimationFrame(pump)
}
requestAnimationFrame(pump)
requestAnimationFrame(frame)
