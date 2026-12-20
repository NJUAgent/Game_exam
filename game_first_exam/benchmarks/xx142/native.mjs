// xx142-b2.exe by Ben Clark and Salvatore Previti. See UPSTREAM-LICENSE.
// Native source at 39bd729b5f18f82bda6c7b1e094e70521c09fbfd.
// Browser-only calls are inert. The three marked additions expose state for the adapter.
const element = {}
const document = { getElementById: () => element, body: {} }
const setTimeout = () => {}
const Draw = { resetCamera() {} }
const Sounds = { move() {}, switchDown() {}, switchUp() {}, death() {}, win() {} }

// src/settings.js
const settings_tps = 20
const settings_timeToDie = 13
const settings_playerRadius = 10
const settings_switchRadius = 15
const settings_playerSpeed = 5
const settings_maxGhosts = 4

const glScale = 1 / 100
const glSwitchRadius = 20

// src/math.js
const { sin, cos, tan, hypot, atan2, sqrt, abs, floor, round, PI } = Math
const PI2 = PI * 2

const colour = (r, g, b) => [r / 255, g / 255, b / 255]

const clamp01 = t => (t > 0 ? (t > 1 ? 1 : t) : 0)

const angleLerp = (a0, a1, t) => {
  const da = (a1 - a0) % PI2
  return a0 + (((2 * da) % PI2) - da) * clamp01(t)
}

const lerp = (v0, v1, t) => {
  t = clamp01(t)
  return v0 * (1 - t) + v1 * t
}

// src/vectors.js
class Vec2 {
  constructor(x, y) {
    this.x = x
    this.y = y
  }

  add(v) {
    return new Vec2(this.x + v.x, this.y + v.y)
  }

  sub(v) {
    return new Vec2(this.x - v.x, this.y - v.y)
  }

  len() {
    const { x, y } = this
    return sqrt(x * x + y * y)
  }

  mul(n) {
    return new Vec2(this.x * n, this.y * n)
  }

  normal() {
    const len = this.len()
    return new Vec2(-this.y / len, this.x / len)
  }

  normalize() {
    const len = this.len()
    return new Vec2(this.x / len, this.y / len)
  }

  copy() {
    return new Vec2(this.x, this.y)
  }
}

const Vec3 = {
  add: (p1, p2) => [p1[0] + p2[0], p1[1] + p2[1], p1[2] + p2[2]],
  sub: (p1, p2) => [p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2]],
  dot: (p1, p2) => p1[0] * p2[0] + p1[1] * p2[1] + p1[2] * p2[2],
  cross: (p1, p2) => [p1[1] * p2[2] - p1[2] * p2[1], p1[2] * p2[0] - p1[0] * p2[2], p1[0] * p2[1] - p1[1] * p2[0]],
  len: p => sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]),
  normalize: p => {
    const l = Vec3.len(p)
    return [p[0] / l, p[1] / l, p[2] / l]
  },
  mul: (p, n) => [p[0] * n, p[1] * n, p[2] * n]
}

// src/collision.js
function doesLineInterceptCircle(A, B, C, radius) {
  let dist
  const v1x = B.x - A.x
  const v1y = B.y - A.y
  const v2x = C.x - A.x
  const v2y = C.y - A.y
  // get the unit distance along the line of the closest point to
  // circle center
  const u = (v2x * v1x + v2y * v1y) / (v1y * v1y + v1x * v1x)

  // if the point is on the line segment get the distance squared
  // from that point to the circle center
  if (u >= 0 && u <= 1) {
    dist = (A.x + v1x * u - C.x) ** 2 + (A.y + v1y * u - C.y) ** 2
  } else {
    // if closest point not on the line segment
    // use the unit distance to determine which end is closest
    // and get dist square to circle
    dist = u < 0 ? (A.x - C.x) ** 2 + (A.y - C.y) ** 2 : (B.x - C.x) ** 2 + (B.y - C.y) ** 2
  }
  if (dist < radius * radius) {
    const wall = new Vec2(A.x + v1x * u, A.y + v1y * u) //position on wall
    const vec = C.sub(wall).normalize() //the vector from the wall towards the current circle position
    return wall.add(vec.mul(radius + 0.1)) //return the position that the circle should be in
  }
  return false
}

