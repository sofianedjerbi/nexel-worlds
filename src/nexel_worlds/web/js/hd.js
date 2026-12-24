// The HD look (the game's only land view): ONE look on the surface and under ground. The land round you is drawn by VoxStyle
// (vox_style.js) at the art's own size, a tilted perspective, every face from the tileset, on a canvas of its own the page shows
// zoom times bigger (hd_view.js). Behind it the game's own sky (its curved horizon's). The game's frame (render.js) moves who walks, loads the land and paints nothing of it.
// Going down nothing switches: the land is always drawn whole, as it is (meadow, trees, sky, the day's light). When land hides you (a roof over you, or land
// in the eye's line to your feet) you are seen through an X-RAY WINDOW: a hole of your own space's shape (its floors' boxes seen from the eye, vox_style_win.js; a rim of the land a step darker,
// the ground's section, its own earth or stone, along its top edge), through which the land between the eye and your space is not drawn. Nothing is cut out of the land; it fades in over a tenth of a second, and is there before you step under the land (your space is looked for from the surface too). Trees, bushes, crops: upright
// billboards of their own sprites (objectSprite), px for px; furniture, walls, fences, built floors and roofs: small 3D
// pieces in the land (hd_things.js), a built house open over your head; you and the others: drawEntity at zoom 1.
const HdLook = (() => {
  const HALF = .4;   // (half the body's width, tiles: the columns it stands over, between two tiles: its window holds each)
  // (the tiles the body stands over, its own first and then those it straddles: where the land hides any of them the window opens, and holds each)
  function feet(p, tx, ty) { const o = [[tx, ty]]; for (const X of [Math.round(p.x - HALF), Math.round(p.x + HALF)]) for (const Y of [Math.round(p.y - HALF), Math.round(p.y + HALF)]) if (!o.some((t) => t[0] === X && t[1] === Y)) o.push([X, Y]); return o; }
  function northOver(tx, ty, L) { return [1, 2, 3].some((d) => topAt(tx, ty - d) > L); }
  function hiddenOn(F, L, e, sink, k) { return F.filter(([X, Y]) => HdLevel.hides(X, Y, L, e, sink, k)); }
  // (the window is the box round your body: every tile it stands over is of it as your own tile is, floor to a level over, once the land hides one: hd_level.js own)
  function alsoOwn(own, F, L, on) { return !on ? own : own.concat(F.slice(1).map(([X, Y]) => [X, Y, L, L + 1, 1])); }
  const SPACE_A = {reach: 0, walk: true};   // (your space at the open surface, for every block that hides you: your own tile only, the opening round you, a wall's and a hill's the same; a hole's or a room's is all of it: hd.js making)
  const GROW = .25, HOLD = 18, CAP = 20, SEA_L = 1, PART = .25, MOST = .75, EDGE = 32;   // (EDGE: how far off the picture a body's feet may be and it is drawn, art px; how far it may be in tiles: as far as the land is drawn, R + 40, api.far)
  // THE VIEW DISTANCE (options.js `view`, viewOf): a number of tiles, where level ground meets the sky, at any zoom: the bend (vox_style_glsl.js sink) worked out for it, a sixteenth of the picture sky at the least.
  // R: the land made tile by tile, north and as wide as the picture is at the horizon (zoomed out its sides were the far sea patches: "dark walls"). HAZE: the bend the haze is measured on (the old Normal's): farther as the horizon is
  const HAZE = .03;   // (the bend is facets 4 tiles long: level ground meets the sky at a facet's corner, 1 + 4k tiles: the setting goes in 4s from 9)
  let R = 24, vKey = "", vOf = null;
  // STEEP: the steepest the eye ever looks down (degrees): in a hole, a room, a cave, a shaft, behind a mountain. 58: the land's walls stand as walls and you see what you build on; what hides you is cut (the x-ray, hd_level.js hides / veils), not looked over. (It was 78.6, nearly straight down: "the camera's inclination makes it hard to build")
  const STEEP = 58;
  const cfg = {levels: [-9, 12], variants: 4, up: RELIEF_STEP, rock: {from: 5, lo: -512, n: 4}};
  const cam = {kind: "persp", pitch: 36, fov: 26};
  const api = {hold: null, step() { if (!gen) return false; if (!gen.next().done) return true; gen = (function* () {})(); return false; }, eye: null, get on() { return !!this.eye || (!!me && myId !== null); }, u: 0, ms: 0, build: 0, slice: 0, live: false, drew: false, get busy() { return !!gen || (warmOn && warm < 3); }, get warm() { return warm; }, get part() { return (eng ? gen ? eng.part : 1 : 0) * .8 + (warm + 1) / 20; }, get win() { return eng ? eng.win : {n: 0, a: 0, on: 0, tiles: []}; }, steep: STEEP, nowin: false, landOnly: false, edge: "B", force: null, cam, bend: HAZE, faces: 0, builds: 0, n: 0};
  let inHole = false, hidAt = -1e9, bareAt = false, covAt = -1e9, cutHidAt = -1e9, cutBareAt = false, cutAt = -1e9, grow = 0, wantG = 0, genG = 0, shownG = 0, south = 8, gen = null, seen = null, eng = null, key = "", ver = -1, last = performance.now(), since = 0, sinceF = 0, sinceMs = 0, hurry = false, noGL = false, wrote = false, keyNear = "", keyFar = "", slice1 = 0, anc = null, ancG = null, genAt = null, landAt = null, held = false, heldAt = 0, wasAt = null, jump = true, genC = null, shownC = null, spent = 0, warm = -1, warmOn = false, primed = false;
  // the view for a picture h art px tall, w wide, the eye at the surface's pitch -> {v, D, n: tiles to the horizon (flat: to the picture's top), b: the bend, R, rx, fog: the haze's [from, to] from the eye
  // (the old Normal's, as much farther as the view)}; worked out when the screen or the settings change. Two settings, one view: the view distance D, the curved world (curve.js bent: off, b 0, flat)
  function viewOf(h, w, pitch) {
    const D = Math.max(VIEW_MIN, Math.min(VIEW_MAX, Math.round(opt("view")) || VIEW_MIN)), bent = typeof Curve === "undefined" || Curve.bent, k = [D, bent, h, w, pitch.toFixed(1), cam.fov].join(); if (k === vKey) return vOf; vKey = k;
    const t = Math.tan(cam.fov * Math.PI / 360), d = h / (32 * t), p = pitch * Math.PI / 180, cp = Math.cos(p), sp = Math.sin(p), sink = VoxStyleGLSL.sink;
    const top = (b) => { let m = -1e9, at = 0; for (let n = 1; n <= 400; n++) { const s = b * sink(Math.max(0, n - 1)), u = (n * sp - s * cp) / (d + n * cp + s * sp); if (u > m) { m = u; at = n; } } return [at, m]; };   // (the highest ground on the picture: the horizon)
    let b = 0, b1 = 0, n = Math.ceil(t * d / Math.max(.01, sp - t * cp));   // (flat: the row at the picture's top)
    if (bent) { let lo = .0005, hi = .5; for (let i = 0; i < 30; i++) { const q = Math.sqrt(lo * hi); if (top(q)[0] >= D) lo = q; else hi = q; }
      b = b1 = lo; while (top(b)[1] > .88 * t && b < .5) b *= 1.04; n = top(b)[0]; }
    const rx = Math.ceil(w / 32 * (1 + n * cp / d)) + 3, s = (bent ? n : D) / top(HAZE)[0], far = (q) => Math.hypot((Math.sqrt(Math.max(0, q * q - d * d * sp * sp)) - d * cp) * s + d * cp, d * sp);
    vOf = {v: D + (bent ? "" : "f"), D, n, b, capped: b > b1, R: Math.max(24, n + 8, rx), rx, fog: [far(d + 4), far(d + 22)]}; return vOf;
  }
  const sprs = new WeakMap(), things = new Map(), built = new Map();
  // (an insertion sort on each one's y read once into YK: the list comes mostly in order. Array sort asked a.y - b.y a thousand times a frame, each a new number made for the collector)
  let YK = new Float64Array(512); const byY = (l) => { const n = l.length; if (YK.length < n) YK = new Float64Array(n * 2); for (let i = 0; i < n; i++) YK[i] = l[i].y;
    for (let i = 1; i < n; i++) { const k = YK[i]; if (!(k < YK[i - 1])) continue; const o = l[i]; let j = i - 1; while (j >= 0 && k < YK[j]) { YK[j + 1] = YK[j]; l[j + 1] = l[j]; j--; } YK[j + 1] = k; l[j + 1] = o; } };
  const Z = () => artPx() * DPR;   // (canvas px an art px: artPx() CSS px, `zoom` where zoom x density is whole (state.js). It was `zoom` canvas px: on a dense screen, a phone's, the land half the size and twice as far as it would show)
  const mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * k) : a + (b - a) * k;
  function ent(p, now, z, flash = 0) {   // (a person or a creature, drawn by the game at zoom 1: one art px a px; z: the level it is put at; flash: how white its own px are (a creature dying), 0..1)
    // (a FALL: the game says the body's height over the straight line between the two tiles' grounds (the classic picture's lift). Here a body stands at one tile's level, z: its height over THAT.
    // It was the game's number as it is: walking to a rim 12 high you rose 48 px into the air, then dropped 96 px in one frame as the fall began)
    const T = P, pl = BodyPlace.of(p), j = pl.jump, fl = j && pl.fall, up = j ? Math.max(0, Math.ceil(fl ? (fl.z - z) * RELIEF_STEP * Math.cos(cam.pitch * Math.PI / 180) : j.body)) : 0, fo = fl ? Math.round(j.body) - up : 0, dn = Math.max(0, Math.ceil(-pl.up)), A = p.e && WILD[p.e.kind], w = Math.max(T * 4, A ? A.cw + T : 0), h = Math.ceil((Math.max(T * 5, A ? A.ch + T * .5 : 0) + up + dn) / 32) * 32, base = h - T * 1.5 + fo - dn;   // (a big creature's: its frame and a tile round it)   // (a height as this eye sees it: its cosine; taller for a fall: the body and its name stay together)   // (its canvas in steps of 32 rows, the body at its foot: down a stair every hop made it again, and its place in the sprites' sheet)   // (dn: rows under its foot for a body drawn below its line (BodyPlace up < 0: a leap's landing, a swimmer just down from it, drawn from the level the eye is coming to): off a ledge into a pond its legs went past the canvas's bottom and were cut, #355)
    let pc = sprs.get(p) || document.createElement("canvas"); sprs.set(p, pc); if (pc.width !== w || pc.height !== h) { pc.width = w; pc.height = h; }
    const g = pc.getContext("2d", {willReadFrequently: true}); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, w, h); g.imageSmoothingEnabled = false;   // (its shadow is its shape, hd_sun.js)
    const sx = (x) => w / 2 - T / 2 + (x - p.x) * T, sy = Object.assign((y) => base + (y - p.y) * T, {up: (y) => base + (y - p.y) * T, apart: true});   // (apart: a swimmer's wake is not in it: swim.js wakePicture)
    const rc = pc._r || (pc._r = HdView.recorder(g, false)); rc.reset();   // (what was asked of its canvas, as one number: the same as last frame: the same picture: not sent to the GPU again, its shadow not looked for again)
    p._hd = api.n; HdLevel.drawsOf(pc, g, () => drawOn(rc.proxy, 1, () => { try { drawEntity(p, sx, sy, T, now / 1000, now); } catch (e) { /* (nothing to draw) */ } }));
    if (flash) { g.globalCompositeOperation = "source-atop"; g.fillStyle = `rgba(255,255,255,${flash})`; g.fillRect(0, 0, w, h); g.globalCompositeOperation = "source-over"; }
    if (rc.hash + flash !== pc._h) { pc._h = rc.hash + flash; pc._v = (pc._v || 0) + 1; }
    return {canvas: pc, fx: w / 2, fy: Math.round(h - T) - dn, fo, air: j ? Math.max(0, j.body - j.ground) : 0};   // (air: art px over the ground under it, in a jump or a fall: its shadow shrinks)
  }
  function thing(spr) {       // (a thing's sprite on a canvas of its own, once: its foot the middle of its tile's bottom)
    const [img, sx, sy, sw, sh, dx, dy] = spr, k = (img.src || img.id || "") + "|" + sx + "," + sy + "," + sw + "," + sh;
    let c = things.get(k);
    if (!c) { c = document.createElement("canvas"); c.width = sw; c.height = sh; const g = c.getContext("2d"); g.imageSmoothingEnabled = false; g.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh); things.set(k, c); }
    return {canvas: c, fx: 8 - dx, fy: 16 - dy, still: true, d: true};
  }
  const topAt = (x, y) => { const c = Voxels.host.column(x, y); return c && c.length ? c[c.length - 1] : 0; };
  const come = (x, y) => { for (let j = y - 12; j <= y + 6; j += 9) for (let i = x - 10; i <= x + 10; i += 10) if (!blockOf(i, j)) return false; return true; };   // (the blocks of the world round (x, y) are here: a land made before they came has nothing there)
  // where a tile's thing stands: the game has it on the tile's lowest ground. What grows under the sky (a tree, a bush, a flower, a crop) over a room dug under it: on the land's top, where it grew; while the x-ray window is on that tile it is not drawn (after)
  // (flowers stood on a cave's floor, a tree in a tunnel)
  const standAt = (c, x, y) => ("TFUtbvHf;\"w".includes(c) ? Math.max(topAt(x, y), floorAt(x, y)) : thingZ(x, y));
  const solidAt = (c, z) => { for (let i = 0; i < c.length; i += 2) if (z <= c[i]) return i === 0 || z > c[i - 1]; return false; };
  // a bank's top: the pack's shore tile has a white line of foam along the water's edge, where the classic picture's water laps. Here the water lies a level under the bank:
  // the line stood up on the rim, a bright white line along a pond. Its white px take the earth px next inward.
  // a floor under the land (a cave's, a dug room's, a stair's tread): the rock's own paint from the tileset, and its texture: earth (the soil sheet, as dug ground has it), stone where the block is stone, most tiles one of the sheet's
  // speckled ones (its fine specks mostly, its pale blobs seldom). It was the tile's paint as on the surface: a cave under a meadow had a floor of grass, lit warm: flat yellow; dug ground the sheet's plain tile on every tile: one flat colour
  function under(x, y, z, px, at, st) {
    const g0 = gndAt(x, y), put = topAt(x, y) === z && matAt(x, y) === "d"; if (!put && (topAt(x, y) <= z || wet(g0) || g0 === "n" || g0 === "_")) return false;   // (put: a block of earth put down: bare earth, no grass on it. What grows on the land's top is not under it: the edge of the land's cut was grass)   // (and a floor laid there, planks or cobble: its own paint, as on the surface: "cave entry do not properly showcase the color of blocks inside of it")
    const lv = VoxPaint.level(x, y, z), d = sheetData(lv >= 5 ? hillSheet(lv) : IMG.soil), [sx, sy] = plainCell(null, x, y, .8);   // (no darker than three layers down: under a roof the lantern is the light)
    for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) px[at + j * st + i] = d.px[(sy + j) * d.w + sx + i];
    if (lv < 5) deepen(px, at, st, 16, Math.max(-3, lv), "floor");
    return true;   // (no rim: the hill sheet's edge is grass, and nothing grows under the land, nor on a put block of earth: the soil to its edges. The lip of a drop is the shader's)
  }
  function shore(x, y, z, px, at, st) {
    const H0 = Voxels.host; if (under(x, y, z, px, at, st)) return; H0.paintTop(x, y, z, px, at, st); if (H0.water(x, y)) return;
    const white = (v) => (v >>> 24) > 127 && (v & 255) > 214 && (v >> 8 & 255) > 214 && (v >> 16 & 255) > 205;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (H0.water(x + dx, y + dy)) for (let n = 0; n < 16; n++) for (let k = 0; k < 4; k++) {
      const q = (m) => at + (dx ? n : dy > 0 ? 15 - m : m) * st + (dy ? n : dx > 0 ? 15 - m : m); if (!white(px[q(k)])) continue;
      let m = k + 1; while (m < 8 && white(px[q(m)])) m++; px[q(k)] = px[q(m)]; }
    for (const [dx, dy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) if (H0.water(x + dx, y + dy)) for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {   // (a corner's)
      const q = (a, b) => at + (dy > 0 ? 15 - b : b) * st + (dx > 0 ? 15 - a : a); if (white(px[q(i, j)])) px[q(i, j)] = px[q(5, 5)]; }
  }
  // the sea behind the land (hd_view.js show): the columns of the picture where the sea is really there, past the last land you see -> [[x0, x1]...] (it was the sea's tint all across: a sea behind every hill inland)
  let runsKey = "", runsOf = [];
  function seaRuns(w, tx, ty, cam2) {
    const k = [w, tx, ty, eng.stamp, cam2].join(); if (k === runsKey) return runsOf; runsKey = k; runsOf = []; const H0 = Voxels.host; let run = null;
    for (let x = tx - R; x <= tx + R + 2; x += 2) { let n = 0; for (let y = ty - 20; y <= ty - 12; y += 2) if (!H0.column(x, y) || H0.water(x, y)) n++;
      const sea = x <= tx + R && n >= 3, a = eng.at(x, ty - 14, 0), px = x <= tx - R ? 0 : x > tx + R ? w : Math.round(a[0]);
      if (sea && run === null) run = px; if (!sea && run !== null) { runsOf.push([run, px]); run = null; } }
    return runsOf;
  }
  // what is planned (build mode) and what the aim would put: see-through pieces in the land, each where and as it will stand (hd_things.js): a wall, a floor's planks, a roof, a flight of stairs, a bed
  function pieces(list) {
    const out = [], big = (k) => (k === "nyxwing" ? [40, 10] : k === "mossback" ? [30, 8] : ANIMALS[k] && ANIMALS[k].fw === 32 ? [16, 5] : [9, 4]), add = (item, x, y, z, steps, face) => { const l = HdThings.ghost(item, x, y, z, steps, face); if (l) out.push(...l); };
    for (const s of list) if (s.q || s.pile) { const [w0, d0] = s.pile ? [8, 3] : big(s.q.e && s.q.e.kind), k = Math.min(1, (s.air || 0) / (JUMP.top * RELIEF_STEP)), w = Math.max(3, Math.round(w0 * (1 - .5 * k))), d = Math.max(2, Math.round(d0 * (1 - .4 * k))); for (const b of HdThings.shadow(w, d, (s.zs === undefined ? s.z : s.zs) * RELIEF_STEP + .5)) out.push([s.x, s.y + HdLevel.DRAW_AT[s.pile ? "pileShade" : "shade"][1], b]); if (s.q) HdSun.body(out, s); }   // (the shadow under each body and each pile: on the ground where its feet are drawn; in the air, smaller the higher it is: half as wide at a hop's top, JUMP.top)
    HdThings.plans.clear(); if (Build.on) for (const j of Build.S.plans.values()) if (!j.take && !j.dig && j.state !== "bad" && "W%+".includes(PLACEABLE_BLOCK[j.item] || "-")) HdThings.plans.add(j.x + "," + j.y + "," + (j.up ? j.z : floorAt(j.x, j.y)));   // (planned walls join each other)
    if (Build.on) for (const j of Build.S.plans.values()) if (!j.take && !j.dig && j.state !== "bad")
      add(j.item, j.x, j.y, j.up ? j.z : undefined, j.steps, j.face);
    const a = Build.on ? Build.aim() : aimedTile(), it = a && a.it; if (a && a.p && it && it.ghost && it.ok !== false && !it.info && !it.walk) add(it.ghost, a.p.x, a.p.y, it.z !== undefined && !it.draw ? it.z : undefined, it.steps);
    return out;
  }
  const H = {cam, api, get R() { return R; }, SEA_L, topAt: (x, y) => topAt(x, y), winMap: () => winMap(), get eng() { return eng; }, get making() { return !!gen; }, get seen() { return seen; }, get south() { return south; }, get cv() { return cv; }, Z: () => Z()}, eye = HdEye(H), lamps = HdLamps(H), boxed = HdPick(H).boxed, {stands} = HdStands(Object.defineProperties(H, Object.getOwnPropertyDescriptors({ent: (...a) => ent(...a), solidAt: (...a) => solidAt(...a), sprs, get warm() { return warm; }, get gen() { return gen; }, EDGE, byY: (l) => byY(l), winRect: (...a) => winRect(...a)}))), {written} = HdMarks(Object.assign(H, {standAt: (...a) => standAt(...a), thing: (...a) => thing(...a), under: (...a) => under(...a), shown: (...a) => shown(...a), boxed: (...a) => boxed(...a)}));   // (the eye: hd_eye.js; the lamps: hd_lamps.js; the pointer: hd_pick.js; the marks and the words: hd_marks.js; what stands: hd_stands.js)
  function after() {
    const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); last = now; api.n++;   // (n: this look's frames: who it drew in the last one, ent)
    const p = api.eye ? api.eye() : ents.get("agent" + myId); if (!p) return;   // (api.eye: the first screen, title_scene.js: nobody is you: the eye looks at a place {x, y, z, free}: its level, the surface's pitch, no window, nothing aimed at)
    const fr = cover(now, dt, p), {t0, tx, ty, L, Lf, w, h, roof, wet, H0, V} = fr;
    making(p, now, fr);
    // THE FIRST SCREEN'S FIRST PICTURE (p.rush: the island not shown yet, under the wait, index.html #boot): what is done once (the painter's start, each thing's card, the people's pictures) is
    // spread over frames, none much over 0.1 s on a phone's CPU (it was one frame of 0.3 s): -1 the painter made, the land begun, nothing drawn (the game's own first frame is in
    // this one); 0 its first picture with nothing on it (the painter's start), not shown, the land not made on; 1 the land made on, what stands made, 8 ms of new things a frame; 2 the people, 8 ms of new ones a frame; 3 whole. The island is not shown before (busy): no frame of it half made is seen
    warmOn = !!p.rush; if (warmOn && warm < 0) { warm = 0; api.ms = performance.now() - t0; return; }
    if (warmOn && warm === 0 && !primed) { primed = true; eng.start(); api.ms = performance.now() - t0; return; }   // (the painter's start, its programs, in a frame of its own: with its first picture it was one task of 0.1 s on a phone's CPU)
    const fill = warmOn && warm < 3, until = warm < 1 ? 0 : performance.now() + 8; let left = false, nw = 0;   // (nw: new ones made this frame: one at least)
    const camL = eye.level(p, L, Lf, dt), list = [];   // (the eye's level follows yours: hd_eye.js)
    { const F = {p, tx, ty, L, Lf, w, h, now: api.freeze ?? now, dt, list, roof, wet, H0, fill, until, left, nw}; stands(F); left = F.left; nw = F.nw; }   // (what stands: hd_stands.js)
    const snap = (v) => Math.round(v * 16) / 16;
    const sky = typeof Curve !== "undefined" && Curve.on ? api.sky(now / 1000) : null, low = sky ? sky.low : [.62, .78, .86];   // (the sky stays over the far land down to 6 levels; from 10 down none of it, no sun: the dark of the earth)
    const wl = WaterBed.view(Voxels.engine, now / 1000), day = 1;   // (the haze: viewOf)
    const light = {amb: .8, lr: 8, day, fog: V.fog, fogc: low, clear: [0, 0, 0], ca: 0, sun: HdSun.sun, rim: opt("depth") ? .25 : 0, wa: .92, wtint: wl && wl.wtn ? wl.wtn : null};
    frame(p, now, dt, fr, {fill, left, camL, list, snap, sky, light});
  }
  // WHERE YOU ARE AND WHAT HIDES YOU, this frame: your place, the view, the eye's tilt and the x-ray window's cut (all the rest of the frame reads it)
  function cover(now, dt, p) {
    const H0 = Voxels.host, wet = (x, y) => H0.water && H0.water(x, y) && H0.waterTop ? H0.waterTop(x, y) : -1e9;   // (in water: you stand at its face)
    const t0 = performance.now(), P = HdLevel.track(p, now), {L, Lf, tx, ty} = P, F = feet(p, tx, ty), C = HdLevel.cover, {dep} = C;   // (where your body is, once a frame: its column, its level, and the same between two tiles, the land over it: hd_level.js track; all that follows reads it. It was the land's top until the classic x-ray had opened: down a covered stair you were drawn on the grass over it)
    const w = Math.ceil(cv.width / Z()), h = Math.ceil(cv.height / Z());
    // a screen held upright: the eye looks from higher (36 to 52 degrees), or half of it was sky and the land ran out under you; and what stands south of you is drawn as far as the screen shows (it was 6 rows: trees came in half way up a tall screen)
    const b0 = 36 + 16 * Math.max(0, Math.min(1, h / w - 1)), V = viewOf(h, w, b0); R = V.R; api.bend = V.b; if (api.view && api.view.v !== V.v) eye.snap() /* another setting: the sky's line there at once */; api.view = V; south = Math.min(R, HdLevel.south(tx, ty, L, V.rx, Math.ceil(h / 32 / Math.sin(b0 * Math.PI / 180)), eyeRise(cam.pitch), R) + 3 + Math.ceil(dep * .9));   // (deep under the land its top south of you is nearer the eye: more rows of it show; and land south of you higher than you, a hill climbed south (#354): HdLevel.south)
    // HIDDEN: a roof over you, or land south of you over the eye's line to you, most of you (MOST: a hole a level deep hides .64 of you, its rim over your legs: no tilt; once hidden, a quarter of you: PART), from the surface's pitch, the open ground's eye (hd_level.js hides; asked from the pitch the eye has, the eye tilted up and you showed, it came down and you hid): the x-ray window, one view for a tunnel, a room, a shaft, a gorge, a cliff's foot.
    // (Under the open sky you were LIFTED instead (hd_level.js lift, gone): drawn as high as the rim south of you: at the foot of a cliff 12 high, in a river, on the cliff's top edge: "acts like he's above")
    const sink = BodyPlace.of(p).mode === "swim" ? SWIM.sink : 0, roof = C.roof, hidF = hiddenOn(F, L, eyeRise(b0), sink, MOST), hidM = !!hidF.length, hole = inHole = northOver(tx, ty, L) /* (land north within three tiles: a hole, a shaft, a stair; south alone: a hill, no tilt) */ && (hidM || roof || (inHole && HdLevel.hides(tx, ty, L, eyeRise(b0), sink, PART))), hidN = hidM || hole, hidT = hole;   // (hidT: the LAND alone hides you: only that tilts the eye; a built wall opens the window at the pitch you have)
    const bare = !p.free && api.force === null && !roof && (hidT ? (hidAt = api.n, true) : bareAt && api.n - hidAt < HOLD);
    // (CUT: hidden from the surface's pitch tilts the eye (bare); the land is cut only in a hole, or where it hides you from the tilted eye too (STEEP). Terraces stepping down north, a block
    // a level up right south of you (#274): over them from 36 degrees, seen whole from 58, the window cut the stone round you: "ugly")
    const cuts = !p.free && api.force === null && !roof && (hidN ? (cutHidAt = api.n, true) : cutBareAt && api.n - cutHidAt < HOLD);   // (open, it stays while the land hides you from the surface's pitch: along a ridge's foot a low column shut it for a frame, a flicker: hd_vanish)
    // (A HOLE: land north of you over your level, come into where the land itself hides you (MOST: a shaft's bottom) or a roof covers you; then a quarter of you hidden
    // (PART) keeps it, up a dug stair to its last step. Never from the eye's tilt alone: a moment of cover (a forced window, the hold) in a dip a level deep (.64 of
    // you hidden, between PART and MOST) leaves no hole, and the eye comes back, #732)
    // (PART is a hole's: land north of you too, over your level. On an open hillside climbing south (#70) a terrace two tiles on hid you whole (the cut, rightly), then PART held the cut open on every terrace after it, where a step a level up covered your legs and half of you showed: grey see-through terraces under the open sky)
    // (hidAt: hidden stays hidden for the window's hold, 18 drawn frames after the land last hid you: along a hill's foot a low column shut the window for a frame or two: a flicker)
    // (PART: where the eye looks down no steeper (in a hole, or land south of you taller than the eye can look over), land over a quarter of you is enough: cut, not half of you one px in two. At 64 degrees a room 4 deep hid half of you, no window, the floor at your feet under its south wall)
    bareAt = bare; cutBareAt = cuts; const cov0 = p.free ? false : api.force !== null ? api.force > 0 : roof || bare, cov = cov0 || (api.force === null && api.n - covAt < HOLD); api.tiltKept = (bare && !hidT) || (cov && !cov0);   // (tiltKept: hidden no more, the eye kept tilted by the hold alone: tests, waits.py rest)
    const cutB = p.free ? false : api.force !== null ? api.force > 0 : roof || cuts, aim = cutB || api.force !== null ? null : HdLevel.aim(P, eyeRise(cam.pitch), MOST), cut0 = cutB || !!aim, cut = cut0 || (api.force === null && api.n - cutAt < HOLD);   // (the window's: cov tilts the eye)
    const kS = eye.pitch(cov, b0, dt);   // (the eye's pitch, from the cover alone: hd_eye.js)
    const W = aim || P, WC = aim || C;
    const own = alsoOwn(HdLevel.own(W, WC.roof, cut0), F, L, cut0 && hidM && !roof && !aim);   // (the window's boxes that are yours before your space is found: your tile and the covered ones you came from)
    api.aim = aim;   // (aim: build mode's cursor under the land, #466: the window is on its cell, the eye and its tilt stay yours: hd_level.js aim)
    if (cov0) covAt = api.n; if (cut0) cutAt = api.n;   // (the window shuts 18 drawn frames after the land last hid you, and the eye's tilt)
    const st = opening(cut, dt);
    return {H0, wet, t0, P, L, Lf, tx, ty, F, C, dep, roof, w, h, V, bare: bare || (cutB && !roof), hole, cutB, aim, cut, kS, WC, own, st};
  }
  // (bare, returned: land or a wall hides you under the open sky: the window's tiles there, the land made with it)
  function opening(cut, dt) {
    grow = cut ? Math.min(CAP, grow + dt / GROW * CAP) : Math.max(0, grow - dt / GROW * CAP); api.u = grow / CAP;   // (u: how open the window is as this file counts it; the painter eases its own, vox_style.js)
    return cut ? CAP : 0;
  }
  // THE LAND MADE round you (vox_style.js steps), a few ms a frame, and the picture held after a jump until it is
  function making(p, now, {tx, ty, F, L, V, st, bare, aim, cut, hole, roof}) {
    eng = eng || VoxStyle.create(Object.assign({}, Voxels.host, {paintTop: shore, sunk: (x, y, f) => cutBareAt && HdLevel.veils(x, y, f, eng.at), models: (x, y, cz) => { const a = Models.at(x, y), b = thingZ(x, y) > cz ? null : HdThings.at(x, y); return a && b ? a.concat(b) : a || b; },
      chunkKey: (x0, y0, n) => { let c = built.get(x0 + "," + y0); if (!c || c[0] !== Floors.ver) { let f = ""; for (let y = y0; y < y0 + n && !f; y++) for (let x = x0; x < x0 + n; x++) if (Floors.any(x, y)) { f = "f"; break; } if (built.size > 2000) built.clear(); built.set(x0 + "," + y0, c = [Floors.ver, f]); } const fl = c[1];   // (what stands in a chunk hangs on the hour, what is built, open doors; where you are only if something is built in it: a roof over your head is open. And on the blocks of the world that have come, its own and the ones beside it)
        return (fl ? keyNear : keyFar) + fl + [[0, 0], [-1, 0], [n, 0], [0, -1], [0, n]].map(([i, j]) => (blockOf(x0 + i, y0 + j) ? 1 : 0)).join(""); }}), cfg);   // (what is built and put down: small 3D pieces, hd_things.js)
    if (eng.lost) { eng.forget(); key = ""; }   // (a tile that changed: drawTile, below: its chunk alone is made again. It was the whole land, and all its paints, at every change)
    keyNear = HdThings.key(); keyFar = HdThings.key(false); const rx = V.rx, also = F.slice(1); const k = [tx, ty, also.join(";"), L, st, bare, keyNear, eng.stamp, rx, south, R, aim ? [aim.tx, aim.ty, aim.L].join(":") : ""].join(); api.box = [tx - rx, ty - R, tx + rx, ty + Math.min(R, south + 1)]; api.far = [Math.floor((tx - R - 40) / 8) * 8, Math.floor((ty - R - 40) / 8) * 8, Math.ceil((tx + R + 41) / 8) * 8 - 1, api.box[3]];   // (box: the tiles of the land made round the eye: the water's picture covers its water, voxels.js still; far: and its far patches, to the horizon: their blocks are asked for, state.js)
    // (A FREE EYE, the first screen's island, nobody there: no space of its own, no x-ray window. Its level is the meadow's; over a terrace the search found "your space under the land": a hole in the hill, the window's dark back, a black tile beside a tree)
    const wg = cut ? CAP : 0; if (wg !== wantG) { wantG = wg; since = now; sinceF = 0; sinceMs = Infinity; } if (since) sinceF++;   // (since: when land came over you or left; api.lag: ms from then to the land made with your space's window, or with none; api.lagF: frames, that one the first; api.lagMs: the fewest ms a frame of them gave the land's making, its budget below, whatever was used of it)
    if (k !== key && !gen) { gen = eng.steps(tx, ty, L, {r: R, rx, rs: south + 1, deep: 20, sea: SEA_L, win: p.free || (!st && !bare) ? null : st ? (aim ? {at: [aim.tx, aim.ty, aim.L]} : hole || roof ? {} : Object.assign({also}, SPACE_A)) : Object.assign({also}, SPACE_A)}); key = k; genG = st; hurry = st !== shownG; api.build = 0; api.builds++; genAt = come(tx, ty) ? [tx, ty] : null; genC = [tx, ty]; }   // (one land at a time: the next is made when this one is done)
    // (the land being made keeps up with you: a tile or two behind, 2.5 ms a frame; more as it falls behind, 12 at the most. A slow phone's sprint left it 15 tiles back, the screen's edge past it: the far land's coarse slabs round you. api.hold: a number, that many steps a frame instead (0: held), for a test to stand between two of them whatever a frame's length; null: by the ms. api.step(): one step now, between frames; the land made, the next frame shows it)
    const behind = gen && genC ? Math.max(Math.abs(tx - genC[0]), Math.abs(ty - genC[1]), shownC ? Math.max(Math.abs(tx - shownC[0]), Math.abs(ty - shownC[1])) : 0) : 0;
    if (gen) { const b0 = performance.now(), cap = p.rush && warm <= 0 ? 0 : p.rush ? 24 : held ? 12 : Math.max(hurry || st ? 5 : 2.5, Math.min(12, 2.5 * (behind - 1))); let n = 0; api.back = behind; if (since) sinceMs = Math.min(sinceMs, cap); while (api.hold === null ? performance.now() - b0 < cap : n++ < api.hold) if (gen.next().done) { gen = null; break; } api.build = Math.max(api.build, performance.now() - b0); slice1 = performance.now() - b0; api.slice = Math.max(api.slice, slice1); spent += slice1; api.water = eng.water;   // (the chunks that are new or changed, a tile a step, 2.5 ms a frame (5 under the land); what was drawn stays till it is done)
      if (!gen) { shownG = genG; landAt = genAt; shownC = genC; api.landMs = spent; spent = 0; if (genG === wantG && since) { api.lag = performance.now() - since; api.lagF = sinceF; api.lagMs = sinceMs; since = 0; } } }
    // NEVER THE LAND UNPAINTED: after a teleport, waking again, arriving, the picture on the screen stays as it was (no new frame: the land, you, the words) until a land made HERE is done, with the blocks
    // round you come (2.5 s at the most). For 0.3 to 1 s the trees and you stood on the backdrop's flat grey and the sea's blue band, the land not made yet
    // (only after a JUMP: more than 3 tiles in one frame, or the first. Walking it never holds: on a slow phone a land took a second, you ran 12 tiles meanwhile, and the picture stood still most of a sprint)
    // (the 2.5 s count only while no land is being made, `gen`: a land on its way is waited for however long it takes. Counted from the jump,
    // a land of over 2.5 s on a slow machine let the hold go and the backdrop showed until it came: #553)
    if (!wasAt || Math.abs(tx - wasAt[0]) > 3 || Math.abs(ty - wasAt[1]) > 3) jump = true; wasAt = [tx, ty];
    held = jump && !p.free && (!landAt || Math.abs(landAt[0] - tx) > 8 || Math.abs(landAt[1] - ty) > 8); if (!held) heldAt = 0; else if (!heldAt || gen) heldAt = now; if (held && now - heldAt > 2500) held = false; if (!held) jump = false;
  }
  // THE PICTURE: the land with what stands in it drawn on whole art px, the marks and the words over it
  function frame(p, now, dt, {t0, tx, ty, L, Lf, w, h, roof, C, dep, cutB, aim, kS, bare, WC, own}, {fill, left, camL, list, snap, sky, light}) {
    // ON WHOLE ART PX: the eye looks at you as you are (no rounding of where), then the whole picture is moved by under a px so that a place of the land by you (an anchor: kept while you go east or
    // west, and up or down a step) falls on a whole px, and your body (rounded to a px as every sprite is) stays on the same px of the screen. Up or down a step the land goes a whole px a frame at the most
    // (the eye a px or two behind, caught up after). (The eye's place was rounded to 1/16 tile and 1/16 level: the land went a fraction of a px a frame, drawn 0, 1 or 2 px on, and your body a px up and down on a phone)
    const shake = p.free ? 0 : fallShake(now);   // (a fall that hurt shakes the ground: whole art px, jump.js; the setting's Shake)
    const pin = p.free ? null : (pr) => { const b = pr(p.x + .5, p.y + .5, Lf), fx = b[0] - Math.round(b[0]), fy = b[1] - Math.round(b[1]);
      const g = Leap.on() ? Leap.level()[0] : L, sank = ancG !== null && g !== ancG && !Leap.on() && !Leap.gliding() && p.x === p.tx && p.y === p.ty; ancG = g; if (!anc || anc[1] !== ty || Math.abs(anc[0] - tx) > 12 || Math.abs(anc[2] - camL) > 8 || sank) anc = [tx, ty, g, null, null];   // (at the level of the ground you stand on, as your feet; made again there when the ground under you changes while you stand (dug or laid under you; not a step, walked or jumped: through a step it is kept, and the land goes whole px): it was made at the eye's level, which glides a px a frame after a teleport, and kept through drops of up to 8 levels. Levels from your feet, nearer the eye or farther, the next step up moved the land by you 0.965 px a frame, then -0.035 (a level), 0.93 then -0.07 (two): a swim of the whole picture, "0.965 instead of 1", one run in eight: a player woken on a hill, the test's meadow laid a level under them.)
      const o = pr(anc[0] + .5, anc[1] + .5, anc[2]), want = Math.round(o[1] - fy), cap = Math.max(1, Math.round(dt * 60));
      const oy = anc[3] === null || anc[4] !== cam.pitch || Math.abs(want - anc[3]) > 24 ? want : anc[3] + Math.sign(want - anc[3]) * Math.max(Math.min(cap, Math.abs(want - anc[3])), Math.abs(want - anc[3]) - 2);   // (a tilt, a fall, a jump of the eye: as it is. A sprint up a stair: never more than 2 px behind)
      anc[3] = oy; anc[4] = cam.pitch; return [Math.round(o[0] - fx) - o[0], oy - o[1] + shake]; };
    if (warmOn && warm >= 3 && gen) { reachOf(tx, ty, w, h, now); api.ms = performance.now() - t0; return; }   // (the first screen's island, all made but its land, under the wait: nothing to draw, the land made 24 ms a frame)
    let pic = eng.draw({w, h, cam, at: [p.x + .5, p.y + .5, camL + .5], pin, bend: api.bend, t: now / 1000, light,
      water: typeof waterCv !== "undefined" && waterView ? {canvas: waterCv, x: waterView.x, y: waterView.y, ver: Voxels.wver} : null, dep: WC.dep, own, rim: WC.rim, under: (api.under = Light.earth(HdEase.of("under", HdLevel.cover.dep > 3))), sky: bare || !!(aim && !aim.roof), hid: (api.hid = !p.free && cutB ? 1 : 0), win: api.nowin ? 0 : 1, edge: api.edge, sprites: api.landOnly ? [] : api.omit ? list.filter((s) => !s || !api.omit(s)) : list,   /* (api.omit: tests, a sprite to leave out of the picture) */ way: WayShow.land(), ghosts: api.landOnly ? [] : pieces(list), hour: () => lamps.hour(w, h, list, kS)});   // (hid 0: the land in front hides no more than your legs (a step a level up just south of you): it is in front of them, the step's edge over you at your waist, not one px in two of you over it: "it looks like I am above the border but I am under". Higher: you show through it. What stands (a tree, a bush, a rock, a creature, another player) is not land: it covers you whole, #729)
    if (!pic) { if (pic === null) noGL = true; else api.lost = true; api.ms = performance.now() - t0; return; }   // (false: the land's context lost, none given yet: the last picture stays, see `lost`)
    seen = {tx, ty, L, rim: C.rim, top: eye.tilt > .5 && !cutB, ks: eyeRise(cam.pitch), k: zoom / artPx(), me: list.find((q) => q.top), list, at: [snap(p.x + .5), snap(p.y + .5), Lf]}; View.set((x, y, z) => eng.at(x, y, z), list); eye.lines(tx, ty, L + dep, [snap(p.x + .5), snap(p.y + .5), Math.round(camL * 16) / 16 + .5], w, h, dt);   // (eased: the pitch's tilt, a quarter of a second; the edge, climbing, goes down with you, never in a jump)   // (the horizon is the surface's, however deep you are)   // (at: where the eye looks: you, to a px of the land: your own name is written from there)
    api.faces = eng.faces; api.models = eng.models;
    if (fill) { const w0 = warm; warm += w0 === 0 || !left ? 1 : 0; if (w0 === 0) { api.ms = performance.now() - t0; return; } }
    if (!fill) reachOf(tx, ty, w, h, now);   // (not while the first screen's first pictures are made: the reach looks at (R + 40)² places, a sixth of such a frame on a phone)
    // the land's picture over the backdrop on the world's own canvas, at the art's own size (hd_view.js): put together only when one of them is new; under a roof the sky stays as a band over the earth's far edge
    api.held = held; if (held) { api.ms = performance.now() - t0; return; }   // (the last picture stays: see `held`)
    api.drew = HdView.show({w, h, pic, marks: HdView.marks(() => written(p, now, false)), fresh: eng.fresh, sky, runs: seaRuns(w, tx, ty, [snap(p.x), snap(p.y), L, h, cam.pitch].join())});
    wrote = HdView.words(() => written(p, now, true), now);
    api.ms = performance.now() - t0;
  }
  // REACH: the tiles of land the picture shows, [x0, y0, x1, y1] (a column in two, from the south: a top over all the nearer ones' and on the picture), every half second. The server tells of who is there (state.js)
  let reachT = -1e9; api.reach = null;
  function reachOf(tx, ty, w, h, now) { if (now - reachT < 500) return; reachT = now; let x0 = tx, y0 = ty, x1 = tx, y1 = ty, d0 = 0;
    for (let ya = -1e9, z0 = topAt(tx, ty); d0 < 40; d0++) { const a = eng.at(tx + .5, ty + d0 + .5, z0); if (!a || a[1] <= ya || ya > h) break; ya = a[1]; }   // (south as far as the rows go down the picture: past the eye they come back up)
    for (let dx = -R - 40; dx <= R + 40; dx += 2) { let sky = 1e9; for (let dy = d0; dy >= -R - 40; dy--) { const c = Voxels.host.column(tx + dx, ty + dy); if (!c || !c.length) continue; const a = eng.at(tx + dx + .5, ty + dy + .5, c[c.length - 1]); if (!a || a[1] >= sky) continue; sky = a[1];
      if (a[0] >= 0 && a[0] <= w && a[1] >= 0 && a[1] <= h) { x0 = Math.min(x0, tx + dx); x1 = Math.max(x1, tx + dx); y0 = Math.min(y0, ty + dy); y1 = Math.max(y1, ty + dy); } } }
    api.reach = [x0 - 1, y0, x1 + 1, y1]; }
  // THE X-RAY WINDOW'S TILES as this frame's picture has them, and what stands over the land's cut: the marks, what stands and the pointer read them
  function windowTiles() {
    let wmV = -1, wm = new Map(); const winMap = () => { const w = eng ? eng.win : null; if (!w || !w.n || w.on <= 0) { if (wm.size) wm = new Map(); wmV = -1; return wm; } if (w.tiles !== wmV) { wmV = w.tiles; wm = new Map(); for (const [x, y, lo, hi] of w.tiles) { const k = x + "," + y, o = wm.get(k); wm.set(k, o ? [Math.min(o[0], lo), Math.max(o[1], hi)] : [lo, hi]); } } return wm; };   // (the window's tiles now: "x,y" -> [floor, ceiling])
    const winRect = () => { let r = null; for (const [x, y, lo, hi] of eng.win.tiles) for (const z of [lo, hi + 1]) for (const [a, b] of [[x, y], [x + 1, y], [x, y + 1], [x + 1, y + 1]]) { const s = eng.at(a, b, z); if (s) r = r ? [Math.min(r[0], s[0]), Math.min(r[1], s[1]), Math.max(r[2], s[0]), Math.max(r[3], s[1])] : [s[0], s[1], s[0], s[1]]; } return r; };   // (the window's box on the screen, art px: its boxes' corners, floor and ceiling)
    // a tile's height as the picture shows it: the land's top; in the window your space's floor, and the top of the wall beside it (its ceiling's height): the aim's corners go there, not up on the meadow over it
    const shown = (x, y) => { const t = topAt(x, y), m = winMap(), b = m.get(x + "," + y); if (b) return Math.min(t, b[0]); for (const [dx, dy] of [[0, 1], [1, 0], [-1, 0], [0, -1]]) { const n = m.get((x + dx) + "," + (y + dy)); if (n && n[1] < t) return n[1]; } return t; };
    return {winMap, winRect, shown};
  }
  const {winMap, winRect, shown} = windowTiles();
  // WHAT TESTS AND OTHER FILES ASK THE LOOK (api): where you and what stands are drawn, the window, the land's making
  function answers() {
    // what is under the pointer (client px): the nearest top drawn there, as the land shows it (in the x-ray window: your space's floors, the land over them is not drawn)
    Object.defineProperty(api, "level", {get: () => [seen ? seen.L : null, eye.camL, seen ? seen.at[2] : null, 0, seen ? seen.rim : null]});   // (tests: your level as the picture has it, the eye's, yours between two tiles, how much you are lifted in a hole and its rim)
    api.forget = () => { if (eng) { eng.forget(); key = ""; } };   // (tests: the land and its paints wiped, as when the paints ran out (eng.lost), at once: while a land is being made too)
    api.spaceAt = (x, y) => (eng ? eng.spaceAt(x, y) : null); api.winAt = (x, y) => winMap().get(x + "," + y) || null;   // (tests: a tile of your space, vox_style.js; a tile of the window: [floor, ceiling])
    // for what is drawn in the marks pass by others (buildghost.js): an art px there (u), a place's px (at), and is a place behind land as the eye sees it (land south of it over the eye's line to it: eyeRise levels a tile)
    api.markOf = (x, y, z) => api.screenOf(x, y, z);   // (where a mark of yours is)
    api.listed = () => (seen ? seen.list : []).filter((s) => !s.top).map((s) => [s.x, s.y, s.z, s.canvas._h, s.canvas._v, s.fx, s.fy, s.d ? "body" : s.tx !== undefined ? "thing" : "other"].join()).join(" | ");   // (tests: what stood in the last picture's list besides you, its place and its picture's version)
    api.drawnAt = (q) => { const s = seen && seen.list.find((o) => o.q === q); return s ? s.z : null; };   // (the level a body is drawn at: tests)
    api.art = () => (seen ? {u: zoom / seen.k, view: eng.mver + "|" + zoom / seen.k + "|" + cam.pitch, at: api.markOf, behind: (x, y, Z0) => { const z = Z0, k = eyeRise(cam.pitch), y0 = Math.floor(y); for (let d = 1; d <= 8; d++) if (topAt(Math.floor(x), y0 + d) > z + (y0 + d - y) * k) return true; return false; }, wall: (x, y, z) => { const f = HdLevel.wall(x, y, z, seen); return f ? (X, Y, Z) => api.screenOf(...HdLevel.wallAt(X, Y, Z, seen, f)) : null; },
      body: seen.me ? HdLevel.body(seen.me, api.screenOf(seen.me.x, seen.me.y, seen.me.z), zoom / seen.k) : null, sprite: seen.me ? seen.me.canvas : null} : null);   // (wall: a cell in the wall between the eye and you -> where its places are drawn, hd_level.js wallAt; body: your sprite's box; sprite: its canvas)
    api.hidden = (x, y, Z0) => !!seen && !!eng && HdLevel.behind(x, y, Z0, eyeRise(cam.pitch));   // (a body hidden to its head by what stands south of it: hd_level.js)
    api.screenOf = (x, y, z) => (eng && seen ? View.at(x, y, z) : null);   // (view.js: the one place a place of the world is put on the screen)
    api.stands = () => (seen ? seen.list.filter((s) => s.tx !== undefined && !s.q).map((s) => [s.tx, s.ty, s.z]) : []);   // (tests: what stands, drawn this frame: [its tile, the level it stands at])
    api.read = (...a) => HdView.read(...a); api.bodies = () => (seen ? seen.list.filter((s) => s.q && !s.top).map((s) => [s.q.e.kind, s.z]) : []); api.bare = () => (eng && seen ? eng.bare(Math.max(0, Math.ceil(eye.hy) + 2)) : 0); api.raw = () => (eng ? eng.raw() : 0); api.fades = () => (seen ? seen.list.filter((s) => s.fade !== undefined).map((s) => [s.tx, s.ty, s.fade]) : []); api.blank = () => eng && eng.blank(); Object.defineProperty(api, "units", {get: () => eng && eng.units}); Object.defineProperty(api, "why", {get: () => eng && eng.why}); Object.defineProperty(api, "wrote", {get: () => wrote}); Object.defineProperty(api, "made", {get: () => (eng ? eng.made : 0)}); Object.defineProperty(api, "work", {get: () => (eng ? eng.work : null)}); Object.defineProperty(api, "paints", {get: () => (eng ? eng.paints : null)});   // (units: the longest step of each kind of the land's making; why: why the last frame was drawn again; made: chunks made by the last land)   // (px under the horizon where no land is drawn)
  }
  answers();
  // A FRAME (render.js frame): begin, before the game's own step: is this look live (WebGL 2, and you or an eye in the world); end, after it: this look's picture.
  api.begin = () => {
    const on = api.on && !noGL && !!(api.eye || ents.get("agent" + myId)); api.live = on && Voxels.engine.ready(); api.drew = wrote = false; slice1 = 0;
    // LOST: the GPU took a context back (the sky's: VoxGL; the land's: vox_style.js) and gives no new one yet (asked again once a second): the last picture stays on the screen as it was.
    // (It was hidden, or the land drawn from its dead canvas: the whole world gone, the page's dark behind it, until the GPU gave one: "the whole world sometimes disappears")
    api.lost = on && !api.live && !!HdView.el && HdView.el.style.display === "block";
    // WAKING UP: in the world, the world not yet having sent you (its next tick, 0.1 to 0.3 s): the last picture (the first screen's island) stays, as when lost.
    // (The look had nobody to look at: it hid its picture, and the page's dark brown was the world under the bar and the welcome: "the world black after joining")
    api.wait = !on && !!me && myId !== null && !ents.get("agent" + myId) && !!HdView.el && HdView.el.style.display === "block";
    // NO PICTURE CAN BE MADE (WebGL 2 missing: none given at all): said, in a panel (index.html #nogl). (It was the page's dark, and the classic picture's chips and smoke on it: all that was left of that picture)
    const none = api.on && !api.live && !api.lost && !api.wait && (noGL || !Voxels.engine.ready()); if (none !== api.none) { api.none = none; $("nogl").style.display = none ? "block" : "none"; if (none && $("boot")) $("boot").style.display = "none"; }   // (...and the wait for the first picture is over: none comes)
  };
  api.end = (now, t0) => { if (api.live) after(); else if (!api.lost && !api.wait) HdView.hide(); HdView.perf(now, performance.now() - t0, api.drew, eng ? eng.calls : 0, slice1, wrote); };
  api.touch = (x, y) => { if (eng) eng.touch(x, y); };   // (a tile of the land drawn again: its chunk of this land is made again, its paints painted again)
  api.touchBox = (x0, y0, x1, y1) => { if (eng) eng.touchBox(x0, y0, x1, y1); };   // (a block come in at once: every tile of it as drawn again, tiles.js)
  api.wet = (x, y) => { if (eng) eng.wet(x, y); };   // (water that ran there: its chunk alone made again, flow.js)
  return api;
})();
