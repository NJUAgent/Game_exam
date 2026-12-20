const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const original=fs.readFileSync(process.argv[2],"utf8").split("<script>")[1].split("</script>")[0];
const ctx=new Proxy({}, {get:()=>()=>{}});
const element=()=>({style:{},classList:{add(){},remove(){}},getContext:()=>ctx});
const world=vm.createContext({
  document:{body:element()},localStorage:{},Path2D:class {},location:{hash:""},
  setInterval(){},clearInterval(){},clearTimeout(){},
  setTimeout(fn,ms) {
    // Intro level unlock. Other timeouts are text, flashes or scene transitions.
    if (typeof fn==="function" && String(fn).includes("force_exit_open")) unlock={fn,ms};
  },
  canvas:element(),v:element(),start:element(),exit:element(),dialog3:element(),
  timerdiv:element(),light:element(),devil:element(),angel:element(),audio:0
});
// Use the game's level definitions, initialization, time and gravity logic, and collision code.
const script=original.slice(original.indexOf("s_release=1,lightning="));
vm.runInContext(script,world);
let lost=false, won=false, elapsed=0, unlock=null;
const level=Number(process.argv[3]);
function prepare(n) {
  Object.assign(world,{u:0,l:0,r:0,s:0,R:0,d:0,u_release:1,s_release:1,current_level:n,
    level_transition:0,e(){},win_sound:0,gravity_sound:0,time_sound:0,play_music(){}});
  world.play(...world.levels[n]);
  world.restart=()=>{lost=true};
}
const visited=new Set();
function objective() {
  const h=world.hero;
  const pieces=world.cubes.slice(1).filter(c=>!c.holding && c.x>=0 && c.x<800);
  for (const p of world.time_inverters) if (p.active) visited.add(p.x+","+p.y);
  switch(level) {
    case 0:
    case 2: return !!world.level_transition;
    case 1: return !!world.cube_slots[0].active && pieces.some(c=>
      c.y===425 && !c.vy && pieces.some(d=>d.y===475 && !d.vy && Math.abs(c.x-d.x)<45));
    case 6: return h.inverted && world.cube_slots[0].active && world.exit_open>10;
    case 16: return world.gravity_inversions>=4 && visited.size>0;
    case 19: return visited.size===2 && h.x<=100;
    case 21: return h.inverted && h.hold>0 && world.cubes[h.hold].inverted;
    default: throw new Error("Unregistered level");
  }
}
function advance(action) {
  const [buttons,duration]=action.split(":");
  for(const key of ["u","l","r","s"])world[key]=Number(buttons.includes(key.toUpperCase()));
  for(let i=0;i<Number(duration)&&!lost&&!won;i++) {
    elapsed+=30;
    if(unlock && elapsed>=unlock.ms) {unlock.fn();unlock=null}
    world.draw();
    won=!!objective();
    lost=!won && (lost || !!world.level_transition || world.pause2>=150 ||
                  (level>13 && world.timer<=0));
  }
}
function view() {
  const h=world.hero;
  const rows=[];
  for(let y=0;y<12;y++)
    rows.push(world.map.slice(16*y,16*y+16).map(c=>c==1?"#":".").join(""));
  const portals=list=>list.map(p=>[p.x,p.y,+p.active]);
  return {
    rows,hero:[h.x,h.y,h.vy,+h.grounded,+h.mirror_h,+h.mirror_v,+h.inverted,h.hold],
    cubes:world.cubes.slice(1).flatMap((c,i)=>c.x>=0&&c.x<800&&c.y>=0&&c.y<600?
      [[i+1,c.x,c.y,+c.mirror_v,+c.inverted,c.holding]]:[]),
    slots:world.cube_slots.map(p=>[p.x,p.y,+p.inverted,+p.active]),
    gravity:portals(world.gravity_inverters),time:portals(world.time_inverters),
    flips:world.gravity_inversions,visited:visited.size,
    exit:[world.exit_x,world.exit_y,world.exit_open>10],frame:elapsed/30,
    countdown:level>13?world.timer:null,won,lost
  };
}
if(require.main===module) {
  prepare(level);
  console.log(JSON.stringify(view()));
  readline.createInterface({input:process.stdin}).on("line",line=>{
    advance(line);
    console.log(JSON.stringify(view()));
  });
}
