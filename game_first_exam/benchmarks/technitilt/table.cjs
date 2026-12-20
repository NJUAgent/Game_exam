const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
function section(start,end){
  const i=source.indexOf(start),j=source.indexOf(end,i);
  if(i<0||j<=i)throw Error(start);
  return source.slice(i,j);
}
const factory=vm.runInNewContext([
  '(function(index){',
  section('function t(t){','let en=new AudioContext'),
  'const '+section('an=[{id:1',',bn=document'),
  ';const game=r(yn[index],index);',
  `function state(){
    const {balls,boss,coreBalls,phase,launch,pick,points,flippers}=game;
    return {phase,points,coreBalls,rank:boss.rank,hp:boss.hp,power:launch.power,
            balls:balls.map(b=>[b.x,b.y,b.vx,b.vy,b.role]),
            flippers:flippers.map(b=>b.angle),offers:pick?.offers||[],armed:!!pick?.armed};
  }
  function advance(action){
    for(let i=0;i<15;i++){
      const input={left:!!(action&1),right:!!(action&2),launch:action===4,
                   choice:action>=5&&game.pick&&action-5<game.pick.offers.length?action-5:null};
      $(game,input,Pt);
    }
    return state();
  }
  return {state,advance,count:yn.length};
  })`
].join('\n'),{}, {filename:'tilt'});
module.exports=factory;
if(require.main===module){
  const game=factory(Number(process.argv[3]));
  console.log(JSON.stringify(game.state()));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.advance(Number(line))));
  });
}
