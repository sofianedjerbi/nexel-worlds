// LEAP: the jump key is a real jump ("sprinting + jumping should preserve velocity of player - add a real height
// jumping. jump shouldn't be 'go on a bloc with nice animation' but 'gain z coordinates', so jumping + sprinting and
// jumping + directing yourself just like minecraft should be possible"). You leave the ground with the walk's speed
// (none standing, 5 tiles a second walking, 10 sprinting) and go up as a thrown thing does (jump.js JUMP: a block and
// a quarter at the top, 0.41 s in the air on the level), keep going the way you went, and may steer a little in the
// air (LEAP.steer: the keys held push you their way). The land stops you where it is higher than your feet; you come
// down on whatever is under you: a step up, the far side of a gap (two tiles across at a sprint), the foot of a
// ledge. Your screen works it out frame by frame; the world is told when you land: the tiles you went over and the
// height you landed at (sim/leaping.py checks them against the same arc, then makes them, a tile a stride).
// Standing in front of a step, the key takes you up onto it with a hop (walk.js jumpKey: in a tunnel or a shaft there
// is no room for a jump through the air).
// Auto-jump is the same jump: walking towards a step a layer up, you leave the ground just early enough to clear its edge
// (due), at the walk's speed ("it stops the velocity and does an up-block animation": the step's own hop at a third of a
// second a step; it is still how others are drawn going up a step, jump.js jumpOf).

const LEAP = {steer: 8, margin: .45};   // air control (tiles/s2 towards the way held); how near a tile's edge a wall stops you

