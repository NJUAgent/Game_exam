// Only primitive strings cross the WASM boundary. Never stringify guest objects or exceptions.
'use strict';
const fs = require('node:fs');
const readline = require('node:readline');
const { getQuickJS } = require('quickjs-emscripten');
const seat = process.argv[2];
const lines = readline.createInterface({input: process.stdin})[Symbol.asyncIterator]();

async function main() {
  const vm = (await getQuickJS()).newContext();
  vm.runtime.setMemoryLimit(32 * 1024 * 1024);
  vm.runtime.setMaxStackSize(512 * 1024);
  let ticks = 0, total = 0, deadline, fault;
  vm.runtime.setInterruptHandler(() =>
    ++ticks > 500 || ++total > 5000 || performance.now() > deadline);

  function fail(reason) {
    if (!fault) fs.writeFileSync(seat + '.fault', fault = reason);
  }

  function run(code, expectString = false) {
    if (fault) return;
    ticks = 0;
    deadline = performance.now() + 500;
    const result = vm.evalCode(code, 'bot.js', {type: 'global'});
    if (result.error) {
      result.error.dispose();
      fail(ticks > 500 || total > 5000 || performance.now() > deadline ? 'budget' : 'javascript');
      return;
    }
    const h = result.value;
    try {
      if (expectString) {
        if (vm.typeof(h) !== 'string') return fail('missing_response');
        const size = vm.getProp(h, 'length');
        const length = vm.getNumber(size);
        size.dispose();
        if (length > 4096) return fail('invalid_line');
        const s = vm.getString(h);
        if (s.length !== length || /[^\x20-\x7e]/.test(s)) return fail('invalid_line');
        return s.trim();
      }
      if (vm.typeof(h) !== 'undefined') fail('unexpected_response');
    } finally {
      h.dispose();
    }
  }

  run('delete globalThis.Date; delete Math.random; delete globalThis.WeakRef; delete globalThis.FinalizationRegistry; void 0');
  run(fs.readFileSync(seat + '.js', 'utf8') + '\n; if (typeof onLine !== "function") throw 0; void 0');
  let count = 0;
  for await (const line of lines) {
    const [cmd, phase, ...regions] = line.split(' ');
    const pick = cmd === 'pick_starting_regions';
    const ask = pick || cmd === 'go';
    let reply = run('onLine(' + JSON.stringify(line) + ')', ask);
    if (!ask) continue;
    if (pick && !fault) {
      const ids = reply.split(/ +/);
      if (ids.length !== 6 || new Set(ids).size !== 6 || !ids.every(x => regions.includes(x)))
        fail('invalid_pick');
      reply = ids.join(' ');
    } else if (!fault && reply !== 'No moves') {
      const pattern = phase === 'place_armies' ? /^PLR[12] place_armies \d{1,2} \d{1,6}$/
        : /^PLR[12] attack\/transfer \d{1,2} \d{1,2} \d{1,6}$/;
      const moves = reply.split(',').map(s => s.trim());
      if (!moves.every(m => m.startsWith(seat + ' ') && pattern.test(m))) fail('invalid_move');
      reply = moves.join(',');
    }
    // Drain the native engine deterministically after a forfeit. Its result cannot override the fault.
    if (fault) reply = pick ? regions.slice(0, 6).join(' ') : 'No moves';
    fs.writeFileSync(seat + '.count', String(++count));
    console.log(reply);
  }
  vm.dispose();
}
main().catch(() => process.exit(2));
