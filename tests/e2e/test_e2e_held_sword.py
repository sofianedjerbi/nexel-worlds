"""A sword held is drawn above the ground, its tip too, in one hand (#639, the owner: the sword sits a little under the
sprite, its tip hidden, going into the ground; then, of a pose tried: "I can see the hand in double"). It is held at the
hip, the blade almost level (hold_art.js LOW): no px of the blade is on or under the ground line, and the body's own paws
at the hip do not show beside the hand on the hilt (held.js cover), in any facing, standing, walking, running or in a cut."""

import pytest

pytestmark = pytest.mark.e2e

# you drawn at zoom 3 as the game draws you (characters.js drawEntity, on a canvas of your own: test_e2e_held_rim.py),
# facing [fx, fy], at frame f of `pose` (stand, walk, run, or the sword's cut: swing), with empty hands and with a sword.
# -> [the blade's lowest row (its px not in the body's colours), the ground (your feet's lowest solid row, standing),
#     the paw-coloured hands at the hip with the sword in hand (one each: [x,y] of its first px), the sword's px count]; art px
LOW = """([fx, fy, pose, f]) => { const z = 3, p = ents.get('agent' + myId); p.fx = fx; p.fy = fy; p.look = null; p.swing = null;
  Target.aim = null; p.aimT = 0; p.lookD = null; p.lookT = -1e9; p.turnT = -1e9; p.tx = p.x; p.ty = p.y;
  const idle = 140 * (8 * 9000 - (p.e.id * 3) % 8) + 1, base = 140 * 8 * 9000, ms = {walk: 85, run: 60, swing: 50}[pose];
  const now = pose === 'stand' ? idle + 140 * f : base + ms * f + 1, moving = pose === 'walk' || pose === 'run';
  const T = 16 * z, w = Math.round(64 * z), h = Math.round(96 * z), base0 = h - 24 * z;
  const sx = (x) => w / 2 - T / 2 + (x - p.x) * T, sy = Object.assign((y) => base0 + (y - p.y) * T, {up: (y) => base0 + (y - p.y) * T, apart: true});
  const S = wornReady(agentTint(me), p.e.worn, p.e.race, p.e.bot), H = SwingArt.handOf(S).map((c) => c.join(','));
  const shot = (sel, n, walking, cut) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
    const keep = ctx, kz = zoom, ks = selected, kw = p.walking, kr = p.running, km = p.moved; ctx = g; zoom = z; selected = sel;
    myAction = cut ? {tool: 'attack', with: 'wood_sword', t0: base, at: [p.x + fx, p.y + fy]} : null;
    p.walking = walking; p.running = pose === 'run'; p.moved = walking ? n : -1e9;
    try { drawEntity(p, sx, sy, T, n / 1000, n); } finally { ctx = keep; zoom = kz; selected = ks; p.walking = kw; p.running = kr; p.moved = km; myAction = null; }
    return g.getImageData(0, 0, w, h).data; };
  const lowest = (d) => { let m = -1; for (let i = 3; i < d.length; i += 4) if (d[i] > 200) m = Math.max(m, Math.floor(i / 4 / w)); return m; };
  const ground = Math.floor(lowest(shot(null, idle, false, false)) / z);
  const a = shot(null, now, moving, false), b = shot('wood_sword', now, moving, pose === 'swing'), body = new Set();
  for (let i = 0; i < a.length; i += 4) if (a[i + 3] > 128) body.add(a[i] + ',' + a[i + 1] + ',' + a[i + 2]);
  const feet = Math.floor(lowest(a) / z), rgb = (d, i) => d[i] + ',' + d[i + 1] + ',' + d[i + 2], paws = new Set();
  let blade = -1, n = 0;
  for (let i = 0; i < a.length; i += 4) { const x = Math.floor((i / 4) % w / z), y = Math.floor(i / 4 / w / z);
    const diff = Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) + Math.abs(a[i + 3] - b[i + 3]) > 30;
    if (b[i + 3] > 128 && diff) { n++; if (!body.has(rgb(b, i))) blade = Math.max(blade, y); }
    if (b[i + 3] > 128 && rgb(b, i) === H[1] && y >= feet - 7 && y <= feet - 1) paws.add(x + ',' + y); }
  // the hand on the hilt is in the paw's colour too: the paw px, joined (8 ways) into hands
  const hands = []; for (const k of [...paws].sort()) { const [x, y] = k.split(',').map(Number); if (!paws.has(k)) continue;
    hands.push(k); const q = [k]; paws.delete(k);
    while (q.length) { const [u, v] = q.pop().split(',').map(Number); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) { const m = (u + dx) + ',' + (v + dy); if (paws.delete(m)) q.push(m); } } }
  return [blade, ground, hands, n]; }"""

FACING = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}
POSES = [("stand", f) for f in range(8)] + [(m, f) for m in ("walk", "run", "swing") for f in range(8)]


@pytest.mark.parametrize("facing", list(FACING))
def test_a_sword_held_is_drawn_above_the_ground_in_one_hand_in_every_facing(game, facing):
    """Facing `facing`, at each of the 8 frames of standing, the walk, the run and the sword's cut: the sword is drawn (px
    of it); held (not in the cut, which swings it down at what you hit), the blade's lowest px is above the ground line,
    your feet's lowest px standing (in the run's leap they are off it); and the paw-coloured px at the hip are one hand
    (the one on the hilt), not two: the body's own paws do not show beside it."""
    game.hold_item("wood_sword")
    game.until("!!wornReady(agentTint(me), ents.get('agent' + myId).e.worn, ents.get('agent' + myId).e.race, ents.get('agent' + myId).e.bot)")
    fx, fy = FACING[facing]
    seen = {f"{pose} {f}": game.js(LOW, [fx, fy, pose, f]) for pose, f in POSES}
    unseen = [k for k, v in seen.items() if v[3] <= 10]
    below = {k: v[:2] for k, v in seen.items() if not k.startswith("swing") and v[0] >= v[1]}
    two = {k: v[2] for k, v in seen.items() if len(v[2]) > 1}
    assert not unseen, f"facing {facing}: the sword not drawn in {unseen}; [blade, ground, paws, px]: {seen}"
    assert not below, f"facing {facing}: the blade not above the ground (art px rows [blade, ground]): {below}; all: {seen}"
    assert not two, f"facing {facing}: a second hand beside the one on the hilt (art px [x, y] of each hand): {two}"
