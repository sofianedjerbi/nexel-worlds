// VOX: the land in a "2.5D" look (the game's HD look, hd.js). It names no global of the game: the host is the
// engine's own (vox_engine.js: column, paintTop, paintFront, rock, water, waterTop; chunkKey(x0, y0, n): what stands in a chunk hangs on; sunk(x, y, f): a tile under the open sky, its floor at f, is in a hole of the land and hidden from the eye: the window is on it).
// Drawn at the art's own size (one px of the canvas = one art px; the page shows that canvas zoom times bigger),
// every face painted from the tileset: a top by paintTop, a side by paintFront (its cfg.up rows, never stretched).
//   VoxStyle.create(host, cfg) -> {build(x, y, L, o), steps(...) (the same over frames), touch(x, y), draw(view) -> canvas, win, cost, faces, fresh, calls, paints: the shown sheet's {mean: the lost paint's colour, floors: floor paints made, n, free, cap, shown(place), held(place): the shown land or the one being made has it, making, slot(key, paint)}}
//   o (build): {r: tiles round, rx, rs: columns across and rows south shown, deep: levels under your feet, sea: the far sea's level,
//              win: {reach}: land hides you: your space is looked for, and the boxes of the x-ray window on it (vox_style_land.js), or none}
//   view: {w, h, cam: {kind: "persp"|"iso"|"obl", pitch, fov, yaw}, at: [x, y, z], bend, dep: levels of land over your floor, light: {amb, lr, day,
//          fog: [near, far], fogc: [r, g, b], clear, rim, sun: how dark the sun's shadows are, 0..1}, water: {canvas, x, y, ver},
//          own: [[x, y, lo, hi, sky]...] boxes of the window that are yours whatever the search found (your tile, where you came from), rim: the level of the land round your hole (the depth told in the window, vox_style_glsl.js), sky: land under the open sky hides you (its tiles of your space are in the window), hid: 0: what land hides of you is not drawn at all (in a hole seen from above you are drawn at its rim: hd.js lift); 1: blocks hide you and the window is open: you are drawn whole in it, hole: 0..1: you are in a hole of the land looked at from above (its open walls get the strata too),
//          t, sprites: [{canvas, x, y, z, fx, fy, on: stands on the land, lie: lies flat on the land at level z (its canvas a px an art px of it), drawn after the water, zh: the level its depth is taken at, if not z}] (its foot at px (fx, fy) of its canvas, drawn px for px; canvas._v: goes up when its picture changed),
//          way: {on: Map "x,y" -> level, dim, key} | null (a way shown: `light`; its floors are in the window too), win: 0 | 1: the x-ray window shut or open (whole, from one frame to the next), sect: [, , , the dark behind the land]: the tone behind the window,
//          hour: {wash: [r, g, b, a], lit: canvas | tint: [r, g, b]} the hour's light, laid here over what is drawn and not over the air, or a
//          function giving it, called once this frame's matrix is set: its lamps are placed (at) where this frame draws them}
// What a frame costs the GPU: the land is ONE list (the chunks' faces, what stands, the far land, the frame's ghosts at its end), the shadows one, the water one;
// the sprites are one list from one sheet of their pictures (a picture is sent when it changed, not each frame); a frame that is the last one again is not drawn at all (fresh: false).
const VoxStyle = (() => {
  const H = VoxStyleGLSL.H, C = 16, AW = VoxStyleGLSL.AW, SL = AW / C, N = VoxStyleLand.N, {SW, SV6} = VoxStyleSprites;
  const {VS, SV, SF} = VoxStyleGLSL, {FS} = VoxStyleFS;      // (the shaders: vox_style_glsl.js, the land's fragment one: vox_style_fs.js)
  function mul(a, b) { const r = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; r[i * 4 + j] = s; } return r; }
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  function look(e, c) { const z = norm(sub(e, c)), x = norm(cross([0, 1, 0], z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]); }
  const gp = (x, y, z) => [x, z * H, y], same = (a, b) => { if (!a || !b || a.length !== b.length) return false; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false; return true; };
  const sameN = (a, an, b, bn) => { if (!a || !b || an !== bn) return false; for (let i = 0; i < an; i++) if (a[i] !== b[i]) return false; return true; }, sameW = (a, b) => !!b && sameN(a.f, a.n, b.f, b.n);   // (the first n numbers of two kept buffers; a writer {f, n})
  const firstOff = (a, b) => { for (let i = 0; i < a.n; i++) if (!b || i >= b.n || a.f[i] !== b.f[i]) return i; return -1; };
  // THE PAINT SHEET: the places of the paints (A shown, B being made), and the land that asks for them (vox_style_land.js)
  const sheetOf = (K, host, cfg, dirty) => {
    // the paints: A the ones the land now drawn was made with (and what is drawn each frame over it: shadows, ghosts), B the ones of a land being made (A's and its new ones; after a wipe from none); B becomes A when that land is done
    // (B is made when the land being made first asks for a paint A has not: a land made again with nothing new in it copies nothing)
    // (FULL while a land is made: the places of the paints that land does not use (used: the ones it asked for and the ones of the chunks it keeps) are given again, theirs first wiped; the chunks
    // and far patches made with them are let go (land.evicted). Not all wiped and the whole land made again from none: that comes every second or so walking: 4096 places, a land some 2000)
    // (CAP: the places the land's paints may take; the last one, CAP itself, is kept for a paint asked for when the sheet shown is full
    //  (overs): it took the last place a face of the land shown still named, drawn with another paint until the land was made again)
    const CAP = SL * SL - 1;   // (shown: the places the land shown uses; asked: the frame each place was last asked for outside a land's making)
    function evict() { land.farKeep(); for (const [k, v] of K.B.slots) if (!K.used.has(v)) K.B.slots.delete(k); K.B.free = []; for (let i = CAP - 1; i >= 0; i--) if (!K.used.has(i)) K.B.free.push(i); K.B.full = true; land.evicted((v) => K.used.has(v)); }   // (the far patches of this land kept with their places: vox_style_land.js farKeep)
    // (a place for a paint asked outside a land's making (a ghost, a moving shadow, the window's section) while the shown sheet is full: one the
    // shown land does not use and no other such paint was given this frame. They all took the last place: every one drew the paint of the last to
    // ask, your shadow under you a block of another's paint, dark over you till the land was made again from none (hd_sun, #106). None: undefined.
    // Nor one the land being made (B, over frames) uses; and if it holds that paint too, it lets it go there, to its free ones: the making would use it later with
    // the ghost's px on the GPU, never sent again at the swap (only B.add is). The place is the land's or the ghost's, never both)
    const loose = (S) => { for (const [k, v] of S.slots) if (v !== CAP && !K.shown.has(v) && !K.used.has(v) && K.asked.get(v) !== K.fno) { S.slots.delete(k); if (K.B && K.B.slots.get(k) === v) { K.B.slots.delete(k); K.B.free.push(v); } return v; } };
    const wipeAt = (S, s) => { const at = (s / SL | 0) * C * AW + (s % SL) * C; for (let j = 0; j < C; j++) S.px.fill(0, at + j * AW, at + j * AW + C); };
    function slot(key, paint) {
      if (K.mk && !K.B) { const s0 = K.fromNone ? undefined : K.A.slots.get(key); if (s0 !== undefined) { K.used.add(s0); return s0; }
        if (K.fromNone) { K.spare.fill(0); K.B = {slots: new Map(), px: K.spare, add: [], full: true, n: 0, free: []}; } else { K.spare.set(K.A.px); K.B = {slots: new Map(K.A.slots), px: K.spare, add: [], full: false, n: K.A.n, free: K.A.free.slice()}; } }
      const S = K.mk ? K.B : K.A; let s = S.slots.get(key); if (s !== undefined) { if (K.mk) K.used.add(s); else K.asked.set(s, K.fno); return s; }   // (mk: the land being made is asking)
      if (S.n >= CAP && !K.mk && S.free.length) { s = S.free.pop(); const at = (s / SL | 0) * C * AW + (s % SL) * C; for (let j = 0; j < C; j++) S.px.fill(0, at + j * AW, at + j * AW + C); }   // (a place given again: see evict)
      else if (S.n >= CAP && !K.mk) { K.overs++; s = loose(S); if (s !== undefined) wipeAt(S, s); else { s = CAP; for (const [k0, v0] of S.slots) if (v0 === s) { S.slots.delete(k0); break; } if (!K.over) K.over = K.lost = true; } }   // (the sheet of the land now SHOWN is full, and a paint is asked for outside a land's making (the window's section, a ghost): it takes the last place, and the land is made again from none behind the picture (lost). Its paints are not all wiped at once: every face of the land shown would read an empty paint for the second the making takes, painted one earth brown: "the whole meadow brown, seen once")
      else { if (S.n >= CAP && !S.free.length) evict();
        if (S.n < CAP) s = S.n++; else if (S.free.length) { s = S.free.pop(); const at = (s / SL | 0) * C * AW + (s % SL) * C; for (let j = 0; j < C; j++) S.px.fill(0, at + j * AW, at + j * AW + C); }
        else { K.spills++; S.slots.clear(); S.px.fill(0); S.n = 0; K.spill = true; K.B.full = true; s = S.n++; } K.used.add(s); }   // (the land being made uses all 4096: its own paints go, never the shown land's; it is made again, steps)
      S.slots.set(key, s); const at = (s / SL | 0) * C * AW + (s % SL) * C; paint(S.px, at, AW); { const q = S.px[at + 7 * AW + 7]; if (key.endsWith("mfl")) K.floors++; else if ((q >>> 24) > 127) for (let i = 0; i < 3; i++) K.mean[i] += ((q >> 8 * i & 255) / 255 - K.mean[i]) * .03; } if (!K.mk) dirty.push(s); else K.B.add.push(s); return s;   // (the mean is of the land you see: a floor hidden under a block, key's "fl" mark, does not move it; a new paint is sent alone: the whole sheet, a million px, was sent again for each)
    }
    const land = VoxStyleLand.create(host, cfg, {SL, C, slot, unslot(k) { K.A.slots.delete(k); if (K.B) K.B.slots.delete(k); }, use(l) { for (const v of l) K.used.add(v); }, get mk() { return K.mk; }, start(ag) { K.fromNone = K.wipe || ag; K.wipe = false; if (K.fromNone) K.wipes++; K.B = null; K.spill = false; K.used = new Set(); return K.fromNone; }, spill: () => K.spill});
    return {CAP, slot, land};
  };
  // THE CONTEXT (WebGL 2): made, and made again when lost; the lists of faces on the GPU; the sprites and the light that draw with it
  const contextOf = (K, cfg, {bufs, U, cnt, projTo, PJ}) => {
    // A LOST CONTEXT (a phone's tab put away, its GPU's memory wanted, the GPU reset): a new canvas and context, made the next frame (then once a second till one is given), everything sent again
    // from what is kept here (the faces' lists, the paints' px): the land comes back as it stood, not gone for good with the sky and the names left ("sometimes the map disappears")
    function start() {
      if (K.gl && K.gl.isContextLost()) { K.gl = null; K.was = true; K.tried = 0; }   // (lost before its event came: not a frame drawn on a dead canvas)
      if (K.gl) return true; if (K.was && performance.now() - K.tried < 1000) return false;
      const c = document.createElement("canvas"), g = c.getContext("webgl2", {antialias: false, depth: true, stencil: true, preserveDrawingBuffer: true}); if (!g) { K.tried = performance.now(); return false; }
      c.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (K.gl === g) { K.gl = null; K.was = true; K.tried = 0; } }); K.el = c; K.gl = g;
      const keep = K.was ? {land: bufs.land.stat, shade: bufs.shade.stat, water: bufs.water.stat} : null; for (const k in U) delete U[k];
      const prog = (vs, fs, names) => { const p = K.gl.createProgram(); for (const [ty, s] of [[K.gl.VERTEX_SHADER, vs], [K.gl.FRAGMENT_SHADER, fs]]) { const sh = K.gl.createShader(ty); K.gl.shaderSource(sh, s); K.gl.compileShader(sh); if (!K.gl.getShaderParameter(sh, K.gl.COMPILE_STATUS)) throw new Error(K.gl.getShaderInfoLog(sh)); K.gl.attachShader(p, sh); } names.forEach((n, i) => K.gl.bindAttribLocation(p, i, n)); K.gl.linkProgram(p); return p; };
      K.pr = prog(VS, FS, ["p", "uv", "a", "e"]); K.sp = prog(SV, SF, ["p", "uv", "s", "k"]); K.W_ = VoxStyleWin.create(K.gl); K.W2 = VoxStyleWin.create(K.gl, 5); [K.tex, K.wtx, K.ltx, K.atx, K.stx] = [0, 0, 0, 0, 0].map(() => K.gl.createTexture());
      // a list of faces on the GPU: what was made (stat) and after it room for what changes by the frame (its tail)
      for (const k of ["land", "shade", "water", "spr"]) { const b = bufs[k] = {buf: K.gl.createBuffer(), vao: K.gl.createVertexArray(), n: 0, cap: 0, stat: new Float32Array(0)}; K.gl.bindVertexArray(b.vao); K.gl.bindBuffer(K.gl.ARRAY_BUFFER, b.buf);
        (k === "spr" ? [[3, 0], [2, 12], [1, 20], [2, 24]] : [[3, 0], [2, 12], [4, 20], [1, 36]]).forEach(([sz, off], i) => { K.gl.enableVertexAttribArray(i); K.gl.vertexAttribPointer(i, sz, K.gl.FLOAT, false, (k === "spr" ? SV6 : N) * 4, off); }); }
      K.gl.bindVertexArray(null); K.gl.activeTexture(K.gl.TEXTURE1); K.gl.bindTexture(K.gl.TEXTURE_2D, K.atx); K.gl.texImage2D(K.gl.TEXTURE_2D, 0, K.gl.RGBA, SW, SW, 0, K.gl.RGBA, K.gl.UNSIGNED_BYTE, null); near(); K.gl.activeTexture(K.gl.TEXTURE0);
      if (keep) { fill(bufs.land, keep.land, K.far); fill(bufs.shade, keep.shade, new Float32Array(0)); fill(bufs.water, keep.water, new Float32Array(0)); cnt.ghost = cnt.shade2 = 0;
        K.stale = true; K.again = true; K.wat = null; GLOW.lost(); K.wKey = ""; K.lastU = K.lastS = K.lastG = K.lastD = null; SPR.reset(); }
      return true;
    }
    const near = () => { for (const [a, b] of [[K.gl.TEXTURE_MIN_FILTER, K.gl.NEAREST], [K.gl.TEXTURE_MAG_FILTER, K.gl.NEAREST], [K.gl.TEXTURE_WRAP_S, K.gl.CLAMP_TO_EDGE], [K.gl.TEXTURE_WRAP_T, K.gl.CLAMP_TO_EDGE]]) K.gl.texParameteri(K.gl.TEXTURE_2D, a, b); };
    function fill(b, stat, tail) {   // (stat: null: the same, only its tail changed)
      K.gl.bindBuffer(K.gl.ARRAY_BUFFER, b.buf); if (stat) b.stat = stat; b.n = b.stat.length;
      if (stat || b.n + tail.length > b.cap) { b.cap = b.n + tail.length + 8192; K.gl.bufferData(K.gl.ARRAY_BUFFER, b.cap * 4, K.gl.DYNAMIC_DRAW); K.gl.bufferSubData(K.gl.ARRAY_BUFFER, 0, b.stat); }
      if (tail.length) K.gl.bufferSubData(K.gl.ARRAY_BUFFER, b.n * 4, tail);
    }
    const cat = (...l) => { let n = 0; for (const a of l) n += a.length; const d = new Float32Array(n); n = 0; for (const a of l) { d.set(a, n); n += a.length; } return d; };
    // the sprites (vox_style_sprites.js) and the light of your space (vox_style_glow.js)
    const SPR = VoxStyleSprites.create({projTo, PJ, up: cfg.up, get wmap() { return K.wmap; }, get wrim() { return K.wrim; }});
    const GLOW = VoxStyleGlow.create({get gl() { return K.gl; }, get stx() { return K.stx; }, near, sameN, get space() { return K.space; }});
    return {start, near, fill, cat, SPR, GLOW};
  };
  // A LAND MADE, over frames (vox_style_land.js steps), then sent
  const makingOf = (K, {land, start, fill, cat, GLOW, bufs, cnt, units, dirty}) => {
    function build(...a) { for (const _ of steps(...a)); }
    function* steps(...a) {   // (a tile a step: the caller spreads it over frames; only while it runs do the paints asked for go to the land being made)
      const t0 = performance.now(), g = land.steps(...a); let r;
      for (let u0 = t0, what = "first";;) { K.mk = true; try { r = g.next(); } finally { K.mk = false; } const u1 = performance.now(); units[what] = Math.max(units[what] || 0, u1 - u0); if (r.done) break; yield; u0 = performance.now(); what = r.value || "tile"; }   // (units: the longest step of each kind, ms: what a frame can be held by)
      const tS = performance.now(), R = r.value, q = R.parts; K.space = R.space; { const wj = R.win.join(), kd = R.win.kind || 0; K.swap(wj, R.win, kd); } GLOW.poke(); K.clip = R.clip; K.wet = R.wet; K.far = q.far; K.made = R.made;   // (the window's boxes: all that changes when your space does, and sent only then; no face of the land is made again for it)
      if (start()) { fill(bufs.land, cat(q.main, q.floor, q.model), K.far); fill(bufs.shade, q.shade, new Float32Array(0)); fill(bufs.water, cat(q.water, q.sea), new Float32Array(0)); }
      else if (bufs.land) { bufs.land.stat = cat(q.main, q.floor, q.model); bufs.shade.stat = q.shade; bufs.water.stat = cat(q.water, q.sea); }   // (no context: the GPU took it back and gives none yet. The land made is kept as what the lists hold, and the context given next is filled with it (start: keep). The look's key is this land's, so nothing asks for it again: without it a hill laid meanwhile is on the page, your level and the eye on it, and the picture stays the flat meadow under you, #551)
      Object.assign(cnt, {main: (q.main.length + q.floor.length) / N, model: q.model.length / N, far: K.far.length / N, shade: q.shade.length / N, water: (q.water.length + q.sea.length) / N});
      if (K.B) { K.spare = K.A.px; if (K.B.full || K.B.add.length > 500) K.stale = true; else dirty.push(...K.B.add); K.A = {slots: K.B.slots, px: K.B.px, n: K.B.n, free: K.B.free}; K.B = null; K.over = false; }   // (only the paints this land added are sent)
      K.shown = K.used;   // (the places this land uses: a paint asked outside a making never takes one, loose)
      K.again = true; K.lastG = K.lastD = null; K.cost = performance.now() - t0; units.send = Math.max(units.send || 0, performance.now() - tS);
    }
    return {build, steps};
  };
  // THE EYE: the camera's matrix, and a place's px through it
  const viewOf = (K) => {
    // the camera: px of the canvas a tile is across at the eye's target = 16 (one art px a px)
    function matrix(v) {
      const c = v.cam, at = gp(...v.at), RW = v.w, RH = v.h;
      if (c.kind === "obl") return {m: new Float32Array([32 / RW, 0, 0, 0, 0, 32 / RH, -1 / 60, 0, 0, -32 / RH, -1 / 60, 0, -32 / RW * at[0], 32 / RH * (at[2] - at[1]), (at[2] + at[1]) / 60, 1]), eye: [at[0], at[1] + 40, at[2] + 40]};
      const yaw = (c.yaw || 0) * Math.PI / 180, p = c.pitch * Math.PI / 180, dir = [Math.sin(yaw) * Math.cos(p), Math.sin(p), Math.cos(yaw) * Math.cos(p)];
      if (c.kind === "iso") {
        const eye = at.map((a, i) => a + dir[i] * 60), hw = RW / 32, hh = RH / 32;
        return {m: mul(new Float32Array([1 / hw, 0, 0, 0, 0, 1 / hh, 0, 0, 0, 0, -2 / 119, 0, 0, 0, -121 / 119, 1]), look(eye, at)), eye};
      }
      const t = Math.tan(c.fov * Math.PI / 360), d = RH / (32 * t), eye = at.map((a, i) => a + dir[i] * d), n = .5, f = 200;
      const P = new Float32Array(16); P[0] = 1 / t / (RW / RH); P[5] = 1 / t; P[10] = (f + n) / (n - f); P[11] = -1; P[14] = 2 * f * n / (n - f);
      const m = mul(P, look(eye, at)); if (!v.pin) return {m, eye};
      // (v.pin(pr) -> [dx, dy]: px to move the whole picture by, land and sprites alike, pr(x, y, z): a place's px as drawn without it. The caller puts the land on whole px with it)
      const [dx, dy] = v.pin((x, y, z) => { const q = gp(x, y, z), w = m[3] * q[0] + m[7] * q[1] + m[11] * q[2] + m[15]; return [((m[0] * q[0] + m[4] * q[1] + m[8] * q[2] + m[12]) / w * .5 + .5) * RW, (.5 - (m[1] * q[0] + m[5] * q[1] + m[9] * q[2] + m[13]) / w * .5) * RH]; });
      const kx = 2 * dx / RW, ky = 2 * dy / RH; for (const i of [0, 4, 8, 12]) { m[i] += kx * m[i + 3]; m[i + 1] -= ky * m[i + 3]; } return {m, eye};
    }
    const PJ = new Float64Array(3);   // (projTo: a place's clip coordinates into PJ, no array made (a few hundred a frame); project: the same as a new array, for a caller that keeps it)
    const projTo = (m, x, y, z, eye) => { const p0 = x, p1 = (z - K.lastB[0] * (eye ? VoxStyleGLSL.sink(K.lastB[1] - 1 - y) : VoxStyleGLSL.sinkAt(K.lastB[1] - 1, y)) / H) * H, p2 = y,   // (sunk with the bend north of you, as the shader sinks the land: what stands there stood in the air past the bend, and the aim was off)
      w = m[3] * p0 + m[7] * p1 + m[11] * p2 + m[15]; PJ[0] = (m[0] * p0 + m[4] * p1 + m[8] * p2 + m[12]) / w; PJ[1] = (m[1] * p0 + m[5] * p1 + m[9] * p2 + m[13]) / w; PJ[2] = (m[2] * p0 + m[6] * p1 + m[10] * p2 + m[14]) / w; return PJ; };
    const project = (m, x, y, z) => { projTo(m, x, y, z); return [PJ[0], PJ[1], PJ[2]]; };
    // THE CIRCLE OF SIGHT (#716, the owner 12-24): when blocks hide you, those between the eye and your space go away inside a circle round your drawn body: clear to SIGHT_CLEAR art px, gone from the land at SIGHT_FADE, in between its opacity
    // rises from 0 to 1, one value a px (vox_style_glsl.js lens). The same constants in every place, never cut to a tile, a room or a wall. ce: how open it is, eased over EASE s from the window's being open (K.wxr): opening and shutting
    // move the same opacity. ci: its centre (gl px, y up) and the two radii, from where your body is drawn (view.sight: [x, y, feet's level]); K.wxrP: the mask and the passes are on while it is open or easing
    const SIGHT_CLEAR = 24, SIGHT_FADE = 48, BODY_UP = 10, EASE = .15;
    function circleOf(v, m, RW, RH) {
      const t = v.t || 0, dt = K.ceT === undefined ? 0 : Math.max(0, Math.min(.25, t - K.ceT)); K.ceT = t;
      const to = K.wxr > 0 ? 1 : 0, ce = to > K.ce ? Math.min(1, K.ce + dt / EASE) : to < K.ce ? Math.max(0, K.ce - dt / EASE) : K.ce; K.ce = ce; K.kt = Math.min(1, K.kt + dt / EASE); K.wxrP = K.wxr > 0 || ce > 0 ? 1 : 0;
      const b = v.sight || v.at; projTo(m, b[0], b[1], b[2]);
      return [[Math.round((PJ[0] * .5 + .5) * RW), RH - Math.round((.5 - PJ[1] * .5) * RH) + BODY_UP, SIGHT_CLEAR, SIGHT_FADE], ce];
    }
    // the circle's opening the NEXT draw (at time t, seconds) will have: the same easing as circleOf, read without moving it. What stands is listed before the picture is drawn (hd.js), and a window that
    // turned on in the last draw has its circle open in this one: a thing listed with the old opening (shut) was drawn in the open circle for a frame (#731)
    const ceAt = (t) => { const dt = K.ceT === undefined ? 0 : Math.max(0, Math.min(.25, t - K.ceT)), to = K.wxr > 0 ? 1 : 0; return to > K.ce ? Math.min(1, K.ce + dt / EASE) : to < K.ce ? Math.max(0, K.ce - dt / EASE) : K.ce; };
    return {matrix, PJ, projTo, project, circleOf, ceAt};
  };
  // WHAT THE PROGRAMS TAKE this frame: their uniforms, and every number of it kept to tell a frame like the last (draw: why)
  const uniformsOf = (K, cfg, {GLOW, UB, Z40, NOTINT}) => {
    const uP = (x) => { K.ub[K.uq++] = x; }, uA = (a) => { for (let i = 0; i < a.length; i++) K.ub[K.uq++] = a[i]; };
    // what the land's and the sprites' programs are given for this frame (u, us: their uniforms by name)
    function setUniforms(u, us, {v, L, RW, RH, m, eye, lamp, ci, ce, wv, rimz, cpx, hw}) {
      const gl = K.gl;   // (the context of this frame: start gave it, nothing here changes it)
      gl.uniformMatrix4fv(u("m"), false, m); gl.uniform1i(u("t"), 0); gl.uniform1i(u("wt"), 2); gl.uniform1i(u("gw"), 3); gl.uniform1i(u("mk"), 4); gl.uniform1i(u("mk2"), 5); gl.uniform1f(u("kt"), K.kt); gl.uniform1f(u("xr"), K.wxrP); gl.uniform3fv(u("go"), GLOW.sorg); gl.uniform3fv(u("lamp"), [lamp[0], lamp[1] + .6, lamp[2]]); gl.uniform3fv(u("eye"), eye);   // ("gw", not "st": the sprites' names are kept under "s" + name)
      gl.uniform3fv(u("em"), K.mean); gl.uniform3fv(u("ctr"), lamp); gl.uniform1f(u("bend"), v.bend || 0); gl.uniform2f(u("vpx"), RW, RH); gl.uniform3fv(u("fogc"), L.fogc); gl.uniform4fv(u("cl"), K.clip);
      { const f1 = (n, x) => gl.uniform1f(u(n), x); f1("lr", L.lr); f1("day", L.day); f1("amb", L.amb); f1("fn", L.fog[0]); f1("ff", L.fog[1]); f1("rim", L.rim); f1("wa", L.wa ?? .62); f1("dep", v.dep || 0); f1("sun", L.sun ?? 1); f1("shp", 0); f1("cd", GLOW.cdv); f1("rz", rimz); f1("ud", v.under || 0); }
      gl.uniform4fv(u("wtn[0]"), L.wtint || Z40); gl.uniform4fv(u("wv"), wv); gl.uniform4fv(u("ci"), ci); gl.uniform1f(u("ce"), ce); gl.uniform1f(u("cp"), 0); gl.uniform4fv(u("hwash"), hw); gl.uniform1f(u("hmix"), 0);
      gl.useProgram(K.sp); gl.uniform1i(us("t"), 1); gl.uniform1i(us("mk"), 4); gl.uniform2f(us("nf"), .5, 200); gl.uniform4fv(us("ci"), ci); gl.uniform1f(us("ce"), ce); gl.uniform4fv(us("hwash"), hw); gl.useProgram(K.pr);
    }
    // the numbers this frame's painter takes, into the writer the last frame drawn is not in (draw keeps it: lastU)
    function numbers({v, L, RW, RH, m, eye, lamp, wv, ci, ce, rimz, cpx, hr}) {
      const un = UB[K.lastU === UB[0] ? 1 : 0]; K.ub = un.f; K.uq = 0;   // (every number the painter takes, into the buffer the last frame drawn is not in)
      uP(RW); uP(RH); uA(m); uA(eye); uA(lamp); uP(v.bend || 0); uA(L.fogc); uP(L.lr); uP(L.day); uP(L.amb); uP(L.fog[0]); uP(L.fog[1]); uP(L.rim); uP(L.wa ?? .62); uP(v.dep || 0); uP(L.sun ?? 1);
      uA(L.wtint || Z40); uA(wv); uA(ci); uP(ce); uA(K.clip); uA(L.clear); uP(L.ca ?? 1); uP(GLOW.sver); uA(GLOW.sorg); uP(K.wxrP); uP(K.W_.ver); uP(K.kt); uP(K.W2.ver); uP(rimz); uP(cpx); uP(v.under || 0);
      if (hr) { uP(1); uA(hr.wash); uA(hr.tint || NOTINT); uP(hr.lit ? (hr.lit._v === undefined ? NaN : hr.lit._v) : -1); } else uP(0); un.n = K.uq;
      return un;
    }
    return {setUniforms, numbers};
  };
  // WHAT DRAW SENDS before it paints: the x-ray window's boxes, the new paints, pictures and water
  const sendOf = (K, host, cfg, {near, row, dirty}) => {
    // draw's x-ray window for this frame: its boxes (W_), how open it is (wxr) -> the level of the land round your hole and the px a level of it
    function windowOf(v) {
      const own = (v.own || []).filter((b) => (v.sky || !b[4]) && !K.winL.some((t) => t[0] === b[0] && t[1] === b[1] && t[2] <= b[2] && t[3] > b[2])), winA = (own.length ? K.winL.concat(own) : K.winL).filter((t) => v.sky || !t[4]);   // (a tile of your space under the open sky only while land hides you there (v.sky, hd_level.js hides): the shaft you stepped out of had its south wall cut away, its floor drawn where it projects, south of its rim: "a drawer")   // (view.own: boxes that are yours whatever the last land's search found: your tile, where you came from: the window is on you the frame land covers you, not when the search is done)
      const rimz = v.rim === undefined ? v.at[2] - .5 : v.rim, cpx = cfg.up * Math.cos(v.cam.pitch * Math.PI / 180), sn = 16 * Math.sin(v.cam.pitch * Math.PI / 180), per = (t) => Math.max(1, Math.min(48, (rimz - t[3]) * cpx)) / sn, gn = rimz + "," + cpx;
      // (view.rim: the level of the land round your hole. per(t): how far north a box's rim reaches on the screen, the ground over its ceiling seen from this eye (cpx px a level, 48 px at most): the rim's depth (ba, vox_style_win.js), what stands in your space is drawn against)
      const mask = winA, tilesA = winA, wk = K.winN + "|" + (v.way ? v.way.key : "") + "|" + own.join() + "|" + gn; const apply = () => { if (wk !== K.wKey && (winA.length || K.wxr <= 0)) { K.wKey = wk; K.wmap = new Map(tilesA.map((t) => [t[0] + "," + t[1], [t[2], t[3]]])); const roofed = (x, y, lv) => { const c = host.column(x, y); return !!c && c.length > 0 && c[c.length - 1] > lv; }; const way = v.way && winA.length ? [...v.way.on].map(([k, lv]) => { const [x, y] = k.split(",").map(Number); return [x, y, lv, lv + 2]; }).filter((b) => roofed(b[0], b[1], b[2])) : []; if (K.xf) { K.W2.set(K.W_.tiles, per, K.W_.boxes); K.kt = 0; K.xf = false; } K.W_.set(tilesA.concat(way), per, mask.concat(way)); }   // (shut: the last window's boxes stay, the mask off) (the way's floors under the land only: under the open sky its marks are seen as they are. Along a river in a gorge they would be a path of boxes one tile wide through the bank: slivers of it left standing in the hole)
        K.wxr = K.W_.n && v.win && winA.length ? 1 : 0; };   // (the window open or shut whole, never part of it: applied when the frame is drawn (draw), so the next frame's things (hd_stands.js) and its picture read the same window)
      return {rimz, cpx, apply};
    }
    // draw's new paints, pictures and water sent to the GPU before it paints (the land's sheet, the sprites', the water's)
    function sendPaints(v, S, W, wup) {
      const gl = K.gl;   // (the context of this frame: start gave it, nothing here changes it)
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, K.tex);
      if (K.stale) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, AW, AW, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(K.A.px.buffer)); near(); K.stale = false; dirty.length = 0; }
      if (dirty.length) { const rows = new Map(); for (const sl of dirty) { const j = sl / SL | 0, i = sl % SL, r = rows.get(j); if (r) { r[0] = Math.min(r[0], i); r[1] = Math.max(r[1], i); } else rows.set(j, [i, i]); }   // (new paints: each row of the sheet's slots in one piece, not a piece a paint)
        for (const [j, [i0, i1]] of rows) { const w = (i1 - i0 + 1) * C; for (let k = 0; k < C; k++) row.set(K.A.px.subarray((j * C + k) * AW + i0 * C, (j * C + k) * AW + i0 * C + w), k * w); gl.texSubImage2D(gl.TEXTURE_2D, 0, i0 * C, j * C, w, C, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(row.buffer, 0, w * C * 4)); } dirty.length = 0; }
      if (wup) { gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, K.wtx); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, W.canvas); near(); K.wat = [W.x, W.y, W.canvas.width, W.canvas.height, v.t || 0, W.ver]; }   // (with where it stood then)
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, K.stx); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, K.wtx); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, K.atx);
      for (let i = 0; i < S.un; i++) { const c = S.ups[i]; gl.texSubImage2D(gl.TEXTURE_2D, 0, c._a.x, c._a.y, gl.RGBA, gl.UNSIGNED_BYTE, c); }
      gl.activeTexture(gl.TEXTURE0);
    }
    return {windowOf, sendPaints};
  };
  // THE FRAME PAINTED
  const paintOf = (K, {bufs, cnt, U, near, setUniforms, NOWASH}) => {
    // draw's painting of the frame, once what it is made of is sent: the land, the shadows, the sprites, the water, the hour's light
    function paintFrame({v, L, RW, RH, m, eye, lamp, hr, ci, ce, wv, rimz, cpx, S, hw}) {
      const gl = K.gl;   // (the context of this frame: start gave it, nothing here changes it)
      gl.useProgram(K.pr); const u = (n) => U[n] || (U[n] = gl.getUniformLocation(K.pr, n)), us = (n) => U["s" + n] || (U["s" + n] = gl.getUniformLocation(K.sp, n));
      setUniforms(u, us, {v, L, RW, RH, m, eye, lamp, ci, ce, wv, rimz, cpx, hw});
      const go = (b, from, n) => { if (n > 0) { gl.bindVertexArray(b.vao); gl.drawArrays(gl.TRIANGLES, from, n); K.calls++; } };
      go(bufs.land, 0, cnt.main + cnt.model + cnt.far + cnt.ghost);   // (the land, what stands in it as boxes, the far land, the ghosts: one list)
      gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniform1f(u("hmix"), 1);
      // the shadows: each px of the land shaded once, however many lie on it (a stencil): first all their full px, then their soft rims where no full one lies
      gl.enable(gl.STENCIL_TEST); gl.stencilFunc(gl.NOTEQUAL, 1, 1); gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);
      for (let rimp = 0; rimp < 2; rimp++) { gl.uniform1f(u("shp"), rimp); go(bufs.shade, 0, cnt.shade + cnt.shade2); } gl.disable(gl.STENCIL_TEST);
      gl.depthMask(true); gl.disable(gl.BLEND); gl.uniform1f(u("hmix"), 0);
      // the sprites: px for px, their foot snapped to a whole px (you are never lost: under the land the window is on you, behind it you show through it)
      gl.bindBuffer(gl.ARRAY_BUFFER, bufs.spr.buf); gl.bufferData(gl.ARRAY_BUFFER, S.d, gl.STREAM_DRAW, 0, S.n);   // (its first S.n numbers: the buffer is kept, and longer)
      const run = (g) => { const R = S.runs[g], rn = S.rn[g]; if (!rn) return; gl.useProgram(K.sp); gl.uniform1f(us("xr"), g === 1 ? 0 : K.wxrP); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, K.atx);
        for (let ri = 0; ri < rn; ri += 3) { const from = R[ri], n = R[ri + 1], how = R[ri + 2];
          if (how === 1 && v.hid !== 0 && K.wxrP > 0) { gl.depthMask(false); gl.depthFunc(gl.GREATER); gl.uniform1f(us("hid"), 2); go(bufs.spr, from, n); gl.uniform1f(us("hid"), 0); gl.depthFunc(gl.LEQUAL); }   // (YOU ARE BEHIND blocks and the window is open: inside its mask you are drawn whole, over it not at all; the x-ray is the one look for a body hidden, #729)
          go(bufs.spr, from, n); gl.depthMask(true); }
        gl.activeTexture(gl.TEXTURE0); gl.useProgram(K.pr); };
      run(0);
      gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniform1f(u("hmix"), 1);
      go(bufs.water, 0, cnt.water);
      gl.blendFuncSeparate(gl.ONE_MINUS_DST_ALPHA, gl.ONE, gl.ONE_MINUS_DST_ALPHA, gl.ONE); gl.uniform1f(u("hmix"), 0); gl.uniform1f(u("wu"), 1); go(bufs.water, 0, cnt.water); gl.uniform1f(u("wu"), 0);   // (and under what it left half there: whole where nothing is behind it, vox_style_glsl.js)
      gl.depthMask(true); gl.disable(gl.BLEND); run(3);
      if (S.me) run(1); run(2);
      if (K.wxrP > 0 && ce > 0) {   // the land the circle took away, last: only the nearest of its px counts (a pass lays their depth, a second paints at that depth), each laid by the circle's opacity over what stands behind it (you, what stands, the floor of your space)
        gl.uniform1f(u("cp"), 1); gl.colorMask(false, false, false, false); go(bufs.land, 0, cnt.main + cnt.model);
        gl.colorMask(true, true, true, true); gl.depthMask(false); gl.depthFunc(gl.EQUAL); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.uniform1f(u("hmix"), 1); gl.uniform1f(u("cp"), 2);
        go(bufs.land, 0, cnt.main + cnt.model);
        gl.uniform1f(u("cp"), 0); gl.uniform1f(u("hmix"), 0); gl.disable(gl.BLEND); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); }
      if (hr) {   // the hour's light, here and not on a canvas of the page's (not four of them laid on each other every frame, the last cut out by this picture: slow on a phone, and a phone can draw such chains wrong): a wash of the hour's colour where something is drawn, then all of it times the light's picture (the lamps in it)
        const quad = (t, sf, df) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.blendFuncSeparate(sf, df, gl.ZERO, gl.ONE); go(bufs.spr, S.quad, 6); }, one = (t, c, k) => { if (k !== t._k) { gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([c[0], c[1], c[2], 255])); near(); t._k = k; } };
        gl.useProgram(K.sp); gl.uniform1f(us("xr"), 0); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.activeTexture(gl.TEXTURE1); gl.uniform4fv(us("hwash"), NOWASH);   // (the wash is on every px already, in the shaders: the light's picture takes none)
        if (hr.lit) { const k = "c" + hr.lit._v; if (hr.lit._v === undefined || K.ltx._k !== k) { gl.bindTexture(gl.TEXTURE_2D, K.ltx); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, hr.lit); near(); K.ltx._k = k; } quad(K.ltx, gl.DST_COLOR, gl.ZERO); }
        else if (hr.tint) { one(K.ltx, hr.tint, hr.tint.join()); quad(K.ltx, gl.DST_COLOR, gl.ZERO); }   // (hour.tint: the light one colour all over)
        gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0); gl.useProgram(K.pr);
      }
    }
    return paintFrame;
  };
  // A FRAME: what it is made of, then sent and painted, or the last one kept when nothing changed
  const drawOf = (K, host, cfg, P) => {
    const {land, slot, start, fill, cat, SPR, GLOW, matrix, project, circleOf, windowOf, sendPaints, numbers, paintFrame, bufs, cnt, dirty, GW, DW, NOWASH} = P;
    function draw(v) {
      K.fno++;
      if (!start()) return K.was ? false : null; GLOW.light(v.t || 0, v.way || null);   // (false: lost, none given yet: the host keeps its last picture, hd.js lost; null: no WebGL 2 at all)
      const t0 = performance.now(), L = v.light, RW = v.w, RH = v.h, W = v.water, sized = K.el.width !== RW || K.el.height !== RH;
      if (sized) { K.el.width = RW; K.el.height = RH; }
      const {m, eye} = matrix(v); if (!sameN(m, 16, K.lastM, 16) || K.lastB[0] !== (v.bend || 0) || K.lastB[1] !== v.at[1]) K.mver++; K.lastM = m; K.lastB = [v.bend || 0, v.at[1]]; const lamp = gp(...v.at), hr = typeof v.hour === "function" ? v.hour() : v.hour;   // (mver: goes up when where a place is drawn (at) changes: marks drawn from it are kept till then)
      // what this frame is made of, before anything is sent: the ghosts and the moving shadows (view.ghosts: [[x, y, box]...], made each frame), the sprites, every number the painter takes
      const gh = GW[K.lastG === GW[0] ? 1 : 0], sd = DW[K.lastD === DW[0] ? 1 : 0]; gh.n = sd.n = 0; for (const g of v.ghosts || []) land.model(g[0], g[1], g[2], g[2].shade ? sd : gh);   // (into the writer the last frame drawn is not in: GW, DW)
      const [ci, ce] = circleOf(v, m, RW, RH); K.sightC = {x: ci[0], y: RH - ci[1], r0: ci[2], r1: ci[3], ce};   // (the circle of sight: where it is on the screen and how open, eased; eng.sight: the picture's px, y down, for what stands, hd_stands.js)
      const wup = !!(W && W.canvas && W.canvas.width && K.wet && (!K.wat || (W.ver !== undefined ? W.ver !== K.wat[5] : Math.abs((v.t || 0) - K.wat[4]) > .1 || !v.t)));   // (the water's picture: when the host made a new one (ver), ten times a second; with no water in the land, never)
      const wv = W && W.canvas && W.canvas.width && K.wet ? (wup ? [W.x, W.y, W.canvas.width, W.canvas.height] : K.wat.slice(0, 4)) : [0, 0, 0, 0];
      const {rimz, cpx, apply} = windowOf(v); K.wxrD = K.wxr;
      try {
      K.wrim = rimz; let S = SPR.list(v, m, K.lastS); if (!S) { SPR.reset(); S = SPR.list(v, m, K.lastS); if (!S) return K.el; }
      const un = numbers({v, L, RW, RH, m, eye, lamp, wv, ci, ce, rimz, cpx, hr});
      const gSame = sameW(gh, K.lastG), dSame = sameW(sd, K.lastD);
      K.why = K.again ? "land" : sized ? "size" : K.stale || dirty.length ? "paints" : S.un ? "pictures" : wup ? "water" : !gSame ? "ghosts" : !dSame ? "shadows" : !sameN(S.d, S.n, K.lastS, K.lastSn) ? "sprites" : !sameW(un, K.lastU) ? "view " + firstOff(un, K.lastU) : "";   // (why this frame is drawn again; "": it is the last one)
      if (!K.why) { K.fresh = false; K.cost = performance.now() - t0; return K.el; }   // (nothing changed: the picture drawn last frame is this frame's)
      K.again = false; K.fresh = true; K.lastU = un; K.lastS = S.d; K.lastSn = S.n; K.calls = 0;
      if (!gSame) { fill(bufs.land, null, cat(K.far, gh.f.subarray(0, gh.n))); K.lastG = gh; cnt.ghost = gh.n / N; } if (!dSame) { fill(bufs.shade, null, sd.f.subarray(0, sd.n)); K.lastD = sd; cnt.shade2 = sd.n / N; }
      if (K.wxrP > 0) { K.W_.pass(m, lamp, v.bend || 0, RW, RH); if (K.kt < 1) K.W2.pass(m, lamp, v.bend || 0, RW, RH); }
      const ca = L.ca ?? 1, hw = hr && hr.wash[3] > .004 ? [hr.wash[0] / 255, hr.wash[1] / 255, hr.wash[2] / 255, hr.wash[3]] : NOWASH;   // (the hour's wash: in the shaders, on each px as it is drawn, vox_style_fs.js; what is cleared takes it as a px laid whole does)
      K.gl.viewport(0, 0, RW, RH); K.gl.clearColor(...L.clear.map((c, i) => c * (1 - hw[3]) + hw[i] * hw[3] * ca), ca); K.gl.clearStencil(0); K.gl.clear(K.gl.COLOR_BUFFER_BIT | K.gl.DEPTH_BUFFER_BIT | K.gl.STENCIL_BUFFER_BIT); K.gl.enable(K.gl.DEPTH_TEST); K.gl.depthFunc(K.gl.LEQUAL); K.gl.disable(K.gl.CULL_FACE); K.gl.disable(K.gl.BLEND); K.gl.depthMask(true);
      sendPaints(v, S, W, wup);
      paintFrame({v, L, RW, RH, m, eye, lamp, hr, ci, ce, wv, rimz, cpx, S, hw});
      K.gl.bindVertexArray(null); K.cost = performance.now() - t0;
      return K.el;
      } finally { apply(); }   // (the window this frame found is the next frame's, for its things and its picture alike)
    }
    return draw;
  };
  function create(host, cfg) {
    // (a frame's numbers into kept writers {f, n}, two of each, the one the last frame drawn is not: the ghosts', the moving shadows', the painter's uniforms (ub, uq: the one being written))
    const wr = (k) => [{f: new Float32Array(k), n: 0}, {f: new Float32Array(k), n: 0}], GW = wr(4096), DW = wr(4096), UB = wr(512), Z40 = new Float32Array(40), NOWASH = [0, 0, 0, 0], NOTINT = [-1, -1, -1];
    // (all that a frame, a land's making or a lost context changes, kept here for the parts that change it: K)
    const K = {el: null, lastM: null, lastB: [0, 0], gl: null, pr: null, sp: null, tex: null, wtx: null, ltx: null, atx: null, stx: null, space: null, W_: null, wxr: 0, wxrD: 0, wxrP: 0, ce: 0, kind: 0, xf: false, kt: 1, ceT: undefined, wKey: "", winL: [], winN: 0, winJ: "", stale: true, cost: 0, spill: false, wipe: false, mk: false, lost: false, wat: null, fresh: true, calls: 0, why: "",
      wmap: new Map(), wrim: 0, over: false, mean: [.6, .66, .38], floors: 0, clip: [-1e9, 1e9, -1e9, 1e9], wet: 0, far: new Float32Array(0), made: 0, again: true, lastU: null, lastS: null, lastG: null, lastD: null, hk: "", lk: "",
      ub: UB[0].f, uq: 0, lastSn: 0, mver: 0,
      wipes: 0, spills: 0, overs: 0, A: {slots: new Map(), px: new Uint32Array(AW * AW), n: 0, free: []}, B: null, spare: new Uint32Array(AW * AW), fromNone: false, used: new Set(), shown: new Set(), asked: new Map(), fno: 0,
      was: false, tried: 0};
    // (the window's boxes of the new land: when your space changes kind (a doorway, a tunnel's mouth) the old ones stay in K.W2 for one ease, the land going from the old picture to the new px by px, the circle open all along)
    K.swap = (wj, win, kd) => { if (kd && K.kind && kd !== K.kind && K.ce > 0) K.xf = true; if (wj !== K.winJ) { K.winJ = wj; K.winL = win; K.winN++; } if (kd) K.kind = kd; };
    const dirty = [], row = new Uint32Array(AW * C), U = {}, units = {}, cnt ={main: 0, model: 0, far: 0, ghost: 0, shade: 0, shade2: 0, water: 0}, bufs = {};
    const {CAP, slot, land} = sheetOf(K, host, cfg, dirty), {matrix, PJ, projTo, project, circleOf, ceAt} = viewOf(K);
    const {start, near, fill, cat, SPR, GLOW} = contextOf(K, cfg, {bufs, U, cnt, projTo, PJ}), {build, steps} = makingOf(K, {land, start, fill, cat, GLOW, bufs, cnt, units, dirty});
    const {setUniforms, numbers} = uniformsOf(K, cfg, {GLOW, UB, Z40, NOTINT}), {windowOf, sendPaints} = sendOf(K, host, cfg, {near, row, dirty});
    const paintFrame = paintOf(K, {bufs, cnt, U, near, setUniforms, NOWASH});
    const draw = drawOf(K, host, cfg, {land, slot, start, fill, cat, SPR, GLOW, matrix, project, circleOf, windowOf, sendPaints, numbers, paintFrame, bufs, cnt, dirty, GW, DW, NOWASH});
    const NONE = [], WIN = {kind: 0, c: null, ce: 0, wp: 0, n: 0, a: 0, on: 0, tiles: NONE, boxes: NONE}, SIGHT_AT = {x: 0, y: 0, r0: 0, r1: 0, ce: 0};   // (win and sightAt: one object each, written over at every read, so a frame's many reads make nothing for the collector to take back; read what you need at once, do not keep the object)
    return {build, steps, start, touch: land.touch, touchBox: land.touchBox, wet: land.wet, get water() { return cnt.water; }, draw, forget() { K.wipe = true; land.clear(); }, get lost() { const l = K.lost; K.lost = false; return l; }, get cost() { return K.cost; },
      get win() { const w = WIN; w.kind = K.kind; w.c = K.sightC; w.ce = K.ce; w.wp = K.wxrP; w.n = K.W_ ? K.W_.n : 0; w.a = K.wxrD; w.on = K.wxr; w.tiles = K.W_ ? K.W_.tiles : NONE; w.boxes = K.W_ ? K.W_.boxes : NONE; return w; },   // (the x-ray window: its boxes [x, y, lo, hi]; a: open (1) or shut (0) in the picture last drawn; on: in the next one (draw: what its things are read by, hd_stands.js))
      spaceAt(x, y) { const sp = K.space, i = sp ? x - sp.x : -1, j = sp ? y - sp.y : -1; return sp && i >= 0 && j >= 0 && i < sp.D && j < sp.D && sp.cls[j * sp.D + i] && sp.lvl[j * sp.D + i] !== -32768 ? [sp.lvl[j * sp.D + i], sp.cls[j * sp.D + i]] : null; },   // (tests: a tile of your space: [its floor's level, 1 walked to | 2 dropped to | 3 dropped from])
      walkAt(x, y) { const sp = K.space, i = sp ? x - sp.x : -1, j = sp ? y - sp.y : -1; return sp && sp.wlk && i >= 0 && j >= 0 && i < sp.D && j < sp.D && sp.wcl[j * sp.D + i] ? [sp.wlk[j * sp.D + i], sp.wcl[j * sp.D + i]] : null; },   // (tests: a floor the walk joins to you, seen or not, as its light is: [its level, 1 walked to | 2 dropped to])
      get stamp() { return land.stamp; }, get work() { return {wipes: K.wipes, spills: K.spills, overs: K.overs, fars: land.fars, forgot: land.forgot, fresh: land.fresh, remade: land.why}; }, get paints() { return {mean: K.mean.slice(), floors: K.floors, n: K.A.n, free: K.A.free.length, cap: CAP, shown: (s) => K.shown.has(s), held: (s) => K.shown.has(s) || K.used.has(s) || (!!K.B && [...K.B.slots.values()].includes(s)), making: !!K.B, slot}; }, get part() { return land.part; },   // (work: lands made again from none, far patches made: tests)
      get made() { return K.made; }, get fresh() { return K.fresh; }, get calls() { return K.calls; }, get why() { return K.why; }, units,
      bare(y0) { const w = K.el ? K.el.width : 0, h = K.el ? K.el.height - y0 : 0; if (!K.gl || w <= 0 || h <= 0) return 0; const b = new Uint8Array(w * h * 4); K.gl.readPixels(0, 0, w, h, K.gl.RGBA, K.gl.UNSIGNED_BYTE, b); let n = 0; for (let i = 3; i < b.length; i += 4) if (!b[i]) n++; return n; },   // (tests: px of the picture from row y0 down where no land is drawn: the backdrop shows there)
      raw() { const w = K.el ? K.el.width : 0, h = K.el ? K.el.height : 0; if (!K.gl || w <= 0 || h <= 0) return 0; const b = new Uint8Array(w * h * 4); K.gl.readPixels(0, 0, w, h, K.gl.RGBA, K.gl.UNSIGNED_BYTE, b); let n = 0; for (let i = 3; i < b.length; i += 4) if (b[i] > 235 && b[i] < 255) n++; return n; }, blank() { K.A.px.fill(0); K.stale = true; },   // (tests: px of the picture drawn from a paint that is not there (the painter marks them: vox_style_glsl.js `raw`); blank: the shown land's paints taken away, as a lost sheet would be)
      at(x, y, z, eye) { if (!K.lastM) return null;   /* (eye: bent as from a corner row of the bend, vox_style_glsl.js sink: the sky's line, hd_eye.js, still as you walk) */ const f = projTo(K.lastM, x, y, z, eye); return [(f[0] * .5 + .5) * K.el.width, (.5 - f[1] * .5) * K.el.height]; }, get sight() { return K.sightC; }, sightAt(t) { const c = K.sightC; if (!c) return c; const o = SIGHT_AT; o.x = c.x; o.y = c.y; o.r0 = c.r0; o.r1 = c.r1; o.ce = ceAt(t); return o; }, get mver() { return K.mver; }, get faces() { return (cnt.main + cnt.model) / 6; }, get models() { return cnt.model / 6; }};
  }
  return {create};
})();
