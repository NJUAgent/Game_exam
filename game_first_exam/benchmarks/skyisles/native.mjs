// Sky Isles, Stanislav Sorokin, MIT (see UPSTREAM-LICENSE).
// Source revision efdc8a8bc1b76a36222a22f5a211fee859fc84f7.
// Headless extraction. Retain native THREE colliders, player physics,
// jump pads and puzzle. Rendering, ornaments, camera and audio are omitted.
const THREE = await import(process.env.SKYISLES_THREE || '/srv/three.core.mjs');
export { THREE };
const toonMaterial = () => new THREE.MeshBasicMaterial();
const addOutline = () => {};

// Pure player movement math — no three imports, unit-testable.

export const MOVE = {
  gravity: -22,
  jumpSpeed: 8.6,
  doubleJumpSpeed: 7.6,
  maxJumps: 2,
  glideFallSpeed: -2.5,
  glideBoost: 4.2,
  walkSpeed: 6.2,
  accel: 34,
  respawnY: -40,
  coyoteTime: 0.12
};

export function createMoveState() {
  return {
    vx: 0,
    vz: 0,
    vy: 0,
    grounded: true,
    jumpsUsed: 0,
    gliding: false,
    coyote: 0
  };
}

// Advance vertical motion one step.
// input: { jumpPressed: boolean, jumpHeld: boolean }
// mutates and returns `state`; returns via state.events what happened.
export function stepVertical(state, input, dt, cfg = MOVE) {
  const events = { jumped: 0, landed: false };

  if (state.grounded) {
    state.coyote = cfg.coyoteTime;
    state.jumpsUsed = 0;
    state.gliding = false;
  } else {
    state.coyote = Math.max(0, state.coyote - dt);
  }

  if (input.jumpPressed) {
    const canGroundJump = (state.grounded || state.coyote > 0) && state.jumpsUsed === 0;
    if (canGroundJump) {
      state.vy = cfg.jumpSpeed;
      state.jumpsUsed = 1;
      state.grounded = false;
      state.coyote = 0;
      events.jumped = 1;
    } else if (!state.grounded && state.jumpsUsed < cfg.maxJumps) {
      // mid-air jump (also the save-yourself jump after falling off a ledge)
      state.vy = cfg.doubleJumpSpeed;
      state.jumpsUsed = cfg.maxJumps;
      events.jumped = 2;
    }
  }

  // Glide: holding jump while falling caps fall speed.
  state.gliding = !state.grounded && state.vy < 0 && input.jumpHeld;

  state.vy += cfg.gravity * dt;
  if (state.gliding && state.vy < cfg.glideFallSpeed) {
    state.vy = cfg.glideFallSpeed;
  }

  state.events = events;
  return state;
}

// Horizontal velocity approaches the wish velocity with smooth acceleration.
// `wish` is a normalized-ish direction scaled by walk speed already.
export function stepHorizontal(state, wishX, wishZ, dt, cfg = MOVE) {
  const speedScale = state.gliding ? (cfg.walkSpeed + cfg.glideBoost) / cfg.walkSpeed : 1;
  const tx = wishX * speedScale;
  const tz = wishZ * speedScale;
  const t = Math.min(1, cfg.accel * dt / cfg.walkSpeed);
  state.vx += (tx - state.vx) * t;
  state.vz += (tz - state.vz) * t;
  return state;
}

export function shouldRespawn(y, cfg = MOVE) {
  return y < cfg.respawnY;
}

// Seeded deterministic RNG (mulberry32) — pure module, no three imports.

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class Rng {
  constructor(seed = 1337) {
    this.seed = seed >>> 0;
    this._next = mulberry32(this.seed);
  }

  float(min = 0, max = 1) {
    return min + (max - min) * this._next();
  }

  int(min, max) {
    // inclusive min, exclusive max
    return Math.floor(this.float(min, max));
  }

  pick(list) {
    return list[Math.min(list.length - 1, Math.floor(this._next() * list.length))];
  }

  sign() {
    return this._next() < 0.5 ? -1 : 1;
  }

  chance(p) {
    return this._next() < p;
  }
}

