// Map text cells to the native tensors used by js/tile.js, without a browser.
import {createInterface} from 'node:readline';
import * as full from './full.mjs';
import {WinningStatus} from './winning_status.mjs';
import {velocityI, velocityJ} from './const.mjs';

const optics = {
  '.': full.identity, D: full.zero, X: full.zero, g: full.glass,
  '=': full.thinMirror[0], '|': full.thinMirror[2],
  '~': full.thinSplitter[0], ':': full.thinSplitter[2],
  '/': full.thinMirror[1], '\\': full.thinMirror[3],
  '+': full.thinSplitter[1], '-': full.thinSplitter[3],
};
function cell(c) {
  const rotation = '>^<v'.indexOf(c);
  if (rotation >= 0) {
    return {rotation, type: {generation: r => full.source[r]}, transitionAmplitudes: full.zero};
  }
  if (!Object.hasOwn(optics, c)) throw Error('Unknown optical element');
  return {type: {}, transitionAmplitudes: optics[c], tileName: c === 'X' ? 'Mine' : c,
          isDetector: c === 'D'};
}

function evaluate(rows) {
  const matrix = Array.from(rows[0], (_, x) => rows.map(row => cell(row[x])));
  const result = new WinningStatus(matrix);
  result.run();
  const detectors = matrix.flat().filter(tile => tile.isDetector).length;
  const won = result.compareToObjectives(1, detectors);
  const hits = result.absorptionProbabilities.filter(({i, j}) => matrix[i]?.[j]?.isDetector);
  const rays = new Map();
  for (const state of result.rays) {
    for (const {i, j, to} of state) {
      const dir = to[0];
      rays.set([i, j, dir].join(','), [i, j, i + velocityI[dir], j + velocityJ[dir]]);
    }
  }
  return {won, hits, forbidden: result.probsAtMines, rays: [...rays.values()]};
}
for await (const line of createInterface({input:process.stdin})) {
  console.log(JSON.stringify(evaluate(JSON.parse(line))));
}
