import { spawn } from 'node:child_process';

export class BrainProcess {
  constructor(name, image) {
    this.ready = false;
    this.busy = false;
    this.pending = null;
    this.seq = 0;
    const args = ['run', '--rm', '-i', '--pull=never', '--name', name, '--network=none',
      '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges', '--user=65534:65534',
      '--pids-limit=32', '--memory=192m', '--cpus=1', '--log-driver=none', image];
    this.child = spawn('docker', args, { stdio: ['pipe', 'pipe', 'ignore'] });
    this.name = name;
    this.child.stdin.on('error', () => {});
    let remainder = Buffer.alloc(0);
    this.child.stdout.on('data', (bytes) => {
      remainder = Buffer.concat([remainder, bytes]);
      if (remainder.length > 100000) {
        this.finish({ crashed: true, error: 'oversized worker response' });
        this.child.kill();
        return;
      }
      const breakAt = remainder.indexOf(10);
      if (breakAt < 0) return;
      const line = remainder.subarray(0, breakAt);
      remainder = remainder.subarray(breakAt + 1);
      if (this.pending === null) return;
      try {
        if (remainder.length !== 0) throw new Error('extra worker data');
        this.finish(this.validateReply(JSON.parse(line)));
      } catch {
        this.finish({ crashed: true, error: 'bad worker response' });
        this.child.kill();
      }
    });
    this.child.on('error', () => this.finish({ crashed: true, error: 'worker launch failed' }));
    this.child.on('exit', () => this.finish({ crashed: true, error: 'worker exited' }));
  }

  validateReply(reply) {
    if (!reply || reply.id !== this.seq) throw new Error('wrong worker response id');
    const result = {};
    if (typeof reply.ok === 'boolean') result.ok = reply.ok;
    if (typeof reply.ms === 'number' && Number.isFinite(reply.ms) && reply.ms >= 0) result.ms = reply.ms;
    if (typeof reply.error === 'string') result.error = reply.error.slice(0, 600);
    if (reply.timeout === true) result.timeout = true;
    if (Array.isArray(reply.logs)) result.logs = reply.logs.slice(0, 20)
      .filter((line) => typeof line === 'string').map((line) => line.slice(0, 256));
    if (typeof reply.stateJson === 'string' && Buffer.byteLength(reply.stateJson) <= 65536) result.stateJson = reply.stateJson;
    if (typeof reply.json === 'string' && Buffer.byteLength(reply.json) <= 8192) result.json = reply.json;
    return result;
  }

  finish(reply) {
    if (this.pending === null) return;
    const { timer, resolve } = this.pending;
    this.pending = null;
    clearTimeout(timer);
    resolve(reply);
  }

  request(msg, timeout) {
    if (this.pending !== null) throw new Error('concurrent worker request');
    if (this.child.exitCode !== null || this.child.signalCode !== null) {
      return Promise.resolve({ crashed: true, error: 'worker exited' });
    }
    return new Promise((resolve) => {
      const timer = setTimeout(() => this.finish({ watchdog: true, error: 'worker response timed out' }), timeout);
      this.pending = { resolve, timer };
      this.child.stdin.write(JSON.stringify({ ...msg, id: ++this.seq }) + '\n');
    });
  }

  async load(code, info, seed, oldState) {
    // First container startup includes cold Docker I/O. Native VM and decision
    // budgets are unchanged. A live reload still runs against the match clock.
    const timeout = this.seq === 0 ? 120000 : 20000;
    const reply = await this.request({ type: 'load', code, info: JSON.stringify(info), seed, oldState }, timeout);
    if (reply.ok === true) this.ready = true;
    else if (reply.crashed || reply.watchdog) this.ready = false;
    return reply;
  }

  decide(view) {
    if (!this.ready || this.busy) return null;
    this.busy = true;
    this.decision = this.request({ type: 'decide', view }, 500).finally(() => { this.busy = false; });
    return this.decision;
  }

  async state() {
    if (!this.ready) return '';
    if (this.decision) await this.decision;
    const reply = await this.request({ type: 'state' }, 1000);
    return reply.stateJson || '';
  }

  async kill() {
    this.ready = false;
    this.finish({ crashed: true, error: 'worker closed' });
    this.child.stdin.end();
    await new Promise((resolve) => {
      const rm = spawn('docker', ['rm', '-f', this.name], { stdio: 'ignore' });
      const timer = setTimeout(() => { rm.kill(); resolve(); }, 5000);
      const done = () => { clearTimeout(timer); resolve(); };
      rm.once('error', done);
      rm.once('exit', done);
    });
    this.child.kill();
  }
}