// How you are drawn in the air and after it: the level the eye draws you from (S.L: you in the air, Leap's)
const LeapCam = (S) => {
  const {V0} = LeapWay;
  const ORDER = ["takeoff", "rise", "apex", "fall", "touch"];
  // What jump.js jumping() draws for you in the air: as a jump's, its height over the level you left
  function body(p, now) {
    const L = S.L;
    if (!L || !p.e || p.e.kind !== "agent" || p.e.id !== myId) return null;
    const ground = settleAt(L.tx, L.ty, L.z + 1e-6), v0 = V0();
    const now1 = L.t < .03 ? "takeoff" : L.vz < 0 && L.z - ground < .12 ? "touch" : L.vz > .4 * v0 ? "rise" : L.vz < -.3 * v0 ? "fall" : "apex";
    const pose = ORDER[L.pi = Math.max(L.pi || 0, ORDER.indexOf(now1))];   // (one after the other, never back: a touch over the start of a step, then its edge, flashed)
    const c = C === null ? L.z0 : C;
    return {body: L.z - c, ground: ground - c, air: false, squash: false, tuck: true, pose, leap: true};
  }
  // The level you are drawn from (hd_level.js): from the jump on, it goes towards where you are a px a frame at the
  // most (CAM), in the air towards the ground under you, and after it to the level you would be drawn from; then it is
  // that again. (Up a step the land went down 16 px in a frame as you came down on it, the eye easing after it.) off:
  // how far that is from it, levels (jump.js jumping adds it to your body)
  let C = null, Ct = 0, off = 0, air = false;
  const CAM = 60 / RELIEF_STEP;
  function cam(natural, now, fd) {
    const L = S.L;
    if (C === null) { off = 0; return natural; }
    const dt = Math.min(FRAME_S, fd ?? (L ? 0 : Math.max(0, (now - Ct) / 1000))), rate = (d) => Math.min(2 * CAM, Math.max(CAM, (Math.abs(d) - 1) * 10)) * dt;   // (on the ground after a jump: a px a frame for a level or less; past that it closes a tenth of the way left every 1/100 s, twice that at the most (CAM: a px a frame at the pitch's flattest; 5 px a frame zoomed in, 9 at 4 x was seen as a jolt): off a ledge a px a frame had the land scroll a second after you)
    Ct = now;
    if (L) { const g = settleAt(L.tx, L.ty, L.z + 1e-6), goal = g >= L.z0 ? g : Math.max(g, Math.min(L.z0, L.z)), step = g >= L.z0 ? CAM * dt : Math.max(CAM * dt, Math.abs(goal - C) * Math.min(1, 14 * dt));   // (in the air: up onto higher ground, a px a frame to its level; down, with your body once it is under the level you left, never under the ground (not a px a frame to the ground under you: the land would rush under a jump's top, or lag a second behind a fall))
      C += Math.max(-step, Math.min(step, goal - C)); off = 0; air = true; return C; }
    // (on the ground: what is left between the two goes, a px a frame, while the eye goes with you as it does: it
    // chased you at a px a frame, and running down a flight of steps after a jump you ran away from it, 5 px a frame
    // down the screen)
    if (air) { off = natural - C; air = false; }          // (just down: from then on only the difference left goes)
    off -= Math.sign(off) * Math.min(Math.abs(off), rate(off));
    if (Math.abs(off) < 1e-3) { C = null; off = 0; return natural; }
    C = natural - off;
    return C;
  }
  // jump.js jumping: you on the ground, drawn from that level: lifted by the difference (levels as the eye sees them)
  const lift = (p) => (off && p.e && p.e.kind === "agent" && p.e.id === myId ? off : 0);
  // how the eye sees a height of yours drawn from its own level (C), as the land's levels: its pitch's cosine (a level up drawn 16 px up landed a few px off it).
  // The picture's (BodyPlace's px), not the height's: in the height, your place's z said 1 level at a hop's top, the table's 1.25 (RULES.leap.top) seen from 36 degrees
  const seen = () => Math.cos(HdLook.cam.pitch * Math.PI / 180);
  const up = (z, now) => { if (C === null) { C = z; Ct = now; } };   // (off the ground: from the level you left)
  const follow = (L, now, dt) => { if (C !== null && L) cam(null, now, dt); };
  const down = (z) => { if (C !== null && air) { off = z - C; air = false; } };
  return {cam, body, lift, seen, up, follow, down};
};
// Off the ground (S.L: you in the air, Leap's)
const LeapStart = (S, up) => {
  const {V0, tileOf, held} = LeapWay, {stairArc, hits} = LeapPlan;
  // Off the ground, with the walk's speed
  // (carry: {w, run}, on again at once from where you landed, against a step: no walk to take the speed from, land)
  // (auto: the auto-jump's, not the key's: up a flight of steps it is planned, stairArc)
  // (vz0: up as you leave the ground, levels/s: a step off a ledge leaves with none, dropDue)
  function start(p, now, carry, auto, vz0) {
    const [x, y] = tileOf(p.x, p.y), run = carry ? carry.run : !!(walking && walking.run && sprinting()), w = carry ? carry.w : walking && p.walking ? DIRV[walking.dir] : held();   // (no walk, a way held (just down, going to the tile's middle): that way, as walking: the air's steering took it there anyway, unplanned, into a step's face)
    let sp = w ? RULES.pace[run ? "sprint" : "walk"] : 0, vz = vz0 === undefined ? V0() : vz0, cap = null;
    if (w && sp > 0 && vz > 0) {                         // (a jump on the move, the key's or the auto-jump's: never into a step's face)
      const a = stairArc(p, w, sp); if (a) { sp = cap = a.v; vz = a.vz; }
      while (sp > .5 && hits(p, w, sp, vz)) sp = cap = Math.max(.5, sp - .25);
    }
    if (walking) {                                         // the walk ends where you leave the ground: the world comes to that tile first
      const args = {at: mark(x, y)}; if (walking.run) args.run = true; if (autoJump()) args.jump = true;   // (the way there may go up a step, sprung, as walk.js's stop says: without it the world did not take the step up off a stair's foot, refused every flight after it, and the screen was put back 5 tiles)
      walking = null; p.walking = false; pred = {x, y, until: now + 2000};
      rpc("act", {tool: "stop", args});
    }
    const L = S.L = {t: 0, x: p.x, y: p.y, z: myZ(x, y), vx: w ? w[0] * sp : 0, vy: w ? w[1] * sp : 0, vz, path: [], run, tx: x, ty: y, cap};
    L.z0 = L.z; L.drop = vz === 0 && sp > 0; up(L.z, now);   // (drop: off a ledge, walking: on its level till you are over the edge, frame)
    if (w) BodyPlace.face(p, w[0], w[1]);
    if (vz > 0) jumpDust(p, 3, .8);
  }
  return start;
};
// A frame in the air, a piece at a time (S.L: you in the air, Leap's)
const LeapFly = (S, follow, land) => {
  const {G, fits, held} = LeapWay;
  // A frame in the air (render.js, in place of the walk). A long one (render.js: up to 0.1 s) in pieces of a 60th of a second at
  // the most, the step the jump is planned in (hits, stairArc: 1/120 s a step): the body rises over the step it clears at the
  // place planned, a frame every 100 ms as at 60 a second
  function frame(p, dt, now) {
    const n = Math.max(1, Math.ceil(dt * 60 - .01));
    let i = 0;
    for (; i < n && S.L; i++) step(p, dt / n, now);
    follow(S.L, now, dt);   // (C moves here only, by the arc's dt, after its steps: to where the body is this frame, not a frame behind it, however long the frame: test_e2e_fall)
    if (!S.L && i < n && walking && p.walking) walkOn(p, (n - i) * dt / n, now);   // (down mid-frame: the walk takes the time left)
  }
  function step(p, dt, now) {
    const L = S.L;
    if (!L) return;
    L.t += dt;
    const h = held(), cap = L.cap || RULES.pace[L.run ? "sprint" : "walk"];   // (a planned jump up a flight: steered at its own speed, not the walk's)
    if (h) {                                               // steering: the way held pulls your speed towards it, a little
      const k = Math.min(1, LEAP.steer * dt / cap);
      L.vx += (h[0] * cap - L.vx) * k; L.vy += (h[1] * cap - L.vy) * k;
      BodyPlace.face(p, h[0], h[1]);
    }
    const g = G(), z1 = L.z + L.vz * dt - g * dt * dt / 2;
    L.vz -= g * dt;
    for (const [ax, v] of [["x", "vx"], ["y", "vy"]]) {    // along each axis: stopped by the land higher than your feet
      if (!L[v]) continue;
      const n = L[ax] + L[v] * dt, nt = Math.round(n), cur = ax === "x" ? L.tx : L.ty;
      if (nt !== cur) {
        const [x, y] = ax === "x" ? [nt, L.ty] : [L.tx, nt];
        if (!fits(x, y, Math.max(z1, L.z))) { const m = cur + Math.sign(L[v]) * LEAP.margin; L[ax] = (L[ax] - m) * Math.sign(L[v]) > 0 ? cur + Math.sign(L[v]) * Math.min(.499, Math.abs(L[ax] - cur)) : m; continue; }   // (against it, still pushing: higher up, on it)
        L[ax] = n; if (ax === "x") L.tx = nt; else L.ty = nt;
        L.path.push([L.tx, L.ty]);
        rpc("act", {tool: "leap", args: {path: [[L.tx, L.ty]], n: trailN, run: L.run}});   // (each tile as you come over it: the world goes with you, sim/leaping.py)
      } else L[ax] = n;
    }
    const ground = settleAt(L.tx, L.ty, L.z + 1e-6);      // (the ground under where you were: what you come down on)
    if (L.drop && ground >= L.z0 - 1e-6) { L.vz = 0; L.z = L.z0; p.x = L.x; p.y = L.y; p.tx = L.tx; p.ty = L.ty; p.moved = now; return; }   // (still on the ledge: walked on at the walk's speed, nothing falls yet)
    L.drop = false;
    if (L.vz > 0 && solidAt(L.tx, L.ty, Math.floor(z1) + 3)) L.vz = 0;   // (the head against a ceiling)
    L.z = Math.max(z1, Math.min(L.z, ground));
    p.x = L.x; p.y = L.y; p.tx = L.tx; p.ty = L.ty; p.moved = now;
    if (!myAt || myAt.x !== L.tx || myAt.y !== L.ty) { myWas = myAt; myAt = {x: L.tx, y: L.ty, z: ground}; } else myAt.z = ground;
    if (L.vz < 0 && L.z0 - L.z > .5) fallWind(Math.min(1, -L.vz * 16 / 600));   // (falling: the wind in your ears, louder and higher with your speed, as a fall's was: audio.js)
    if (L.vz <= 0 && L.z <= ground + 1e-6) land(p, now, ground);
  }
  return frame;
};
// Down on the ground, and on from there (S.L: you in the air, Leap's)
const LeapLand = (S, start, down) => {
  const {fits, held, can, leapable} = LeapWay;
  let landed0 = null;
  // Down on the ground at `z`: the world is told the way you went; the walk goes on if a way is held
  function land(p, now, z) {
    const L = S.L;
    const path = L.path.filter((t, i, a) => !i || t[0] !== a[i - 1][0] || t[1] !== a[i - 1][1]), run = L.run, z0 = L.z0;
    const h = held(), past = h && (p.x - p.tx) * h[0] + (p.y - p.ty) * h[1] >= 0 && Math.abs((p.x - p.tx) * h[1]) + Math.abs((p.y - p.ty) * h[0]) < .01 && fits(p.tx + h[0], p.ty + h[1], z);   // (and room on the way held: down by a wide hole's far wall, on into the wall was a step up four levels drawn as its arc, the body 20 px up and down)
    const st = BodyPlace.state(p); S.L = null; st.settle = now; fallWind(-1);
    // (the eye's way left to go, from this frame on: the body drawn on the ground is lifted by it (lift) from the frame
    //  you land, not at the eye's next look (cam): else the landing frame draws you with none, 20 px up from the arc's
    //  last frame, a hole's floor four down under an eye two levels behind, then down again)
    down(z);
    // (where you came down on the tile, off its middle: you go to it, at the walk's pace, before the walk goes on. On
    // the way you are on that tile and its height: between it and the one before, the step's own arc drew you a
    // second time, and half a level low. Past its middle the way you go, the walk goes on from there)
    // (come down against a step a layer up, the way to it held, auto-jump on: up it at once at the speed you had, as
    //  walking into it does. You were put back to the tile's middle first and walked on from a standstill: "when
    //  sprinting + jumping the player is getting hit by the block AFTER jumping and it loses all his velocity")
    const nx = h && p.tx + h[0], ny = h && p.ty + h[1];
    const bump = !past && h && autoJump() && solidAt(nx, ny, z + 1) && landAt(z, nx, ny, p.tx, p.ty) === z + 1 && leapable(p.tx, p.ty, z, nx, ny);
    landed0 = {x: p.x, y: p.y, tx: p.tx, ty: p.ty, z, h, past, bump, can: can(p), up: !!h && solidAt(nx, ny, z + 1), to: h && landAt(z, nx, ny, p.tx, p.ty), room: !!h && leapable(p.tx, p.ty, z, nx, ny)};   // (Leap.landed: shown by a test that fails)
    st.leapAt = past || bump ? null : {x: p.tx, y: p.ty, z};
    if (myAt) myAt.z = z;
    if (z0 - z >= FALL.from) {                // (what it costs shown as you land, by the world's own rule: sim/movement.py fell. Waiting for its `fall` event showed it most of a second after)
      const n = softLanding(p.tx, p.ty, z) ? 0 : (z0 - z - RULES.fall_safe) * RULES.fall_hp; if (n > 0) { st.hurt = n; st.told = now; hurtNow(n); }   // (a server without fall_hp in its rules: NaN, its event says it)
      landed(p, z0 - z, now, true, st); st.bounce = null; }   // (down from high: a fall's landing, jump.js: its dust, its thud; what it cost when the world says, state.js. Not its bounce: the body 12 px up the screen in a frame and back)
    else { jumpDust(p, 4, z < z0 ? 1.3 : 1); sfx(z < z0 ? "thud" : "step", p.tx, p.ty); }
    if (path.length) {
      const [x, y, n] = mark(p.tx, p.ty);
      if (!past) pred = {x, y, until: now + 3000};   // (walking on at once: no stop to wait for. A stop there read as turned back: `cut`, the flight dropped)
      rpc("act", {tool: "leap", args: {land: z, n, run}}).then(() => refresh());   // (the world's own count as soon as it has the fall: hurtNow guessed it)
    } else rpc("act", {tool: "jump", args: {}}).then(() => refresh());
    if (past) { p.tx += h[0]; p.ty += h[1]; syncWalk(); }   // (on into the next tile, as the walk is: the tile behind you read as a step down to it)
    else if (bump) { if (can(p)) start(p, now, {w: h, run}, true); else st.leapAt = {x: p.tx, y: p.ty, z}; }
  }
  // You on the tile you came down on, on your way to its middle: its height (else null; and off it, put elsewhere by the
  // world, null too: else a teleport there leaves you gliding for good, the walk never on again). (jump.js jumpOf, relief.js liftOf, hd_level.js)
  function landedOn(p) {
    const st = BodyPlace.peek(p), a = st && st.leapAt;
    if (!a) return null;
    if (Math.round(p.x) !== a.x || Math.round(p.y) !== a.y || (walking && p.walking)) { st.leapAt = null; return null; }
    return a.z;
  }
  // render.js, a frame of yours on the ground: at the middle of the tile you came down on, the walk goes on if a way is held
  function after(p) {
    const st = BodyPlace.peek(p), a = st && st.leapAt;
    if (a && Math.abs(p.x - a.x) < 1e-3 && Math.abs(p.y - a.y) < 1e-3) { st.leapAt = null; if (st.jumpNext) { st.jumpNext = false; jumpKey(); } else if (held()) syncWalk(); }
  }
  return {land, landedOn, after, get landed() { return landed0; }};
};
const Leap = (() => {
  const S = {L: null};   // {L: {t, x, y, z, vx, vy, vz, z0, path, run, tx, ty}: you in the air}
  const {can, leapable, ahead, dropDue, ledge} = LeapWay, {room, due} = LeapPlan;
  const {cam, body, lift, seen, up, follow, down} = LeapCam(S), start = LeapStart(S, up);
  const parts = LeapLand(S, start, down), {landedOn, after} = parts, frame = LeapFly(S, follow, parts.land);
  // hd_level.js: the level you stand at (the ground under you) and the one you are drawn from (the one you left)
  const level = () => (S.L ? [settleAt(S.L.tx, S.L.ty, S.L.z + 1e-6), S.L.z0] : null);
  return {leapable, can, due, room, dropDue, ledge, start, ahead, frame, body, level, landedOn, after, cam, lift, seen, on: () => !!S.L, landing: (p) => !!(BodyPlace.peek(p) || {}).leapAt, get landed() { return parts.landed; }, gliding: () => { const p = ents.get("agent" + myId); return !!(p && landedOn(p) !== null); }, get state() { return S.L; }};
})();
