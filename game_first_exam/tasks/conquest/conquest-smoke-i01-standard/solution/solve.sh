#!/bin/bash
set -euo pipefail
cp /app/output/bot.js /app/previous.js
cat > /app/output/bot.js <<'BOT'
// Expand from the lowest numbered border, targeting low region IDs.
const high = false;
const adj = Array.from({length: 43}, () => new Set());
let me, armies, own;

function choose(ids) {
  return high ? Math.max(...ids) : Math.min(...ids);
}

function onLine(line) {
  const a = line.trim().split(/ +/);
  if (a[1] === 'your_bot') me = a[2];
  if (a[1] === 'starting_armies') armies = +a[2];
  if (a[1] === 'neighbors') {
    for (let i = 2; i < a.length; i += 2) {
      for (const j of a[i + 1].split(',').map(Number)) {
        adj[+a[i]].add(j);
        adj[j].add(+a[i]);
      }
    }
  }
  if (a[0] === 'pick_starting_regions') return (high ? a.slice(-6) : a.slice(2, 8)).join(' ');
  if (a[0] === 'update_map') {
    own = new Map();
    for (let i = 1; i < a.length; i += 3) {
      if (a[i + 1] === me) own.set(+a[i], +a[i + 2]);
    }
  }
  if (a[0] !== 'go') return;
  const targets = i => [...adj[i]].filter(k => !own.has(k));
  const edge = [...own.keys()].filter(i => targets(i).length);
  if (a[1] === 'place_armies') {
    const p = choose(edge.length ? edge : [...own.keys()]);
    own.set(p, own.get(p) + armies);
    return me + ' place_armies ' + p + ' ' + armies;
  }
  return edge.filter(i => own.get(i) > 1).map(i =>
    me + ' attack/transfer ' + i + ' ' + choose(targets(i)) + ' ' + (own.get(i) - 1)
  ).join(',') || 'No moves';
}
BOT
python3 /app/kit/practice.py play --opponent-file /app/previous.js --seat 2
python3 /app/kit/practice.py validate --opponent self
python3 /app/kit/practice.py validate --opponent builtin --seed 12345
