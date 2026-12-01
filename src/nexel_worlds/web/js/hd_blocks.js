// The HD look's built blocks (hd_things.js, floors.js): a floor's planks, a step, a roof's shingles, painted from the game's
// own picture of the block: its 16 rows the top, the rows under them its face.
//   HdBlocks(S, T) (S: HdSheet; T: {UP, PITCH, FH, cast, hid}) -> {pitch, block}
const HdBlocks = (S, T) => {
  const {sheet, SW, room, pix, shotOf, cut, side, push, flat} = S, {UP, PITCH, FH, cast, hid} = T;
  // ---- built blocks (floors.js): a floor's planks, a step, a roof's shingles. The game's own picture of the block: its 16 rows the top, the rows under them its face
  // a roof tile's place in its run north-south: up, down: tiles of roof north and south of it; yr: where the ridge is (tiles from the run's north edge); hat(v): px the roof stands over its eave there; split: the ridge crosses this tile
  function pitch(x, y, z) { const same = (dy) => { const c = Floors.get(x, y + dy, z); return !!c && c[0] === "roof" && !hid(x, y + dy, z); }; let up = 0, down = 0; while (up < 14 && same(-up - 1)) up++; while (down < 14 && same(down + 1)) down++;
    const n = up + down + 1, yr = n / 2; return {up, down, yr, split: up === Math.floor(yr) && yr % 1 > 0, hat: (v) => PITCH * Math.min(v, n - v)}; }   // (PITCH px a tile, the ridge half way down the run: on the middle of a tile when the run is odd, between two when even; every half of a tile 6 px up or down over its 8, whole px)
  // a block of glass at level z into `out`: g(dx, dy, dz): the kind of block beside it, "" for none (block, below)
  function glass(out, g, z) {
    const N = FH - UP, TINT = 0xfff2eacf, WHITE = 0xffffffff, gl = (dx, dy, dz = 0) => g(dx, dy, dz) === "glass";      // (N: a tile's px, the block's picture less its face. All glass: a pale edge, no frame; the edge only where the glass ends, so panes side by side are one sheet)
    const face = (W, H, l, r, t, b) => room("glass" + [W, H, +l, +r, +t, +b], W, H, (put) => { for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const d = i + j - (H >> 1), in1 = j > 1 && j < H - 2;      // (d: the glint's diagonal, two px of it and a short one lower)
      put(i, j, (t && j === 0) || (b && j === H - 1) || (l && i === 0) || (r && i === W - 1) ? TINT : in1 && (d === 1 || d === 2) && i > 1 && i < 11 ? (d === 1 ? WHITE : TINT) : in1 && d === 5 && i > 6 && i < 10 ? TINT : 0); } });
    const t = !gl(0, 0, 1), b = !gl(0, 0, -1), w = !gl(-1, 0), e = !gl(1, 0), n = !gl(0, -1), s = !gl(0, 1);
    push(out, {x: 0, y: 0, z: (z - 1) * UP, w: N, d: N, h: UP, top: g(0, 0, 1) ? null : face(N, N, w, e, n, s), front: g(0, 1) ? null : face(N, UP, w, e, t, b), west: g(-1, 0) ? null : face(N, UP, n, s, t, b), east: g(1, 0) ? null : face(N, UP, n, s, t, b)});
  }
  function block(out, kind, x, y, z) {
    const g = (dx, dy, dz = 0) => { const c = Floors.get(x + dx, y + dy, z + dz); return c && !hid(x + dx, y + dy, z + dz) ? c[0] : ""; }, same = (dx, dy) => g(dx, dy) === kind;
    if (kind === "roof") {                                  // shingles: a real roof, two pitched faces: up from its north edge to the ridge (the pack's ridge row: half way down its run), down from it to the eave; the eave its front, the gable its sides
      const {up, down, yr, hat} = pitch(x, y, z), w = same(-1, 0), e = same(1, 0);
      const rz = (z - 1) * UP + 7; cast(out, x, y, 0, [-1, -1, 17, 17], 0, rz - floorAt(x, y) * UP + hat(up + .5), true);   // (rz: the shingles' foot line: 7 px over its cell's floor, the walls' top: a roof lies on them, never hangs over a gap)
      const P = Structures.roofPx(up, down, w, e), E = pix(IMG.house_roof, 16, 64, 16, 7);
      const eave = room("eave", 16, 7, (put) => { for (let j = 0; j < 7; j++) for (let i = 0; i < 16; i++) put(i, j, E.px[j * 16 + i]); }), S = {px: sheet.px, w: SW, key: "eaveS"};
      for (const y0 of [0, 8]) { const y1 = y0 + 8, last = y1 === 16, r0 = 7 + y0 / 8 * 10;      // (two halves, 8 px deep and 6 up or down: a 10 px slope, its 10 rows of paint, td: structures.js roofPx)
        push(out, {x: 0, y: y0, z: rz - 7, w: 16, d: 8, td: 10, h: 7, tilt: [hat(up + y0 / 16), hat(up + y1 / 16)], k: up + y0 / 16 < yr ? .7 : 1, top: cut(P, 0, 16, r0, r0 + 10), front: last && !down ? eave : null,
          west: w ? null : side(S, eave[0], eave[0] + 16, eave[1], eave[1] + 7, 8, 0), east: e ? null : side(S, eave[0], eave[0] + 16, eave[1], eave[1] + 7, 8, 1)}); }
      if (!up) push(out, {x: 0, y: -7, z: rz - 2, w: 16, d: 7, h: 2, top: cut(P, 0, 16, 0, 7)});      // (its scalloped far edge: over the wall's back)
      return;
    }
    // a side is hidden only by a neighbour that covers it whole. STANDS: how much of a level each kind stands by itself, a roof none (7 px of shingles and its pitch, on a side of UP);
    // a step half, and a whole box with a block on it. A ring of planks round a roof showed the trees behind through its inner sides (#492)
    const STANDS = {plank: 1, stairs: .5}, full = (dx, dy) => (STANDS[g(dx, dy)] || 0) * (g(dx, dy, 1) ? 2 : 1) >= 1;
    const bits = [full(0, -1), full(-1, 0), full(1, 0), full(0, 1), g(0, 0, 1)].map((v) => (v ? 1 : 0)).join(""), stairs = kind === "stairs";
    if (stairs && !g(0, 0, 1)) {      // a step: two treads, the low half of its tile half its height, on the side it is climbed from
      const P = shotOf("st" + [x, y, z, Floors.ver, landVer], 16, FH, () => Floors.cell(kind, x, y, z, () => 0, () => shOf(z), 16, 1)), tone = P.px[(16 + UP / 2) * 16 + 7] || P.px[8 * 16 + 7] || 0xff5d6290;
      const [ux, uy] = [[0, -1], [1, 0], [-1, 0], [0, 1]].find(([dx, dy]) => solidAt(x + dx, y + dy, z + 1) && !solidAt(x + dx, y + dy, z + 2)) || [0, -1];
      for (const hi of [0, 1]) { const x0 = ux && (ux > 0) === !!hi ? 8 : 0, y0 = uy && (uy > 0) === !!hi ? 8 : 0, w = ux ? 8 : 16, d = uy ? 8 : 16, h = hi ? UP : UP / 2;
        push(out, {x: x0, y: y0, z: (z - 1) * UP, w, d, h, top: cut(P, x0, x0 + w, y0, y0 + d), front: cut(P, x0, x0 + w, FH - h, FH), west: flat(tone, d, h, tone), east: flat(tone, d, h, tone)}); }
      return;
    }
    if (kind === "glass") { glass(out, g, z); return; }           // glass (#135): a block you see through. A face keeps a px only where it has a colour: clear where it is 0, what is behind it shows. No shadow: the light goes through
    cast(out, x, y, 0, [-1, -1, 17, 17], 0, (z - floorAt(x, y)) * UP, true);
    if (stairs) { const P = shotOf("st" + [x, y, z, Floors.ver, landVer], 16, FH, () => Floors.cell(kind, x, y, z, () => 0, () => shOf(z), 16, 1)), tone = P.px[(16 + UP / 2) * 16 + 7] || P.px[8 * 16 + 7] || 0xff5d6290;   // (a step under a block: its own picture)
      push(out, {x: 0, y: 0, z: (z - 1) * UP, w: 16, d: 16, h: UP, top: null, front: full(0, 1) ? null : cut(P, 0, 16, 16, FH), west: full(-1, 0) ? null : flat(tone, 16, UP, tone), east: full(1, 0) ? null : flat(tone, 16, UP, tone)}); return; }
    // planks: the pack's house floor on top, its line along the edges where no block goes on (north, west, east); its face a level of the pack's planks, 7 rows a course, a line over and under them
    const T = pix(IMG.house_walls, 16, 16, 16, 16), F = pix(IMG.house_walls, 56, 9, 16, 7), ink = Structures.look("W").ink, [n, w, e] = [full(0, -1), full(-1, 0), full(1, 0)], ends = (i) => (!w && i === 0) || (!e && i === 15);
    const top = room("plankT" + bits, 16, 16, (put) => { for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) put(i, j, (!n && j === 0) || ends(i) ? ink : T.px[j * 16 + i]); });
    const front = room("plankF" + bits, 16, UP, (put) => { for (let j = 0; j < UP; j++) for (let i = 0; i < 16; i++) put(i, j, j === 0 || j === UP - 1 || ends(i) ? ink : F.px[(j % 7) * 16 + i]); });
    const tone = F.px[((UP / 2) % 7) * 16 + 7];
    push(out, {x: 0, y: 0, z: (z - 1) * UP, w: 16, d: 16, h: UP, top: STANDS[g(0, 0, 1)] ? null : top, front: full(0, 1) ? null : front, west: w ? null : flat(tone, 16, UP, tone), east: e ? null : flat(tone, 16, UP, tone)});   // (its top is hidden only by what stands on it whole or half. Shingles stand none: under a roof's eave the wall's top is what is seen through the eave's scallops. Without it, from inside the house, the meadow behind showed there, #500)
  }
  return {pitch, block};
};
