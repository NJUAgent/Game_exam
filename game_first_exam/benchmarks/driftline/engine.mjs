// Native code is vendored verbatim. Only this trusted bridge sees poses and inputs.
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {resolveTrack} from './native/src/track/kit.ts'
import {poses, sampleSegment, segmentLength, widthAt, turnSign, wallTop, wallPoint} from './native/src/track/pose.ts'
import {gateLine, gateUp, barrierPillars} from './native/src/track/schema.ts'
import {FixedStepper, trackSurface, TICK_HZ, NO_INPUT, wheelContacts} from './native/src/physics/index.ts'
import {LapLoop, advanceRace, COUNTDOWN_TICKS} from './native/src/race/lap.ts'
import {earnedMedal} from './native/src/race/medals.ts'

const name = process.argv[2]
if (!['showcase','crossover'].includes(name)) throw Error('track')
const track = resolveTrack(JSON.parse(readFileSync(new URL('./native/assets/track/'+name+'.json', import.meta.url))))
const entries = poses(track), points = [], offsets = []
let total = 0
for (const [i,seg] of track.segments.entries()) {
  offsets.push(total)
  const length = segmentLength(seg), n = Math.ceil(length/1.5)
  for (let j=0;j<n;j++) {
    const t=j/n, p=sampleSegment(entries[i],seg,t)
    const yaw=seg.type==='loop'?entries[i].heading:p.heading
    const half=widthAt(seg,t)/2
    const edge = u => [p.x+Math.cos(yaw)*u,p.y-turnSign(seg)*u*Math.tan(p.roll),p.z-Math.sin(yaw)*u]
    const wall=[]
    if (seg.type==='wallride') for(let a=0;a<=3;a++) {
      const {x,y,z}=wallPoint(entries[i],seg,t,wallTop(t)*a/3)
      wall.push([x,y,z])
    }
    const zone=(track.zones??[]).find(z=>z.segment===i && z.from<=t && t<z.to)
    points.push({zone:zone?.kind,s:total+t*length,c:[p.x,p.y,p.z],l:edge(half),r:edge(-half),wall,
                 gap:seg.type==='gap',w:half,seg:i})
  }
  total+=length
}
offsets.push(total)
const gates=track.gates.filter(g=>g.kind==='checkpoint').map(g=>{
  const base=offsets[g.segment], end=offsets[g.segment+1]
  const s=base+(g.at??0)*(end-base)
  return {s,spawn:gateUp(track,g)===-1?end:s}
})
const finish=gateLine(track,track.gates.find(g=>g.kind==='start-finish'))
const line=total+Math.hypot(finish.x-track.start.x,finish.z-track.start.z)
const loop=new LapLoop(track,()=>false,1)
const sim=new FixedStepper(loop.spawn(),trackSurface(track))
let respawn=false, ms=null, effective=NO_INPUT
loop.on({respawn:()=>respawn=true,lapFinish:(_,time)=>ms=time})
const original=loop.tickInput.bind(loop)
loop.tickInput=(...args)=>effective=original(...args)
loop.start(sim.state.tick)
for(let i=0;i<COUNTDOWN_TICKS;i++)advanceRace(loop,sim,1/TICK_HZ,NO_INPUT)
function snapshot(){
  return {state:sim.state,passed:loop.passed,respawn,ms,effective,
          contact:wheelContacts(sim.state,sim.surface)>0,
          medal:ms===null?null:earnedMedal(track.medals,ms)}
}
const barriers=barrierPillars(track).map(p=>{
  const edge=s=>[p.x+s*Math.sin(p.heading)*p.halfDepth, p.y, p.z+s*Math.cos(p.heading)*p.halfDepth]
  return [edge(1),edge(-1),p.height]
})
console.log(JSON.stringify({road:{points,gates,line,total,barriers},initial:snapshot()}))
for await (const request of createInterface({input:process.stdin})) {
  let rows=[]
  for (const [throttle,brake,steer,handbrake,recover] of JSON.parse(request)) {
    if(ms!==null || sim.state.tick>=COUNTDOWN_TICKS+18000)break
    respawn=false
    if(recover)sim.state=loop.respawn(sim.state.tick)
    advanceRace(loop,sim,1/TICK_HZ,{throttle,brake,steer,handbrake})
    rows.push(snapshot())
  }
  console.log(JSON.stringify(rows))
}
