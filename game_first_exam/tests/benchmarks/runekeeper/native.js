// Inserted after the page registers its caster and gameplay callbacks.
const events = [];
let hp = 10;
G(0, event => events.push(event[0] ? [event[1] ? 'column' : 'row', B[event[0]]] : 'rejected'));
G(6, damage => { hp = Math.max(0, hp - damage); });

function readState() {
  const obstacles = v("obstacle");
  const stone = obstacles.find(unit => unit.position);
  return {
    health: hp, score: v("game")[0].getScore(), player: stone.position(),
    enemies: v("enemy").map(enemy => [enemy.getX(), enemy.getY(), ...enemy.stats()]),
    pickups: obstacles.filter(unit => unit.pickup).map(unit => [unit.getX(), unit.getY(), ...unit.pickup])
  };
}

const states = [];
const recognized = [];
for (const {stroke, frames} of [{stroke: [], frames: 1}, ...route]) {
  events.length = 0;
  if (stroke.length) {
    for (let j = 0; j <= stroke.length; j++) {
      const [clientX, clientY] = stroke[Math.min(j, stroke.length - 1)];
      const type = !j ? "mousedown" : j < stroke.length ? "mousemove" : "mouseup";
      window.dispatchEvent(new MouseEvent(type, {clientX, clientY}));
    }
  }
  for (let j = 0; j < frames && hp > 0; j++) {
    clock += 1000 / 60;
    pending.sort((a, b) => a.at - b.at);
    while (pending.length && pending[0].at <= clock) pending.shift().fn();
    nextFrame(clock);
  }
  recognized.push(events.length ? events[events.length - 1] : null);
  states.push(readState());
}
return {recognized, states};
