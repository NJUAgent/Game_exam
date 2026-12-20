// Evaluate the author's board setup and update callback without the DOM or rendering.
const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const page = fs.readFileSync(process.argv[2], "utf8");
const script = page.split(/<script[^>]*>/).pop().split("</script>")[0];
const world = vm.createContext({
  Path2D: class {}, Image: class {}, localStorage: { getItem() {}, setItem() {} }
});
const setup = script.slice(0, script.indexOf(",zt=document.getElementById"));
const frame = script.split("case 2:").pop().split(")(e)}})(e)})(t)")[0] + ")";
vm.runInContext(setup + "; Re=()=>{}; var tick=" + frame, world);
const keys = ["up","dn","lf","rt"];
function prepare(level) {
  world.At(level - 1);
  world.xe = false;
  world.Ue = -1;
  world.$e.isActive = false;
}
function advance(choice) {
  world.Gt.btnp = {[keys[choice]]:true};
  world.tick(0);
  world.Gt.btnp = {};
  for (let i=0; world.tt && !world.$e.isActive && world.Ue < 0; i++) {
    if (i > 100) throw new Error("Unsettled turn");
    world.tick(200);
  }
}
function view() {
  const pair = p => [p.x,p.y];
  return {
    terrain:world.ee.map(row=>row.map(t=>t>=7?0:t).join("")),
    body:world.qe.map(pair), grow:world.te.map(pair), shrink:world.le.map(pair),
    won:world.Ue >= 0, lost:world.Ue < 0 && !!world.$e.isActive
  };
}
if (require.main === module) {
  prepare(Number(process.argv[3]));
  console.log(JSON.stringify(view()));
  readline.createInterface({input:process.stdin}).on("line",line=>{
    advance(Number(line));
    console.log(JSON.stringify(view()));
  });
}
