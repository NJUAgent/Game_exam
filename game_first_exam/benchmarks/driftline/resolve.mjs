import {registerHooks} from 'node:module'
import {existsSync} from 'node:fs'
registerHooks({resolve(spec,ctx,next){
 if(spec.startsWith('.')){
  for (const end of ['.ts','/index.ts']){
   const u=new URL(spec+end,ctx.parentURL)
   if(existsSync(u))return {url:u.href,shortCircuit:true}
  }
 }
 return next(spec,ctx)
}})
