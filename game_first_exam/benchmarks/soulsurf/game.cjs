// Keep the original 120 Hz logic, dispatching only game input and timer callbacks.
const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const original = fs.readFileSync(process.argv[2],"utf8").split(/<script[^>]*>/).pop().split("</script>")[0];
const initial = original.split(".then(async A=>{const e=").pop().split(";addEventListener")[0];
const script=original.split("(async()=>{const t=new Image")[0]
  .replace("rt(A,A.I+1)", "A.won=true")
  .replace("j=A=>{const e=Date.now()", "j=A=>{return;const e=Date.now()")
  .replace("IA=(A,e,a,r,o=[])=>{", "IA=(A,e,a,r,o=[])=>{return;")
  .replace("TA=(A,t=!1)=>{", "TA=(A,t=!1)=>{return;");
const gl=new Proxy({}, {get:()=>()=>true});
let ticks=0;
const timers=new Set();
const world=vm.createContext({
  document:{querySelector:()=>({width:272,height:272,getContext:()=>gl})},
  AudioContext: class {}, localStorage:{getItem(){},setItem(){}},
  clearTimeout(t){timers.delete(t)}, setInterval(){},
  setTimeout(f,ms){const t={f,due:ticks+Math.round(ms*.12)};timers.add(t);return t}
});
const native=vm.runInContext(script+';({create:()=>('+initial+'),load:rt,frame:ot,laser:NA,key:w,press:k=>d=k,levels:At})',world);
const level=Number(process.argv[3]);
const keys={L:"arrowleft",R:"arrowright",U:"arrowup",D:"arrowdown",X:"x"};
function prepare(stage) {
  const s=native.create();
  native.load(s,stage);
  s.N=true;
  return s;
}
function advance(s,action) {
  const [buttons,duration]=action.split(":");
  const stage=s.I;
  const pressed={};
  for(const b of buttons) if(keys[b]) pressed[keys[b]]=1;
  for(const k of Object.values(keys)) native.key[k]=pressed[k]||0;
  native.press(pressed);
  for(let i=0;i<Number(duration)&&s.I===stage&&!s.won;i++) {
    for(const t of timers) if(ticks>=t.due) {timers.delete(t);t.f()}
    native.frame(s);
    native.press({});
    ticks++;
  }
}
function view(s) {
  const round=v=>Math.round(v*100)/100;
  const position=u=>[round(u.x),round(u.y),round(u.v),round(u.g)];
  const soul=s.S[0];
  const lasers=native.laser(s.map);
  const rows=[];
  const devices=[];
  for(let y=0;y<15;y++) {
    let row="";
    for(let x=0;x<17;x++){
      const i=y*17+x;
      const [id,...params]=s.map[i];
      if([6,7,8].includes(id)) devices.push([x,y,id,...params]);
      row+=id===1&&params[0]===1?"B":".#..*EGD!^"[id];
    }
    rows.push(row);
  }
  const bodies=s.U.map(b=>[...position(b),b.type,b.m?1:0,b.host>=0?1:0,b.J,b.A]);
  return {rows,devices,beams:lasers.map((v,i)=>v?[i%17,Math.floor(i/17),v]:null).filter(Boolean),bodies,soul:position(soul),binding:soul.transition,
          host:s.U.indexOf(soul.O),frame:ticks,won:!!s.won,lost:false};
}
if(require.main===module) {
  const s=prepare(level);
  const snapshot=view(s);
  console.log(JSON.stringify(snapshot));
  readline.createInterface({input:process.stdin}).on("line",line=>{
    advance(s,line);
    const state=view(s);
    console.log(JSON.stringify(state));
  });
}
