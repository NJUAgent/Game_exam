import readline from 'node:readline';
import { validateBrain } from './native/server/arena/sandbox.js';
import { BrainBox } from './native/server/arena/brainbox.js';
import { LIMITS } from './native/shared/brain_api.js';

const box = new BrainBox(LIMITS);
for await (const line of readline.createInterface({ input: process.stdin })) {
  const msg = JSON.parse(line);
  let reply;
  if (process.argv[2] === 'validate') {
    process.stdout.write(JSON.stringify(await validateBrain(msg.code, msg)) + '\n');
    break;
  }
  if (msg.type === 'load') reply = box.load(msg.code, msg.info, msg.seed, msg.oldState);
  else if (msg.type === 'decide') reply = box.decide(msg.view);
  else if (msg.type === 'state') reply = { stateJson: box.stateJson() };
  else throw new Error('unknown worker message');
  process.stdout.write(JSON.stringify({ id: msg.id, ...reply }) + '\n');
}
