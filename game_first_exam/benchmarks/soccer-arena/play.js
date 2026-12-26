import fs from 'node:fs';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { parseArgs } from 'node:util';
import { ArenaMatch } from './native/server/arena/match.js';
import { createRecorder } from './native/server/arena/recorder.js';
import { TRACKING_COLS, ORDER_COLS, EVENT_COLS } from './native/server/arena/teamdata.js';
import { brainInfo } from "./native/shared/brain_api.js";
import { BrainProcess } from './adapter.js';
import { LiveArenaMatch, liveSocket } from './live.js';

const { values } = parseArgs({ options: {
  brain: { type: 'string' }, opponent: { type: 'string' },
  side: { type: 'string', default: 'home' }, seed: { type: 'string' },
  mode: { type: 'string' }, out: { type: 'string' },
  repeat: { type: 'string' },
  'live-socket-dir': { type: 'string' }, 'kickoff-file': { type: 'string' }, 'agent-end-file': { type: 'string' },
  'worker-image': { type: 'string' }, 'worker-prefix': { type: 'string' },
} });
const { brain, opponent, side, mode, out } = values;
const live = mode === 'live';
const official = mode === 'official' || live;
const image = values['worker-image'];
const prefix = values['worker-prefix'];
const seed = Number(values.seed);
const repeat = values.repeat === undefined ? undefined : Number(values.repeat);
if (!brain || !out || !['home', 'away'].includes(side) ||
    !['short', 'fast', 'official', 'live'].includes(mode) || !Number.isInteger(seed) ||
    seed < 0 || seed >= 2 ** 31 || (official && (!image || !prefix)) ||
    (live && (!values['live-socket-dir'] || !values['kickoff-file'])) ||
    (repeat !== undefined && (!official || ![1, 2].includes(repeat))) ||
    (!official && ![1, 2, 3].includes(seed))) {
  throw new Error('usage: --brain FILE [--opponent FILE] --side home|away --seed N --mode short|fast --out DIR');
}
function source(file) {
  const bytes = fs.readFileSync(file);
  const code = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
  if (!code.trim() || bytes.length > 65536) throw new Error('brain must be 1–65536 UTF-8 bytes');
  return code;
}
const me = side === 'home' ? 0 : 1;
const code = [source(brain), source(opponent || new URL('./kit/fixed_opponent.js', import.meta.url))];
if (me === 1) code.reverse();
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');
const roster = JSON.parse(fs.readFileSync(new URL('./native/roster.json', import.meta.url), 'utf8'));
const Match = live ? LiveArenaMatch : ArenaMatch;
const arena = new Match({ seed, fast: !official, halfLengthSec: mode === 'short' ? 20 : 300,
  roster, startCode: code, ...(live ? { baselineCode: code[me] } : {}) }, image, prefix);

// A formal seat may restart its own program, but it never receives another source.
if (official) {
  for (const T of arena.T) T.sandbox = new BrainProcess(prefix + '-' + T.team, image);
  arena._reload = async (team, version) => {
    team.swapping = true;
    await team.sandbox.kill();
    team.sandbox = new BrainProcess(prefix + '-' + team.team, image);
    try {
      const result = await team.sandbox.load(version.code, brainInfo(arena.m, team.team),
        arena.seed + team.team + version.n * 7919 + team.health.kills);
      return result.ok === true;
    } finally {
      team.swapping = false;
      team.latest = null;
    }
  };
  if (!live) arena._rollback = async (team, reason) => {
    arena.policyFailures ??= {};
    arena.policyFailures[team.team] = reason;
    arena._end('policy_failure');
  };
}
fs.mkdirSync(out, { recursive: false });
let recorder, closeSocket;
try {
  await arena.init();
  if (official) {
    recorder = createRecorder({ dir: out, name: 'replay.arena.gz', header: {
      kind: 'arena', seed, side, repeat, halfLengthSec: 300, snapshotHz: 30, roster, source_sha256: code.map(sha),
    } });
    arena.on('snap', (snapshot) => recorder.frame(snapshot));
    arena.on('arena', (event) => recorder.write({ k: 'a', event }));
    if (live) closeSocket = await liveSocket(arena, me, values['live-socket-dir'], values['kickoff-file'], values['agent-end-file']);

  }
  const started = performance.now();
  const timer = official ? setTimeout(() => arena._end('wall_timeout'), 840000) : null;
  let result;
  try {
    result = await arena.start();
  } finally {
    clearTimeout(timer);
  }
  const xg = arena.stats.cum.map((stats) => stats.xg);
  const data = { schema: 'soccer-arena-leg/1.0', mode, seed, side, repeat, half_length_s: arena.m.halfLen,
    reason: result.reason, score: result.score, xg, xgd: xg[me] - xg[1 - me],
    shots: arena.stats.cum.map((stats) => stats.shots), ticks: arena.m.tick,
    sim_seconds: arena.m.time, elapsed_s: (performance.now() - started) / 1000,
    source_sha256: code.map(sha), versions: arena.T.map((team) => team.versions.length),
    ...(live ? { version_history: arena.T.map((team) => team.versions.map((v) => ({
      version: v.n, source: v.source, source_sha256: sha(v.code), live_at: v.liveAt, ended_at: v.endedAt,
    }))) } : {}),
    health: arena.T.map((team) => arena.healthOf(team)), policy_failures: arena.policyFailures ?? {},
    digest: arena.getDigest(me, { mark: false }) };
  if (recorder) {
    recorder.write({ k: 'end', result });
    await recorder.close();
    data.replay_sha256 = sha(fs.readFileSync(path.join(out, 'replay.arena.gz')));
    // Keep validated orders for both seats with the trusted referee. No
    // opponent data is returned by either the practice kit or live client.
    data.orders_sha256 = arena.teamData.map((team, seat) => {
      const bytes = gzipSync([ORDER_COLS.join(','), ...team.orders, ''].join('\n'));
      fs.writeFileSync(path.join(out, `orders-${seat}.csv.gz`), bytes);
      return sha(bytes);
    });
  } else {
    const team = arena.teamData[me];
    for (const [name, cols] of [['tracking', TRACKING_COLS], ['orders', ORDER_COLS], ['events', EVENT_COLS]]) {
      fs.writeFileSync(path.join(out, name + '.csv'), cols.join(',') + '\n' + team[name].join('\n') + '\n');
    }
  }
  const json = JSON.stringify(data, null, 2);
  fs.writeFileSync(path.join(out, 'result.json'), json + '\n');
  console.log(JSON.stringify({ score: data.score, xg, side, seed, mode, reason: data.reason }));
} finally {
  if (closeSocket) closeSocket();
  await arena.stop();
}
