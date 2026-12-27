// Run the published board, request generator, packing checks and native counters.
const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const script = fs.readFileSync(process.argv[2],"utf8").split("<script>")[1].split("</script>")[0];
const stage=Number(process.argv[3]);
let seed=42 + stage*65537;
const math=Object.create(Math);
math.random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const world = {
  window:{},Image:class {}, Math:math, oncontextmenu:null, onkeydown:null, onkeyup:null,
  onmousedown:null, onmousemove:null, onmouseup:null, onwheel:null
};
const code=script.slice(0,script.indexOf("let rs,ls,as,cs")) +
  "globalThis.bridge={Board:os,House:Yt,point:c}}()";
vm.runInNewContext(code,world);
const {Board,House,point}=world.bridge;
const board=new Board(15,15);
let piece=null, skips=3, lost=false, won=false;
const target=[0,12,28,48,70,88,106,123,138,150][stage];
function next() {
  board.ks();
  piece=new House(point());
  const placeable=board.Ms(piece);
  lost=!board.ws || (!placeable && skips===0);
}
function advance(action) {
  if(!piece) {
    if(action==="done" && board.fs) next();
    if(action.startsWith("road ")) {
      const [x,y,x1,y1]=action.slice(5).split(",").map(Number);
      if (x!==x1 && y!==y1) return;
      const type=board.vs(x,y).type;
      board.Rs(point(x,y),point(x1,y1),type===2||type===5?0:2);
      board.$s();
      board.jt();
    }
  } else if(action==="skip" && skips>0) {
    skips--;
    next();
  } else if(action==="rotate") {
    piece.rotate(1);
  } else if(action.startsWith("put ")) {
    const [x,y]=action.slice(4).split(",").map(Number);
    piece.ht=point(2*x,2*y);
    if(board.ps(piece) && board.ys(piece)) {
      board.Ss(piece);
      if(board.Ps().Ws>=target) won=true;
      else next();
    }
  }
}
function view() {
  const terrain=[];
  for(let y=0;y<15;y++) {
    let row="";
    for(let x=0;x<15;x++) row+=".HR??!"[board.vs(x,y).type];
    terrain.push(row);
  }
  return {terrain,roads_ready:!!board.fs,phase:piece?"housing":"roads",
    request:piece&&!won?piece.Ot.map(row=>row.map(v=>v&7?"H":".").join("")):[],
    skips,houses:board.ls.length,covered:board.Ps().Ws,target,won,lost};
}
if(require.main===module) {
  console.log(JSON.stringify(view()));
  readline.createInterface({input:process.stdin}).on("line",line=>{
    advance(line);
    console.log(JSON.stringify(view()));
  });
}
