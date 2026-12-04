"""A sword held is drawn above the ground, its tip too (#639, the owner: the sword sits a little under the sprite, its tip
hidden, going into the ground). It is held at the hip, the blade down and out (hold_art.js LOW): no px of it is on or
under the ground line, in any facing, standing, walking or running."""

import pytest

pytestmark = pytest.mark.e2e

# you drawn at zoom 3 as the game draws you (characters.js drawEntity, on a canvas of your own: test_e2e_held_rim.py),
# facing [fx, fy], standing (`walk` null) or at frame f of the walk's (the run's) 8, with empty hands and with a sword:
# [the sword's lowest px row, your feet's (the body's lowest solid px; the pale mark under you is not solid), its px count]
LOW = """([fx, fy, walk, run, f]) => { const z = 3, p = ents.get('agent' + myId); p.fx = fx; p.fy = fy; p.look = null; p.swing = null;
  Target.aim = null; p.aimT = 0; p.lookD = null; p.lookT = -1e9; p.turnT = -1e9; p.tx = p.x; p.ty = p.y;
  const ms = run ? 60 : 85, now = walk ? ms * (8 * 9000 + f) + 1 : 140 * (8 * 9000 - (p.e.id * 3) % 8) + 1;
  const T = 16 * z, w = Math.round(64 * z), h = Math.round(96 * z), base = h - 24 * z;
  const sx = (x) => w / 2 - T / 2 + (x - p.x) * T, sy = Object.assign((y) => base + (y - p.y) * T, {up: (y) => base + (y - p.y) * T, apart: true});
  const shot = (sel) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
    const keep = ctx, kz = zoom, ks = selected, kw = p.walking, kr = p.running, km = p.moved; ctx = g; zoom = z; selected = sel; myAction = null;
    p.walking = !!walk; p.running = !!run; p.moved = walk ? now : -1e9;
    try { drawEntity(p, sx, sy, T, now / 1000, now); } finally { ctx = keep; zoom = kz; selected = ks; p.walking = kw; p.running = kr; p.moved = km; }
    return g.getImageData(0, 0, w, h).data; };
  const a = shot(null), b = shot('wood_sword'); let feet = -1, low = -1, n = 0;
  for (let i = 0; i < a.length; i += 4) {
    const y = Math.floor(i / 4 / w);
    if (a[i + 3] > 200) feet = Math.max(feet, y);
    if (b[i + 3] > 128 && Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) + Math.abs(a[i + 3] - b[i + 3]) > 30) { low = Math.max(low, y); n++; }
  }
  return [Math.floor(low / z), Math.floor(feet / z), n]; }"""

FACING = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}


@pytest.mark.parametrize("facing", list(FACING))
def test_a_sword_held_is_drawn_above_the_ground_in_every_facing(game, facing):
    """Facing `facing`, standing and at each of the walk's and the run's 8 frames: the sword is drawn (px of it), and
    its lowest px (the tip, the blade pointing down and out) is above the ground line: your feet's lowest px standing
    (in the run's leap they are off the ground, higher)."""
    game.hold_item("wood_sword")
    fx, fy = FACING[facing]
    poses = [("standing", None, False, 0)] + [(f"{'run' if r else 'walk'} {f}", True, r, f) for r in (False, True) for f in range(8)]
    seen = {name: game.js(LOW, [fx, fy, walk, run, f]) for name, walk, run, f in poses}
    shown = {name: v for name, v in seen.items() if v[2] > 10}
    ground = seen["standing"][1]                          # (where you stand: the run's leap lifts your feet off it, not the ground)
    below = {name: v for name, v in shown.items() if v[0] >= ground}
    assert len(shown) == len(poses), f"facing {facing}: the sword not drawn in {sorted(set(seen) - set(shown))}; [lowest, feet, px]: {seen}"
    assert not below, f"facing {facing}: the sword's tip not above the ground (row {ground}, your feet standing; art px rows [lowest, feet, px]): {below}; all: {seen}"
