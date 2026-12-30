import {resolveRules} from './native/sim/rules.mjs'
import fs from 'node:fs'
import {spawn} from 'node:child_process'
import {createInterface} from 'node:readline'
import {TOOLS} from './native/sim/commands.mjs'
import {stringToIds} from './native/sim/util.mjs'
import {Game} from './native/sim/game.mjs'
import {observe} from './native/sim/observe.mjs'
import {createBot} from './native/agents/scripted/index.mjs'
import {worldOptions} from './native/agents/scripted/world-bot.mjs'
import {validateCall} from './native/agents/llm/validate.mjs'
import {currentSimVersion} from './native/sim-versions/lib.mjs'
import {resolveScenarioRules,ruleInput} from './native/tools/solo/scenario.mjs'
import {judge} from './native/tools/solo/judge.mjs'

worldOptions.chat=false
const input=JSON.parse(fs.readFileSync(0,'utf8'))
const {seed,seat,bot,paired,limit=15000,out,sources}=input
const version=currentSimVersion()
if(version!=='sim-5b029590482b') throw Error('sim version')
const workers=[]
async function worker(src) {
  const proc=spawn(input.python,['-I','sandbox.py'],{stdio:['pipe','pipe','inherit'],env:{}})
  workers.push(proc)
  proc.stdin.on('error',()=>{})
  const lines=createInterface({input:proc.stdout})[Symbol.asyncIterator]()
  async function exchange(value){
    proc.stdin.write(JSON.stringify(value)+'\n')
    let timer
    try {
      const line=await Promise.race([lines.next(),new Promise(resolve=>{
        timer=setTimeout(()=>{proc.kill('SIGKILL');resolve({done:true})},2000)
      })])
      return line.done?null:JSON.parse(line.value)
    } finally {clearTimeout(timer)}
  }
  if(await exchange(src)!==true) return null
  return exchange
}
// Resolve IDs only against the serialized seat view. Never probe hidden entities.
const schemas = new Map(TOOLS.map(t=>[t.name,t.parameters.properties]))
function validator(obs) {
  const own = new Set(obs.buildings.map(b=>b.id))
  const caravans = (obs.caravans?.seen??[]).map(c=>c.id)
  const known = new Set([...own,...caravans,...obs.enemy_buildings.map(b=>b.id),
    ...obs.enemy_minor_buildings.map(b=>b.id)])
  for(const group of [...obs.units,...obs.enemy_units]) {
    for(const id of stringToIds(group.ids)??[]) known.add(id)
  }
  return raw=>{
    if(!raw || typeof raw.cmd!=='string' || !schemas.has(raw.cmd))return null
    const {cmd,...args}=raw
    if(Object.keys(args).some(k=>!Object.hasOwn(schemas.get(cmd),k)))return null
    const checked=validateCall({name:cmd,args}).cmd
    if(!checked)return null
    if(checked.building_id!=null && !own.has(checked.building_id))return null
    for(const key of ['near','target','to']) {
      const v=checked[key]
      if(v==null || (cmd==='attack_wave' && v==='enemy_base') || cmd==='tribute')continue
      if(Array.isArray(v) && v.length===2 && v.every(Number.isFinite))continue
      if(!known.has(v))return null
    }
    for(const v of Object.values(checked)){
      if(typeof v==="string" && (v.length>1024 || /[0-9]{10}/.test(v)))return null
      if(typeof v==='number' && (!Number.isFinite(v)||Math.abs(v)>1e9))return null
      if(Array.isArray(v) && (v.length>256||!v.every(Number.isFinite)))return null
      if(v && typeof v==='object' && !Array.isArray(v))return null
    }
    return checked
  }
}
async function run(){
  const players=await Promise.all(sources.map(worker))
  if(input.check) return {valid:!!players[0]}
  const scenario=JSON.parse(fs.readFileSync(out?'duel-ladder.json':'practice.json'))
  const rules=out?resolveScenarioRules(scenario):resolveRules(ruleInput(scenario))
  const names=[1,2].map(p=>bot&&p!==seat?bot:'controller-'+p)
  const g=new Game({seed,players:names.map((name,i)=>({name,team:i+1})),numPlayers:2,rules})
  const ai=bot?createBot(bot):null
  const seats=ai?[seat]:[seat,3-seat]
  const feedback=[[],[],[]],trace=[],faults=[]
  const log=out?fs.openSync(out+'/log.jsonl','wx'):null
  const write=row=>{if(out)fs.writeSync(log,JSON.stringify(row)+'\n')}
  write({type:'start',sim_version:version,seed,bots:names,teams:[1,2],map:g.mapName,rules})
  function apply(pid,cmd){
    const r=g.command(pid,cmd)
    write({type:'cmd',t:g.t,p:pid,cmd,ok:r.ok,err:r.ok?undefined:r.error})
    return r.ok?{ok:true}:{ok:false,error:r.error}
  }
  function planBot(){
    const pid=3-seat
    const obs=observe(g,pid,{sinceTick:g.t?g.t-20:-1})
    return ai.think(JSON.parse(JSON.stringify(obs)))
  }
  while(!g.over&&g.t<limit){
    if(g.t%20===0){
      const scripted=ai?planBot():[]
      if(!paired)for(const cmd of scripted)apply(3-seat,cmd)
      const plans=[null,[],[]]
      if(ai&&paired)plans[3-seat]=scripted
      for(const [i,p] of seats.entries()){
        const obs=observe(g,p,{sinceTick:g.t?g.t-20:-1,fullIds:true})
        const batch=players[i]?await players[i]([obs,feedback[p]]):null
        if(!batch){faults.push(p);continue}
        plans[p]=batch.slice(0,24).map(validator(obs))
        feedback[p]=[]
        if(!out && (g.t<100||g.t%500===0))trace.push({tick:g.t,obs,feedback:feedback[p]})
        if(batch.length>24)plans[p].dropped=batch.length-24
      }
      if(faults.length)break
      const first=paired?g.firstPlayer(g.t)+1:seat
      for(const p of [first,3-first]){
        if(!seats.includes(p))feedback[p]=[]
        for(const c of plans[p])feedback[p].push(c?apply(p,c):{ok:false,error:'invalid'})
        if(plans[p].dropped)feedback[p].push({dropped:plans[p].dropped})
      }
    }
    // Resignation preserves the pre-command checkpoint at this tick.
    if(g.over)break
    g.step()
    if(g.t%100===0){
      write({type:'state',t:g.t,hash:g.hash(),players:g.players.filter(Boolean).map(p=>({id:p.id,res:p.res,pop:p.pop,cap:p.cap,tier:p.tier,score:g.score(p)}))})
    }
  }
  const result={...g.result(),hash:g.hash()}
  if(!g.over)result.reason='cutoff'
  write({type:'result',...result})
  const row={seed,seat,bot,ticks:g.t,faults}
  if(!out)return {...row,trace,final:observe(g,seat,{sinceTick:g.t-20,fullIds:true}),over:g.over,winner:g.over?result.winnerTeam:null}
  fs.closeSync(log)
  fs.writeFileSync(out+'/result.json',JSON.stringify(result))
  if(faults.length)return {...row,end:'technical',winner:faults.length===1?3-faults[0]:null}
  const j=judge({result,logPath:out,scenario,modelSeat:seat})
  if(paired){
    const other=judge({result,logPath:out,scenario,modelSeat:3-seat})
    if(other.end?.source!=='resim'||other.metrics.rulesMatchScenario!==true||
       other.endClass!==j.endClass||other.outcome==='invalid'||
       (j.endClass==='destroyed' && (j.outcome==='win')===(other.outcome==='win')))
      throw Error('inconsistent paired replay')
  }
  if(j.end?.source!=='resim'||j.metrics.rulesMatchScenario!==true||j.outcome==='invalid'||j.metrics.endTick!==g.t)
    throw Error('invalid replay '+JSON.stringify(j))
  const winner=j.endClass==='destroyed'||(paired&&j.endClass==='resign')?result.winnerTeam:null
  return {...row,hash:result.hash,end:j.endClass,winner,source:j.end.source,outcome:j.outcome}
}
try {console.log(JSON.stringify(await run()))} finally {for(const p of workers)p.kill()}
