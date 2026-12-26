// Independent replay using upstream source and main.ts-style initial state.
import {readFileSync} from 'node:fs'
import {resolveTrack} from './src/track/kit.ts'
import {FixedStepper, createCarAt, trackSurface, TICK_HZ, NO_INPUT, wheelContacts} from './src/physics/index.ts'
import {LapLoop,advanceRace,COUNTDOWN_TICKS} from './src/race/lap.ts'
import {earnedMedal} from './src/race/medals.ts'
const track=resolveTrack(JSON.parse(readFileSync('assets/track/'+process.argv[2]+'.json')))
const sim=new FixedStepper(createCarAt(track.start),trackSurface(track))
const loop=new LapLoop(track,()=>false,1)
let respawn=false, ms=null
loop.on({respawn:()=>respawn=true,lapFinish:(_,time)=>ms=time})
loop.start(0)
for(let n=0;n<COUNTDOWN_TICKS;n++) advanceRace(loop,sim,1/TICK_HZ,NO_INPUT)
function print(){
 console.log(JSON.stringify({state:sim.state,passed:loop.passed,respawn,ms,contact:wheelContacts(sim.state,sim.surface)>0,medal:ms===null?null:earnedMedal(track.medals,ms)}))
}
print()
for(const [throttle,brake,steer,handbrake,recover] of JSON.parse(readFileSync(0,'utf8'))){
 if(ms!==null)break
 respawn=false
 if(recover)sim.state=loop.respawn(sim.state.tick)
 advanceRace(loop,sim,1/TICK_HZ,{throttle,brake,steer,handbrake})
 print()
}
