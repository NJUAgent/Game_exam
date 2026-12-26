// Drive the hash-pinned, unmodified upstream browser build. No policy runs in this page.
({map,quality})=>{
 Date.now=()=>2026;
 const raf=window.requestAnimationFrame.bind(window);
 window.requestAnimationFrame=()=>0;
 const store=Storage.prototype.getItem;
 Storage.prototype.getItem=function(k){
   if(k==="feiche3d.v1")return JSON.stringify({map,mode:"speed",laps:2,skin:0,diff:1,quality});
   return store.call(this,k);
 };
 let seed=73;
 Math.random=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
 const fields="x y z h m s d lat lapsDone half owed progress finished gauge nitroCount airborne vy steer drifting driftDir throttle nitroTime smallBoost padTime startBoost pitchVis rollVis hint wrongWay".split(" ");
 window.qqStart=()=>{
   const g=window.game;
   if(g.map.id!==map||g.loading)throw Error("map");
   g.startRace();
   const p=g.player;
   if(g.racers.length!==6||p.slot!==3||g.items)throw Error("grid");
   for(const r of g.racers)if(!r.isPlayer){
     // AI gets its pose only at the first physics step. Initialize the grid for frame zero without advancing.
     const t=r.s2;
     Object.assign(r,{x:t.x+t.rx*r.lat,z:t.z+t.rz*r.lat,h:t.hd,trackHd:t.hd,slope:trSlope(r),bank:g.track.bank[r.hint],spinAng:0});
     r.syncModel(0);
   }
   function trSlope(r){return g.track.slope[r.hint]}
   document.getElementById("keys").classList.add("hidden");
   document.getElementById("touch").classList.add("hidden");
   g.input.onKey=null;
   p.syncModel(0);g.updateRaceHUD(0);
   const outline=document.createElement("canvas");outline.width=outline.height=420;
   const ctx=outline.getContext("2d"),tr=g.track;
   ctx.fillStyle="black";ctx.fillRect(0,0,420,420);ctx.strokeStyle="white";ctx.lineWidth=9;
   for(let i=0;i<tr.N;i+=2)ctx.lineTo(...g.hud.mmT(tr.px[i],tr.pz[i]));
   ctx.closePath();ctx.stroke();
   let ticks=0,prev=0;
   function snapshot(reset){
     const rivals=g.racers.filter(r=>!r.isPlayer).map(r=>[
       r.x,r.y,r.z,r.h,r.s,r.d,r.progress,+r.finished,r.finishTime,
       r.model.rotation.x,r.model.rotation.z,r.model.userData.root.rotation.z,
       r.model.userData.wheels[0].spin.rotation.x,r.model.userData.wheels[0].steer.rotation.y,
       +r.drifting,+r.airborne,+!!(r.nitroTime>0),r.driftDir
     ]);
     const u=p.model.userData;
     return [...fields.map(f=>p[f]),g.raceTime,reset,u.root.rotation.x,u.root.rotation.z,u.wheels[0].spin.rotation.x,p.lapTimes.length?Math.min(...p.lapTimes):0,rivals,g.standings.map(r=>r.slot),g.firstFinish,g.resultShown];
   }
   const names=["up","down","left","right","shift","w","nitro","reset"];
   window.qqStep=(batch,summaryOnly=false)=>{
     let count=0, lastReset=false;
     const rows=[];
     for(const mask of batch){
       const inp={swapPressed:false};
       names.forEach((n,j)=>{inp[n]=!!(mask&1<<j);inp[n+"Pressed"]=inp[n]&&!(prev&1<<j)});
       const reset=inp.resetPressed&&g.state==="race";
       prev=mask;ticks++;g.time=ticks/60;g.step(1/60,inp);
       g.updateCamera(1/60);
       if(g.state==="countdown" ? ticks>=181 : ticks<181)throw Error("countdown mismatch");
       count++;lastReset=reset;
       if(!summaryOnly)rows.push(snapshot(reset));
       if(p.finished||g.resultShown||ticks===18181)break;
     }
     if(g.racers.length!==6||g.standings.length!==6)throw Error("grid");
     if(summaryOnly)return [count,snapshot(lastReset)];
     return JSON.stringify(rows);
   };
   window.qqDraw=()=>{
     g.camera.userData.fixed=true;
     const rand=seed;
     g.render(0);seed=rand;
     g.camera.userData.fixed=false;
     if(g.renderer.getContext().isContextLost())throw Error("context lost");
   };
   return {row:snapshot(false),outline:outline.toDataURL().split(",")[1],length:tr.length,fields,grid:g.racers.map(r=>[r.name,r.skill??0,r.startDelay??0,r.nitroCd??0,r.personal??0])};
 };
 window.qqRAF=raf;
}
