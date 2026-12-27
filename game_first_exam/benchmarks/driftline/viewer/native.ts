// Trusted offline replacement for main.ts's menu/input and wall-clock frame loop.
// Gameplay, camera, HUD, scene and assets all come from Driftline v0.7.2.
import './style.css'
import { createCarAt, dot, FixedStepper, forwardOf, materialUnder, TICK_HZ, trackSurface, NO_INPUT } from './physics'
import { createCameraController } from './camera/controller'
import { createView } from './render/view'
import { GhostRecorder } from './ghost'
import { createRaceGhosts } from './ghost/race-ghosts'
import { recordPaceLap } from './ghost/pace'
import { ghostLivery } from './render/car/livery'
import { initRace } from './race'
import { COUNTDOWN_TICKS } from './race/lap'
import { loadLap } from './track/registry'
import { loadSettings, effectiveFxQuery } from './menu/settings'
import { applyAccess, reducedFor } from './render/quality-runtime'
import { qualityKnobs } from './render/quality'
import { trackEnvironment } from './track/environment'

const track = loadLap(new URLSearchParams(location.search).get('track')!)
const settings = loadSettings(localStorage)
applyAccess(settings)
const env = trackEnvironment(track)
const view = await createView(track, effectiveFxQuery(location.search, settings), env, env.seed ?? 1,
  settings.livery, qualityKnobs('low'), reducedFor(settings))
const sim = new FixedStepper(createCarAt(track.start), trackSurface(track))
const recorder = new GhostRecorder()
// Wait for the same pace lap the upstream worker produces. The ghost always starts at GO.
const pace = recordPaceLap(track)
if (!pace) throw new Error('missing native pace lap')
const ghosts = await createRaceGhosts(view.scene, track, sim, recorder,
  ghostLivery(settings.livery), Promise.resolve(pace))

// Drive transient native UI (GO, split flashes and results) with simulation time.
// Install after all async scene loading. There are no input callbacks in the page.
let now = 0
let serial = 0
const timers = new Map<number, { due: number, callback: () => void }>()
Object.defineProperty(performance, 'now', { value: () => now })
window.setTimeout = ((callback: () => void, delay = 0) => {
  timers.set(++serial, { due: now + delay, callback })
  return serial
}) as typeof window.setTimeout
window.clearTimeout = (id) => { if (id !== undefined) timers.delete(id) }
// A browser's document timeline normally runs while the client thinks.
// Keep upstream keyframes, easing, delays, fill modes and transitions. Discover
// them at their creating physics tick, even in a 1,000-action request.
const animationStarts = new WeakMap<Animation, number>()
let needsPaint = false
function syncHud() {
  for (const anim of document.getAnimations()) {
    let start = animationStarts.get(anim)
    if (start === undefined) {
      start = now
      animationStarts.set(anim, start)
      anim.pause()
    }
    // A transition can start and finish inside a batch. Even then Chromium
    // needs a paint to settle the transformed speedometer ticks on the GPU.
    if (anim instanceof CSSTransition) needsPaint = true
    anim.currentTime = now - start
  }
}
const race = initRace(sim, track, {
  laps: 1, listeners: [recorder.listener(() => sim.state), ghosts.listener()],
})
const cam = createCameraController({
  camera: view.camera, canvas: view.renderer.domElement, track, car: () => sim.state,
  onFly: () => {}, pose: null, search: location.search, store: localStorage,
  reduced: () => reducedFor(settings),
  race: () => ({
    phase: race.loop.phase,
    countdownLeft: race.loop.countdownLeft(sim.state.tick) / TICK_HZ,
    countdownTotal: COUNTDOWN_TICKS / TICK_HZ,
  }),
})
const dt = 1 / TICK_HZ
const held = new Set<string>()
let braking = false
function tick(input: typeof NO_INPUT) {
  now += 1000 * dt
  for (const [id, timer] of timers) {
    if (timer.due <= now) {
      timers.delete(id)
      timer.callback()
    }
  }
  race.frame(dt, input)
  syncHud()
  recorder.consume(sim.fed)
  ghosts.frame(dt, { paused: false, hold: false, selected: settings.ghosts, laps: 1 })
  const s = sim.render()
  cam.frame(s, dot(s.velocity, forwardOf(s)), dt, held)
  braking = input.brake > 0
}
race.start()
syncHud()
for (let i = 0; i < COUNTDOWN_TICKS; i++) tick(NO_INPUT)
Object.assign(window, {
  async drawRace(actions: [number, number, number, boolean, boolean][]) {
    for (const [throttle, brake, steer, handbrake, recover] of actions) {
      if (recover) sim.state = race.loop.respawn(sim.state.tick)
      tick({ throttle, brake, steer, handbrake })
    }
    const s = sim.render()
    view.start?.update(race.board())
    view.frame(s, dt, materialUnder(s, sim.surface), braking)
    ghosts.drawTags(view.camera)
    syncHud()
    if (needsPaint) {
      // The second callback follows a paint. Neither callback advances physics.
      await new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))
      needsPaint = false
    }
    return sim.state
  },
})
