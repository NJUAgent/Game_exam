// Load only the pinned executable dependency. No external resources or saved game.
const fs = require('node:fs');
const vm = require('node:vm');
const readline = require('node:readline');
const source = fs.readFileSync(process.argv[2], 'utf8').split('<script>')[1].split('</script>')[0];
const el = () => ({relList:{supports:()=>true},style:{setProperty(){}}});
const world = vm.createContext({
  document:{querySelector(){},querySelectorAll(){return []},createElement:el,
            documentElement:el(),body:el()},
  window:{},localStorage:{getItem(){return null}},customElements:{define(){}},
  HTMLElement:class {},AudioContext:class {}
});
const {Grid,level} = vm.runInContext(source + '\n;({Grid:at,level:G})',world);
function count(board, type) {
  const tiles = board.M.filter(t => t.type === type);
  return {total:tiles.length,j:tiles.filter(t => t.hide).length};
}
function game(board) {
  const grid = new Grid();
  grid.level = board;
  grid.G = count(board,3);
  grid.D = count(board,1);
  // Replace the animation callback. A hidden collectible is already picked up.
  grid.tt = () => {grid.D = count(grid.level,1)};
  return grid;
}
function step(board, act) {
  const grid = game(board);
  grid.V(act < 4 ? 'BLACK':'YELLOW',act%4);
  return grid.level;
}
function view(board) {
  const grid = game(board);
  const items = board.M.filter(t=>!t.hide).map(t=>[t.type,t.position.x,t.position.y]);
  return {width:board.width,height:board.height,items,
          cats:board.N.map(t=>[t.position.x,t.position.y,!!t.destroy]),
          keys:grid.G.j,locks:grid.G.total,coins:grid.D.j,total:grid.D.total,
          won:grid.nt(),lost:!grid.nt() && board.N.some(t=>t.destroy)};
}
if (require.main === module) {
  let board;
  for (const command of ['start']) {
    board=level(Number(process.argv[3])-1);
    console.log(JSON.stringify(view(board)));
  }
  readline.createInterface({input:process.stdin}).on('line',line=>{
    board=step(board,Number(line));
    console.log(JSON.stringify(view(board)));
  });
}
module.exports={step,view,level};
