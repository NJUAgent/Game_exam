import {createBot} from './native/agents/scripted/boom.mjs'
import {worldOptions} from './native/agents/scripted/world-bot.mjs'
worldOptions.chat=false
const b=createBot()
globalThis.decide=o=>b.think(o)
