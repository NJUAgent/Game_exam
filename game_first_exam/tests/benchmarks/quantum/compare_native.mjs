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
  "=": [tiles.ThinMirror, 0], "|": [tiles.ThinMirror, 2],
  "~": [tiles.ThinSplitter, 0], ":": [tiles.ThinSplitter, 2],
  "/": [tiles.ThinMirror, 1], "\\": [tiles.ThinMirror, 3],
  "+": [tiles.ThinSplitter, 1], "-": [tiles.ThinSplitter, 3]
};

function cell(symbol, x, y) {
  const direction = ">^<v".indexOf(symbol);
  const [type, rotation = 0] = direction >= 0 ? [tiles.Source, direction] : cells[symbol];
  return new tiles.Tile(type, rotation, symbol !== ".", x, y);
}

function propagate(Class, matrix) {
  let seed = 42;
  Math.random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
  const game = new Class(matrix);
  game.initialize();
  game.propagateToEnd(false);
  return game;
}

// A browser-free event target for the upstream drag callbacks. SVG attributes,
// transitions and sounds do not affect the grid. Keep stock counts, placement
// rules, blocked drops and rotation in the release's own handlers.
const node = {parentNode: {appendChild() {}}, appendChild() {}};
const selection = new Proxy({}, {get: () => () => selection});
const handlers = {};
globalThis.d3 = {
  event: {sourceEvent: {stopPropagation() {}}},
  select: () => selection,
  behavior: {drag: () => ({on(name, fn) {handlers[name] = fn; return this;}})},
};
const {Stock} = await load(upstream, "stock");
const {bindDrag} = await load(upstream, "drag_and_drop");
const {tileSize} = await load(upstream, "config");
const names = {mirror:"ThinMirror", splitter:"ThinSplitter", glass:"Glass"};

function editor(grid, counts) {
  const matrix = Array.from(grid[0], (_, x) => grid.map((row, y) => cell(row[x], x, y)));
  const board = {
    tileMatrix:matrix, level:{width:grid[0].length, height:grid.length},
    boardGroup: {node:() => node}, clickBehavior() {}, logger:{logAction() {}},
    callbacks:{tileRotated() {}},
    removeTile(x,y) {matrix[x][y] = cell(".", x, y);},
  };
  const stock = new Stock(null, board);
  stock.elementCount({initialStock:Object.fromEntries(
    Object.entries(counts).map(([key,count]) => [names[key], count])), tileRecipes:[]});
  stock.stockSlots = selection;
  bindDrag(selection, board, stock);

  function edit(action) {
    const [op, ...args] = action.split(" ");
    const kind = op === "place" ? args.shift() : null;
    const [x,y,u,v] = args.map(Number);
    let piece;
    if (kind) {
      // Capture the real tile created by the stock factory before dragging it.
      const icon = {
        append() {return this;},
        datum(make) {
          piece = make({name:names[kind], i:board.level.width + 1, j:0});
          return this;
        },
        attr() {return this;},
        each(draw) {draw.call(node, piece); return selection;},
      };
      stock.regenerateTile(icon);
    } else {
      piece = matrix[x][y];
    }
    piece.node = node;
    piece.g = selection;
    const [tx,ty] = op === "return" ? [-1,-1] : op === "move" ? [u,v] : [x,y];
    d3.event.x = (tx + 0.5) * tileSize;
    d3.event.y = (ty + 0.5) * tileSize;
    handlers.dragstart(piece);
    handlers.drag.call(node, piece);
    handlers.dragend(piece);
  }
  function check(rows, inventory) {
    for (const [key, count] of Object.entries(inventory)) assert.equal(stock.stock[names[key]], count);
    matrix.forEach((col,x) => col.forEach((piece,y) => {
      const expected = cell(rows[y][x], x, y);
      assert.equal(piece.type, expected.type);
      assert.equal(piece.rotation, expected.rotation);
      assert.deepEqual([piece.i, piece.j, piece.frozen], [x,y,grid[y][x] !== "."]);
    }));
  }
  return {matrix, edit, check};
}

const counts = {opening: 0, sample: 0, edit: 0, solution: 0, states: 0};
let active;
for (const [grid, kind, observed, stock, action] of JSON.parse(fs.readFileSync(0, "utf8"))) {
  if (kind === "opening") active = editor(grid, stock);
  else if (action !== "fire") active.edit(action);
  active.check(grid, stock);
  const {matrix} = active;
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