// src/level.js
function Level(levelObject) {
  let currentLevel = JSON.parse(JSON.stringify(levelObject))

  this.last = !!currentLevel.last

  const doesCircleCollide = (position, radius) => {
    for (let i = 0; i < currentLevel.walls.length; i++) {
      for (let j = 1; j < currentLevel.walls[i].length; j++) {
        const colPos = doesLineInterceptCircle(currentLevel.walls[i][j - 1], currentLevel.walls[i][j], position, radius)
        if (colPos) {
          return doesCircleCollide(colPos, radius) || colPos
        }
      }
    }

    for (let i = 0; i < currentLevel.doors.length; i++) {
      if (currentLevel.doors[i].open) {
        continue
      }
      const colPos = doesLineInterceptCircle(
        currentLevel.doors[i].polygon[0],
        currentLevel.doors[i].polygon[1],
        position,
        radius
      )
      if (colPos) {
        return doesCircleCollide(colPos, radius) || colPos
      }
    }

    return false
  }

  const toggleDoor = doorName => {
    const door = currentLevel.doors.find(d => d.name === doorName)
    door.open = !door.open
  }

  const handleSwitches = (oldPos, newPos, radius) => {
    if (oldPos.x !== newPos.x || oldPos.y !== newPos.y) {
      for (const s of currentLevel.switches) {
        const switchPos = new Vec2(s.x, s.y)
        const wasTouching = oldPos.sub(switchPos).len() < radius + settings_switchRadius
        const nowTouching = newPos.sub(switchPos).len() < radius + settings_switchRadius

        if (!wasTouching && nowTouching) {
          //only toggle if you're the first one on it
          if (s.pressed === 0) {
            for (const target of s.targets) {
              toggleDoor(target)
            }
            Sounds.switchDown()
          }
          s.pressed++
        }
        if (wasTouching && !nowTouching && s.type !== 'single') {
          if (s.pressed <= 0) {
            continue
          }
          s.pressed--
        }
        if (wasTouching && !nowTouching && s.type === 'momentary' && s.pressed === 0) {
          for (const target of s.targets) {
            toggleDoor(target)
          }
        }
        if (wasTouching && !nowTouching && s.pressed === 0) {
          Sounds.switchUp()
        }
      }
    }
  }

  const handleEnd = (position, radius) => {
    const isEnded = position.sub(new Vec2(levelObject.end.x, levelObject.end.y)).len() < radius + settings_switchRadius
    if (isEnded) {
      this.completed = true
      this.completedAt = position // Game Exam: end contact for the verifier.
    }
  }

  this.ghostRemoved = (position, radius) => {
    for (const s of currentLevel.switches) {
      const isTouching = position.sub(new Vec2(s.x, s.y)).len() < radius + settings_switchRadius
      if (isTouching) {
        if (s.type !== 'single') {
          s.pressed--
        }
        if (s.pressed === 0 && s.type === 'momentary') {
          for (const target of s.targets) {
            toggleDoor(target)
          }
        }
      }
    }
  }

  this.getStart = () => new Vec2(levelObject.start.x, levelObject.start.y)

  this.reset = () => {
    currentLevel = JSON.parse(JSON.stringify(levelObject))
  }

  this.interact = (oldPos, radius, plannedVector) => {
    let newPos = oldPos.add(plannedVector)

    const collisionPosition = doesCircleCollide(newPos, radius)

    newPos = collisionPosition || newPos

    handleSwitches(oldPos, newPos, radius)

    handleEnd(newPos, radius)

    if (collisionPosition) {
      return collisionPosition.sub(oldPos)
    }

    return plannedVector
  }

  this.getLevel = () => currentLevel
}

