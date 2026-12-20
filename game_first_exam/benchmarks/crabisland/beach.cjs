const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
const canvas={style:{},setAttribute(){},getContext(){return {canvas:this}},appendChild(){}};
const context={seed:Number(process.argv[3]),document:{getElementById:()=>canvas,querySelector:()=>canvas,createElement:()=>canvas,body:canvas},window:{addEventListener(){}}};
const game=vm.runInNewContext([
  'Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
  source.slice(0,source.indexOf('let rt=new st(ht)')),
  `const map=new tt(32),player=new et(ht,map),world=new it(ht,map,player);
  const spawn=map.findSand();player.sprite.x=spawn.x;player.sprite.y=spawn.y;
  world.updateTiles=()=>{};world.updateTrees();
  function state(){
    const p=player.sprite;
    return {x:p.x,y:p.y,wood:player.wood,crabs:player.crab,hp:Math.floor(player.health*100)/100,
      blocks:Object.keys(map.blocks),tile:map.tile(p.x,p.y),
      trees:world.treesSprites.filter(t=>t.isAlive).map(t=>[Math.round(t.x),Math.round(t.y),Math.ceil(t.properties.health)]),
      food:world.crabsSprites.filter(t=>t.isAlive).map(t=>[Math.round(t.x),Math.round(t.y)])};
  }
  function step(action){
    for(const key of ['w','a','s','d','space','e'])k[key]=action.split('+').includes(key);
    for(let i=0;i<16&&player.health>=0;i++){
      player.update(); world.update();
    }
    return state();
  }
  ({state,step})`
].join('\n'),context,{filename:'beach',timeout:3000});
module.exports=game;
if(require.main===module){
  console.log(JSON.stringify(game.state()));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.step(line)));
  });
}