// Chime sequence puzzle — pure logic, no three imports.
// Five wind chimes, each with a distinct color, symbol and pentatonic note.
// The murals on the home isle show the correct order; playing the full
// sequence opens the portal. A wrong note resets progress with a low tone.

export const CHIMES = [
  { id: 'moon', symbol: 'moon', color: '#a8e6cf', note: 523.25 }, // C5
  { id: 'star', symbol: 'star', color: '#cdb4f0', note: 587.33 }, // D5
  { id: 'sun', symbol: 'sun', color: '#fff3d6', note: 659.25 }, // E5
  { id: 'wave', symbol: 'wave', color: '#9fd8f0', note: 783.99 }, // G5
  { id: 'leaf', symbol: 'leaf', color: '#f2b8c6', note: 880.0 } // A5
];

// The mural order (indices into CHIMES): sun, leaf, moon, wave, star.
export const MURAL_ORDER = [2, 4, 0, 3, 1];

export class ChimePuzzle {
  constructor(order = MURAL_ORDER) {
    if (!Array.isArray(order) || order.length === 0) {
      throw new Error('ChimePuzzle needs a non-empty order array');
    }
    this.order = [...order];
    this.progress = 0;
    this.portalOpen = false;
    this.lastResult = null;
  }

  // Number of chimes correctly played in the current run == unlocked layers.
  get unlocked() {
    return this.progress;
  }

  // Play chime `index`. Returns a result object:
  //   { type: 'correct', index, progress, complete }
  //   { type: 'wrong',   index, progress: 0, complete: false }
  //   { type: 'replay',  index, progress, complete: true } (portal already open)
  play(index) {
    if (this.portalOpen) {
      this.lastResult = { type: 'replay', index, progress: this.progress, complete: true };
      return this.lastResult;
    }
    if (index === this.order[this.progress]) {
      this.progress += 1;
      const complete = this.progress >= this.order.length;
      if (complete) this.portalOpen = true;
      this.lastResult = { type: 'correct', index, progress: this.progress, complete };
    } else {
      this.progress = 0;
      this.lastResult = { type: 'wrong', index, progress: 0, complete: false };
    }
    return this.lastResult;
  }

  reset() {
    this.progress = 0;
    this.portalOpen = false;
    this.lastResult = null;
  }
}

// ---- src/sim/player.js ----
const HOME_SPAWN = new THREE.Vector3(0, 0.5, 3.5);

export class Player {
  constructor(scene, camera, colliders) {
    this.camera = camera;
    this.colliders = colliders;
    this.pos = HOME_SPAWN.clone();
    this.lastGrounded = HOME_SPAWN.clone();
    this.move = createMoveState();
    this.heading = Math.PI; // facing -z initially

    // orbit camera state
    this.orbit = { yaw: Math.PI, pitch: 0.38, dist: 8 };

    this.ray = new THREE.Raycaster();
    this.ray.far = 4;
    this._down = new THREE.Vector3(0, -1, 0);
    this._origin = new THREE.Vector3();
    this._wish = new THREE.Vector3();
    this.onJumpPad = null; // callback set by main
    this._padCooldown = 0;
  }

  teleport(x, y, z) {
    this.pos.set(x, y, z);
    // only checkpoint sensible spots — never the void below the kill plane
    if (y > MOVE.respawnY + 5) this.lastGrounded.set(x, y, z);
    this.move.vx = 0;
    this.move.vy = 0;
    this.move.vz = 0;
    this.move.grounded = false;
  }

  respawn() {
    this.teleport(this.lastGrounded.x, this.lastGrounded.y + 0.4, this.lastGrounded.z);
  }

