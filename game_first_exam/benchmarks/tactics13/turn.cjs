const vm=require('node:vm');
const source=require('node:fs').readFileSync(process.argv[2],'utf8').split(/<script[^>]*>/).pop().split('</script>')[0];
const ctx=new Proxy({}, {get:(o,k)=>o[k]||(()=>{})});
const element=()=>({style:{},classList:{add(){},remove(){}},getContext:()=>ctx,append(){},appendChild(){},addEventListener(){}});
const boot=source.split('const R=(l,n,t,s,i,u,c)=>')[0].replace('this.Rt=new C(this)','this.Rt={jn(){}}');
const create=vm.runInNewContext(boot+`
d.Y(800,800);d.k=sound;
function create(index){
 const game=new f(element());
 game.init(index);
 const board=game.kn;
 let ticks=0;
 function load(s){
   ticks=s.ticks;game.At=true;
   cells.forEach(c=>c.Tl=null);
   function init(list,own){return list.map(([x,y,type,dir])=>{
     board.pn(x,y,type,dir,own);
     return board.wn[y][x].Tl;
   })}
   game.In=init(s.allies,true);game.ft=init(s.rivals,false);
 }
 const cells=board.wn.flat();
 function moves(unit){
    cells.forEach(c=>c.click(0,0));
    board.vn=unit;board.select();
    return cells.filter(c=>c.Ll && !c.Tl?.ll);
 }
 function legal(){return game.In.flatMap((u,i)=>moves(u).map(c=>[i,c.Pl,c.yl]))}
 function state(){
   const piece=u=>[u.x,u.y,u.$,u.direction];
   return {ticks,allies:game.In.map(piece),rivals:game.ft.map(piece),walls:cells.filter(c=>c.Gl).map(c=>[c.Pl,c.yl]),moves:legal()};
 }
 function step(m){
   const [i,x,y]=m;
   const cell=moves(game.In[i]).find(c=>c.Pl===x&&c.yl===y);
   if(!cell)throw Error('invalid cell');
   board.Sn(cell);game.zt();ticks++;
   if(ticks%26===0 && game.ft.length){
     game.jt();
     for(let i=0;i<17 && game.In.length;i++){
       if(game.At)game.jt();
       if(!game.At && board.vn)game.Nt();
     }
   }
   return state();
 }
 return {state,step,load};
}
create`,{element,setInterval:fn=>fn,clearInterval(){},navigator:{userAgent:""},window:{},document:{createElement:element,getElementById:element},sound:new Proxy({},{get:()=>()=>{}})}, {filename:'turn'});
module.exports=create;
if(require.main===module){
  const game=create(Number(process.argv[3]));
  let s=game.state();
  console.log(JSON.stringify(s));
  require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
    const action=s.moves.find(m=>m.join('')===line);
    if(action)s=game.step(action);
    console.log(JSON.stringify(s));
  });
}
