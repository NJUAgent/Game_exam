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
  section("function l(){return je", "function ie()"),
  section("const Me=Math.sqrt", ',ke.addEventListener("mousedown"') + ";",
  "function frame() {",
  section("(function(){for(const e of Xt)", ',"name"!==_e?'),
  "}",
  `
  function startIsland(level, seed) {
    je = seed;
    // Start at the native card choice immediately before the selected island.
    // No prior purchases or hearts carry over from another Exam.
    Ze = level - 1;
    ne();

    function observe() {
      if (_e === "pick") {
        return {
          phase: "pick", level, balance: Ve, offered: en.map(id => ({id, name: Re[id].name})),
          moves: ["pick1", "pick2", "pick3"], items: [], won: false, lost: false,
          result: "", hasKey: false, enemyKey: false
        };
      }
      // Ask the native highlighter for targeted item destinations. Instant
      // tools would consume the turn if selected, so only list their button.
      const saved = [Ht, Wt, Nt];
      Ht = "move";
      E();
      const moves = [...Nt];
      for (let slot = 0; slot < Qe.length; slot++) {
        const id = Qe[slot];
        if (Re[id].need) {
          V(slot);
          for (const hex of Nt) moves.push("i" + id + "," + hex);
        } else {
          moves.push("i" + id);
        }
      }
      [Ht, Wt, Nt] = saved;
      if (_t) moves.push("undo");
      return {
        phase: "play", items: Qe.slice(), balance: Ve, level, width: $e, height: et, player: Tt, shadow: vt,
        gems: mt, key: gt, seals: pt, hasKey: !!kt, enemyKey: !!zt,
        circles: [...dt], shield: Mt, blocked: [...ht], temporary: [...ut], hearts: [...yt],
        moves: Ut || jt ? [] : moves, mode: nt, won: !!Ut, lost: !!jt, result: Kt
      };
    }

    function step(action) {
      if (_e === "pick") {
        if (observe().moves.includes(action)) {
          keyDown({key: action.slice(-1)});
          // The page loads the island halfway through its transition.
          for (let i = 0; i < 48; i++) frame();
          Zt = 0;
          E();
        }
      } else if (action === "undo") {
        keyDown({key: "b"});
      } else if (action === "wait") {
        keyDown({key: "x"});
      } else if (observe().moves.includes(action)) {
        const parts = action.split(",");
        if (action.startsWith("i")) {
          V(Qe.indexOf(Number(parts[0].slice(1))));
          if (parts.length === 3) Q(Qe[Wt], {q: Number(parts[1]), r: Number(parts[2])});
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
