const vm=require('node:vm');
const src=require('node:fs').readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
function section(start,end) {
  const i=src.indexOf(start), j=src.indexOf(end,i);
  if(i<0||j<=i) throw Error(start);
  return src.slice(i,j);
}
const code=[
  'const Ae=480,Ee=800;function t(){} function o(){}',
  section('function re(e,t,n,o,r)','function fe(e,t,n)'),
  section('function l(){return je','function te(e)'),
  section('const Me=Math.sqrt','addEventListener("keydown"'),
  'function ai(){Ct=0;',
  section('function(){if(Ut||jt)return;if(St=',',(Ut||jt)&&Gt++').replace(/\)\)$/,'').replace(/^function/,'!function'),
  '}',
  `function play(level,moves){
     je=42;ee(level);Zt=0;Qe=[12,1];
     for(const move of moves){
       if(Ut||jt)break;
       const next=p(Tt,false).find(a=>r(a.q,a.r)===move);
       if(move.startsWith("i")){
         const [id,q,r0]=move.slice(1).split(",").map(Number);
         Wt=Qe.indexOf(id);
         if(Wt<0)throw Error(move);
         Q(id,{q,r:r0});
       }else if(next)O(next.q,next.r);else C();
       if(Ct)ai();
     }
     return {items:Qe.slice(),level,width:$e,height:et,player:Tt,shadow:vt,gems:mt,key:gt,seals:pt,
       hasKey:!!kt,enemyKey:!!zt,blocked:[...ht],temporary:[...ut],hearts:[...yt],
       moves:[...p(Tt,false).map(a=>r(a.q,a.r)),...Qe.flatMap(id=>(id===12?w():P()).map(a=>"i"+id+","+r(a.q,a.r)))],mode:nt,won:!!Ut,lost:!!jt,result:Kt};
   };play`
].join('\n');
const play=vm.runInNewContext(code,{}, {filename:'island'});
module.exports=play;
if(require.main===module){
  const level=Number(process.argv[3]), moves=[];
  let state=play(level,moves);
  console.log(JSON.stringify(state));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    moves.push(state.moves.includes(line)?line:'wait');
    state=play(level,moves);
    console.log(JSON.stringify(state));
  });
}
