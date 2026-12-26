// Read-only playback. The native models and HUD consume recorded poses, never game.step.
(async()=>{
 const {map,frames,fields,metrics}=window.raceData;
 while(!window.game?.track||game.loading||game.racers.length!==6)await new Promise(r=>setTimeout(r,25));
 qqStart();
 const g=game,p=g.player,others=g.racers.filter(r=>r!==p),last=frames.length-1;
 const $=id=>document.getElementById(id);
 const bar=document.createElement('div');
 bar.id='review';
 bar.innerHTML='<button id="play">暂停</button><b id="stage"></b><input aria-label="进度" id="seek" type="range" min="0"><output id="stamp"></output><button id="rate">1×</button><button id="camera">视角 C</button>';
 document.body.append(bar);
 const seek=$('seek'); seek.max=last;
 $('stage').textContent=g.map.name+' · 赛事回放';
 const speeds=[.5,1,1.5,2];
 let speed=1,playing=!window.capture,now=0,previous=-1,wall=performance.now();
 const total=(last-181)/60;
 function draw(i,cut=false){
   i=Math.max(0,Math.min(last,Math.round(i)));
   const row=frames[i],dt=Math.min(.1,Math.max(0,i-previous)/60);
   g.time=i/60;g.raceTime=row[29];g.state=i<=180?'countdown':'race';
   fields.forEach((name,k)=>p[name]=row[k]);
   p.finishTime=p.finished?row[29]:0;p.lapTimes=row[34]?[row[34]]:[];
   for(let j=0;j<5;j++){
     const r=others[j],v=row[35][j];
     [r.x,r.y,r.z,r.h,r.s,r.d,r.progress,r.finished,r.finishTime]=v;
     r.drifting=!!v[14];r.airborne=!!v[15];r.nitroTime=v[16];r.driftDir=v[17];
     r.trackHd=r.h;r.slope=r.bank=r.spinAng=0;
     r.syncModel(0);r.model.rotation.set(v[9],r.h,v[10],"YXZ");
     const u=r.model.userData;u.root.rotation.z=v[11];
     for(const w of u.wheels){w.spin.rotation.x=v[12];if(w.front)w.steer.rotation.y=v[13]}
   }
   p.syncModel(0);
   const u=p.model.userData;
   u.root.rotation.x=row[31];u.root.rotation.z=row[32];
   for(const w of u.wheels)w.spin.rotation.x=row[33];
   g.standings=row[36].map(k=>g.racers[k]);
   if(cut||previous<0||i<previous||i-previous>30){
      g.snapCamera();g.fx.skids.clear();g.fx.smoke.update(10);g.fx.glow.update(10);g.hud.clearFx();
   }
   for(const f of g.updaters)f(dt,g.time,g.camera.position);
   for(const w of g.waters)w.material.uniforms.uTime.value=g.time;
   for(const b of g.track.boostPads)b.mat.map.offset.y=-1.2*g.time;
   g.emitEffects(dt);g.fx.smoke.update(dt);g.fx.glow.update(dt);g.fx.skids.update();
   g.updateRaceHUD(dt);
   g.hud.finalCount(row[37]>=0&&!p.finished&&i<last?'有车手已冲线！剩余 '+Math.max(0,Math.ceil(10+row[37]-row[29]))+' 秒':'');
   const text=i===last?(p.finished?'第 '+metrics.place+' 名  ·  '+metrics.finish_time_s.toFixed(3)+' s':'未完赛  ·  '+(metrics.progress*100).toFixed(2)+'%'):'';
   $('verdict').textContent=text;
   const cd=i<181?Math.max(1,3-Math.floor(i/60)):i<223?'GO!':'';
   if($('countdown').textContent!==String(cd))g.hud.countdown(cd);
   if(row[30]&&previous!==i)g.hud.message('复位','#ffffff',true);
   g.render(dt);
   seek.value=i;
   $('stamp').textContent=(i<181?'−'+((181-i)/60).toFixed(1):row[29].toFixed(2))+' / '+Math.max(0,total).toFixed(2)+' s';
   previous=i;
 }
 function toggle(){
   if(now>=last){now=0;previous=-1}
   playing=!playing;wall=performance.now();
   $('play').textContent=playing?'暂停':'播放';
 }
 $('play').onclick=toggle;
 $('camera').onclick=()=>{g.camMode=(g.camMode+1)%3;draw(now,true)};
 $('rate').onclick=()=>{speed=(speed+1)%4;$('rate').textContent=speeds[speed]+'×'};
 seek.oninput=()=>{now=Number(seek.value);draw(now,true)};
 window.addEventListener("keydown",e=>{
   if(e.code==="Space"){e.preventDefault();toggle()}
   if(e.code==="KeyC")$('camera').click();
 });
 function loop(ts){
   if(playing){
      now=Math.min(last,now+Math.min(300,Math.max(0,ts-wall))*.06*speeds[speed]);
      draw(now);
      if(now>=last){playing=false;$('play').textContent='重播'}
   }
   wall=ts;qqRAF(loop)
 }
 draw(0,true);window.seekRace=draw;window.raceLast=last;
 if(!window.capture)qqRAF(loop);
})();
