// Drive the same public edit queue as the browser. Read the map and town panels only.
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.argv[2] + "/src/game/");
const { headless } = await import(new URL("headless.ts", base));
const S = await import(new URL("schema.ts", base));
const { Game } = S;
const notices = [];
const town = headless({ size: "small", land: "rich", term: 45, seed: Number(process.argv[3]) },
                      { toast: event => notices.push(event) });

const panels = Game.Inspector("Exam/Panels", {
  resources: Object.fromEntries([
    "Time", "Charter", "Fate", "Census", "Mood", "Ledger", "Treasury", "Policy",
    "Crown", "Market", "Land", "Stock", "Flow", "Appeal"
  ].map(key => [key, Game.System.readResource(S[key])])),
  queries: {
    tiles: Game.Query({ selection: {
      Tile: Game.Query.read(S.Tile),
      ...Object.fromEntries([
        "Road", "Paved", "Park", "Ruin", "Site", "Rising", "Tree", "Rock", "Water",
        "Field", "House", "Building", "Status", "Paused", "Staff", "Inventory", "Upgraded"
      ].map(key => [key, Game.Query.optional(S[key])]))
    } })
  }
}, ({ resources, queries }) => {
  const view = key => resources[key].get();
  const land = view("Land").mask;
  const map = [...land].map(c => c === "1" ? "." : " ");
  const houses = [], buildings = [];
  const { data } = queries.tiles;
  for (const entity of queries.tiles.each()) {
    const get = key => data[key].get(entity);
    const has = key => data[key].has(entity);
    const { x, y, size } = get("Tile");
    const k = y * 64 + x;
    const site = has("Site") || has("Rising");
    let symbol;
    if (has("House")) {
      const h = get("House");
      const needs = ["food", "bread", "cloth", "faith", "furniture"]
        .map((n, i) => h[n] > 0 ? "FBCRT"[i] : "-").join("");
      symbol = site ? "h" : has("Paused") ? "x" : String(h.tier);
      houses.push([x, y, symbol, h.residents, needs, view("Appeal").cells[k] ?? 0]);
    } else if (has("Building")) {
      const kind = get("Building").kind;
      const staff = get("Staff");
      const stock = Object.fromEntries(Object.entries(get("Inventory")?.stock ?? {}).filter(([, n]) => n));
      const state = site ? "building" : has("Paused") ? "paused" : get("Status");
      buildings.push([kind, x, y, size, state, staff.assigned, staff.needed, stock, get("Upgraded")?.level ?? 0]);
      symbol = kind === "townhall" ? "H" : site ? "b" : "B";
    } else if (has("Rock")) symbol = get("Rock").ore ? "O" : "S";
    else symbol = has("Road") ? (has("Paved") ? "=" : "#") : has("Park") ? "+" :
      has("Water") ? "~" : has("Tree") ? "*" : has("Field") ? "%" : "!";
    for (let j = 0; j < size; j++) {
      for (let i = 0; i < size; i++) map[k + j * 64 + i] = symbol;
    }
  }
  const { state, reason, rank } = view("Fate");
  const { approval, target } = view("Mood");
  const t = view("Time").step - view("Charter").founded;
  const c = view("Crown");
  const crown = c.open ? { good: c.good, amount: c.amount, reward: c.reward,
                           left: Math.ceil((c.due - t) / 60) } : null;
  const occupied = map.flatMap((c, i) => c === " " ? [] : [i]);
  const xs = occupied.map(k => k % 64);
  const x = Math.min(...xs), end = Math.max(...xs);
  const y = Math.floor(occupied[0] / 64);
  const rows = [];
  for (let j = y; j <= Math.floor(occupied.at(-1) / 64); j++) {
    rows.push(map.slice(64 * j + x, 64 * j + end + 1).join(""));
  }
  return { seconds: t / 60, state, reason, rank, coins: view("Treasury").coins,
           census: view("Census"), approval, outlook: target, ledger: view("Ledger"),
           stock: view("Stock"), made: view("Flow").last?.made ?? null,
           policy: view("Policy"), prices: view("Market").prices, crown, orders: c.met,
           origin: [x, y], rows, houses, buildings, notices };
});

const live = Game.Inspector("Exam/Fate", { resources: { fate: Game.System.readResource(S.Fate) } },
                            ({ resources }) => resources.fate.get().state === "playing");
const report = () => console.log(JSON.stringify(town.runtime.inspect(panels)));
report();
for await (const line of createInterface({ input: process.stdin })) {
  notices.length = 0;
  const edit = JSON.parse(line);
  if (edit) town.edit(edit);
  for (let i = 0; i < 10 && town.runtime.inspect(live); i++) town.run(1);
  report();
}
