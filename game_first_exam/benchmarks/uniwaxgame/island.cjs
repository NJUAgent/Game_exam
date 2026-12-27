// Execute the published island logic. The page hash is checked before launch.
const fs = require("node:fs");
const vm = require("node:vm");
const readline = require("node:readline");
const page = fs.readFileSync(process.argv[2], "utf8");
const script = page.split("<script>")[1].split("</script>")[0];

function section(start, end) {
  const first = script.indexOf(start);
  const last = script.indexOf(end, first);
  if (first < 0 || last <= first) throw new Error("Missing Uniwax section: " + start);
  return script.slice(first, last);
}

// Keep the native key handler (including B / Undo) and update loop. Drawing,
// audio and persistent campaign storage are unnecessary for a single island.
const source = [
  "const Ae=480, Ee=800; function e(){} function t(){} function o(){}",
  "let keyDown; function addEventListener(name, fn){ keyDown=fn; }",
  section("function re(e,t,n,o,r)", "function fe(e,t,n)"),
  section("function l(){return je", "function te(e)"),
  section("const Me=Math.sqrt", ',ke.addEventListener("mousedown"') + ";",
  "function frame() {",
  section("(function(){for(const e of Xt)", ',"name"!==_e?'),
  "}",
  `
  function startIsland(level, seed) {
    je = seed;
    ee(level);
    Zt = 0;       // Dismiss the tutorial.
    Qe = [12, 1]; // Fixed inventory replaces level starter and campaign carry.
    E();

    function observe() {
      const moves = p(Tt, false).map(cell => r(cell.q, cell.r));
      for (const id of Qe) {
        const targets = id === 12 ? w() : P();
        for (const cell of targets) moves.push("i" + id + "," + r(cell.q, cell.r));
      }
      if (_t) moves.push("undo");
      return {
        items: Qe.slice(), level, width: $e, height: et, player: Tt, shadow: vt,
        gems: mt, key: gt, seals: pt, hasKey: !!kt, enemyKey: !!zt,
        blocked: [...ht], temporary: [...ut], hearts: [...yt],
        moves: Ut || jt ? [] : moves, mode: nt, won: !!Ut, lost: !!jt, result: Kt
      };
    }

    function step(action) {
      if (action === "undo") {
        keyDown({key: "b"});
      } else if (action === "wait") {
        keyDown({key: "x"});
      } else if (observe().moves.includes(action)) {
        const parts = action.split(",");
        if (action.startsWith("i")) {
          V(Qe.indexOf(Number(parts[0].slice(1))));
          Q(Qe[Wt], {q: Number(parts[1]), r: Number(parts[2])});
        } else {
          // Select Move first, even if undo restored the item tool.
          Ht = "move";
          Wt = -1;
          O(Number(parts[0]), Number(parts[1]));
        }
      }
      // Advance exactly the page's pending frames without a wall-clock delay.
      while (Ct && !Ut && !jt) frame();
      return observe();
    }
    return {observe, step};
  }
  startIsland`
].join("\n");

const startIsland = vm.runInNewContext(source, {}, {filename: "island"});
const game = startIsland(Number(process.argv[3]), Number(process.argv[4]));
console.log(JSON.stringify(game.observe()));
readline.createInterface({input: process.stdin}).on("line", action => {
  console.log(JSON.stringify(game.step(action)));
});