// src/levels.js
// autogenerated file
const levels = [
  {
    id: 0,
    walls: [
      [
        { x: 384, y: 704 },
        { x: 384, y: 768 },
        { x: 416, y: 800 },
        { x: 480, y: 800 },
        { x: 512, y: 768 },
        { x: 512, y: 704 },
        { x: 480, y: 672 },
        { x: 480, y: 576 },
        { x: 480, y: 480 },
        { x: 480, y: 384 },
        { x: 480, y: 288 },
        { x: 576, y: 288 },
        { x: 576, y: 160 },
        { x: 320, y: 160 },
        { x: 320, y: 288 },
        { x: 416, y: 288 },
        { x: 416, y: 384 },
        { x: 416, y: 480 },
        { x: 416, y: 576 },
        { x: 416, y: 672 },
        { x: 384, y: 704 }
      ]
    ],
    polys: [
      [
        { x: 480, y: 288 },
        { x: 576, y: 288 },
        { x: 576, y: 160 },
        { x: 320, y: 160 },
        { x: 320, y: 288 },
        { x: 416, y: 288 }
      ],
      [
        { x: 384, y: 768 },
        { x: 416, y: 800 },
        { x: 480, y: 800 },
        { x: 512, y: 768 },
        { x: 512, y: 704 },
        { x: 480, y: 672 },
        { x: 416, y: 672 },
        { x: 384, y: 704 }
      ],
      [
        { x: 416, y: 384 },
        { x: 416, y: 480 },
        { x: 416, y: 576 },
        { x: 416, y: 672 },
        { x: 480, y: 672 },
        { x: 480, y: 576 },
        { x: 480, y: 480 },
        { x: 480, y: 384 },
        { x: 480, y: 288 },
        { x: 416, y: 288 }
      ]
    ],
    doors: [
      {
        name: 'door1',
        polygon: [{ x: 416, y: 288 }, { x: 480, y: 288 }, { x: 480, y: 297 }, { x: 416, y: 297 }, { x: 416, y: 288 }],
        open: false
      }
    ],
    switches: [{ uid: 0, x: 448, y: 480, targets: ['door1'], type: 'momentary', pressed: 0 }],
    start: { x: 448, y: 736 },
    end: { x: 448, y: 224 }
  },
  {
    id: 1,
    walls: [
      [
        { x: 288, y: 928 },
        { x: 320, y: 960 },
        { x: 384, y: 960 },
        { x: 416, y: 928 },
        { x: 416, y: 928 },
        { x: 512, y: 928 },
        { x: 544, y: 896 },
        { x: 544, y: 736 },
        { x: 448, y: 640 },
        { x: 448, y: 608 },
        { x: 512, y: 544 },
        { x: 640, y: 544 },
        { x: 640, y: 576 },
        { x: 576, y: 608 },
        { x: 576, y: 704 },
        { x: 704, y: 768 },
        { x: 832, y: 704 },
        { x: 832, y: 608 },
        { x: 768, y: 576 },
        { x: 768, y: 512 },
        { x: 704, y: 448 },
        { x: 512, y: 448 },
        { x: 512, y: 352 },
        { x: 512, y: 352 },
        { x: 544, y: 352 },
        { x: 544, y: 224 },
        { x: 416, y: 224 },
        { x: 416, y: 352 },
        { x: 448, y: 352 },
        { x: 448, y: 448 },
        { x: 320, y: 576 },
        { x: 320, y: 672 },
        { x: 448, y: 800 },
        { x: 448, y: 864 },
        { x: 416, y: 864 },
        { x: 384, y: 832 },
        { x: 320, y: 832 },
        { x: 288, y: 864 },
        { x: 288, y: 928 }
      ]
    ],
    polys: [
      [
        { x: 512, y: 352 },
        { x: 544, y: 352 },
        { x: 544, y: 224 },
        { x: 416, y: 224 },
        { x: 416, y: 352 },
        { x: 448, y: 352 }
      ],
      [
        { x: 640, y: 576 },
        { x: 576, y: 608 },
        { x: 576, y: 704 },
        { x: 704, y: 768 },
        { x: 832, y: 704 },
        { x: 832, y: 608 },
        { x: 768, y: 576 }
      ],
      [
        { x: 416, y: 864 },
        { x: 384, y: 832 },
        { x: 320, y: 832 },
        { x: 288, y: 864 },
        { x: 288, y: 928 },
        { x: 320, y: 960 },
        { x: 384, y: 960 },
        { x: 416, y: 928 }
      ],
      [{ x: 448, y: 864 }, { x: 416, y: 864 }, { x: 416, y: 928 }, { x: 512, y: 928 }],
      [{ x: 768, y: 512 }, { x: 704, y: 448 }, { x: 512, y: 448 }, { x: 512, y: 544 }, { x: 640, y: 544 }],
      [{ x: 640, y: 544 }, { x: 640, y: 576 }, { x: 768, y: 576 }, { x: 768, y: 512 }],
      [
        { x: 320, y: 672 },
        { x: 448, y: 800 },
        { x: 448, y: 640 },
        { x: 448, y: 608 },
        { x: 448, y: 448 },
        { x: 320, y: 576 }
      ],
      [
        { x: 512, y: 352 },
        { x: 448, y: 352 },
        { x: 448, y: 448 },
        { x: 448, y: 608 },
        { x: 512, y: 544 },
        { x: 512, y: 448 }
      ],
      [
        { x: 544, y: 896 },
        { x: 544, y: 736 },
        { x: 448, y: 640 },
        { x: 448, y: 800 },
        { x: 448, y: 864 },
        { x: 512, y: 928 }
      ]
    ],
    doors: [
      {
        name: 'door2',
        polygon: [{ x: 448, y: 352 }, { x: 512, y: 352 }, { x: 512, y: 359 }, { x: 448, y: 359 }, { x: 448, y: 352 }],
        open: false
      },
      { name: 'door1', polygon: [{ x: 448, y: 416 }, { x: 512, y: 416 }, { x: 448, y: 416 }], open: false }
    ],
    switches: [
      { uid: 1, x: 768, y: 672, targets: ['door1'], type: 'momentary', pressed: 0 },
      { uid: 2, x: 640, y: 672, targets: ['door2'], type: 'momentary', pressed: 0 }
    ],
    start: { x: 352, y: 896 },
    end: { x: 480, y: 288 }
  },
  {
    id: 2,
    walls: [
      [
        { x: 416, y: 832 },
        { x: 480, y: 832 },
        { x: 480, y: 672 },
        { x: 576, y: 672 },
        { x: 576, y: 608 },
        { x: 480, y: 608 },
        { x: 480, y: 320 },
        { x: 416, y: 320 },
        { x: 416, y: 608 },
        { x: 320, y: 608 },
        { x: 320, y: 672 },
        { x: 416, y: 672 },
        { x: 416, y: 832 }
      ],
      [{ x: 576, y: 768 }, { x: 576, y: 704 }, { x: 512, y: 704 }, { x: 512, y: 768 }, { x: 576, y: 768 }],
      [{ x: 384, y: 768 }, { x: 384, y: 704 }, { x: 320, y: 704 }, { x: 320, y: 768 }, { x: 384, y: 768 }],
      [{ x: 384, y: 576 }, { x: 384, y: 512 }, { x: 320, y: 512 }, { x: 320, y: 576 }, { x: 384, y: 576 }],
      [{ x: 576, y: 576 }, { x: 576, y: 512 }, { x: 512, y: 512 }, { x: 512, y: 576 }, { x: 576, y: 576 }]
    ],
    polys: [
      [{ x: 416, y: 608 }, { x: 320, y: 608 }, { x: 320, y: 672 }, { x: 416, y: 672 }],
      [{ x: 480, y: 672 }, { x: 576, y: 672 }, { x: 576, y: 608 }, { x: 480, y: 608 }],
      [
        { x: 480, y: 832 },
        { x: 480, y: 672 },
        { x: 480, y: 608 },
        { x: 480, y: 320 },
        { x: 416, y: 320 },
        { x: 416, y: 608 },
        { x: 416, y: 672 },
        { x: 416, y: 832 }
      ],
      [{ x: 576, y: 704 }, { x: 512, y: 704 }, { x: 512, y: 768 }, { x: 576, y: 768 }],
      [{ x: 384, y: 704 }, { x: 320, y: 704 }, { x: 320, y: 768 }, { x: 384, y: 768 }],
      [{ x: 384, y: 512 }, { x: 320, y: 512 }, { x: 320, y: 576 }, { x: 384, y: 576 }],
      [{ x: 576, y: 512 }, { x: 512, y: 512 }, { x: 512, y: 576 }, { x: 576, y: 576 }]
    ],
    doors: [
      { name: 'door1', polygon: [{ x: 416, y: 608 }, { x: 480, y: 608 }, { x: 416, y: 608 }], open: false },
      { name: 'door2', polygon: [{ x: 416, y: 544 }, { x: 480, y: 544 }, { x: 416, y: 544 }], open: false },
      { name: 'door3', polygon: [{ x: 416, y: 480 }, { x: 480, y: 480 }, { x: 416, y: 480 }], open: false },
      { name: 'door4', polygon: [{ x: 416, y: 416 }, { x: 480, y: 416 }, { x: 416, y: 416 }], open: false }
    ],
    switches: [
      { uid: 3, x: 352, y: 640, targets: ['door1', 'door3'], type: 'momentary', pressed: 0 },
      { uid: 4, x: 416, y: 640, targets: ['door3', 'door4'], type: 'momentary', pressed: 0 },
      { uid: 5, x: 480, y: 640, targets: ['door1', 'door2'], type: 'momentary', pressed: 0 },
      { uid: 6, x: 544, y: 640, targets: ['door2', 'door3'], type: 'momentary', pressed: 0 },
      { uid: 7, x: 448, y: 448, targets: ['door4'], type: 'single', pressed: 0 }
    ],
    start: { x: 448, y: 800 },
    end: { x: 448, y: 352 }
  },
  {
    id: 3,
    walls: [
      [
        { x: 448, y: 960 },
        { x: 512, y: 960 },
        { x: 512, y: 864 },
        { x: 512, y: 736 },
        { x: 640, y: 736 },
        { x: 800, y: 736 },
        { x: 800, y: 672 },
        { x: 640, y: 672 },
        { x: 512, y: 672 },
        { x: 512, y: 544 },
        { x: 512, y: 352 },
        { x: 576, y: 352 },
        { x: 640, y: 288 },
        { x: 576, y: 224 },
        { x: 384, y: 224 },
        { x: 320, y: 288 },
        { x: 384, y: 352 },
        { x: 448, y: 352 },
        { x: 448, y: 544 },
        { x: 448, y: 672 },
        { x: 320, y: 672 },
        { x: 192, y: 672 },
        { x: 192, y: 640 },
        { x: 224, y: 608 },
        { x: 352, y: 608 },
        { x: 416, y: 544 },
        { x: 416, y: 448 },
        { x: 352, y: 384 },
        { x: 192, y: 384 },
        { x: 96, y: 480 },
        { x: 96, y: 704 },
        { x: 128, y: 736 },
        { x: 320, y: 736 },
        { x: 448, y: 736 },
        { x: 448, y: 864 },
        { x: 448, y: 960 }
      ]
    ],
    polys: [
      [
        { x: 512, y: 352 },
        { x: 576, y: 352 },
        { x: 640, y: 288 },
        { x: 576, y: 224 },
        { x: 384, y: 224 },
        { x: 320, y: 288 },
        { x: 384, y: 352 },
        { x: 448, y: 352 }
      ],
      [
        { x: 512, y: 672 },
        { x: 512, y: 544 },
        { x: 512, y: 352 },
        { x: 448, y: 352 },
        { x: 448, y: 544 },
        { x: 448, y: 672 }
      ],
      [
        { x: 448, y: 736 },
        { x: 448, y: 864 },
        { x: 448, y: 960 },
        { x: 512, y: 960 },
        { x: 512, y: 864 },
        { x: 512, y: 736 }
      ],
      [{ x: 192, y: 384 }, { x: 96, y: 480 }, { x: 96, y: 704 }, { x: 192, y: 672 }, { x: 192, y: 640 }],
      [{ x: 352, y: 384 }, { x: 192, y: 384 }, { x: 192, y: 640 }, { x: 224, y: 608 }],
      [{ x: 224, y: 608 }, { x: 352, y: 608 }, { x: 416, y: 544 }, { x: 416, y: 448 }, { x: 352, y: 384 }],
      [
        { x: 640, y: 736 },
        { x: 800, y: 736 },
        { x: 800, y: 672 },
        { x: 640, y: 672 },
        { x: 512, y: 672 },
        { x: 448, y: 672 },
        { x: 320, y: 672 },
        { x: 192, y: 672 },
        { x: 96, y: 704 },
        { x: 128, y: 736 },
        { x: 320, y: 736 },
        { x: 448, y: 736 },
        { x: 512, y: 736 }
      ]
    ],
    doors: [
      {
        name: 'door2',
        polygon: [{ x: 448, y: 352 }, { x: 512, y: 352 }, { x: 512, y: 359 }, { x: 448, y: 359 }, { x: 448, y: 352 }],
        open: false
      },
      {
        name: 'door1',
        polygon: [{ x: 448, y: 672 }, { x: 448, y: 736 }, { x: 440, y: 736 }, { x: 440, y: 672 }, { x: 448, y: 672 }],
        open: false
      }
    ],
    switches: [
      { uid: 8, x: 352, y: 512, targets: ['door2'], type: 'momentary', pressed: 0 },
      { uid: 9, x: 769, y: 702, targets: ['door1'], type: 'toggle', pressed: 0 }
    ],
    start: { x: 480, y: 928 },
    end: { x: 480, y: 288 }
  },
  {
    id: 4,
    walls: [[{ x: 416, y: 704 }, { x: 480, y: 704 }, { x: 480, y: 320 }, { x: 416, y: 320 }, { x: 416, y: 704 }]],
    polys: [[{ x: 480, y: 704 }, { x: 480, y: 320 }, { x: 416, y: 320 }, { x: 416, y: 704 }]],
    doors: [
      { name: 'door2', polygon: [{ x: 416, y: 544 }, { x: 480, y: 544 }, { x: 416, y: 544 }], open: false },
      { name: 'door3', polygon: [{ x: 416, y: 480 }, { x: 480, y: 480 }, { x: 416, y: 480 }], open: false },
      { name: 'door4', polygon: [{ x: 416, y: 416 }, { x: 480, y: 416 }, { x: 416, y: 416 }], open: true }
    ],
    switches: [
      { uid: 10, x: 448, y: 448, targets: ['door3', 'door4'], type: 'single', pressed: 0 },
      { uid: 11, x: 448, y: 512, targets: ['door4'], type: 'momentary', pressed: 0 },
      { uid: 12, x: 448, y: 576, targets: ['door2', 'door3'], type: 'momentary', pressed: 0 }
    ],
    start: { x: 448, y: 672 },
    end: { x: 448, y: 384 }
  },
  {
    id: 5,
    walls: [
      [
        { x: 224, y: 160 },
        { x: 224, y: 0 },
        { x: 160, y: 0 },
        { x: 160, y: 160 },
        { x: 96, y: 160 },
        { x: 64, y: 96 },
        { x: 0, y: 96 },
        { x: 0, y: 288 },
        { x: 64, y: 288 },
        { x: 96, y: 224 },
        { x: 160, y: 224 },
        { x: 160, y: 288 },
        { x: 128, y: 288 },
        { x: 160, y: 384 },
        { x: 224, y: 384 },
        { x: 256, y: 288 },
        { x: 224, y: 288 },
        { x: 224, y: 224 },
        { x: 288, y: 224 },
        { x: 320, y: 288 },
        { x: 384, y: 288 },
        { x: 384, y: 96 },
        { x: 320, y: 96 },
        { x: 288, y: 160 },
        { x: 224, y: 160 }
      ]
    ],
    polys: [
      [
        { x: 288, y: 224 },
        { x: 320, y: 288 },
        { x: 384, y: 288 },
        { x: 384, y: 96 },
        { x: 320, y: 96 },
        { x: 288, y: 160 }
      ],
      [
        { x: 160, y: 288 },
        { x: 128, y: 288 },
        { x: 160, y: 384 },
        { x: 224, y: 384 },
        { x: 256, y: 288 },
        { x: 224, y: 288 }
      ],
      [{ x: 160, y: 224 }, { x: 160, y: 288 }, { x: 224, y: 288 }, { x: 224, y: 224 }],
      [{ x: 96, y: 160 }, { x: 64, y: 96 }, { x: 0, y: 96 }, { x: 0, y: 288 }, { x: 64, y: 288 }, { x: 96, y: 224 }],
      [{ x: 224, y: 160 }, { x: 224, y: 0 }, { x: 160, y: 0 }, { x: 160, y: 160 }],
      [
        { x: 160, y: 160 },
        { x: 96, y: 160 },
        { x: 96, y: 224 },
        { x: 160, y: 224 },
        { x: 224, y: 224 },
        { x: 288, y: 224 },
        { x: 288, y: 160 },
        { x: 224, y: 160 }
      ]
    ],
    doors: [
      { name: 'door2', polygon: [{ x: 160, y: 224 }, { x: 224, y: 224 }, { x: 160, y: 224 }], open: false },
      { name: 'door1', polygon: [{ x: 160, y: 160 }, { x: 224, y: 160 }, { x: 160, y: 160 }], open: false },
      { name: 'door3', polygon: [{ x: 160, y: 160 }, { x: 160, y: 224 }, { x: 160, y: 160 }], open: false },
      { name: 'door4', polygon: [{ x: 224, y: 160 }, { x: 224, y: 224 }, { x: 224, y: 160 }], open: true }
    ],
    switches: [
      { uid: 13, x: 352, y: 128, targets: ['door4'], type: 'momentary', pressed: 0 },
      { uid: 14, x: 352, y: 256, targets: ['door4', 'door3'], type: 'momentary', pressed: 0 },
      { uid: 15, x: 32, y: 128, targets: ['door3', 'door2'], type: 'momentary', pressed: 0 },
      { uid: 16, x: 32, y: 256, targets: ['door4', 'door3'], type: 'momentary', pressed: 0 },
      { uid: 17, x: 192, y: 352, targets: ['door2', 'door1'], type: 'momentary', pressed: 0 }
    ],
    start: { x: 192, y: 192 },
    end: { x: 192, y: 32 }
  },
  {
    id: 6,
    walls: [
      [
        { x: 416, y: 960 },
        { x: 480, y: 960 },
        { x: 480, y: 288 },
        { x: 512, y: 288 },
        { x: 576, y: 352 },
        { x: 576, y: 576 },
        { x: 480, y: 672 },
        { x: 480, y: 864 },
        { x: 640, y: 736 },
        { x: 640, y: 192 },
        { x: 480, y: 192 },
        { x: 480, y: 32 },
        { x: 128, y: 32 },
        { x: 128, y: 960 },
        { x: 416, y: 960 },
        { x: 416, y: 864 },
        { x: 256, y: 736 },
        { x: 256, y: 192 },
        { x: 416, y: 192 },
        { x: 256, y: 192 },
        { x: 256, y: 736 },
        { x: 416, y: 864 },
        { x: 416, y: 672 },
        { x: 320, y: 576 },
        { x: 320, y: 352 },
        { x: 384, y: 288 },
        { x: 416, y: 288 },
        { x: 416, y: 960 }
      ],
      [
        { x: 576, y: 352 },
        { x: 512, y: 288 },
        { x: 480, y: 288 },
        { x: 480, y: 672 },
        { x: 576, y: 576 },
        { x: 576, y: 352 }
      ],
      [{ x: 640, y: 192 }, { x: 640, y: 32 }, { x: 480, y: 32 }, { x: 480, y: 192 }, { x: 640, y: 192 }],
      [
        { x: 384, y: 288 },
        { x: 320, y: 352 },
        { x: 320, y: 576 },
        { x: 416, y: 672 },
        { x: 416, y: 288 },
        { x: 384, y: 288 }
      ],
      [{ x: 640, y: 736 }, { x: 480, y: 864 }, { x: 480, y: 960 }, { x: 640, y: 960 }, { x: 640, y: 736 }],
      [{ x: 704, y: 32 }, { x: 640, y: 32 }, { x: 640, y: 960 }, { x: 704, y: 960 }, { x: 704, y: 32 }]
    ],
    polys: [
      [{ x: 256, y: 736 }, { x: 416, y: 864 }, { x: 416, y: 672 }, { x: 320, y: 576 }],
      [{ x: 256, y: 192 }, { x: 256, y: 736 }, { x: 320, y: 576 }, { x: 320, y: 352 }],
      [{ x: 416, y: 192 }, { x: 256, y: 192 }, { x: 320, y: 352 }, { x: 384, y: 288 }],
      [{ x: 416, y: 192 }, { x: 384, y: 288 }, { x: 416, y: 288 }],
      [{ x: 128, y: 960 }, { x: 416, y: 960 }, { x: 416, y: 864 }, { x: 256, y: 736 }],
      [{ x: 128, y: 32 }, { x: 128, y: 960 }, { x: 256, y: 736 }, { x: 256, y: 192 }],
      [{ x: 480, y: 192 }, { x: 480, y: 32 }, { x: 128, y: 32 }, { x: 256, y: 192 }, { x: 416, y: 192 }],
      [
        { x: 480, y: 192 },
        { x: 416, y: 192 },
        { x: 416, y: 288 },
        { x: 416, y: 960 },
        { x: 480, y: 960 },
        { x: 480, y: 288 }
      ],
      [{ x: 640, y: 192 }, { x: 480, y: 192 }, { x: 480, y: 288 }, { x: 512, y: 288 }],
      [{ x: 640, y: 192 }, { x: 512, y: 288 }, { x: 576, y: 352 }],
      [{ x: 640, y: 736 }, { x: 640, y: 192 }, { x: 576, y: 352 }, { x: 576, y: 576 }],
      [{ x: 576, y: 576 }, { x: 480, y: 672 }, { x: 480, y: 864 }, { x: 640, y: 736 }],
      [{ x: 512, y: 288 }, { x: 480, y: 288 }, { x: 480, y: 672 }, { x: 576, y: 576 }, { x: 576, y: 352 }],
      [{ x: 640, y: 32 }, { x: 480, y: 32 }, { x: 480, y: 192 }, { x: 640, y: 192 }],
      [{ x: 320, y: 352 }, { x: 320, y: 576 }, { x: 416, y: 672 }, { x: 416, y: 288 }, { x: 384, y: 288 }],
      [{ x: 640, y: 736 }, { x: 480, y: 864 }, { x: 480, y: 960 }, { x: 640, y: 960 }, { x: 640, y: 736 }],
      [{ x: 704, y: 32 }, { x: 640, y: 32 }, { x: 640, y: 960 }, { x: 704, y: 960 }, { x: 704, y: 32 }]
    ],
    doors: [
      { name: 'door2', polygon: [{ x: 416, y: 416 }, { x: 480, y: 416 }, { x: 416, y: 416 }], open: false },
      { name: 'door1', polygon: [{ x: 416, y: 512 }, { x: 480, y: 512 }, { x: 416, y: 512 }], open: false },
      { name: 'door3', polygon: [{ x: 576, y: 576 }, { x: 640, y: 576 }, { x: 576, y: 576 }], open: false }
    ],
    switches: [
      { uid: 18, x: 448, y: 480, targets: ['door2'], type: 'momentary', pressed: 0 },
      { uid: 19, x: 320, y: 703, targets: ['door3'], type: 'momentary', pressed: 0 },
      { uid: 20, x: 448, y: 576, targets: ['door1'], type: 'momentary', pressed: 0 }
    ],
    start: { x: 448, y: 736 },
    end: { x: 576, y: 703 }
  },
  {
    id: 7,
    walls: [
      [
        { x: 256, y: 128 },
        { x: 96, y: 480 },
        { x: 256, y: 832 },
        { x: 736, y: 832 },
        { x: 896, y: 480 },
        { x: 736, y: 128 },
        { x: 256, y: 128 }
      ],
      [{ x: 338, y: 701 }, { x: 281, y: 797 }, { x: 338, y: 701 }],
      [{ x: 657, y: 699 }, { x: 711, y: 796 }, { x: 657, y: 699 }],
      [
        { x: 448, y: 416 },
        { x: 416, y: 480 },
        { x: 448, y: 544 },
        { x: 544, y: 544 },
        { x: 576, y: 480 },
        { x: 544, y: 416 },
        { x: 576, y: 480 },
        { x: 544, y: 544 },
        { x: 448, y: 544 },
        { x: 416, y: 480 },
        { x: 448, y: 416 }
      ],
      [{ x: 128, y: 480 }, { x: 224, y: 480 }, { x: 128, y: 480 }],
      [{ x: 768, y: 480 }, { x: 864, y: 480 }, { x: 768, y: 480 }],
      [{ x: 654, y: 258 }, { x: 713, y: 163 }, { x: 654, y: 258 }],
      [{ x: 277, y: 163 }, { x: 334, y: 257 }, { x: 277, y: 163 }]
    ],
    polys: [
      [
        { x: 96, y: 480 },
        { x: 256, y: 832 },
        { x: 736, y: 832 },
        { x: 896, y: 480 },
        { x: 736, y: 128 },
        { x: 256, y: 128 }
      ],
      [{ x: 338, y: 701 }, { x: 281, y: 797 }, { x: 338, y: 701 }],
      [{ x: 657, y: 699 }, { x: 711, y: 796 }, { x: 657, y: 699 }],
      [
        { x: 448, y: 416 },
        { x: 416, y: 480 },
        { x: 448, y: 544 },
        { x: 544, y: 544 },
        { x: 576, y: 480 },
        { x: 544, y: 416 },
        { x: 576, y: 480 },
        { x: 544, y: 544 },
        { x: 448, y: 544 },
        { x: 416, y: 480 },
        { x: 448, y: 416 }
      ],
      [{ x: 128, y: 480 }, { x: 224, y: 480 }, { x: 128, y: 480 }],
      [{ x: 768, y: 480 }, { x: 864, y: 480 }, { x: 768, y: 480 }],
      [{ x: 654, y: 258 }, { x: 713, y: 163 }, { x: 654, y: 258 }],
      [{ x: 277, y: 163 }, { x: 334, y: 257 }, { x: 277, y: 163 }]
    ],
    doors: [
      { name: 'l1door', polygon: [{ x: 352, y: 672 }, { x: 640, y: 672 }, { x: 352, y: 672 }], open: false },
      { name: 'l1door_open', polygon: [{ x: 352, y: 672 }, { x: 256, y: 480 }, { x: 352, y: 672 }], open: false },
      { name: 'l1door', polygon: [{ x: 736, y: 480 }, { x: 640, y: 672 }, { x: 736, y: 480 }], open: false },
      { name: 'l1door', polygon: [{ x: 736, y: 480 }, { x: 640, y: 288 }, { x: 736, y: 480 }], open: false },
      { name: 'l1door', polygon: [{ x: 352, y: 288 }, { x: 640, y: 288 }, { x: 352, y: 288 }], open: false },
      { name: 'l1door', polygon: [{ x: 352, y: 288 }, { x: 256, y: 480 }, { x: 352, y: 288 }], open: false },
      { name: 'l2door_open', polygon: [{ x: 416, y: 352 }, { x: 576, y: 352 }, { x: 416, y: 352 }], open: false },
      { name: 'l2door', polygon: [{ x: 640, y: 480 }, { x: 576, y: 352 }, { x: 640, y: 480 }], open: false },
      { name: 'l2door', polygon: [{ x: 640, y: 480 }, { x: 576, y: 608 }, { x: 640, y: 480 }], open: false },
      { name: 'l2door', polygon: [{ x: 416, y: 608 }, { x: 576, y: 608 }, { x: 416, y: 608 }], open: false },
      { name: 'l2door', polygon: [{ x: 416, y: 608 }, { x: 352, y: 480 }, { x: 416, y: 608 }], open: false },
      { name: 'l2door', polygon: [{ x: 416, y: 352 }, { x: 352, y: 480 }, { x: 416, y: 352 }], open: false }
    ],
    switches: [
      { uid: 21, x: 494.074, y: 639.013, targets: ['l2door_open'], type: 'momentary', pressed: 0 },
      { uid: 22, x: 495.676, y: 254.644, targets: ['l1door_open'], type: 'momentary', pressed: 0 }
    ],
    start: { x: 496, y: 720 },
    end: { x: 496, y: 478 },
    last: 1
  }
]

