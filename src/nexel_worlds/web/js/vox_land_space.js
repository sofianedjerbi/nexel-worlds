// VOX: YOUR SPACE and THE CUT for one land asked of vox_style_land.js (steps): where you can walk, drop to and came down from (the flood),
// the x-ray window's boxes over it and the hollows beside it. Split out of VoxStyleLand's create (#154):
// the same code, given what it reads of that land (K: host, real: a column as it is, topOf, inBox and at: the land's box and a tile's place
// in it, cx, cy, r: its middle and reach, L: your level, pt: the window's settings (null: none), D, NO, BIG, DIR: the box's side and its marks, solidC: is a column's cell solid).
//   VoxLandSpace(K) -> {hollow, hop, floorOf, inTo, mouth, upsOf: the game's own walk over that land; flood(): your space into the
//     reach arrays; boxes() -> win: the window's boxes; reachA, clsA, reached, win, sky0}
// The game's own walk over that land (VoxLandSpace's host, real, topOf, solidC): a hollow, a hop, a step's floor,
// a way in, a mouth, the floors over
const VoxLandWalk = ({host, real, topOf, solidC}) => {
  // HOLLOW: a top under the open sky at f with land over it (f + 1) within 12 tiles NORTH of it (land south hides it: host.sunk), or both east and west: a trench, a pit, a gorge's floor, a strip under a cliff.
  // (north alone, not north and south both: a strip's ends past the plateau south of it, its corners leaning over them, open too)
  // Only such a tile, land hiding it, carries your space on and is a box of the window (the near ones aside). (Not any tile land hides: at a mountain's north foot every meadow tile behind the
  // mountain would be "your space", 24 tiles each way: the mountain cut away over half the screen, "the whole world disappears, the camera behind the mountain x-raying everything")
  const hollow = (x, y, f) => { const s = [[0, -1], [0, 1], [-1, 0], [1, 0]].map(([dx, dy]) => { for (let j = 1; j <= 12; j++) if (topOf(x + dx * j, y + dy * j) > f) return 1; return 0; }); return s[0] || (s[2] && s[3]); };
  const hop = (x0, y0, x1, y1, h) => { const a = real(x0, y0), b = real(x1, y1); return !!a && !!b && solidC(a, h) && !solidC(a, h + 1) && !solidC(a, h + 2) && solidC(b, h + 1) && !solidC(b, h + 2); };   // (the game's own rule: from a floor at h a jump up one level, room over it and over your head)
  // where a step from (x0, y0) at f0 onto (x, y) lands, by the game's own walk: level, up one (hop), or down any drop with nothing in the way -> the floor's level (as a drop of two or more: + .5: no way back up), or null: a wall
  // (not any floor within two levels: a stair's treads two levels over a dead end would be "your space", lit and lipped as the next step)
  const floorOf = (x0, y0, x, y, f0) => { const c = real(x, y); if (!c || !c.length) return null; if (host.water && host.water(x, y) && host.waterTop) { const w = host.waterTop(x, y); if (w >= c[c.length - 1]) return Math.abs(w - f0) <= 1 ? w : null; }
    if (solidC(c, f0 + 1)) return hop(x0, y0, x, y, f0) || (host.water && host.water(x0, y0) && !solidC(c, f0 + 2)) ? f0 + 1 : null; for (let dz = 0; dz <= 8; dz++) if (solidC(c, f0 - dz)) return f0 - dz + (dz > 1 ? .5 : 0); return null; };
  // A MOUTH: from the open floor f on (ox, oy) a step by the game's own walk into (mx, my) lands under land (a roof over your head), and on from there, straight in, under land again:
  // a way in. A wall (no step in), a ledge of one tile over the ground (no way on from under it), water: none
  const inTo = (x0, y0, x, y, f) => { if (host.water && host.water(x, y)) return null; const g = floorOf(x0, y0, x, y, f); return g !== null && g % 1 === 0 && topOf(x, y) > g + 1 ? g : null; };
  const mouth = (ox, oy, f, mx, my) => { if (host.water && host.water(ox, oy)) return false; const g = inTo(ox, oy, mx, my, f); return g !== null && inTo(mx, my, 2 * mx - ox, 2 * my - oy, g) !== null; };
  // from a floor at f0 on (x0, y0): the floors of (x, y) over it (up to 8 levels) from which a step lands on f0: the way you came down by
  const upsOf = (x0, y0, x, y, f0) => { const c = real(x, y), l = []; if (c) for (let j = 0; j < c.length; j += 2) { const f = c[j]; if (f > f0 && f <= f0 + 8) { const g = floorOf(x, y, x0, y0, f); if (g !== null && Math.floor(g) === f0) l.push(f); } } return l; };
  return {hollow, hop, floorOf, inTo, mouth, upsOf};
};
// Your space into the reach arrays (flood) and the window's boxes over it (boxes), and whether you stand under the open sky (sky0)
const VoxLandReach = ({host, real, topOf, inBox, at, cx, cy, r, pt, D, NO, DIR, solidC,
                       sx, sy, sL, reachA, farA, clsA, walkA, walkC, lowA, reached, win, floorOf, hollow, upsOf}) => {
  let sky0 = false;
  const SIGHT = 7;   // (tiles from yours a box of your space is made: the circle's reach on the screen is three, the north-south slant of the eye makes a tile of ground fewer rows than that: ground seen through the circle is at most this far)
  function joined(L0) {
  // (THE FLOORS JOINED TO YOU BY THE WALK, within the reach: where you can walk to and back, from your floor, a step up or down included. Not your space (it is the air you see: spaceAt, the boxes): only their LIGHT, a cave
  // joined to yours is lit as yours whether or not a line of air shows it to you; a cave not joined to you stays cold. From the open sky the land over a floor stops the walk past two tiles: its caves are not entered)
  { walkA[at(sx, sy)] = L0; walkC[at(sx, sy)] = 1; const wlim = pt.reach ?? Infinity, nodes = [[sx, sy, L0, 0]], gone = new Set([at(sx, sy) * 2048 + L0 + 1024]);
    for (const pass of [1, 2]) { let fr = nodes.slice();   // (1 where you can walk, there and back; 2 from there where you can only drop to and on from there: the light of the drops is dimmer)
      for (let d = 1; d <= wlim && fr.length; d++) { const nx = [];   // (the walk's own reach, not the sight's: as far as the land made goes, and stops five steps out under the open sky (o: the steps since the last floor under land: on a meadow it ran over the whole surface, 8 ms of a frame, for nothing: only what is under land is looked into)
        for (const [x, y, f0, o] of fr) { if (o > 4) continue; for (const [ox, oy] of DIR) { const X = x + ox, Y = y + oy, i = at(X, Y); if (i < 0) continue; const g = floorOf(x, y, X, Y, f0); if (g === null || (pass < 2 && g % 1)) continue;
          const f = Math.floor(g), k = i * 2048 + f + 1024; if (gone.has(k) || (sky0 && topOf(X, Y) > f && Math.abs(X - sx) + Math.abs(Y - sy) > 2)) continue; gone.add(k); const q = [X, Y, f, topOf(X, Y) <= f && !(host.sunk && hollow(X, Y, f) && host.sunk(X, Y, f)) ? o + 1 : 0]; nx.push(q); nodes.push(q); if (walkA[i] === NO) { walkA[i] = f; walkC[i] = pass; } } }
        fr = nx; } } }
  }
  function flood() {
    // YOUR SPACE (#716, the circle of sight): the air your character can SEE, not the air it could walk to: a tile within SIGHT with a straight line of air to you at your level, a step up or down on the way included (the game's own
    // floorOf, tile to tile along the line), of ONE kind, the kind you stand in: with a block over your head only the covered air, under the open sky only the open air (the room's floor is not seen from behind the house, the meadow
    // is not seen through the room's back door). It does not turn corners: behind a house the room is not in it unless a door is in your line, out of a tunnel the meadow behind the hill is not. A tile has the floor its line comes to.
    if (!pt) return;
    let L0 = sL; const c0 = real(sx, sy); if (c0 && !(host.water && host.water(sx, sy))) for (let n = 0; n < 8 && !solidC(c0, L0); n++) L0--;   // (in the air, a jump, a fall: your space is the floor's under you. From a level in mid air the flood found another space for the frames of a fall: the picture flashed)
    const body = pt.body && pt.body.length ? pt.body : [[sx, sy]];   // (the tiles your body is on: a block over ANY part of you is a block over you)
    sky0 = topOf(sx, sy) <= L0 && body.every(([x, y]) => topOf(x, y) <= L0); const i0 = at(sx, sy); reachA[i0] = L0; clsA[i0] = 1; reached.push(i0);
    const lim = Math.min(SIGHT, pt.reach ?? SIGHT), seen = [];
    const half = (v) => Math.sign(v) * Math.round(Math.abs(v));   // (a half tile off the line is rounded away from your middle, on both sides alike: Math.round took -.5 to 0 and .5 to 1, a place was open on its west and shut on its east)
    for (let dy = -lim; dy <= lim; dy++) for (let dx = -lim; dx <= lim; dx++) {
      if ((!dx && !dy) || dx * dx + dy * dy > lim * lim) continue;
      const X = sx + dx, Y = sy + dy, i = at(X, Y); if (i < 0) continue;
      const n = Math.max(Math.abs(dx), Math.abs(dy)); let px = sx, py = sy, f = L0, ok = true;
      for (let k = 1; k <= n && ok; k++) { const x = sx + half(dx * k / n), y = sy + half(dy * k / n); if (x === px && y === py) continue; const g = floorOf(px, py, x, y, f); if (g === null) ok = false; else { f = Math.floor(g); px = x; py = y; } }
      if (ok) seen.push([i, f, topOf(X, Y) <= f, Math.abs(dx) + Math.abs(dy) > 2 ? 1 : 0, dy, X, Y]);
    }
    // (the kind you stand in: OUTDOORS when the sky is over you and most of the air you see is under the sky, else under cover: a lit tile in a cave is a hole in its roof, the cave stays round you. Your own tile is always in.)
    const nSky = seen.filter((t) => t[2]).length; sky0 = sky0 && nSky * 2 > seen.length;
    // (the one open air a cave's space keeps: a hole in its roof. The patch of joined open air at that floor (the game's own walk, tile to tile, a step up or down included) that land you cannot step onto closes on every side is the cave's, whatever its width: the end of a
    // shaft, a pit in the ceiling. A patch that goes on past the reach is outdoors, and stays the outside's light: the notch of a cutting a tunnel's mouth comes out into, the meadow behind it)
    const SPAN = lim + 1, holes = new Map();
    // (a null of floorOf is a wall only when land lies higher than a step: a drop past the walk's reach, water far from you, is open air)
    const wallAt = (x, y, h) => { const c = real(x, y); if (!c.length) return true; if (host.water && host.water(x, y) && host.waterTop && host.waterTop(x, y) >= c[c.length - 1]) return false; return solidC(c, h + 1); };
    const hole = (X, Y, f) => {
      const k = (X * 4099 + Y) * 64 + f, got = holes.get(k); if (got !== undefined) return got;
      const seenAt = new Map([[X * 4099 + Y, f]]), todo = [[X, Y, f]];
      while (todo.length) { const [x, y, h] = todo.pop();
        if (Math.max(Math.abs(x - sx), Math.abs(y - sy)) > SPAN) { holes.set(k, false); return false; }
        for (const [ox, oy] of DIR) { const nx = x + ox, ny = y + oy, nk = nx * 4099 + ny; if (seenAt.has(nk)) continue;
          if (!real(nx, ny)) { holes.set(k, false); return false; }
          const g = floorOf(x, y, nx, ny, h);
          if (g === null) { if (wallAt(nx, ny, h)) continue; holes.set(k, false); return false; }   // (land higher than a step closes the patch; a drop or water is air: outdoors)
          if (topOf(nx, ny) > Math.floor(g)) continue;                      // (a step onto covered air: your cave's own space, the patch ends there)
          seenAt.set(nk, Math.floor(g)); todo.push([nx, ny, Math.floor(g)]); } }
      for (const [tk, tf] of seenAt) holes.set(tk * 64 + tf, true);   // (every tile of a closed patch: what it reaches is inside the same patch, closed too)
      return true;
    };
    for (const [i, f, open, far, dy, X, Y] of seen) if ((open === sky0 || (open && !sky0 && hole(X, Y, f))) && !(sky0 && dy > 0 && f > L0)) {   // (under the open sky, ground a step higher than you and nearer the eye than you is a block in front of your space, not a floor of it: the circle takes it away like any other block)
      reachA[i] = f; clsA[i] = 1; farA[i] = far; reached.push(i); }
    for (const [x, y] of body) { const i = at(x, y); if (i >= 0 && !reached.includes(i)) { reachA[i] = L0; clsA[i] = 1; farA[i] = 0; reached.push(i); } }   // (every tile your body is on is in your space)
    joined(L0);
  }
  function boxes() {
    // THE BOXES OF YOUR SPACE, one rule for every place (#716, the circle of sight): each floor of your space within SIGHT tiles of you: under the land from the floor (the lower of two near each other) up to its ceiling, six levels at most; under the open sky
    // a body and its head room, two levels. The painter's mask finds the land that stands between the eye and them; the circle round your body takes that land away (vox_style.js circleOf). Not the passage past a wall, the treads you cannot reach:
    // what is not joined to you at your level is not your space, and the rock past the cave's walls stays
    const lit = [];   // (the tiles open to the sky, in a cave: their box is made after the covered ones')
    for (const i of reached) { const x = cx - r + i % D, y = cy - r + (i / D | 0), f = reachA[i], tp = topOf(x, y), c = real(x, y);
      if (tp > f) { let z = f; while (z < f + 40 && z + 1 < tp && !solidC(c, z + 1)) z++; win.push([x, y, f, Math.max(z, f + 1)]); }
      else if (!sky0) lit.push([x, y, f]);
      else win.push([x, y, f, f + 40, 1]); }
    // (under cover your own lit tile's air stops at the ceiling of the cave round it, what its covered neighbours' boxes reach: its sky is not a column over you)
    for (const [x, y, f] of lit) { const his = DIR.map(([dx, dy]) => win.find((q) => q[0] === x + dx && q[1] === y + dy && !q[4])).filter(Boolean).map((q) => q[3]); win.push([x, y, f, Math.max(f + 1, his.length ? Math.min(...his) : f + 2)]); }
    win.kind = sky0 ? 1 : 2; return win;
  }
  return {flood, boxes, get sky0() { return sky0; }};
};
const VoxLandSpace = ({host, real, topOf, inBox, at, cx, cy, r, L, pt, D, NO, BIG, DIR, solidC}) => {
  // (pt.at: the cell the space is looked for from when it is not the land's middle: build mode's cursor, hd.js #466; out of the land made, the middle)
  const [sx, sy, sL] = pt && pt.at && at(pt.at[0], pt.at[1]) >= 0 ? pt.at : [cx, cy, L];
  const reachA = new Int16Array(D * D).fill(NO), farA = new Uint8Array(D * D), clsA = new Uint8Array(D * D), walkA = new Int16Array(D * D).fill(NO), walkC = new Uint8Array(D * D), lowA = new Int16Array(D * D).fill(BIG), reached = [], win = [];
  const {hollow, hop, floorOf, inTo, mouth, upsOf} = VoxLandWalk({host, real, topOf, solidC});
  const R = VoxLandReach({host, real, topOf, inBox, at, cx, cy, r, pt, D, NO, DIR, solidC,
                          sx, sy, sL, reachA, farA, clsA, walkA, walkC, lowA, reached, win, floorOf, hollow, upsOf}), {flood, boxes} = R;
  return {hollow, hop, floorOf, inTo, mouth, upsOf, flood, boxes, reachA, clsA, walkA, walkC, reached, win, get sky0() { return R.sky0; }};
};
