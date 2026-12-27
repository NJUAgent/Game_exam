"use strict";

const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const source = fs.readFileSync(process.argv[2], "utf8").split("<script>").pop().split("</script>")[0];
const script = new vm.Script(`(function () {
  ${source.replace("function Fa(t){","function Fa(t){return;")}
  // Drop decorative stars, keep all level bodies and the original frame loop.
  ca.forEach(body => G(body));
  ca.length = 0;
  yt.aa = () => {};
  const pair = p => [Math.round(p.x), Math.round(p.y)];
  const points = obj => obj.g.filter((_,idx) => idx % Math.max(1, Math.floor(obj.g.length/12)) === 0).map(pair);
  const piece = shape => shape === vt ? "square" : shape === bt ? "bar" :
                        shape === mt ? "triangle" : shape === ct ? "wedge" :
                        shape === gt ? "slash" : "backslash";
  function view() {
    return {turn_angle: Math.round(ra*180/Math.PI), placed: la.length, total: aa, result: ya,
            core: St[jt][1], rim: St[jt][2],
            current: ta ? piece(_t) : null, next: fa > 0 ? piece(zt) : null,
            supports: oa.map(points), blocks: la.map(points),
            spin: oa.map(body => body.la || 0)};
  }
  return {start: level => Da(level), view,
    hover: (x,y) => {sa.position = {x,y};},
    click: () => {sa.button = 0;},
    rotate: direction => {sa.wheelDelta = direction;},
    finished: () => ya !== 0, stabilizing: () => fa===0 && !ta};
})()`, {filename:"planet"});

function start(level, seed = 42) {
  const noop = () => {};
  const paint = new Proxy({createLinearGradient:()=>({addColorStop:noop})}, {get:(o,k)=>o[k] || noop});
  const canvas = {style:{}, clientWidth:1000, clientHeight:1000, addEventListener:noop,
    getContext:()=>paint, getAttribute:()=>null};
  const math = Object.create(Math);
  math.random = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  let frame;
  const engine = script.runInNewContext({
    Math:math, document:{getElementById:()=>canvas},
    window:{innerHeight:1000, innerWidth:1000, addEventListener:noop, AudioContext:class {},
      localStorage:{getItem:()=>null,setItem:noop}, requestAnimationFrame:cb=>{frame=cb;}}
  });
  const tick = n => {for (let i=0; i<n && !engine.finished(); i++) frame();};
  engine.start(level);
  tick(10);
  function advance(action) {
    if (engine.finished()) throw Error("Game ended");
    if (action === "wait") tick(30);
    else if (action === "cw" || action === "ccw") {
      engine.rotate(action === "cw" ? 1 : -1);
      tick(5);
    } else {
      const [radius, degrees] = action.split("@").map(Number);
      engine.hover(Math.round(radius*Math.cos(degrees*Math.PI/180)),
                   Math.round(radius*Math.sin(degrees*Math.PI/180)));
      engine.click();
      tick(110);
      if (engine.stabilizing()) tick(250);
    }
    return engine.view();
  }
  return {state:engine.view, advance};
}

module.exports = start;
if (require.main === module) {
  const engine = start(Number(process.argv[3]), Number(process.argv[4]));
  console.log(JSON.stringify(engine.state()));
  readline.createInterface({input:process.stdin}).on("line", action => {
    console.log(JSON.stringify(engine.advance(action)));
  });
}
