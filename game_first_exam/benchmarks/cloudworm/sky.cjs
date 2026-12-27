'use strict';
// Load the published simulation and its native cursor and portal handlers.
const vm = require('node:vm');
const source = require('node:fs').readFileSync(process.argv[2], 'utf8')
  .split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start, end) {
  const pos = source.indexOf(start), limit = source.indexOf(end, pos);
  if (pos < 0 || limit < 0) throw new Error('Unsupported game release');
  return source.slice(pos, limit);
}
const context={seed:42,level:Number(process.argv[3]),setTimeout(){}};
const script=[
  'Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
  'const E=()=>{}; let flow=0,A=0;',
  'const '+section('o=24,l=624','let P=new AudioContext'),
  section('let I=[],D=null','kt={B:'),
  section('Gt=2.045','function Ut('),
  'let lost=false; const tick=',
  section('function(){p++,Math.random()', '():p++,e.setTransform(')
    .replaceAll('nt(y)','(lost=true)'),
  `;nt(level-1);
  function observe() {
    return {frames:p,player:{...T},crates:I.map(b=>({...b})),holding:I.indexOf(D),
      patrols:$.map(b=>({...b})),gate:g,beams:w,portals:C.map(b=>b&&({...b})),
      exit:[x,d],grid:c.map(row=>row.join('')),coldAngle:Wt,warmAngle:It,
      jumpHeld:!!_,grabHeld:!!V,won:!!u,lost};
  }
  function advance(action) {
    const [move,angle]=action.split(':');
    const firing=angle!==undefined;
    const index=Number(move==='warm');
    const ticks=firing?12:move.startsWith('tap')?2:10;
    j.a=move.endsWith('left');j.d=move.endsWith('right');
    j.w=move.startsWith('jump');j.e=move==='grab';
    const direction=(firing?Number(angle):-60)*Math.PI/180;
    for(let i=0;i<ticks&&!u&&!lost;i++){
      const origin=index?Ft(...St):Ft(bt[0]+wt[0],bt[1]+wt[1]);
      U=origin.x+Math.cos(direction)*18;
      X=origin.y+Math.sin(direction)*18;
      tick();
    }
    if(firing&&!u&&!lost)ft(index);
    return observe();
  }
  ({observe,advance})`
].join('\n');
const world=vm.runInNewContext(script,context,{filename:'sky',timeout:3000});
module.exports=world;
if(require.main===module){
  console.log(JSON.stringify(world.observe()));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(world.advance(line)));
  });
}
