// Load the unmodified browser scripts in their original order. Only presentation
// effects (CSS, sound, sprite visibility and repaint callbacks) are stubbed.
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const { createInterface } = require('node:readline')
const vm = require('node:vm')

function element() {
  return {
    firstChild: {}, dataset: {}, style: {}, addEventListener() {},
    appendChild() {}, removeChild() {}, insertAdjacentHTML() {}
  }
}

const game = vm.createContext({
  document: {
    getElementById: element, getElementsByClassName: () => [element()],
    createElement: element, createTextNode: () => '', head: element()
  },
  floor: '', grass: '', btouv: () => 0, setTimeout() {},
  aa: { play() {} }, addEventListener() {}
})
game.window = game
for (const filename of ['as.js', 'util.js', 'escapist.js', 'enemy.js', 'game.js']) {
  vm.runInContext(readFileSync(join(__dirname, filename), 'utf8'), game, { filename })
}

const cell = obj => [obj.x, obj.y]
const body = enemy => enemy ? [cell(enemy), ...enemy.$tail.map(cell)] : []
function report(event) {
  console.log(JSON.stringify({
    depth: game.depth, player: cell(game.escapist),
    red: body(game.enemy1), blue: body(game.enemy2),
    escaped: game.$scr.className === 'win', event
  }))
}

const directions = new Map([
  ['left', 'ArrowLeft'], ['right', 'ArrowRight'],
  ['up', 'ArrowUp'], ['down', 'ArrowDown']
])
report('start')
createInterface({input: process.stdin}).on('line', action => {
  if (!directions.has(action) || !game.depth) throw new Error('Invalid key or closed game')
  game.controls({ key: directions.get(action), preventDefault() {} })
  // Complete the browser's transitionend callbacks before the next input.
  if (game.escapist.levelComplete) {
    game.moved()
    report('exit')
  } else if (game.$caught.className === 's') {
    game.throwBack()
    report('caught')
  } else {
    report('move')
  }
})