  // input: { x, z (camera-relative wish dir, len<=1), jumpPressed, jumpHeld }
  update(dt, input, time) {
    const m = this.move;

    // camera-relative movement
    const yaw = this.orbit.yaw;
    const sin = Math.sin(yaw);
    const cos = Math.cos(yaw);
    this._wish.set(
      (input.x * cos + input.z * sin) * MOVE.walkSpeed,
      0,
      (-input.x * sin + input.z * cos) * MOVE.walkSpeed
    );
    stepHorizontal(m, this._wish.x, this._wish.z, dt);
    const events = stepVertical(m, input, dt);

    // integrate
    this.pos.x += m.vx * dt;
    this.pos.z += m.vz * dt;
    this.pos.y += m.vy * dt;

    // ground detection: raycast down from waist height
    this._origin.copy(this.pos);
    this._origin.y += 1.0;
    this.ray.set(this._origin, this._down);
    this.ray.far = 1.0 + (m.vy < 0 ? Math.max(0.3, -m.vy * dt + 0.25) : 0.3);
    const hits = this.ray.intersectObjects(this.colliders, false);
    const wasGrounded = m.grounded;
    this.surface = null; // Expose the support mesh for scoring.
    m.grounded = false;
    if (hits.length && m.vy <= 0.01) {
      const hit = hits[0];
      const groundY = hit.point.y;
      if (this.pos.y <= groundY + 0.28) {
        this.pos.y = groundY;
        m.vy = 0;
        m.grounded = true;
        this.lastGrounded.copy(this.pos);
        this.surface = hit.object.userData.island ?? null;
        // jump pad?
        const pad = hit.object.userData.jumpPad;
        if (pad && this._padCooldown <= 0) {
          m.vy = pad.strength;
          m.grounded = false;
          m.jumpsUsed = 1; // still allow one air jump after the bounce
          pad.pulse = 1;
          this._padCooldown = 0.5;
          if (this.onJumpPad) this.onJumpPad(pad);
        }
      }
    }
    this._padCooldown = Math.max(0, this._padCooldown - dt);
    if (!wasGrounded && m.grounded) events.landed = true;

    // fell off the world -> respawn at last grounded spot
    if (shouldRespawn(this.pos.y)) this.respawn();

    return events;
  }
}

// ---- src/world/islands.js ----
export const ISLANDS = [
  { name: 'home', x: 0, y: 0, z: 0, r: 9 },
  { name: 'tree', x: 26, y: 5, z: -14, r: 7 },
  { name: 'temple', x: -24, y: 10, z: -20, r: 8 },
  { name: 'koi', x: 18, y: 8, z: 22, r: 7 },
  { name: 'meadow', x: -14, y: 3, z: 18, r: 6 },
  { name: 'windmill', x: -30, y: 8, z: 4, r: 6 },
  { name: 'crystal', x: 34, y: 13, z: 4, r: 5 },
  { name: 'lookout', x: 2, y: 14, z: -30, r: 5 },
  { name: 'stepping', x: 14, y: 11, z: -26, r: 3.5 }
];

const GRASS = 0x8fdcb4;

// Consume the same decorative RNG draws before generating bridge geometry.
function scatterProps(group, r, rng, density) {
  for (let i = 0; i < Math.round((6 + r) * density); i++) {
    rng.float();
    rng.float();
    const kind = rng.float();
    rng.float();
    if (kind >= 0.45 && kind < 0.75) {
      rng.float();
      rng.float();
      rng.float();
    }
  }
}

// Glowing mushroom jump pad. userData.jumpPad marks it for the player sim.
function buildJumpPad(color = 0xf2b8c6) {
  const g = new THREE.Group();
  const stem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.22, 0.34, 0.5, 10),
    toonMaterial(0xfff3d6)
  );
  stem.position.y = 0.25;
  g.add(stem);
  const cap = new THREE.Mesh(
    new THREE.SphereGeometry(0.62, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.5),
    new THREE.MeshToonMaterial({ color, emissive: color, emissiveIntensity: 0.55 })
  );
  cap.position.y = 0.48;
  cap.scale.y = 0.72;
  addOutline(cap, 0.05);
  g.add(cap);
  const halo = new THREE.Mesh(
    new THREE.TorusGeometry(0.72, 0.045, 8, 32),
    new THREE.MeshBasicMaterial({
      color,
      transparent: true,
      opacity: 0.65,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    })
  );
  halo.rotation.x = Math.PI / 2;
  halo.position.y = 0.56;
  g.add(halo);
  cap.userData.jumpPad = { strength: 15.5, group: g, cap, halo, pulse: 0 };
  return { group: g, pad: cap.userData.jumpPad };
}

