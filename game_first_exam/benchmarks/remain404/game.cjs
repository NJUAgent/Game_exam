const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const source = fs.readFileSync(process.argv[2], "utf8").split("<script>")[1].split("</script>")[0];
const world = { window:{document:{createElement:()=>({getContext:()=>({})})}} };
// Capture the level constructor instead of entering the menu and skip rendering.
vm.runInNewContext(source.replace("l.main()}", "window.bridge={stage:u,game:l,phase:g}}")
  .replace('for(t.fillStyle="#AAA"', 'return;for(t.fillStyle="#AAA"'), world);
const {stage,game,phase}=world.window.bridge;
game.s={play(){}};
const canvas={canvas:{width:1920,height:1080}};
function prepare(level) {
  const scene=new stage({loadLevel(){scene.won=true},end(){scene.won=true}},canvas);
  scene.loadLevel(game.r.lvl[level-1]);
  scene.update(canvas,1/30);
  return scene;
}
function advance(s,action) {
  if (action === "clap") {
    s.distract();
    for(let i=0;i<31 && s.currentActor>=0;i++) s.update(canvas,1/30);
    return;
  }
  const [x,y] = action.split(",").map(Number);
  const player = s.actor[s.currentActor];
  if (player.dst.get(x,y) < 0 || player.dst.get(x,y)>10) return;
  player.click((x+.5)*s.grid,(y+.5)*s.grid);
  for(let i=0;i<3000;i++) {
    s.update(canvas,1/30);
    if (s.won || s.currentActor<0) return;
    const p = s.actor[s.currentActor];
    if(p.isPlayer() && p.phase===phase.TURN_START) return;
  }
  throw new Error("Native turn did not settle");
}
function view(s) {
  const width=s.bsp.w,height=s.bsp.h;
  const point=a=>[Math.floor(a.x/s.grid),Math.floor(a.y/s.grid)];
  const terrain=[];
  for(let y=0;y<height;y++) {
    let row="";
    for(let x=0;x<width;x++) {
      const distance=s.player[s.currentActor]?.dst.get(x,y);
      row+=s.bsp.get(x,y)?"#":distance>=0&&distance<=10?"+":".";
    }
    terrain.push(row);
  }
  const exit=s.lvl.gl[0];
  return {
    terrain,goal:[exit.x,exit.y,exit.w,exit.h].map(c=>c/s.grid),
    players:s.player.map(point),active:s.currentActor,
    guards:s.actor.slice(s.player.length).map(a=>[...point(a),Math.round(a.dir*180/Math.PI)%360]),
    won:!!s.won,lost:!s.won && s.currentActor===-1
  };
}
if (require.main === module) {
  const scene=prepare(Number(process.argv[3]));
  console.log(JSON.stringify(view(scene)));
  readline.createInterface({input:process.stdin}).on("line",line=>{
    advance(scene,line);
    console.log(JSON.stringify(view(scene)));
  });
}
