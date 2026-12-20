const vm = require('node:vm');
const source = require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start,end){
  const i=source.indexOf(start), j=source.indexOf(end,i);
  if(i<0||j<=i) throw Error(start);
  return source.slice(i,j);
}
// Preserve the scene's lexical state. Render and audio handlers are never called.
const factory = vm.runInNewContext([
  '(function(level,seed){',
  'const Math=Object.create(globalThis.Math); Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
  'let l=800,i=480,scene=2;function F(next){scene=next}',
  section('function a(){return l}', 'function o()'),
  section('var r=[]','var D=new function'),
  section('const B=[','function q()').replace('this.hasEnergy=', 'this.read=()=>({target:T,lane:M,energy:D,shield:C,tick:z,hand:Array.from({length:S},(_,i)=>x[i]?x[i].title[0]:null)});this.hasEnergy='),
  `Y.reset();Y.setLevel(level);Y.setMaxShield(3+Math.max(0,level-7));
  const flight=new G(); h(flight);
  function state(){
    return {...flight.read(),minerals:Y.getMinerals(),scene,
      ship:[flight.getShipX(),flight.getShipY()],scale:flight.laneScale(),
      objects:s().filter(o=>o instanceof L||o instanceof H).map(o=>[o.obstacle?'rock':'ore',o.x,o.y])};
  }
  function advance(slot){
    if(slot>=0) f.emit('tap',{x:400+(slot-1)*Math.min(800*.95/4,480*.185)*1.17,y:480*.735});
    for(let i=0;i<30&&scene===2;i++){
      s().forEach(o=>{
        (o.ecs||[]).forEach(fn=>fn(1/60));
        if(o.update)o.update(1/60);
      });
      r=r.filter(o=>!o.destroyed);
    }
    return state();
  }
  return {state,advance};
  })`
].join('\n'),{}, {filename:'flight'});
module.exports=factory;
if(require.main===module){
  const game=factory(Number(process.argv[3]),42);
  console.log(JSON.stringify(game.state()));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.advance(Number(line))));
  });
}