// src/player.js
function Player(level) {
  this.position = level.getStart()
  this.movementVector = new Vec2(0, 0) //stores last movement vector
  this.drawMovementVector = new Vec2(0, -1)

  this.forceMove = v => {
    this.movementVector = v
    this.position = this.position.add(v)

    this.drawMovementVector = this.movementVector.mul(-1) //reverse so we draw correctly
  }

  this.move = buttons => {
    const movement = new Vec2(0, 0)

    if (buttons.up) {
      movement.y -= settings_playerSpeed
    }
    if (buttons.down) {
      movement.y += settings_playerSpeed
    }
    if (buttons.left) {
      movement.x -= settings_playerSpeed
    }
    if (buttons.right) {
      movement.x += settings_playerSpeed
    }
    if (movement.x || movement.y) {
      this.drawMovementVector = movement
    }

    this.movementVector = level.interact(this.position, settings_playerRadius, movement)
    this.position = this.position.add(this.movementVector)
    if (this.movementVector.x || this.movementVector.y) {
      Sounds.move()
    }

    return this.movementVector
  }
}

// src/ghost.js
const defaultMovementVector = new Vec2(0, -1)

function Ghost(history, level) {
  this.position = level.getStart()
  //stores the last movementVector
  this.movementVector = defaultMovementVector
  this._a = undefined
  this.history = history // Game Exam: audit recorded displacements.

  this.tick = currentTick => {
    if (currentTick > history.length) {
      return
    }
    if (currentTick === history.length) {
      level.ghostRemoved(this.position, settings_playerRadius)
      this.dead = true
      return
    }

    const movementVector = history[currentTick]
    level.interact(this.position, settings_playerRadius, movementVector)
    this.position = this.position.add(movementVector) //always apply the vector, cause we're a ghost
    this.movementVector = currentTick === 0 ? defaultMovementVector : movementVector
  }

  this.reset = () => {
    this.position = level.getStart()
    this.dead = false
  }
}

