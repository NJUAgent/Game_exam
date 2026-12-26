// Compare a frozen match with a clean checkout of RTS Arena, without executing a submission.
// node game_first_exam/tests/rtsarena_parity.mjs <upstream checkout> <game-01> [game-02 ...]
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'

const [checkout, ...games] = process.argv.slice(2)
assert(checkout && games.length, 'provide an upstream checkout and at least one match directory')
const upstream = resolve(checkout)
const root = fileURLToPath(new URL('../benchmarks/rtsarena/', import.meta.url))
const git = (...args) => execFileSync('git', ['-C', upstream, ...args], {encoding:'utf8'}).trim()
assert.equal(git('rev-parse', 'HEAD'), '2f496923664e2127f398747c60b80b804a30889a')
assert.equal(git('status', '--porcelain'), '', 'use an unmodified upstream checkout')
const read = path => JSON.parse(readFileSync(path, 'utf8'))
const scenario = read(join(upstream, 'scenarios/duel-ladder.json'))
assert.deepEqual(read(join(root, 'duel-ladder.json')), scenario)

async function engine(base) {
  const load = file => import(pathToFileURL(join(base, file)))
  const {Game} = await load('sim/game.mjs')
  const {observe} = await load('sim/observe.mjs')
  const {judge} = await load('tools/solo/judge.mjs')
  const {resolveScenarioRules} = await load('tools/solo/scenario.mjs')
  const rules = resolveScenarioRules(scenario)
  return {Game, observe, judge, rules}
}
const engines = await Promise.all([engine(upstream), engine(join(root, 'native'))])

for (const dir of games) {
  const match = read(join(dir, 'match.json'))
  assert(['destroyed', 'cutoff'].includes(match.end), 'use a destruction or cutoff record')
  assert(Number.isInteger(match.ticks) && match.ticks > 0 && match.ticks <= 15000)
  const result = read(join(dir, 'result.json'))
  const [start, ...log] = readFileSync(join(dir, 'log.jsonl'), 'utf8').trim().split('\n').map(JSON.parse)
  const page = readFileSync(join(dir, 'replay.html'), 'utf8')
  const payload = page.split('<script id="match" type="application/json">')[1].split('</script>')[0]
  const viewer = JSON.parse(payload)
  assert.deepEqual(viewer.start, start)
  assert.deepEqual(viewer.commands, log.filter(r => r.type === 'cmd').map(r => [r.t, r.p, r.cmd]))
  assert.deepEqual(viewer.checkpoints, log.filter(r => r.type === 'state').map(r => [r.t, r.hash]))
  assert.deepEqual(viewer.result, {tick:match.ticks, hash:match.hash, end:match.end, winner:match.winner})
  assert.equal(start.type, 'start')
  assert.equal(start.seed, match.seed)
  assert.deepEqual(start.teams, [1, 2])
  assert.deepEqual(log.pop(), {type:'result', ...result})
  const players = start.bots.map((name, i) => ({name, team:i + 1}))
  const sims = engines.map(({Game, rules}) => {
    assert.deepEqual(rules, start.rules)
    return new Game({seed:start.seed, players:structuredClone(players), numPlayers:2, rules})
  })
  const [a, b] = sims
  let index = 0, commands = 0, views = 0, checkpoints = 0
  const initial = a.hash()
  for (let tick = 0; tick <= match.ticks; tick++) {
    assert.equal(a.t, tick)
    assert.equal(b.t, tick)
    assert.equal(a.hash(), b.hash(), 'divergent state at tick ' + tick)
    if (tick < match.ticks && tick % 20 === 0 && !a.over) {
      for (const seat of [1, 2]) {
        const obs = engines.map(({observe}, i) =>
          observe(sims[i], seat, {sinceTick:tick ? tick - 20 : -1, fullIds:true}))
        assert.deepEqual(obs[0], obs[1])
        views++
      }
    }
    while (log[index]?.t === tick) {
      const row = log[index++]
      if (row.type === 'state') {
        assert.equal(row.hash, a.hash())
        assert.deepEqual(row.players, a.players.filter(Boolean).map(p =>
          ({id:p.id, res:p.res, pop:p.pop, cap:p.cap, tier:p.tier, score:a.score(p)})))
        checkpoints++
      } else {
        assert.equal(row.type, 'cmd')
        const [x,y] = sims.map(g => g.command(row.p, structuredClone(row.cmd)))
        assert.deepEqual(x, y)
        assert.equal(x.ok, row.ok)
        assert.equal(x.ok ? undefined : x.error, row.err)
        commands++
      }
    }
    if (tick < match.ticks) {
      assert(!a.over && !b.over)
      a.step()
      b.step()
    }
  }
  assert.equal(index, log.length)
  for (const g of sims) {
    const native = {...g.result(), hash:g.hash()}
    if (!g.over) native.reason = 'cutoff'
    assert.deepEqual(JSON.parse(JSON.stringify(native)), result)
  }
  assert.equal(match.hash, result.hash)
  assert.equal(match.ticks, result.tick)
  assert.deepEqual(match.faults, [])
  for (const {judge} of engines) {
    const j = judge({result, logPath:resolve(dir), scenario, modelSeat:match.seat})
    assert.equal(j.end.source, 'resim')
    assert.equal(j.metrics.rulesMatchScenario, true)
    assert.equal(j.endClass, match.end)
    assert.equal(j.outcome, match.outcome)
  }
  assert.equal(match.winner, match.end === 'destroyed' ? result.winnerTeam : null)
  console.log(JSON.stringify({dir, seed:match.seed, initial, ticks:match.ticks, commands, views,
    checkpoints, final:result.hash, end:match.end, outcome:match.outcome, winner:match.winner}))
}
