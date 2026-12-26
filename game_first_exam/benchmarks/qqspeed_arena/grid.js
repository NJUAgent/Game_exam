// The page is the trusted simulator. No driver or agent code is injected.
({map,mode,focus,names,practice,quality})=>{
 const raf=requestAnimationFrame.bind(window);
 window.requestAnimationFrame=()=>0;
 window.arenaRAF=raf;
 const get=Storage.prototype.getItem;
 Storage.prototype.getItem=function(k){
   if(k==="feiche3d.v1")return JSON.stringify({map,mode,laps:2,skin:0,diff:1,quality});
   return get.call(this,k);
 };
 Date.now=()=>2026;
 let seed=73;
 Math.random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
 const keys=['up','down','left','right','shift','w','nitro','reset','swap'];
 const fields='x y z h m s d lat progress finished finishTime lapsDone gauge nitroCount airborne vy steer drifting driftDir throttle nitroTime smallBoost padTime startBoost pitchVis rollVis hint wrongWay shield spin magnet'.split(' ');
 window.arenaStart=()=>{
   seed=73;
   const g=game;
   if(!window.arenaOriginal){
     const methods={};
     for(const key of ["onLap","handleEvents","hitRacer","checkRaceEnd","updateRaceHUD","collide","emitEffects","applyStartBoost","onMissileLock"])methods[key]=g[key];
     window.arenaOriginal={methods,message:g.hud.message};
   }
   Object.assign(g,arenaOriginal.methods);g.hud.message=arenaOriginal.message;
   g.startRace();
   if(g.map.id!==map||g.loading||g.racers.length!==6||!!g.items!==(mode==='item'))throw Error('unsupported map or mode');
   const Player=g.player.constructor;
   const grid=g.racers.slice(0,4);
   for(const r of g.racers.slice(4))g.scene.remove(r.model);
   // Reuse all original grid models. Each human uses the exact same native Player class.
   const cars=grid.map((source,i)=>{
     const human=!practice||focus===i;
     const model=source.model, name=names[i];
     const tag=model.userData.tag;
     if(tag)tag.visible=false;
     const car=human?new Player(g.track,model,name):source;
     if(!human&&source.isPlayer){
       const Bot=grid[0].constructor;
       let n=2026;
       const bot=new Bot(g.track,model,name,.94,()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296));
       return init(bot,i);
     }
     return init(car,i);
   });
   function init(car,i){
     car.reset(-14-Math.floor(i/2)*11,(i%2?1:-1)*5.5);
     Object.assign(car,{name:names[i],slot:i,items:[],lapTimes:[],stats:{...grid[i].stats},
       itemTimer:2+i*.37,finished:false,finishTime:0,lapStart:0});
     if(car.isPlayer)Object.assign(car,{lapsDone:-1,owed:true,half:false,lastD:car.d});
     else{
       const t=car.s2;
       Object.assign(car,{x:t.x+t.rx*car.lat,z:t.z+t.rz*car.lat,h:t.hd,trackHd:t.hd,
         slope:g.track.slope[car.hint],bank:g.track.bank[car.hint],spinAng:0});
     }
     g.updateProgress(car,true);car.syncModel(0);
     return car;
   }
   const lead=cars[focus],humans=cars.filter(r=>r.isPlayer);
   g.racers=cars;g.standings=[...cars];g.player=lead;g.acc=0;
   g.input.onKey=null;
   for(const id of ['keys','touch','result'])document.getElementById(id).classList.add('hidden');
   const orig={};
   for(const k of ['onLap','handleEvents','hitRacer','checkRaceEnd','updateRaceHUD','collide','emitEffects'])orig[k]=g[k].bind(g);
   const update=humans.map(r=>r.update.bind(r));
   let tick=0,previous=[0,0,0,0], inputs,sub,events=[],end=false;
   const firstPress=[false,false,false,false],startReady=[false,false,false,false];
   const emit=(r,event,detail='')=>events.push([tick,r.slot,event,detail]);
   const flagged=new Set();
   const warnings=[0,0,0,0];
   // The original ends the race when its only human finishes. Keep the other seats active.
   g.onLap=r=>{
     actor=r;orig.onLap(r);actor=null;
     if(r.finished){g.state='race';emit(r,'finish')}
     else emit(r,'lap');
   };
   g.checkRaceEnd=()=>{
     end=cars.every(r=>r.finished||flagged.has(r.slot))||
       (g.firstFinish>=0&&g.raceTime-g.firstFinish>=10)||tick>=18181;
   };
   const hud=g.hud;
   // Context-specific messages and warnings must not leak from another cockpit.
   const originalMessage=hud.message.bind(hud);
   const messages=cars.map(()=>[]);
   let actor=lead;
   hud.message=(text,color,small)=>{if(actor){const m=messages[actor.slot];m.push([tick,text,color,small]);if(m.length>3)m.shift()}};
   hud.flash=()=>{};
   g.onMissileLock=()=>{};
   g.handleEvents=()=>{
     for(const r of humans){
       actor=r;
       for(const e of r.events)if(e.type!=='scrape')emit(r,e.type);
       orig.handleEvents(r);
     }
     actor=lead;
   };
   g.hitRacer=(r,type)=>{
      actor=r;emit(r,r.shield>0?'block':'hit',type);orig.hitRacer(r,type);actor=lead;
   };
   // Never use the spectator camera as an input to the physics.
   g.updateRaceHUD=()=>{};
   g.emitEffects=()=>{};
   g.applyStartBoost=()=>{};
   if(g.items){
     const items=g.items, give=items.giveRandom.bind(items),use=items.use.bind(items);
     items.giveRandom=(r,rank,n)=>{
       const before=r.items.length;give(r,rank,n);
       if(r.items.length>before)emit(r,'get',r.items[before]);
     };
     items.use=r=>{
       if(r.items.length)emit(r,'use',r.items[0]);
       const n=items.missiles.length;
       use(r);
       if(items.missiles.length>n){
         const target=items.missiles.at(-1).target;
         if(target){warnings[target.slot]=tick+96;emit(target,'lock',r.slot)}
       }
     };
   }
   // game.step executes two native 120 Hz substeps. Feed every car once per substep
   // before game.collide(), with each pressed edge present only on the first.
   lead.update=(dt,ignored,live,item)=>{
     const first=sub++===0;
     for(let j=0;j<humans.length;j++){
       const r=humans[j],inp=inputs[r.slot];
       update[j](dt,first?inp:{...inp,upPressed:false,wPressed:false,nitroPressed:false},live,item);
     }
   };
   g.collide=()=>{
     if(sub===1&&tick>181){
       for(let i=0;i<4;i++)for(let j=i+1;j<4;j++){
         const a=cars[i],b=cars[j];
         if(Math.abs(a.y-b.y)<2.5&&Math.hypot(a.x-b.x,a.z-b.z)<3.1)emit(a,'contact',j);
       }
     }
     orig.collide();
   };
   function prepare(r,mask){
     const id=r.slot;
     if(r.finished)return g.autopilot(r);
     const inp={};
     keys.forEach((k,b)=>{inp[k]=!!(mask&(1<<b));inp[k+'Pressed']=inp[k]&&!(previous[id]&(1<<b))});
     previous[id]=mask;
     if(!r.isPlayer||flagged.has(id))return inp;
     if(inp.upPressed&&!firstPress[id]){
       firstPress[id]=true;startReady[id]=tick/60>2.72&&tick/60-181/60<.28;
     }
     if(startReady[id]&&tick>=181){
       r.startBoost=1.4;r.s=Math.max(r.s,16);startReady[id]=false;emit(r,'startBoost');
     }
     if(tick>181){
       actor=r;g.player=r;
       if(inp.resetPressed){g.resetPlayer();emit(r,'reset')}
       if(g.items){
         if(inp.nitroPressed)g.items.use(r);
         if(inp.swapPressed&&r.items.length===2){g.items.swap(r);emit(r,'swap')}
       }
     }
     return inp;
   }
   function snapshot(){
     return [tick,cars.map(r=>{
       const u=r.model.userData;
       return [fields.map(k=>r[k]??0),[...r.items],r.lapTimes.slice(),u.root.rotation.x,u.root.rotation.z,u.wheels[0].spin.rotation.x,warnings[r.slot]];
     }),g.standings.map(r=>r.slot),g.firstFinish,end];
   }
   function hudFor(r){
     const i=r.slot;
     g.player=r; g.missileWarn=Math.max(0,(warnings[i]-tick)/60);
     // The HUD uses isPlayer for highlighting, while physics uses it for dynamics.
     const flags=cars.map(c=>c.isPlayer);
     cars.forEach(c=>c.isPlayer=c===r);
     orig.updateRaceHUD(0);
     cars.forEach((c,j)=>c.isPlayer=flags[j]);
     hud.msgs.replaceChildren();
     for(const [t,...args] of messages[i].slice(-3))if(tick-t<69)originalMessage(...args);
     hud.countdown(tick<181?String(Math.max(1,3-Math.floor(tick/60))):tick<223?'GO!':'');
     hud.finalCount(g.firstFinish>=0&&!r.finished?'剩余 '+Math.max(0,Math.ceil(10-g.raceTime+g.firstFinish))+' 秒':'');
   }
   // Native camera smoothing, with independent camera history per seat.
   const cameras=cars.map(r=>{
     g.player=r;g.snapCamera();
     return {pos:g.camPos.clone(),look:g.camLook.clone(),yaw:g.camYaw,fov:66};
   });
   function camera(i,dt){
     const c=cameras[i];g.player=cars[i];
     g.camPos.copy(c.pos);g.camLook.copy(c.look);g.camYaw=c.yaw;g.camera.fov=c.fov;
     g.shake=0;g.updateCamera(dt);
     c.pos.copy(g.camPos);c.look.copy(g.camLook);c.yaw=g.camYaw;c.fov=g.camera.fov;
   }
   g.player=lead;
   window.arenaDraw=i=>{
     const rand=seed;
     camera(i,0);hudFor(cars[i]);g.camera.userData.fixed=true;
     g.render(0);g.camera.userData.fixed=false;g.player=lead;seed=rand;
     if(g.renderer.getContext().isContextLost())throw Error('GPU lost');
   };
   window.arenaStep=({batch,brief,fail=[]})=>{
     for(const i of fail)flagged.add(i);
     const frames=[];events=[];
     for(const masks of batch){
       if(end)throw Error('terminal');
       ++tick;g.time=tick/60;sub=0;
       inputs=cars.map((r,i)=>prepare(r,masks[i]));
       actor=null;g.player=lead;g.step(1/60,{});
       if(sub!==2)throw Error('physics step');
       for(const r of humans)camera(r.slot,1/60);
       g.player=lead;
       if(tick===181&&g.state!=='race')throw Error('countdown');
       if(!brief)frames.push(snapshot());
       if(end||(practice&&lead.finished))break;
     }
     return JSON.stringify({frames,latest:snapshot(),events});
   };
   window.roadFields=fields;
   const canvas=document.createElement('canvas');canvas.width=canvas.height=420;
   const ctx=canvas.getContext('2d'),tr=g.track;
   ctx.fillRect(0,0,420,420);ctx.strokeStyle='white';ctx.lineWidth=9;
   for(let i=0;i<tr.N;i+=2)ctx.lineTo(...hud.mmT(tr.px[i],tr.pz[i]));
   ctx.closePath();ctx.stroke();
   return {initial:snapshot(),fields,length:tr.length,outline:canvas.toDataURL().split(',')[1]};
 };
}