// src/game.js
const STATE_TITLE = 0
const STATE_FADEIN = 1
const STATE_PLAY = 2
const STATE_DEAD = 3
const STATE_FADEOUT = 4
const STATE_COMPLETE = 5

function Game(levels) {
  let level
  let player
  let ghosts = []
  let currentTick = 0
  let history = []
  let currentLevel = 0
  let fadeTimer = 0
  let state = STATE_TITLE

  const elementL = document.getElementById('L')

  let levelNameShowed = -1

  function showLevelName() {
    elementL.innerText = level.last ? 'THE MEMORY CORE' : `Level ${currentLevel}`
    elementL.className = 'a'
    setTimeout(() => {
      elementL.className = ''
    }, 2000)
  }

  let buttons = {}

  const reset = () => {
    for (const g of ghosts) {
      g.reset()
    }
    ghosts.push(new Ghost(history, level))
    if (ghosts.length > settings_maxGhosts) {
      ghosts.shift()
    }
    currentTick = 0
    history = []

    //reset level and player
    level.reset()
    player = new Player(level)
    state = STATE_FADEIN
    Draw.scale = 1.5
  }

  const die = () => {
    Sounds.death()
    state = STATE_DEAD
  }

  this.draw = (accumulator, frameTime, timeDelta) => {
    Draw.accumulator = accumulator
    switch (state) {
      case STATE_TITLE:
        Draw.titleScreen()
        break
      case STATE_FADEIN:
      case STATE_FADEOUT:
      case STATE_DEAD:
      case STATE_PLAY:
        Draw.setCamera(player.position, player.movementVector)
        Draw.bg()
        Draw.level(level.getLevel(), frameTime, timeDelta, state)
        Draw.player(player)
        if (state === STATE_PLAY) {
          for (const g of ghosts) {
            Draw.ghost(g)
          }
        }
        Draw.timer(currentTick / settings_tps)
        break
      case STATE_COMPLETE:
        Draw.endScreen()
        break
    }
  }

  this.tick = () => {
    if (state === STATE_FADEIN && levelNameShowed !== currentLevel) {
      levelNameShowed = currentLevel
      showLevelName()
    }

    if (state === STATE_FADEIN || state === STATE_FADEOUT) {
      if (fadeTimer > 0) {
        fadeTimer -= 1 / settings_tps
      }
    }

    if (state === STATE_DEAD) {
      let mv = new Vec2(0, 0)
      while (mv.len() < 40 && currentTick > 0) {
        --currentTick
        mv = mv.sub(history[currentTick])
      }
      Draw.scale /= 0.95
      player.forceMove(mv)
      if (currentTick === 0) {
        reset()
      }
      return
    }

    if (state === STATE_PLAY) {
      if (level.completed) {
        state = STATE_FADEOUT
        player.movementVector = new Vec2(0, 0) //stops flickering while fading out
        fadeTimer = 1.0
        Sounds.win()
        return
      }
      if (currentTick === settings_timeToDie * settings_tps) {
        die()
        return
      }
      history[currentTick] = player.move(buttons)
      for (const g of ghosts) {
        g.tick(currentTick)
      }
      ++currentTick
    }

    if (state === STATE_FADEOUT && fadeTimer <= 0) {
      if (level.last) {
        document.body.className = 'started won'
      } else {
        this.loadLevel(currentLevel + 1)
        state = STATE_FADEIN
        fadeTimer = 1.0
      }
    }
  }

  this.buttonDown = key => {
    if (state === STATE_TITLE) {
      document.body.className = 'started'
      state = STATE_FADEIN
      fadeTimer = 1.0
      return
    }
    if (state === STATE_FADEIN && fadeTimer <= 0) {
      state = STATE_PLAY
    }
    buttons[key] = true
    if (key === 'back') {
      die()
    }
  }

  this.buttonUp = key => {
    if (key === undefined) {
      buttons = {}
    }
    buttons[key] = false
  }

  this.loadLevel = index => {
    currentLevel = index
    if (index >= levels.length) {
      state = STATE_COMPLETE
    }
    level = new Level(levels[index])
    history = []
    player = new Player(level)
    ghosts = []
    currentTick = 0
    Draw.resetCamera()
  }

  // Game Exam: read-only access for the headless driver.
  this.inspect = () => ({level, player, ghosts, currentTick, history, state})
  this.loadLevel(currentLevel)
}

export {Game, levels, STATE_PLAY, STATE_DEAD, settings_tps, settings_timeToDie}
