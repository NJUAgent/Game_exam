const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start,end){
  const i=source.indexOf(start),j=source.indexOf(end,i);
  if(i<0||j<=i)throw Error(start);
  return source.slice(i,j);
}
// Run the outpost generator up to sprite creation and the order handler up to painting.
const factory=vm.runInNewContext([
  '(function(seed,count){',
  'const Math=Object.create(globalThis.Math);Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
  'const qa=null,J='+section('J=(a,c=0)=>',',ba=').slice(2)+';',
  'function market(k){'+section('b.H=(k,d)=>{const f={};','(d=q([d[0],d[1]]').split('=>{').slice(1).join('=>{')+'return f}',
  'function order(a,g,c,quantity){let k=Object.keys(g).length,b=0;',
  'function key(f){'+section('var h=Object.keys(g)[c];',',d.fillStyle=n[4]')+')}',
  'for(let i=0;i<Math.abs(quantity);i++)key({keys:{[quantity>0?"d":"a"]:true}});key({keys:{e:true}})}',
  `let ports=[];
   while(ports.length<count){
     const m=market("o");
     delete m.Weapons;
     if(Object.keys(m).length>=3) ports.push(m);
   }
   function start(){return {cash:2000,hold:{},port:0,ports:JSON.parse(JSON.stringify(ports))}}
   function step(state,action){
     if(action.startsWith('sail')){
       if(Number(action.slice(4))<count)state.port=Number(action.slice(4)); return state;
     }
     const [good,q]=action.split(':');
     const shop=state.ports[state.port],i=Object.keys(shop).indexOf(good);
     if(i!==-1){
       const g={i:state.cash,h:state.hold};
       order({g},shop,i,Number(q));state.cash=g.i;
     }
     return state;
   }
   return {start,step};
  })`
].join('\n'),{}, {filename:'market'});
module.exports=factory;
if(require.main===module){
  const game=factory(Number(process.argv[3]),Number(process.argv[4]));
  const state=game.start();
  console.log(JSON.stringify(state));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.step(state,line)));
  });
}
