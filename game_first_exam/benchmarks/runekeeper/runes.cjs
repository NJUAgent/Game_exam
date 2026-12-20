const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start,end){
  const i=source.indexOf(start), j=source.indexOf(end,i);
  if(i<0||j<=i)throw Error(start);
  return source.slice(i,j);
}
const factory=vm.runInNewContext([
  '(function(seed){',
  'const Math=Object.create(globalThis.Math);Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
  'let clock=0, queue=[];const setTimeout=(fn,ms)=>queue.push([clock+Number(ms),fn]);',
  'const canvas={getContext:()=>({}),toDataURL(){}};',
  'const innerWidth=800,innerHeight=1100,window={},document={getElementsByTagName:()=>[canvas],createElement:()=>canvas,querySelector:()=>canvas};',
  section('var I={};','requestAnimationFrame(function'),
  section('var W=function','Z(function(){let f=document.create')
     .replace('getX:()=>I,getY:()=>t','getX:()=>I,getY:()=>t,health:()=>u,charge:()=>H')
     .replace('getX:()=>h,getY:()=>o','getX:()=>h,getY:()=>o,element:r,pattern:m')
     .replace('getX:()=>t,getY:()=>a}}()),','getX:()=>t,getY:()=>a}}());'),
  'Z(i());u();u();u();G(2,u);let health=10;G(6,n=>health-=n);',
  'function tick(t){let i;'+section('o.length=0,l.map',',e?l.map')+'}',
  `function state(){
    const units=v("obstacle");
    const player=units.find(o=>!o.health && o.element===undefined);
    return {health,score:v("game")[0].getScore(),player:clock===0?[0,2]:[player.getX(),player.getY()],
      enemies:v("enemy").map(o=>[o.getX(),o.getY(),o.health(),o.charge()]),
      pickups:units.filter(o=>o.element!==undefined).map(o=>[o.getX(),o.getY(),o.element,o.pattern])};
  }
  function advance(action){
    S(0,[[5,1,3,2,4,6][action%6],action<6?1:0]);
    for(let j=0;j<110;j++){
      clock+=1000/60;
      queue.sort((a,b)=>a[0]-b[0]);
      while(queue.length&&queue[0][0]<=clock)queue.shift()[1]();
      tick(1/60);
    }
    return state();
  }
  return {state,advance};
  })`
].join('\n'),{atob}, {filename:'runes'});
module.exports=factory;
if(require.main===module){
  const game=factory(Number(process.argv[3]));
  console.log(JSON.stringify(game.state()));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.advance(Number(line))));
  });
}