export function buildIslands(scene, rng) {
  const group = new THREE.Group();
  const colliders = [];
  const islands = [];
  const jumpPads = [];

  for (const def of ISLANDS) {
    const isle = new THREE.Group();
    isle.position.set(def.x, def.y, def.z);
    isle.userData.name = def.name;

    const grass = new THREE.Mesh(
      new THREE.CylinderGeometry(def.r, def.r * 0.9, 1.1, 28),
      toonMaterial(GRASS)
    );
    grass.position.y = -0.55;
    addOutline(grass, 0.018);
    grass.userData.island = def.name;
    isle.add(grass);
    colliders.push(grass);

    if (def.name !== 'stepping') {
      scatterProps(isle, def.r, rng, def.name === 'home' ? 0.6 : 1);
    }

    group.add(isle);
    islands.push({
      name: def.name,
      r: def.r,
      pos: new THREE.Vector3(def.x, def.y, def.z),
      group: isle,
      grass
    });
  }

  // jump pads: home (toward koi), tree (toward stepping), koi (toward crystal)
  const padDefs = [
    { island: 'home', angle: Math.atan2(22, 18), dist: 6.2, strength: 16.5 },
    { island: 'tree', angle: Math.atan2(-12, -12), dist: 4.6, strength: 15 },
    { island: 'koi', angle: Math.atan2(-18, 16), dist: 4.6, strength: 15 }
  ];
  for (const pd of padDefs) {
    const isle = islands.find((i) => i.name === pd.island);
    const { group: padGroup, pad } = buildJumpPad();
    pad.strength = pd.strength;
    padGroup.position.set(Math.cos(pd.angle) * pd.dist, 0, Math.sin(pd.angle) * pd.dist);
    isle.group.add(padGroup);
    colliders.push(pad.cap);
    jumpPads.push(pad);
  }

  scene.add(group);
  return { group, colliders, islands, jumpPads };
}

export function updateJumpPads(jumpPads, t, dt) {
  for (const pad of jumpPads) {
    pad.pulse = Math.max(0, pad.pulse - dt * 2.2);
    const s = 1 + pad.pulse * 0.45 + Math.sin(t * 2.4) * 0.04;
    pad.cap.scale.set(s, 0.72 * (1 + pad.pulse * 0.3), s);
    pad.halo.scale.setScalar(1 + pad.pulse * 0.8);
    pad.halo.material.opacity = 0.4 + 0.3 * Math.sin(t * 2.4) + pad.pulse * 0.3;
  }
}
// ---- src/world/bridges.js ----
export const BRIDGE_LINKS = [
  ['home', 'meadow'],
  ['home', 'tree'],
  ['meadow', 'windmill'],
  ['temple', 'windmill'],
  ['stepping', 'lookout']
];

function buildBridge(a, b, rng) {
  const group = new THREE.Group();
  const dir = new THREE.Vector3().subVectors(b.pos, a.pos);
  const dist = dir.length();
  dir.normalize();
  const start = a.pos.clone().addScaledVector(dir, a.r - 0.4);
  const end = b.pos.clone().addScaledVector(dir, -(b.r - 0.4));
  const sag = Math.max(0.8, dist * 0.055);
  const mid = start.clone().lerp(end, 0.5);
  mid.y -= sag;
  const curve = new THREE.QuadraticBezierCurve3(start, mid, end);

  const span = start.distanceTo(end);
  const plankCount = Math.max(8, Math.round(span / 0.85));
  const plankGeo = new THREE.BoxGeometry(1.5, 0.09, 0.55);
  const plankMat = toonMaterial(0xd9b98f);
  const planks = [];
  const tmpT = new THREE.Vector3();
  for (let i = 0; i < plankCount; i++) {
    const t = (i + 0.5) / plankCount;
    const plank = new THREE.Mesh(plankGeo, plankMat);
    curve.getPoint(t, plank.position);
    curve.getTangent(t, tmpT);
    plank.lookAt(plank.position.clone().add(tmpT));
    plank.rotateZ(rng.float(-0.05, 0.05));
    plank.rotateY(rng.float(-0.06, 0.06));
    group.add(plank);
    planks.push(plank);
  }

  return { group, planks, phase: rng.float(0, Math.PI * 2) };
}

