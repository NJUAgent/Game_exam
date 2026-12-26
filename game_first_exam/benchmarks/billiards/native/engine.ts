// SPDX-License-Identifier: GPL-3.0-only
import { Vector3 } from 'three'
import { Ball, State } from './upstream/src/model/ball'
import { Table } from './upstream/src/model/table'
import { Outcome } from './upstream/src/model/outcome'
import { TableConfig } from './upstream/src/view/tableconfig'
import { TableGeometry } from './upstream/src/view/tablegeometry'
import { PocketGeometry } from './upstream/src/view/pocketgeometry'
import { ProximityIndicator } from './upstream/src/view/proximityindicator'
import { cueStrike, mathavanAdapter } from './upstream/src/model/physics/physics'
import { R } from './upstream/src/model/physics/constants'
import { SnookerUtils } from './upstream/src/controller/rules/snookerutils'
import { createInterface } from 'node:readline'

const tick = 1 / 512
const commit = 'cd1a9ce98bef06f94bd6921e5aae059e50724ba3'
let table: Table
let rule: string
let finished = false

function balls() {
  return table.balls.map(b => ({
    id: b.id, x: b.pos.x, y: b.pos.y, on_table: b.onTable(),
  }))
}

function init(layout) {
  if (table) throw Error('already initialized')
  rule = layout.paper
  TableConfig.apply(rule, layout.table_ft)
  Ball.id = 0
  table = new Table(layout.balls.map(([x, y], i) => new Ball(new Vector3(x, y, 0), undefined, i)))
  table.cueball = table.balls[layout.cue_ball]
  table.cushionModel = mathavanAdapter
  // The browser advances the rack while the player is aiming. Several snooker
  // questions park unused reds in pocket mouths, so settle before the stroke.
  if (rule === 'snooker') {
    table.advance(tick)
    let ticks = 1
    while (!table.allStationary() && ticks < 90 * 512) {
      table.advance(tick)
      ticks += 1
    }
    if (!table.allStationary()) throw Error('native rack failed to settle')
    table.outcome = []
    table.time = 0
  }
  if (rule === 'threecushion') {
    table.proximityIndicator = new ProximityIndicator()
    table.proximityIndicator.hide()
    table.proximityEnabled = true
  }
  return {
    commit, balls: balls(),
    geometry: {
      x_limit: TableGeometry.tableX, y_limit: TableGeometry.tableY, ball_radius: R,
      pockets: TableGeometry.hasPockets ? PocketGeometry.pocketCenters.map(p => [p.pos.x, p.pos.y]) : [],
    },
  }
}

function shoot([angle, power, x, y, elevation]) {
  if (!table || finished) throw Error('exactly one shot per table')
  finished = true
  table.shotStartConditions = undefined
  const cue = table.cueball
  table.outcome = [Outcome.hit(cue, power, 0)]
  const strike = cueStrike(angle, power, new Vector3(x, y, 0), elevation)
  cue.state = State.Sliding
  cue.vel.copy(strike.vel)
  cue.rvel.copy(strike.rvel)
  const frames = [balls()]
  let ticks = 0
  while (!table.allStationary() && ticks < 90 * 512) {
    table.advance(tick)
    ticks += 1
    if (ticks % 85 === 0) frames.push(balls())
  }
  if (!table.allStationary()) throw Error('native balls failed to settle in 90 simulated seconds')
  if (rule === 'snooker') {
    // On the first stroke the browser controller's target is a red. Its foul
    // branch respots colours before posting the scored stationary table.
    const info = SnookerUtils.shotInfo(table, table.outcome, true, false)
    if (info.pots && (!info.legalFirstCollision || !Outcome.onlyRedsPotted(table.outcome))) {
      SnookerUtils.respotAllPottedColours(table, table.outcome).forEach(b => b.fround())
    }
  }
  const final = balls()
  frames.push(final)
  return {
    balls: final, ticks, frames,
    events: table.outcome.map(o => ({
      type: o.type, a: o.ballA?.id, b: o.ballB?.id, value: o.incidentSpeed, time_ms: o.timestamp,
    })),
  }
}

for await (const line of createInterface({ input: process.stdin })) {
  try {
    const request = JSON.parse(line)
    const response = request.action === 'init' ? init(request.layout) : shoot(request.shot)
    process.stdout.write(JSON.stringify(response) + '\n')
  } catch (error) {
    process.stdout.write(JSON.stringify({ error: String(error) }) + '\n')
  }
}
