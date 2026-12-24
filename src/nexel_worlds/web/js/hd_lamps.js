// THE LAMPS of the HD look (hd.js): the hour's light on the land, and each lamp's light in it, as daylight.js Light says them.
//   HdLamps(K) (K: the look's {api: .under the land over you eased, eng, winMap, topAt}) -> hour(w, h, list, k: the eye's climb a tile, relief.js eyeRise)
// THE DARK OF THE EARTH, for HdLamps below: the light under the land, its tones and rings, and where the day comes in
const HdEarth = (() => {
  // UNDER THE LAND (#716, the owner's pick: "Lantern"), whatever the hour, from 4 levels of land over your floor (a step of it over your head: less, the
  // land is drawn as it is, the page's rule 6), in the window only (your space, its floors and the cut's walls; the land outside it is drawn as ever: the
  // meadow round a tunnel, a hill's face by its mouth, the owner's rules): the dark of the earth, the deeper the darker (DEEP: .85 of the day 5 levels
  // down, .2 less a level, .05 at the least), never under DIM (the whole cave you are in stays read, the way you came too: the owner, "I'm blind in that
  // cave"); lit by your lantern (YOU: whole to 3 tiles, a tenth at 9), by every fire, campfire, lit furnace and torch of your space (FIRE: 5 tiles round
  // it, its own glow seen from anywhere on the screen, in your light or not) and by the day at each way out (DAY: a tile of your space under the open sky
  // beside a covered one, 3 tiles round it). Each is [tiles it reaches, tiles lit whole, how lit the last is]
  const DEEP = [.85, .2, .05], DIM = .45, YOU = [9, 3, .1], FIRE = [5, 2, .2], DAY = [3, 1, .3];
  // ...as lamp() lays them: each disc adds its step to all inside it; the light at ring j over the dark's base, two rings a tile (a ring
  // a tile is a step of a seventh: down a passage it reads as a band across the floor, a step up or down where there is none)
  const steps = ([n, full, end], base) => {
    const at = (j) => (j > n ? 0 : Math.max(0, (j <= full ? 1 : 1 - (1 - end) * (j - full) / (n - full)) - base));
    return Array.from({length: 2 * n}, (_, i) => at((i + 1) / 2) - at((i + 2) / 2));
  };
  // the dark of the earth dep levels of land over your floor: the land's own light at 4 and less, near black from 9
  const dark = (dep) => Math.min(1, Math.max(DEEP[2], DEEP[0] - DEEP[1] * (dep - 5)));
  // the ways out of your space round (tx, ty): its tiles under the open sky beside one of it under the land -> [[x, y, its floor]...]
  function waysOut(K, tx, ty) {
    const at = (x, y) => K.eng.spaceAt(x, y), open = (x, y, v) => K.topAt(x, y) <= v[0], out = [];
    const shut = (x, y) => { const n = at(x, y); return !!n && !open(x, y, n); };
    for (let y = ty - 16; y <= ty + 16; y++) for (let x = tx - 20; x <= tx + 20; x++) {
      const v = at(x, y); if (v && open(x, y, v) && (shut(x, y + 1) || shut(x + 1, y) || shut(x - 1, y) || shut(x, y - 1))) out.push([x, y, v[0]]); }
    return out;
  }
  return {DIM, YOU, FIRE, DAY, steps, dark, waysOut};
})();
const HdLamps = (K) => {
  const {DIM, YOU, FIRE, DAY, steps} = HdEarth;
  let lit = null, space = null, deep = null, at = 0;   // (deep: the dark of the earth in your window, eased: a drop of three levels is no flash)
  // the hour's light on the land: the game's own (daylight.js Light: its tint, its wash, a lamp on each of you and each fire, in whole steps), put
  // where this camera puts them. (Not the shader's `day` alone: that leaves the night's land as bright as noon under a night sky.) -> {wash, lit: the
  // light's picture}
  // for the land's own painter to lay over what it draws (vox_style.js `hour`), or nothing at plain day
  const SOFT = Array(24).fill(.01);   // (a lantern under the sky: 24 rings of a hundredth each: none is seen, the light fades out)
  // (the levels of land over you: your tile's own, or, when it is a hole in the roof of the space you stand in (a lit tile in a cave: the kind of your space is under cover), the least of the covered tiles within a tile and a half of you)
  function spaceDep(me) {
    const own = HdLevel.cover.dep, w = K.eng.win;
    if (own > 0 || w.kind !== 2 || !me) return own;
    const near = w.boxes.filter((b) => Math.hypot(b[0] + .5 - me.x, b[1] + .5 - me.y) < 1.5).map((b) => K.topAt(b[0], b[1]) - b[2]).filter((d) => d > 0);
    return near.length ? Math.min(...near) : own;
  }
  function hour(w, h, list, k) {
    const H = Light.now(), {wash, dark} = H, ud = K.api.under || 0;   // (the hour's light: daylight.js Light; ud: the land over you, eased: hd.js)
    if (!ud && wash[3] <= .004 && dark <= .01) return null;
    // (no lamp shows: one colour, a px of it, not a picture the screen's size sent to the GPU every frame of a morning)
    if (!ud && !H.lamps) return {wash, tint: H.lit};
    lit = lit || document.createElement("canvas"); if (lit.width !== w || lit.height !== h) { lit.width = w; lit.height = h; lit._k = ""; }
    const on = lights(list, k), me = list.find((s) => s.top), mouths = ud && me ? HdEarth.waysOut(K, Math.floor(me.x), Math.floor(me.y)) : [];
    const want = HdEarth.dark(spaceDep(me)), t = performance.now(), dt = Math.min(100, Math.max(0, t - at)) / 600; at = t;
    deep = deep === null ? want : deep + Math.max(-dt, Math.min(dt, want - deep));
    const lift = Math.max(deep, DIM);   // (lift: your space's least light)
    const lamps = []; for (const s of on) { const a = K.eng.at(s.x, s.y, s.z); if (a) lamps.push(Math.round(a[0] * 4), Math.round(a[1] * 4), s.lamp); }
    const tone = H.lit.map((c) => Math.round(c + (lift * 255 - c) * ud));
    const sc = K.eng.sight, ring = sc ? [Math.round(sc.x), Math.round(sc.y), Math.round(sc.r0), Math.round(sc.r1), sc.ce.toFixed(3)] : [];
    const lk = [tone, dark.toFixed(3), ud.toFixed(3), lamps, mouths, K.api.builds, K.winMap().size, ring].join(), out = {wash, lit};
    // (the same lamps at the same places: the picture there is this frame's: not painted, not sent again)
    if (lk === lit._k) return out; lit._k = lk; lit._v = (lit._v || 0) + 1;
    // (TWO PICTURES, each with its own light: q the land as it is from outside, with nobody inside; qs your space, what the circle of sight opens on (vox_style.js
    //  circleOf). The space's light (your lamp, the cave's fires, the earth's dark, the day at a way out) never reaches the outer faces of the blocks that close
    //  it: qs is masked by the circle's own share of the land it has opened, one value a px as the shader's lens, and laid over q, so a px outside the
    //  circle is as with you out of the space and the fading edge mixes the two finished colours)
    const q = lit.getContext("2d"); q.globalAlpha = 1; q.globalCompositeOperation = "source-over"; q.fillStyle = `rgb(${H.lit.join()})`; q.fillRect(0, 0, w, h);
    space = space || document.createElement("canvas"); if (space.width !== w || space.height !== h) { space.width = w; space.height = h; }
    const qs = space.getContext("2d"); qs.globalAlpha = 1; qs.globalCompositeOperation = "source-over"; qs.clearRect(0, 0, w, h);
    if (me && ud) {   // (the earth's dark: the window only)
      qs.save(); winPath(qs, Math.floor(me.x), Math.floor(me.y), Infinity); qs.clip(); qs.fillStyle = `rgb(${tone.join()})`; qs.fillRect(0, 0, w, h); qs.restore(); }
    q.globalCompositeOperation = "lighter"; qs.globalCompositeOperation = "lighter";
    for (const [x, y, z] of mouths) {   // (the day's light in at a way out: not cut, it is under the sky)
      const a = K.eng.at(x + .5, y + .5, z);
      if (a && dark < 1) lamp(qs, a[0], a[1], 16 * DAY[0], `rgb(${H.lit.join()})`, (1 - dark) * ud, [0, 0], steps(DAY, lift)); }
    for (const s of on) paint(q, qs, s, H, ud, lift, sc ? sc.ce : 0);
    if (sc && sc.ce > 0) {
      qs.globalCompositeOperation = "destination-in"; const g = qs.createRadialGradient(sc.x, sc.y, 0, sc.x, sc.y, sc.r1);
      g.addColorStop(0, `rgba(0,0,0,${sc.ce})`); g.addColorStop(sc.r0 / sc.r1, `rgba(0,0,0,${sc.ce})`); g.addColorStop(1, "rgba(0,0,0,0)"); qs.fillStyle = g; qs.fillRect(0, 0, w, h);
      q.globalCompositeOperation = "source-over"; q.drawImage(space, 0, 0); }
    q.globalAlpha = 1; return out;
  }
  function lights(list, k) {
    // (a lamp under the open sky that the land south of it hides from the eye lights nothing: a campfire behind a hill lit the hill's face and the
    //  meadow in front, a round glow through the land read as the moon's. HdLevel.over: as a body there is hidden, hd.js. You are never hidden (the
    //  window); one under the land lights only from your space, cut to the window (paint): nothing hidden shows, a torch in a cave you have not reached
    //  lit your tunnel's walls through the rock)
    const wm = K.winMap(), inSpace = (x, y, z) => { const b = wm.get(x + "," + y); return !!b && b[0] <= z && z <= b[1]; };
    return list.filter((s) => { if (!s.lamp || s.top) return !!s.lamp; const x = Math.floor(s.x), y = Math.floor(s.y), z = s.zs ?? s.z;
      return K.topAt(x, y) > z ? inSpace(x, y, z) : HdLevel.over(x, y, z, k) < 1; });
  }
  function paint(qo, qs, s, H, ud, base, ce) {
    // one lamp's light on the picture q: under the land (ud) yours and each fire's rings over the earth's dark (base); the night's, as much as you are
    // not under it
    const a = K.eng.at(s.x, s.y, s.z), cl = s.top ? HdLevel.cover.roof : K.topAt(Math.floor(s.x), Math.floor(s.y)) > (s.zs ?? s.z);   // (cl: not under it)
    // (zs: the ground's level. A step up or down drew you between two levels: the tile's top over that, your lantern was cut to a window there was none of:
    //  gone the time of the step)
    if (s.top) K.api.youLit = !cl || !!K.winMap().size;
    if (!a) return;
    // (a light under the land, your lantern, a fire in your room, lights what the window shows, not the grass over it: a campfire 14 levels down lit a ring on
    //  the meadow. With the circle shut (ce 0) there is one picture, today's: the same lamp lights the outside layer whole, the grass before a door included;
    //  as the circle opens it goes out there by the circle's own share (1 - ce) and the space's layer, mixed by ce, takes over: no jump)
    if (cl) { glow(qs, s, a, H, ud, base, 1, true); if (ce < 1) glow(qo, s, a, H, ud, base, 1 - ce, false); } else glow(qo, s, a, H, ud, base, 1, false);
  }
  function glow(q, s, a, H, ud, base, wt, cut) {
    const R = s.top ? YOU : FIRE, fire = s.lamp > 1;
    if (cut) { q.save(); winPath(q, Math.floor(s.x), Math.floor(s.y), R[0]); q.clip(); }
    if (ud && (s.top || fire)) lamp(q, a[0], a[1] - 8, 16 * R[0], s.top ? "rgb(255,246,232)" : "rgb(255,226,190)", ud * wt, [0, 0], steps(R, base));
    // (a fire out under the sky lights the land outside as ever)
    if (fire) lamp(q, a[0], a[1] - 8, 64, "rgb(255,176,96)", 1.15 * H.k * (cut || wt < 1 ? 1 - ud : 1) * wt, [0, 0]);
    // (a lantern under the sky or in a house: only once the night is in (the sun down), less with "Light at night", in 24 steps of a hundredth: the land by you a
    //  little lighter, no ring, no disc. Not rings from a fifth of dark on: a yellow halo on a meadow still in the sunset's light)
    else if (H.open > 0) lamp(q, a[0], a[1] - 8, 72, "rgb(255,232,200)", H.open * (1 - ud) * wt, [0, 0], SOFT);
    if (cut) q.restore();
  }
  function winPath(q, tx, ty, r) {
    q.beginPath(); const quad = (l) => { const a = l.map((v) => K.eng.at(...v)); let ar = 0; for (let i = 0; i < 4; i++) ar += a[i][0] * a[(i + 1) % 4][1] - a[(i + 1) % 4][0] * a[i][1]; if (ar < 0) a.reverse(); q.moveTo(...a[0]); for (let i = 1; i < 4; i++) q.lineTo(...a[i]); q.closePath(); };
    for (const [x, y, lo, hi] of K.eng.win.tiles) if (Math.abs(x - tx) <= r && Math.abs(y - ty) <= r) { quad([[x, y, lo], [x + 1, y, lo], [x + 1, y + 1, lo], [x, y + 1, lo]]);
      for (const e of [[[x, y], [x + 1, y]], [[x, y], [x, y + 1]], [[x + 1, y], [x + 1, y + 1]]]) quad([[...e[0], lo], [...e[1], lo], [...e[1], hi], [...e[0], hi]]); }
  }
  return {hour, dep: spaceDep};
};
