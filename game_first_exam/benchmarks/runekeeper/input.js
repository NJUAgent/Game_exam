// Inserted after the page registers its caster and gameplay callbacks.
let gesture = null;
let hp = 10;
G(0, event => { gesture = event[0] ? [event[1] ? "column" : "row", B[event[0]]] : "rejected"; });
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


function step({stroke, frames}) {
  gesture = null;
  if (stroke.length) {
    const mouse = (type, point) => window.dispatchEvent(new MouseEvent(type, {
      clientX: point[0], clientY: point[1]
    }));
    mouse("mousedown", stroke[0]);
    for (const p of stroke.slice(1)) mouse("mousemove", p);
    mouse("mouseup", stroke[stroke.length - 1]);
  }
  for (let n = 0; n < frames && hp > 0; n++) {
    clock += 1000 / 60;
    pending.sort((a, b) => a.at - b.at);
    while (pending.length && pending[0].at <= clock) pending.shift().fn();
    nextFrame(clock);
  }
  return {state: readState(), gesture, png: m.toDataURL().split(",")[1]};
}
return step;
