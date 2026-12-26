import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { ArenaMatch } from './native/server/arena/match.js';

export class LiveArenaMatch extends ArenaMatch {
  constructor(options, image, prefix) {
    super(options);
    this.image = image;
    this.prefix = prefix;
  }

  async submitLive(team, code, notes) {
    const seat = this.T[team];
    if (this.over) return { ok: false, error: 'the match is over' };
    if (seat.validating || seat.pendingSwap || seat.swapping) {
      return { ok: false, error: 'a previous submission is still being validated or loaded' };
    }
    if (this.m.time - seat.lastSubmitSim < this.opts.minSubmitGapSec) {
      return { ok: false, error: 'submissions are limited to one every 5 seconds' };
    }
    if (typeof code !== 'string' || !code.trim() || Buffer.byteLength(code) > this.limits.codeBytes) {
      return { ok: false, error: 'submit 1–65536 bytes of JavaScript' };
    }
    if (code === seat.live.code) return { ok: false, error: 'this code is already live' };
    seat.validating = true;
    seat.lastSubmitSim = this.m.time;
    try {
      const result = await validate(code, this.image, this.prefix + '-validate', this.seed + 17, this.opts.smokeSeconds);
      if (this.over) return { ok: false, error: 'the match is over' };
      if (!result.ok) {
        const error = result.stage + ': ' + result.error;
        this._reject(seat, error, notes);
        return { ok: false, error };
      }
      const warnings = [];
      if (result.invalid) warnings.push(`${result.invalid} invalid orders in validation`);
      if (result.timeouts) warnings.push(`${result.timeouts} timed-out decisions in validation`);
      if (!result.ordersGiven) warnings.push('validation used the built-in AI for all decisions');
      const version = this._newVersion(seat, code, notes, 'agent');
      version.smoke = { msAvg: +result.msAvg.toFixed(3), msMax: +result.msMax.toFixed(2), invalid: result.invalid };
      const reply = new Promise((resolve) => { seat.pendingSwap = { version, warnings, resolve }; });
      return await Promise.race([reply, this.done.then(() => ({ ok: false, error: 'the match is over' }))]);
    } finally {
      seat.validating = false;
    }
  }
}

function validate(code, image, name, seed, simSeconds) {
  return new Promise((resolve) => {
    const proc = spawn('docker', ['run', '--rm', '-i', '--pull=never', '--name', name, '--network=none',
      '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges', '--user=65534:65534',
      '--pids-limit=32', '--memory=224m', '--cpus=2', '--log-driver=none', image, 'validate'],
    { stdio: ['pipe', 'pipe', 'ignore'] });
    let output = '';
    const failed = { ok: false, stage: 'validator', error: 'isolated validator unavailable' };
    const timer = setTimeout(() => { proc.kill(); resolve(failed); }, 24000);
    proc.stdin.on('error', () => {});
    proc.stdout.on('data', (part) => {
      output += part;
      if (output.length > 12000) { proc.kill(); resolve(failed); }
    });
    proc.once('error', () => { clearTimeout(timer); resolve(failed); });
    proc.once('close', (status) => {
      clearTimeout(timer);
      try { resolve(status === 0 ? JSON.parse(output) : failed); }
      catch { resolve(failed); }
    });
    proc.stdin.end(JSON.stringify({ code, seed, simSeconds }) + '\n');
  });
}

export async function liveSocket(arena, seat, directory, kickoff, agentEnd) {
  const socket = path.join(directory, 'arena.sock');
  const status = () => ({ started: arena.started, done: arena.over,
    secondsLeft: arena.over ? 0 : Math.ceil(arena.realSecondsLeft()),
    result: arena.over ? { reason: arena.result.reason, score: [arena.m.score[seat], arena.m.score[1 - seat]] } : null });
  arena.done.then(() => {
    const pending = path.join(directory, 'final.json.tmp');
    fs.writeFileSync(pending, JSON.stringify(status()));
    fs.renameSync(pending, path.join(directory, 'final.json'));
  });
  const sockets = new Set();
  const server = http.createServer(async (req, res) => {
    const reply = (status, data) => {
      res.writeHead(status, { 'content-type': 'application/json' });
      res.end(JSON.stringify(data));
    };
    try {
      if (req.method === 'GET' && req.url === '/status') {
        return reply(200, status());
      }
      if (!arena.started) return reply(409, { error: 'the formal match is about to start' });
      if (req.method === 'GET' && req.url === '/digest') return reply(200, arena.getDigest(seat));
      if (req.method === 'GET' && req.url === '/brain') return reply(200, { code: arena.getCode(seat) });
      if (req.method !== 'POST' || req.url !== '/brain') return reply(404, { error: 'unknown operation' });
      const input = [];
      let length = 0;
      for await (const part of req) {
        length += part.length;
        if (length > 400000) { req.destroy(); return; }
        input.push(part);
      }
      if (agentEnd && fs.existsSync(agentEnd)) return reply(409, { error: 'your agent session has ended' });
      const body = JSON.parse(Buffer.concat(input));
      const notes = typeof body.notes === 'string' ? body.notes.slice(0, 600) : '';
      return reply(200, await arena.submitLive(seat, body.code, notes));
    } catch {
      if (!res.headersSent) reply(400, { error: 'invalid request' });
    }
  });
  server.on('connection', (conn) => { sockets.add(conn); conn.on('close', () => sockets.delete(conn)); });
  server.maxConnections = 24;
  server.requestTimeout = 10000;
  server.headersTimeout = 5000;
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(socket, resolve);
  });
  fs.chmodSync(socket, 0o666);
  while (!fs.existsSync(kickoff)) await new Promise((resolve) => setTimeout(resolve, 50));
  return () => {
    for (const conn of sockets) conn.destroy();
    server.close();
    fs.rmSync(socket, { force: true });
  };
}
