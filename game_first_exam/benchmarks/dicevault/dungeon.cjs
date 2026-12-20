"use strict";

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const readline = require("node:readline");
const {pathToFileURL} = require("node:url");

async function create(file, seed, hero) {
  const {parseHTML} = await import(pathToFileURL(path.join(path.dirname(file), "dom.mjs")).href);
  const [html, inline] = fs.readFileSync(file, "utf8").split("<script>");
  const {document, HTMLElement, HTMLCanvasElement} = parseHTML("<html><body>" + html + "</body></html>");
  const noop = () => {};
  const paint = new Proxy({createLinearGradient: () => ({addColorStop: noop})}, {get: (o,k) => o[k] || noop});
  HTMLCanvasElement.prototype.getContext = () => paint;
  Object.defineProperty(HTMLElement.prototype, "innerText", {
    configurable: true, get() {return this.textContent;}, set(v) {this.textContent = String(v);}
  });
  const math = Object.create(Math);
  math.random = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  let clock = 0;
  const jobs = [];
  const env = {
    document, Math: math, requestAnimationFrame: noop, window: {scrollTo: noop},
    setTimeout: (callback, delay = 0) => jobs.push({callback, time: clock + delay})
  };
  // The upstream minifier leaves three :not selectors unclosed. Browsers
  // accept them at end of input. Close them explicitly for this DOM.
  let script = inline.slice(0, inline.indexOf("</script>")).replace(/:not\(\[data-(freeze|burn|stun)\]"/g, ':not([data-$1])"');
  script = script.slice(0, script.lastIndexOf("}()")) + `
    ; const originalCard = Q;
    Q = (...args) => {const node = originalCard(...args); node.dataset.cardId = args[0]; return node;};
    globalThis.ui = {H, O, F, j, Le, W, ne, grab: id => {I = id;}};
  }()`;
  vm.runInNewContext(script, env, {filename: "cardice"});
  const {H, O, F, j, Le, W, ne, grab} = env.ui;
  const id = name => document.getElementById(name);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const screen = () => document.querySelector(".ls.-active").id;
  function flush() {
    let count = 0;
    while (jobs.length) {
      if (++count > 500) throw Error("Too many pending events");
      jobs.sort((a,b) => a.time-b.time);
      const event = jobs.shift();
      clock = event.time;
      event.callback();
    }
  }
  Le("scc");
  W(hero[0], hero[1]);
  Le("sm");
  flush();
  const dice = () => all("#dl .d");
  const map = () => all("#mw [data-floor].-active");
  const card = key => [key, F[key].d, F[key].e];
  const choices = area => all("#" + area + " .c");
  function state() {
    const view = screen();
    const s = {view, hero, floor: H.f, hp: H.l, gold: H.g, deck: Array.from(H.d)};
    if (view === "sm") {
      s.paths = map().map(node => [Number(node.dataset.x)+1, node.textContent]);
      s.next = j[H.f].map(node => node.l?.map(x => x+1) || []);
    } else if (view === "screen-seller") {
      s.shop = choices("sellerCardList").map(n => [...card(n.dataset.cardId),
        Number(n.querySelector(".c__price").innerText.split(" ").pop())]);
    } else if (view === "sg") {
      s.enemy = [O.c, O.l, O.m, O.sh, O.p];
      s.effects = [H.sh, H.p];
      s.turn = H.t;
      s.dice = dice().map(n => [Number(n.dataset.roll), !!n.dataset.burn, !!n.dataset.stun]);
      s.hand = H.hand.map(card);
      s.valid = dice().map(n => H.hand.flatMap((key,i) => ne(key, n.dataset.roll) ? [i+1] : []));
    } else if (view === "screen-card-add") {
      s.offer = choices("rewardCardList").map(n => card(n.dataset.cardId));
    }
    return s;
  }
  function advance(action) {
    const view = screen();
    if (view === "sm") {
      const node = map().find(n => action === "route" + (Number(n.dataset.x)+1));
      if (node) document.body.onclick({target: node});
    } else if (view === "sg") {
      if (action === "end") id("etb").onclick();
      else if (action.startsWith("use")) {
        const die = dice()[Number(action[3])-1];
        const idx = Number(action[4])-1;
        if (die && ne(H.hand[idx], die.dataset.roll)) {
          const slot = choices("mh")[idx];
          grab(die.id);
          slot.ondrop({target: slot.querySelector(".cd")});
        }
      }
    } else if (view === "screen-seller") {
      if (action === "leave") Le("sm");
      else if (action.startsWith("buy")) {
        const node = choices("sellerCardList")[Number(action.slice(3))-1];
        if (node?.classList.contains("-buyable")) node.onclick();
      }
    } else if (view === "screen-card-add") {
      if (action === "skip") Le("sm");
      else if (action.startsWith("take")) choices("rewardCardList")[Number(action[4])-1]?.onclick();
    }
    flush();
    if (screen() === "screen-reward") Le("screen-card-add");
    if (screen() === "screen-heal") Le("sm");
    flush();
    return state();
  }
  return {state, advance};
}

module.exports = create;
if (require.main === module) {
  create(process.argv[2], Number(process.argv[3]), process.argv[4]).then(engine => {
    console.log(JSON.stringify(engine.state()));
    readline.createInterface({input: process.stdin}).on("line", action => {
      console.log(JSON.stringify(engine.advance(action)));
    });
  });
}
