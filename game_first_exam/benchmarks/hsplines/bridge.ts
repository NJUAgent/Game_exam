// One process per episode. Only the trusted adapter writes to this pipe.
import { createInterface } from 'node:readline';
import { CityDO } from './worker/src/cityDO';
import { mulberry32 } from './src/seededRandom';

const seed = Number(process.argv[2]);
Math.random = mulberry32(seed);
const city: any = new (CityDO as any)();
// No Cloudflare storage or multi-user traffic throttling in a single isolated trial.
city.checkRateLimit = () => true;
city.persist = async () => {};

function placement(text: string) {
  const [toolName, x, y, flags = ''] = text.split(' ');
  return {toolName, x: Number(x), y: Number(y), flags: {
    auto_bulldoze: flags.includes('b'), auto_road: flags.includes('r'), auto_power: flags.includes('p')
  }};
}

async function apply(command: string) {
  const [verb, tool, ...args] = command.split(' ');
  const numbers = args.map(Number);
  switch (verb) {
    case 'advance': return city.advance(Number(tool));
    case 'budget': return {stats: await city.setBudgetSettings({
      fire: Number(tool), police: numbers[0], road: numbers[1]
    })};
    case 'tax': return {stats: await city.setBudgetSettings({taxRate: Number(tool)})};
    case 'batch': return city.executeBatch(command.slice(6).split(';').map(placement));
    case 'place': {
      const {x, y, flags} = placement(command.slice(6));
      return args.length === 2 ? city.placeToolAction(tool, x, y) : city.placeToolWithAuto(tool, x, y, flags);
    }
    case 'line': return city.placeLineTool(tool, ...numbers);
    case 'rect': {
      const [x, y, w, h] = numbers;
      if (x + w > 120 || y + h > 100) return {success: false, reason: 'outside_map', cost: 0};
      return city.placeRectTool(tool, ...numbers);
    }
    default: throw new Error('unexpected command');
  }
}

function emit({stats, ...feedback}: any) {
  // getFullStats mutates populationDelta. Sample at action boundaries only.
  stats ??= city.game.getFullStats();
  const {width, height, tiles} = city.game.getMap();
  const map = Buffer.from(new Uint16Array(tiles).buffer).toString('base64');
  const history = city.game.getCensusHistory();
  process.stdout.write(JSON.stringify({stats, width, height, map, history, feedback,
    zero_funds_months: city.zeroFundsMonths}) + '\n');
}

async function run() {
  emit({stats: await city.init('city_exam', seed)});
  for await (const line of createInterface({input: process.stdin})) emit(await apply(line));
}
run().catch(error => { console.error(error); process.exit(1); });
