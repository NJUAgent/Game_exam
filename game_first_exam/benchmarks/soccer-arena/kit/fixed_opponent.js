// Game Exam fixed opponent. Uses the public Brain API and the engine's team AI.
const GOAL_X = 52.5;

function shoot(view, player, distance) {
  const keeper = view.opp[0];
  const close = distance < 14;
  return {
    [player.id]: {
      type: 'shoot',
      aimZ: keeper.z > player.z * 0.10 ? -2.8 : 2.8,
      power: close ? 0.62 : 0.82,
      style: close ? 'placed' : 'driven',
    },
  };
}

function decide(view) {
  if (view.phase !== 'play') {
    const setPiece = view.setPiece;
    if (setPiece?.mine && setPiece.type === 'freekick' &&
        !setPiece.indirect && setPiece.takerId != null) {
      const taker = view.me[setPiece.takerId];
      if (Math.hypot(GOAL_X - taker.x, taker.z) < 25) {
        return { [taker.id]: {
          type: 'shoot', aimZ: view.opp[0].z > 0 ? -2.8 : 2.8, power: 0.78, style: 'placed',
        } };
      }
    }
    return {};
  }

  const ball = view.ball;
  if (ball.owner != null) {
    const carrier = view.me[ball.owner];
    if (carrier.role === 'GK' || carrier.state !== 'free') return {};
    const dx = Math.max(0.3, GOAL_X - carrier.x);
    const distance = Math.hypot(dx, carrier.z);
    if (distance >= 36) return {};
    const angle = Math.abs(Math.atan2(3.66 - carrier.z, dx) - Math.atan2(-3.66 - carrier.z, dx));
    const quality = 0.5 * angle * Math.exp(-distance / 18);
    let defenderDistance = Infinity;
    for (const opponent of view.opp) {
      if (opponent.active && opponent.role !== 'GK') {
        defenderDistance = Math.min(defenderDistance, Math.hypot(opponent.x - carrier.x, opponent.z - carrier.z));
      }
    }
    const threshold = defenderDistance < 3 ? 0.035 : distance < 13 ? 0.085 : 0.16;
    if (quality >= threshold) return shoot(view, carrier, distance);
    return {};
  }

  if (ball.oppOwner != null || ball.x <= 40 || Math.abs(ball.z) >= 14 || ball.y > 0.9) return {};
  let nearest = null;
  let best = 4;
  for (const player of view.me) {
    if (!player.active || player.role === 'GK' || player.state !== 'free') continue;
    const distance = (player.x - ball.x) ** 2 + (player.z - ball.z) ** 2;
    if (distance < best) {
      best = distance;
      nearest = player;
    }
  }
  if (!nearest) return {};
  return { [nearest.id]: { type: 'shoot', aimZ: view.opp[0].z > 0 ? -2.8 : 2.8, power: 0.72 } };
}
