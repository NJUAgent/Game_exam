import fs from 'node:fs';
import { brainInfo } from './native/shared/brain_api.js';
import { createMatch } from './native/shared/index.js';
import { BrainProcess } from './adapter.js';

const [file, image, name] = process.argv.slice(2);
const worker = new BrainProcess(name, image);
try {
  const code = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(fs.readFileSync(file));
  const roster = JSON.parse(fs.readFileSync(new URL('./native/roster.json', import.meta.url), 'utf8'));
  const match = createMatch({ seed: 1, roster, humanTeams: [], difficulty: 'hard' });
  const result = await worker.load(code, brainInfo(match, 0), 1);
  console.log(JSON.stringify({ ok: result.ok === true, error: result.error,
    infrastructure_error: Boolean(result.crashed) }));
} finally {
  await worker.kill();
}
