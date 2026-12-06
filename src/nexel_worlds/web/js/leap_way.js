// LEAP's ground: where a jump may go from and over (leap.js Leap: the jump itself). Nothing here holds state.

// Where you may jump from, the step ahead, a ledge to go off
const LeapWay = (() => {
  const G = () => JUMP.g, V0 = () => Math.sqrt(2 * G() * JUMP.top);   // levels/s2; levels/s up as you leave the ground
  const tileOf = (x, y) => [Math.round(x), Math.round(y)];
  // the body (feet at level z, two cells tall) fits on tile (x, y)
  const fits = (x, y, z) => { const c = Math.floor(z + 1e-6); return !solidAt(x, y, c + 1) && !solidAt(x, y, c + 2); };
  const held = () => { const k = [...keys].reverse().find((k) => KEYDIR[k]); return k ? DIRV[KEYDIR[k]] : null; };
  // May you jump from where you are? (in the water, in a boat, on a ladder, falling, building: the old ways)
  function can(p, ledge) {   // (ledge: walking off one: the fall jump.js begins on the tile before the edge does not stop it, it is taken over)
    const [x, y] = tileOf(p.x, p.y), t = tile(x, y), h = myZ(x, y);
    // (room over your head for the jump's top: under a roof, in a tunnel or a cave's stair, a hop instead: a jump there
    // meets the roof, the screen's tiles not the world's, and the world puts you back where it has you)
    return !!p && !Build.on && !(p.e && p.e.sail) && !(t && wet(t[1])) && !Climb.climbOf(p) && (ledge || !BodyPlace.state(p).fall) && !eating() && (ledge || (!solidAt(x, y, h + 3) && !solidAt(x, y, h + 4)));   // (off a ledge you do not rise: no room over your head wanted)
  }
  // A step from (x0, y0) at height h up onto (x1, y1) is jumped through the air: not a flight of stairs (walked up), and
  // room for the jump's top over you and over it (two cells up: in a tunnel or a shaft the old hop up it, jump.js jumpOf)
  function leapable(x0, y0, h, x1, y1) {
    const c = FLOORS && Floors.get(x1, y1, h + 1);
    if ((c && c[0] === "stairs") || (FLOORS && (Floors.get(x0, y0, h) || [])[0] === "stairs")) return false;
    return !solidAt(x0, y0, h + 3) && !solidAt(x0, y0, h + 4) && !solidAt(x1, y1, h + 3) && !solidAt(x1, y1, h + 4);
  }
  // The first step a layer up on the way (dx, dy), within two tiles: {d: tiles to its edge, stairs: another a layer up just behind it}, or null (a drop, a wall, nothing near)
  function ahead(p, dx, dy) {
    const s = dx || dy, x = Math.round(p.x), y = Math.round(p.y), h = myZ(x, y), at = dx ? p.x : p.y;
    for (let k = 1; k <= 2; k++) {
      const nx = x + dx * k, ny = y + dy * k, px = nx - dx, py = ny - dy, d = ((dx ? x : y) + (k - .5) * s - at) * s;   // (d: tiles to the edge before it)
      if (d < 0) continue;
      if (solidAt(nx, ny, h + 1)) return landAt(h, nx, ny, px, py) === h + 1 && leapable(px, py, h, nx, ny)
        ? {d, stairs: solidAt(nx + dx, ny + dy, h + 2) && landAt(h + 1, nx + dx, ny + dy, nx, ny) === h + 2 && leapable(nx, ny, h + 1, nx + dx, ny + dy)} : null;
      if (!solidAt(nx, ny, h)) return null;
    }
    return null;
  }
  // WALKING OFF A LEDGE a fall's height or more (FALL.from; a step less is walked down, jump.js STEPDOWN): you go on over it at the walk's speed and come down as a thrown thing does, the same
  // fall as a jump's (frame, cam), not jump.js fallOf's (the eye on the ground under the edge in a frame, the body 55 px up the screen at once,
  // "weird issues when jumping from high heights"). This frame's walk (t s) takes you over the edge: -> true
  function dropDue(p, w, t) {
    const [dx, dy] = DIRV[w.dir], s = dx || dy, x = Math.round(p.x), y = Math.round(p.y);
    const d = ((dx ? x : y) + .5 * s - (dx ? p.x : p.y)) * s, v = RULES.pace[w.run && sprinting() ? "sprint" : "walk"];
    return d >= 0 && d <= Math.max(.25, v * t + 1e-3) && ledge(p, dx, dy);
  }
  // Is the next tile the way (dx, dy) a ledge the jump's fall takes you off? A fall's height or more down, with room to go over it (no overhang in
  // front; a low roof over your head is none: you do not rise), into water too. The one answer: dropDue goes over it; jump.js jumpOf and fallOf leave it to it; the
  // world's walk waits at its edge for it, by the same cells (sim/movement.py at_ledge). Each asked its own: off a ledge into water or in a low tunnel,
  // nothing drew the fall (the body 23 px down the screen in a frame) and the world waited a second for a jump that never came.
  function ledge(p, dx, dy) {
    const x = Math.round(p.x), y = Math.round(p.y), h = myZ(x, y), nx = x + dx, ny = y + dy;
    if (!can(p, true) || solidAt(nx, ny, h + 1) || solidAt(nx, ny, h + 2)) return false;
    const z = settleAt(nx, ny, h + 1e-6);
    return z <= h - FALL.from && !Climb.onLadder(x, y, h, nx, ny, z);   // (down a ladder: climbed rung by rung, walk.js Climb.pace, not fallen past its foot)
  }
  return {G, V0, tileOf, fits, held, can, leapable, ahead, dropDue, ledge};
})();
// How fast a jump on the move goes: up a flight of steps, into the land's face, how near the auto-jump is due
const LeapPlan = (() => {
  const {G, V0, tileOf, fits, can, ahead} = LeapWay;
  // walk.js walkOn, auto-jump: a step a layer up ahead, so near that a jump now, at the walk's speed, just clears its edge
  // (the time to rise a layer: T1; a little early rather than late: against the edge you would wait there)
  const T1 = () => { const v = V0(), g = G(); return (v - Math.sqrt(v * v - 2 * g)) / g; };
  // UP A FLIGHT OF STEPS (a step a layer up and another just behind it): the whole jump (a block and a quarter, a tile and a half long at a walk) came down past the next
  // step's edge, and you hung against its face at every step ("when climbing (walking stairs up) ... i hit the block above when automatically jumping"). Here each jump
  // is planned: over the edge just above it, down on the step in time for the next: from d before the edge at v, over it at t = d / v, as low as clears it
  // (vz = 1 / t + g t / 2), and as fast as lands it dn before the next edge (2 v^2 / g: from there the next one goes at your pace): a flight is walked at a walk's
  // pace from its second step, run at 5.2 tiles a second (the most a jump clears steps a tile deep at). Never higher than the whole jump: from near the edge, slower.
  function stairArc(p, w, sp) {
    const a = ahead(p, w[0], w[1]); if (!a) return null;
    if (!a.stairs) return a.d < sp * T1() ? {v: Math.max(.5, a.d) / T1(), vz: V0()} : null;   // (one step, too near to clear its edge at your pace (off the step before it, the top of a flight): the whole jump, a little slower, over it)
    const g = G(), d = Math.max(.02, a.d), dn = Math.min(.9, 2 * sp * sp / g);   // (dn: where the next jump would go from at your pace: this one comes down there)
    let v = Math.min(sp, Math.sqrt(g * d * (1 + d - dn) / 2)), t = d / v, vz = 1 / t + g * t / 2 + .15;
    if (vz > V0()) { vz = V0(); v = Math.min(sp, d / T1()); }
    return {v, vz};
  }
  // Would a jump from where p is, at v tiles/s the way w and vz levels/s up, meet the face of the land before it comes down? Played ahead as frame plays it (1/120 s a
  // step, the same stops). A run up a hill with the jump key: the whole jump at a run is four tiles long, and came down past the next rise, against its face (18 frames
  // up a hill seven high, "sprinting uphill still do the same issue"); slower, it comes down before the rise instead, and the next jump goes up it (land: on at once).
  function hits(p, w, v, vz) {
    let [tx, ty] = tileOf(p.x, p.y), a = w[0] ? p.x : p.y, z = myZ(tx, ty);
    const dt = 1 / 120, g = G(), s = w[0] || w[1];
    for (let i = 0; i < 240; i++) {
      const z1 = z + vz * dt - g * dt * dt / 2, n = a + s * v * dt, nt = Math.round(n), cur = w[0] ? tx : ty;
      vz -= g * dt;
      if (nt !== cur) { const [X, Y] = w[0] ? [nt, ty] : [tx, nt]; if (!fits(X, Y, Math.max(z1, z))) return true; if (w[0]) tx = nt; else ty = nt; }
      a = n;
      const ground = settleAt(tx, ty, z + 1e-6);
      if (vz > 0 && solidAt(tx, ty, Math.floor(z1) + 3)) vz = 0;
      z = Math.max(z1, Math.min(z, ground));
      if (vz <= 0 && z <= ground + 1e-6) return false;
    }
    return false;
  }
  // -> tiles to walk before the auto-jump is due (Infinity: none ahead). walk.js walks no further than a 60th of a second's walk past it in a frame,
  // however long the frame (0.1 s is a tile at a sprint): the jump leaves where stairArc planned it, far enough from the edge to keep its speed
  function room(p, w) {
    if (!can(p)) return Infinity;
    const [dx, dy] = DIRV[w.dir], v = RULES.pace[w.run && sprinting() ? "sprint" : "walk"], a = ahead(p, dx, dy), need = v * T1() + .08;
    return a ? a.d - (a.stairs ? Math.max(need, Math.min(1, 2 * v * v / G())) : need) : Infinity;   // (up a flight: from as far as its planned jump goes, stairArc)
  }
  const due = (p, w) => room(p, w) <= 1e-6;
  return {stairArc, hits, room, due};
})();
