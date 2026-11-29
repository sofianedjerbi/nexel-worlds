// Build mode's cursor height (build.js): the plane E lifted it to, the ground nearest your own, a layer in the ground;
// and the heights Q and E take it to.
//   BuildCursor(S, K) -> {ride, under, level, buried, onIt, key, stops, lift}
const BuildCursor = (S, K) => {
  const {UPMOST, DEEPEST, LOWEST} = K;
  const piece = (...a) => K.piece(...a);   // (another part's, looked up when called: build.js K)
  // The cursor's height: the plane E lifted it to, or the ground at its tile nearest your own height
  const ride = (p) => { if (p.z !== undefined && solidAt(p.x, p.y, p.z)) return p.z; const s = myPos(); return settleNear(p.x, p.y, s ? myZ(s.x, s.y) : topAt(p.x, p.y)); };   // (p.z: the block the pointer is on, mouse.js rayHit: a side of a cliff, a ledge under an overhang)
  const under = (p, t) => (solidAt(p.x, p.y, t) ? t : settleAt(p.x, p.y, t));      // (sunk to t: in the ground there, or on what is under it)
  const level = (p = S.at) => (S.plane !== null ? S.plane : !p ? 0 : S.deep !== null ? under(p, S.deep) : ride(p));
  const buried = (p, L) => landSolid(p.x, p.y, L) && landSolid(p.x, p.y, L + 1);  // (a block in the ground, land over it: X digs it, the one whose top is at L. Not the air under a room's roof)
  const onIt = (p, L) => solidAt(p.x, p.y, L) && !solidAt(p.x, p.y, L + 1);        // the cursor is on something there (not in the air, not inside it)
  const key = (p, z = level(p)) => p.x + "," + p.y + "," + z;
  // E, Q: the cursor to the next height it can be at on its tile, up or down: in the ground a layer at a time, or what
  // is under it (a floor, a cave's floor, a pit's); on the ground; in the air, a storey at a time (a level at a time with a block in hand, or with nothing to place)
  function stops(p) {
    const s = myPos(), me = myZ(s.x, s.y), r = ride(p), out = [];
    for (let t = Math.max(LOWEST, me - DEEPEST); t < r; t++) { const z = under(p, t); if (z < r && out[out.length - 1] !== z) out.push(z); }
    out.push(r);
    const it = piece(), laid = it === "plank" && !Floors.get(p.x, p.y, r);      // (planks on the ground are a floor laid in it, not a block: build_says.js; on a built block they are the block on top of it)
    const top = laid ? 0 : !it ? 1 : (RULES.block_top[it] && roofRise(p.x, p.y, r)) ?? (LAND_BLOCKS.has(it) || it === "plank" ? 1 : null);      // (a block in hand, earth, stone, planks, shingles: a level a press, the ghost goes up by one block, not a storey, #457: the next cell is the one over the cell the cursor on the ground puts it in. block_top: shingles go a storey over it. null: not a block. Nothing to place in hand, a tool, a stone: a level a press too, #460: the cursor looks at the cells a block would go in, it does not jump a storey over them)
    for (let z = r + 1; z <= me + UPMOST; z++) if (landSolid(p.x, p.y, z) || (FLOORS && (top !== null ? z > r + top : (z - r) % Floors.STOREY === 0) && !landSolid(p.x, p.y, z + 1))) out.push(z);   // (over it: in the ground a layer at a time, as under it: a tunnel's roof, the block over that; in the air a level at a time with a block in hand, a storey at a time with what stands on a floor, where there is room over it. Never a storey at a time through the rock: E from a tunnel's floor would go three layers up into it, "going up in tunnel really isn't intuitive")
    return out;
  }
  function lift(d) {
    if (!myPos()) return sfx("buzz");
    const L = level(), all = stops(S.at), to = d < 0 ? all.filter((z) => z < L).pop() : all.find((z) => z > L), r = ride(S.at);
    if (to === undefined) return d > 0 && !FLOORS ? toast("Floors come when this world's server is restarted", true) : sfx("buzz");
    S.plane = to > r ? to : null; S.deep = to < r ? to : null;
    sfx("pick");
  }
  return {ride, under, level, buried, onIt, key, stops, lift};
};
