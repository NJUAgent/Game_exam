const vm = require('node:vm');
const source = require('node:fs').readFileSync(process.argv[2], 'utf8').split('<script>').pop().split('</script>')[0];

function setup(seed) {
  const ctx = new Proxy({}, {get: (o, k) => o[k] ?? (()=>{})});
  return vm.runInNewContext([
    'Math.random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);',
    source,
    `b = new m(ctx);
    b.Init = ()=>{};
    I = new E(ctx, 800, 608);
    A = {Stop(){}, Update(){}, Play(){}};
    z = {Play(){}};
    w = new v(false);
    w.Start(1,1);
    const guides = w.O.Get([2]);
    for (const npc of guides) if (npc.level < 0) npc.activated=1;
    const pos = obj => [obj.pos.x, obj.pos.y].map(q => Math.round(q/32*100)/100);
    const terrain = b.mapData.map(line => line.map(q => [1,4].includes(q)?'#':[2,3,5,6].includes(q)?'!':'.').join(''));
    const exit = C.maps[1].end;

    function state() {
      const flock = w.O.Get([1]);
      return {
        player:pos(w.player), sheep:flock.map(pos),
        following:flock.filter(q=>q.follow).length, found:w.O.All([1]).filter(q=>q.found).length,
        lost:13-flock.length, npc:guides.filter(q=>q.level>=0).map(pos),
        pen:[exit.x,exit.y], finish:w.M===3, failed:!w.player.enabled || w.M===7,
      };
    }
    function step(action) {
      r.pres = {[action[0]]:true};
      for(let j=0; j<Number(action[1]) && w.M===1; j++) {
        do { w.Update(1/60); } while(w.player.jumpHt && w.M===1);
      }
      return state();
    }
    ({state,step,terrain})`
  ].join('\n'), {seed,ctx,document:{createElement:()=>({getContext:()=>ctx})},window:{},requestAnimationFrame(){}}, {filename:'herd',timeout:3000});
}
module.exports=setup;
if(require.main===module) {
  const game=setup(Number(process.argv[3]));
  console.log(JSON.stringify({...game.state(),terrain:game.terrain}));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    console.log(JSON.stringify(game.step(line)));
  });
}
