// Server-side driver. Only a fixed exam name at startup and one button
// combination per decision cross the adapter boundary.
import {createInterface} from 'node:readline';
import {pathToFileURL} from 'node:url';
import {
  THREE, Rng, Player, buildIslands, updateJumpPads, buildBridges,
  buildChimes, ChimePuzzle, CHIMES, MURAL_ORDER, ISLANDS, BRIDGE_LINKS,
  buildPortal, checkPortalTravel
} from './native.mjs';

const dt = 1 / 60;
const frames = 6;
const xyz = v => ({x: v.x, y: v.y, z: v.z});

export class Episode {
  constructor() {
    const scene = new THREE.Scene();
    const rng = new Rng(20260718);
    const terrain = buildIslands(scene, rng);
    this.bridges = buildBridges(scene, terrain.islands, rng);
    this.pads = terrain.jumpPads;
    this.chimes = buildChimes(terrain.islands);
    this.portal = buildPortal(scene);
    this.puzzle = new ChimePuzzle();
    this.bonus = false;
    this.ticks = 0;
    this.falls = 0;
    this.lastRing = null;
    this.crossing = null;
    this.player = new Player(scene, null,
      [...terrain.colliders, ...this.bridges.colliders, ...this.portal.bonusColliders]);
    this.player.orbit.yaw = 0;
    const respawn = this.player.respawn.bind(this.player);
    this.player.respawn = () => { this.falls++; respawn(); };
    scene.updateMatrixWorld(true);
    this.map = {
      islands: ISLANDS, bridges: BRIDGE_LINKS, mural: MURAL_ORDER.map(i => CHIMES[i].id),
      portal: this.portal.homePortalWorld.toArray(),
      chimes: this.chimes.chimes.map(c => ({
        name: CHIMES[c.index].id, island: c.group.parent.userData.name, ...xyz(c.worldPos)
      })),
      pads: this.pads.map(p => ({
        island: p.group.parent.userData.name, strength: p.strength,
        ...xyz(p.cap.getWorldPosition(new THREE.Vector3()))
      }))
    };
    // Settle the half-unit spawn offset just as title-screen idle frames do.
    for (let i = 0; i < 30; i++) this.tick({x: 0, z: 0});
  }

  tick(input) {
    const time = ++this.ticks * dt;
    this.player.update(dt, input, time);
    const before = this.player.pos.toArray();
    this.bonus = checkPortalTravel(this.portal, this.player, this.bonus);
    if (this.bonus && !this.crossing) this.crossing = before;
    this.bridges.update(time);
    updateJumpPads(this.pads, time, dt);
    // In the browser, rendering refreshes these transforms after each tick.
    for (const b of this.bridges.bridges) b.group.updateMatrixWorld(true);
    for (const p of this.pads) p.cap.updateMatrixWorld(true);
  }

  step(action) {
    this.lastRing = null;
    if (action === 'ring') {
      const c = this.chimes.nearest(this.player.pos);
      if (c) {
        const result = this.puzzle.play(c.index);
        this.portal.state.open = this.puzzle.portalOpen;
        this.lastRing = {name: CHIMES[c.index].id, type: result.type,
                         position: this.player.pos.toArray()};
      }
    }
    const [direction, button] = action.split('+');
    const angle = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
                   'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'].indexOf(direction);
    const x = angle < 0 ? 0 : Math.sin(angle * Math.PI / 8);
    const z = angle < 0 ? 0 : -Math.cos(angle * Math.PI / 8);

    for (let i = 0; i < frames; i++) {
      this.tick({x, z,
                 jumpPressed: button === 'jump' && i === 0,
                 jumpHeld: button === 'hold' || button === 'jump'});
    }
  }

  snapshot() {
    const p = this.player, m = p.move;
    const near = this.chimes.nearest(p.pos);
    return {
      observation: {
        position: p.pos.toArray(), velocity: [m.vx, m.vy, m.vz],
        grounded: m.grounded, jumps_used: m.jumpsUsed, gliding: m.gliding,
        island: m.grounded ? p.surface : null,
        progress: this.puzzle.unlocked, open: this.portal.state.open,
        near: near ? CHIMES[near.index].id : null,
        bonus: this.bonus, falls: this.falls, ring: this.lastRing?.type ?? null
      },
      checkpoint: p.lastGrounded.toArray(), cooldown: p._padCooldown, coyote: m.coyote,
      pulses: this.pads.map(pad => pad.pulse), ticks: this.ticks,
      lastRing: this.lastRing, crossing: this.crossing
    };
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const game = new Episode();
  // Round only serialized output. Live physics retain double precision.
  const emit = obj => console.log(JSON.stringify(obj, (key, value) =>
    typeof value === 'number' ? Number(value.toFixed(8)) : value));
  emit({map: game.map, ...game.snapshot()});
  const lines = createInterface({input: process.stdin});
  for await (const line of lines) {
    game.step(JSON.parse(line));
    emit(game.snapshot());
  }
}
