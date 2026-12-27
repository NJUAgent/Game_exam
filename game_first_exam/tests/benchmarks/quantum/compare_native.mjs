// Use upstream Tile objects so the reference does not reuse the adapter's cell mapping.
import assert from "node:assert/strict";
import fs from "node:fs";
import {pathToFileURL} from "node:url";

const load = (dir, name) => import(pathToFileURL(dir + "/" + name + ".mjs"));
const upstream = process.argv[2];
const tiles = await load(upstream, "tile");
const {WinningStatus} = await load(upstream, "winning_status");
const {Simulation} = await load(upstream, "simulation");
const {Simulation: Integrated} = await load(process.argv[3], "simulation");
const {velocityI, velocityJ} = await load(upstream, "const");
const cells = {
  ".": [tiles.Vacuum], D: [tiles.DetectorFour], X: [tiles.Mine], g: [tiles.Glass],
  "/": [tiles.ThinMirror, 1], "\\": [tiles.ThinMirror, 3],
  "+": [tiles.ThinSplitter, 1], "-": [tiles.ThinSplitter, 3]
};

function cell(symbol, x, y) {
  const direction = ">^<v".indexOf(symbol);
  const [type, rotation = 0] = direction >= 0 ? [tiles.Source, direction] : cells[symbol];
  return new tiles.Tile(type, rotation, true, x, y);
}

function propagate(Class, matrix) {
  let seed = 42;
  Math.random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
  const game = new Class(matrix);
  game.initialize();
  game.propagateToEnd(false);
  return game;
}

const counts = {opening: 0, sample: 0, edit: 0, solution: 0, states: 0};
for (const [grid, kind, observed] of JSON.parse(fs.readFileSync(0, "utf8"))) {
  const matrix = Array.from(grid[0], (_, x) => grid.map((line, y) => cell(line[x], x, y)));
  const reference = propagate(Simulation, matrix);
  const integrated = propagate(Integrated, matrix);
  assert.deepEqual(integrated.history, reference.history);
  assert.deepEqual(integrated.measurementHistory, reference.measurementHistory);
  const verdict = new WinningStatus(matrix);
  verdict.run();
  const won = verdict.compareToObjectives(1, matrix.flat().filter(t => t.isDetector).length);
  const hits = verdict.absorptionProbabilities.filter(({i, j}) => matrix[i]?.[j]?.isDetector);
  const edges = new Map();
  for (const state of reference.history) {
    for (const {i, j, to} of state) {
      const dir = to[0];
      edges.set([i, j, dir].join(","), [i, j, i + velocityI[dir], j + velocityJ[dir]]);
    }
  }
  assert.deepEqual(observed, {won, hits, forbidden: verdict.probsAtMines, rays: [...edges.values()]});
  if (kind === "solution") assert.equal(won, true);
  counts[kind]++;
  counts.states += reference.history.length;
}
console.log(JSON.stringify(counts));
