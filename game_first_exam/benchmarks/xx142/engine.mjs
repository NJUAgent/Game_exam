// Drive the native game one input tick at a time. No browser or running wall clock.
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import {createInterface} from 'node:readline'
import {Game, levels, STATE_PLAY, STATE_DEAD, settings_tps, settings_timeToDie} from './native.mjs'

const keys = {U: 'up', D: 'down', L: 'left', R: 'right'}
const point = p => [p.x, p.y]

export class Driver {
  constructor(id) {
    this.game = new Game([levels[id]])
    this.game.buttonDown('*')
    for (let t = 0; t < settings_tps; t++) this.game.tick()
    this.game.buttonDown('*')
    this.rewinds = []
  }

  advance(action) {
    const game = this.game
    const before = game.inspect()
    if (before.state !== STATE_PLAY || before.level.completed) throw Error('Level is not active')
    game.buttonUp()
    if (action === 'back') {
      game.buttonDown('back')
    } else {
      if (action !== 'wait') {
        for (const key of action) game.buttonDown(keys[key])
      }
      game.tick()
      const {level, currentTick} = game.inspect()
      // Native completion takes precedence at the very last tick.
      if (!level.completed && currentTick === settings_timeToDie * settings_tps) game.tick()
    }
    if (game.inspect().state === STATE_DEAD) {
      this.rewinds.push(action === 'back' ? before.currentTick : settings_timeToDie * settings_tps)
      do game.tick()
      while (game.inspect().state === STATE_DEAD)
      game.buttonUp()
      game.buttonDown('*')
    }
  }

  read() {
    const {level, player, ghosts, currentTick, history} = this.game.inspect()
    const {id, start, end, walls, switches, doors} = level.getLevel()
    const traces = [history, ...ghosts.map(g => g.history)]
    const traceHash = createHash('sha256').update(JSON.stringify(traces)).digest('hex')
    return {
      observation: {
        level: id, start: point(start), exit: point(end), player: point(player.position),
        tick: currentTick, attempt: this.rewinds.length + 1,
        walls: walls.map(chain => chain.map(point)),
        doors: doors.map(d => ({name: d.name, line: d.polygon.slice(0, 2).map(point), open: d.open})),
        switches: switches.map(s => ({id: s.uid, at: point(s), type: s.type, targets: s.targets, pressed: s.pressed})),
        ghosts: ghosts.map(g => ({at: point(g.position), ticks: g.history.length, active: !g.dead})),
      },
      contact: level.completed ? point(level.completedAt) : null,
      rewinds: this.rewinds, traceHash,
    }
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  let driver
  for await (const line of createInterface({input: process.stdin})) {
    const command = JSON.parse(line)
    if (Number.isInteger(command)) driver = new Driver(command)
    else driver.advance(command)
    console.log(JSON.stringify(driver.read()))
  }
}