export function buildBridges(scene, islands, rng) {
  const byName = new Map(islands.map((i) => [i.name, i]));
  const bridges = [];
  const colliders = [];
  for (const [aName, bName] of BRIDGE_LINKS) {
    const bridge = buildBridge(byName.get(aName), byName.get(bName), rng);
    scene.add(bridge.group);
    bridges.push(bridge);
    colliders.push(...bridge.planks);
  }
  return {
    bridges,
    colliders,
    update(t) {
      for (const b of bridges) {
        b.group.rotation.z = Math.sin(t * 0.6 + b.phase) * 0.004;
        b.group.rotation.x = Math.cos(t * 0.45 + b.phase) * 0.003;
      }
    }
  };
}
// ---- src/world/chimes.js ----
// which island each chime lives on + local placement
export const CHIME_SPOTS = [
  { island: 'home', x: 4.6, z: 3.6 },
  { island: 'meadow', x: 1.8, z: -2.4 },
  { island: 'windmill', x: 2.6, z: 2.2 },
  { island: 'crystal', x: -2.2, z: 2.4 },
  { island: 'lookout', x: -1.6, z: 2.2 }
];

export const CHIME_RANGE = 3;

export function buildChimes(islands) {
  const byName = new Map(islands.map((i) => [i.name, i]));
  const chimes = [];
  for (let i = 0; i < CHIME_SPOTS.length; i++) {
    const spot = CHIME_SPOTS[i];
    const c = {group: new THREE.Group(), index: i};
    c.group.position.set(spot.x, 0, spot.z);
    byName.get(spot.island).group.add(c.group);
    c.group.updateWorldMatrix(true, true);
    c.worldPos = new THREE.Vector3();
    c.group.getWorldPosition(c.worldPos);
    c.worldPos.y += 1.6;
    chimes.push(c);
  }

  return {
    chimes,
    // returns nearest chime within range, or null
    nearest(pos) {
      let best = null;
      let bestD = CHIME_RANGE;
      for (const c of chimes) {
        const d = c.worldPos.distanceTo(pos);
        if (d < bestD) {
          bestD = d;
          best = c;
        }
      }
      return best;
    },
  };
}

// ---- src/world/portal.js ----
export const BONUS_POS = new THREE.Vector3(0, 90, 0);

export function buildPortal(scene) {
  const bonus = new THREE.Group();
  bonus.position.copy(BONUS_POS);

  // tiny island
  const grass = new THREE.Mesh(
    new THREE.CylinderGeometry(4, 3.6, 1, 20),
    toonMaterial(0x7ecfae)
  );
  grass.position.y = -0.5;
  addOutline(grass, 0.02);
  bonus.add(grass);
  grass.userData.island = 'bonus';
  scene.add(bonus);
  return {
    state: { open: false },
    homePortalWorld: new THREE.Vector3(-5.2, 2.1, 3.4),
    backPortalWorld: new THREE.Vector3(-2.4, 91.9, -1.6),
    bonusColliders: [grass]
  };
}

// ---- src/main.js ----
export function checkPortalTravel(portal, player, onBonusIsland) {
  if (portal.state.open && !onBonusIsland) {
    if (player.pos.distanceTo(portal.homePortalWorld) < 1.7) {
      onBonusIsland = true;
      player.teleport(BONUS_POS.x + 1.5, BONUS_POS.y + 0.6, BONUS_POS.z + 1.5);
    }
  } else if (onBonusIsland) {
    if (player.pos.distanceTo(portal.backPortalWorld) < 1.7) {
      onBonusIsland = false;
      const p = portal.homePortalWorld;
      player.teleport(p.x + 1.2, p.y + 0.4, p.z + 1.2);
    }
  }
  return onBonusIsland;
}
