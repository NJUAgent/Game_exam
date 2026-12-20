const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start,end){
  const i=source.indexOf(start),j=source.indexOf(end,i);
  if(i<0||j<=i)throw Error(start);
  return source.slice(i,j);
}
class Matrix {
  translateSelf(x,y){this.x=x;this.y=y;return this}
  scaleSelf(x,y){this.sx=x;this.sy=y;return this}
  transformPoint(p){return {x:this.x+p.x*this.sx,y:this.y+p.y*this.sy}}
}
const factory=vm.runInNewContext([
  '(function(start){',
  section('const aa=', 'const Fb=new function'),
  'const Jb={play(){}},Kb=Jb,Lb=Jb,Mb=Jb;',
  section('class Nb extends','!async function(A,t,i,E,g,B='),
  `E=24;xa=-.018;ya=true;S=y(100,70);db=Array(7000).fill(0);
  vb.forEach((v,i)=>La[i]={size:y(128,128)});Y=Cb();Y.O.ra=true;Y.O.T=true;Y.O.U=true;
  if(start)Y.$=y(...start); O=new ec(Y.$);D=Y.$;
  let falls=0, hooks=0, swings=0;
  function state(){
    return {x:O.h.x,y:O.h.y,vx:O.g.x,vy:O.g.y,reach:O.ja,rope:!!O.N,hooks,swings,anchor:O.N?[O.N&&O.l.anchor.x,O.l.anchor.y]:null,grounded:!!O.A,
      won:!!kb,falls,clovers:Y.gb.filter(b=>!b.W).map(b=>[b.h.x,b.h.y,b.constructor.key])};
  }
  function advance(action){
    for(let i=0;i<8&&!kb;i++){
      jb++;
      if(action<4)O.action([0,1,2,5][action]);
      else if(i===0){
        const angle=(action-4)*Math.PI/8;
        Ra=O.h.add(y(Math.cos(angle),Math.sin(angle)));O.action(6);
      }
      const latched=!!O.N;
      mb.forEach(fn=>fn());nb();
      if(!latched&&O.N)hooks++;
      if(O.N)swings++;
      const p=eb(O.h,O.h.m(y(0,1)));
      if(p&&Y.O.getData(p).R===13){O.h.set(Y.$.x,Y.$.y);O.g.set(0,0);falls++}
    }
    return state();
  }
  return {state,advance,map:()=>Array.from({length:70},(_,j)=>Array.from({length:100},(_,i)=>db[100*j+i]?Y.O.getData(y(i,j)).R===13?"!":"#":" ").join(""))};
  })`
].join('\n'),{atob,window:{},document:{createElement:()=>({getContext:()=>({})})},AudioContext:class{},DOMMatrix:Matrix},{filename:'swing'});
module.exports=factory;
if(require.main===module){
  const game=factory(JSON.parse(process.argv[3]));
  const grid=game.map();
  console.log(JSON.stringify({...game.state(),grid}));
  require("node:readline").createInterface({input:process.stdin}).on("line",a=>{
    console.log(JSON.stringify(game.advance(Number(a))));
  });
}
