const vm=require("node:vm");
const source=require("node:fs").readFileSync(process.argv[2],"utf8").split("<script>")[1].split("</script>")[0];
const start=source.indexOf('const COLS');
const stop=source.indexOf('function glow(');
if(start<0||stop<start)throw Error('Missing native arena');
const setup=vm.runInNewContext(`(function(mode,arena,seed){
 const Math=Object.create(globalThis.Math);
 let first=true;
 Math.random=()=>{if(first){first=false;return (arena+.5)/4}return ((seed=(1664525*seed+1013904223)>>>0)/4294967296)};
 const REDUCED=true,addEventListener=()=>{},cvs={addEventListener},matchMedia=()=>({matches:false});
 const sfx=new Proxy({},{get:()=>()=>{}});
 ${source.slice(start,stop)}
 startMatch(false,mode);
 function read(){
   return {maze:maze.name,grid:maze.rows,mode:AI[mode].name,
    players:tanks.map(t=>[t.x,t.y,t.a,canFire(t)]),
    projectiles:shells.map(t=>[t.x,t.y,t.vx,t.vy,t.o,t.b,t.life]),
    points:tanks[0].score,against:tanks[1].score,clock,ended:state==="gameover"};
 }
 function advance(a){
   touch.f=a.includes('W');touch.b=a.includes('S');touch.k=a.includes('F');
   touch.l=a.includes('L');touch.r=a.includes('R');
   for(let j=0;j<60 && state==='play';j++){
    if(j===12){touch.l=false;touch.r=false}
    step(1/60);
   }
   while(state==='roundover')step(1/60);
   return read();
 }
 return {read,advance};
})`);
module.exports=setup;
if(require.main===module){
 const g=setup(...JSON.parse(process.argv[3]));
 console.log(JSON.stringify(g.read()));
 require('node:readline').createInterface({input:process.stdin}).on('line',a=>console.log(JSON.stringify(g.advance(a))));
}
