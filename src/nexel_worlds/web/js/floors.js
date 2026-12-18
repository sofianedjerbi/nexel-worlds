// What is built over the land, a block at a time (the server keeps it: sim/storeys.py, floors.py). A built block is
// a cell of its tile's column, like the land's own (cells.js): stood on, jumped onto and fallen from by the one rule.
// But it is no land: no hill is painted for it. It is drawn as what it is, in its place among the frame's things:
// its top a layer's step higher a cell (relief.js), its south face under that, and what stands on it, on it.
//   planks: a floor (the pack's house floor), its face the pack's wall planks. roof: the pack's shingles
//   (structures.js), the same block.
// So a tile can be stood on at more than one height (the room, the floor over it): a body is drawn at its own.
// What is over your head is seen through, with all that holds to it at that height and all that is higher there: you
// see the room you are in. In build mode: all that is over the cursor's level. It is not drawn (cut away: the HD look,
// hd_things.js; drawn faint was the classic picture's, gone).
// A server from before blocks says `roofs`, not `floors`: each of its roof tiles is shown as a roof block a storey
// over its ground; nobody stands on those (FLOORS false).
let FLOORS = false;
const floorsFits = ({STOREY, get, thingAt}) => {
  // Why a piece cannot go somewhere, by code (fits, Build.landFits, the stairs' and the ladder's: climbing.js), and its
  // few words. The game reads the code, never the words: UNHELD, nothing holds it yet (nothing beside it, built or
  // planned; stairs with nothing higher beside them), is drawn as a dotted box and said nothing in build mode (build.js hint)
  const WHY = {block_there: "A block is there", in_way: "Something is in the way", on_water: "Not on water: a bridge first", too_low: "Too low over the floor",
    no_wall: "Needs a wall under it", taken: "Something is there", you_there: "You stand there", unheld: "Nothing holds it", planned: "Planned",
    no_higher: "Stairs go up to something higher beside them", no_lean: "Needs something taller behind", as_high: "The ground there is as high",
    no_room: "No room: leave the floor open over them", too_far: "Too far down"};
  const UNHELD = new Set(["no_wall", "unheld", "no_higher", "no_lean"]);
  const no = (why, o) => ({text: WHY[why] ?? "", why, ok: false, ...o});      // (a piece that cannot go: its words, its code)
  // As the server's block_fits: why no block can go in the cell (x, y, z), a code of WHY; nothing when one can
  // (planned: blocks that are only planned yet, which hold the ones planned beside them: build.js)
  function fits(x, y, z, planned = () => false) {
    if (solidAt(x, y, z)) return "block_there";
    const under = settleAt(x, y, z - 1), on = thingAt(x, y, under), t = tile(x, y);
    if (under === z - 1) return on && !GROUND.has(on) ? "in_way" : !get(x, y, under) && t && wet(t[1]) ? "on_water" : null;
    if (z - under < STOREY) return "too_low";
    if (z - under === STOREY && tileOf(on).holds) return null;
    return Object.values(DIRV).some(([dx, dy]) => solidAt(x + dx, y + dy, z) || planned(x + dx, y + dy, z)) ? null : "no_wall";
  }
  return {WHY, UNHELD, no, fits};
};

const floorsStand = ({colOf}) => {
  // The height a body is drawn at on a tile: the land's, or, where something is built, its own (yours: caves.js keeps
  // it as the server does; the others': the server says), where it stood a step ago, or where a step would land it
  function standOf(p, x, y) {
    if (!p.e || !(FLOORS && colOf(x, y) || hollow(x, y))) return standAt(x, y);   // (over a hollow too, a cave or a tunnel: on its roof or in it)
    const mine = p.e.kind === "agent" && p.e.id === myId, at = mine ? myAt : p.zAt, was = mine ? myWas : p.zWas;
    if (at && at.x === x && at.y === y) return at.z;
    if (was && was.x === x && was.y === y) return was.z;
    const z = at && Math.abs(at.x - x) + Math.abs(at.y - y) === 1 ? landAt(at.z, x, y, at.x, at.y) : null;
    return z !== null ? z : at ? settleNear(x, y, at.z) : standAt(x, y);
  }
  // a body between two tiles: [ax, ay, bx, by, and their grounds for it] (jump.js, climbing.js, relief.js: once, here)
  const between = (p) => { const ax = Math.floor(p.x), ay = Math.floor(p.y), bx = Math.ceil(p.x), by = Math.ceil(p.y); return [ax, ay, bx, by, standOf(p, ax, ay), standOf(p, bx, by)]; };
  const rise = (p) => { const x = Math.round(p.x), y = Math.round(p.y); return FLOORS && colOf(x, y) ? standOf(p, x, y) - standAt(x, y) : 0; };   // how far over the land it stands
  return {standOf, between, rise};
};

const floorsIntent = ({STOREY, get, fits, no, colOf}) => {
  // what stands on a cell, a bed's head (Z beside a bed turned east or west, #542) read as its bed: slept in, taken down whole
  const bedOf = (on, x, y, z) => (on === "Z" && Object.keys(HEAD).find((b) => (get(x - HEAD[b][0], y - HEAD[b][1], z) || [])[1] === b)) || on;
  // What a click or a key means with a block in hand, or on a tile whose ground at your height is a built block
  // (intent.js asks first): said in a few words, with what does it. Nothing: the ground's own (intent.js goes on)
  function intent(p, shift) {
    const s = myPos(), it = selected && !shift ? selected : null, isMe = s.x === p.x && s.y === p.y;
    // (a block the room's cut leaves undrawn from where you stand, the roof on the wall you face from inside (hd_room.js), is not aimed at, as it is
    // not seen: the aim is the highest block under it that is drawn, #535: "Take the roof block" on a wall whose roof is cut)
    const unseen = (zz) => FLOORS && typeof HdLook !== "undefined" && HdLook.live && !!get(p.x, p.y, zz) && HdThings.hid(p.x, p.y, zz);
    let z = settleNear(p.x, p.y, myZ(s.x, s.y)); while (unseen(z) && get(p.x, p.y, z - 1)) z--;
    const c = FLOORS ? get(p.x, p.y, z) : null, on = c ? bedOf(c[1], p.x, p.y, z) : "", zArg = (zz) => (FLOORS ? {z: zz} : {});
    const place = (zz, text) => ({text, ghost: it, ok: true, z: zz, run: (d) => act("place", {dir: d, item: it, ...zArg(zz)})});
    const h = myZ(s.x, s.y);
    // A block of the land in hand, aimed over ground lower than your own (past a cliff's edge, over a hole): it goes at your own level, the
    // ground you stand on carried on in a straight line through the air, a block at a time, each held by the one before (the world's put_land).
    // Not down onto the ground at the cliff's foot ("placing above a cliff shouldn't make the bloc go right down on the cliff"). (mouse.js
    // points over such ground at your level too: tileAtScreen)
    if (LAND_BLOCKS.has(it) && FLOORS && !isMe && topAt(p.x, p.y) < h) {
      const why = Build.landFits(p.x, p.y, h, () => false);
      return why ? no(why, {ghost: it, z: h}) : place(h, `Place ${label(it)}`);
    }
    const t = tile(p.x, p.y);                         // earth on open ground: the ground comes up a layer (as digging takes it down one)
    if (LAND_BLOCKS.has(it) && FLOORS && t && ".,'".includes(t[1]) && (GROUND.has(t[0]) || t[0] === "f") && !isMe && !c && z === topAt(p.x, p.y) && colAt(p.x, p.y) === colSolid(z) && !colOf(p.x, p.y))
      return entityAt(p) ? {text: "Someone is standing there", ghost: it, ok: false} : {text: "Raise the ground", ghost: it, ok: true, run: (d) => act("place", {dir: d, item: it})};
                                                      // standing on a block, the air before you at your own height: the floor goes on
    if (it === "plank" && FLOORS && get(s.x, s.y, h) && !isMe && !solidAt(p.x, p.y, h) && !fits(p.x, p.y, h)) return place(h, "Lay planks");
    if (it === "roof" || (it === "plank" && c && !isMe)) {       // a block: a roof a storey over the tile; planks on the block you face
      const zz = z + (it === "roof" ? STOREY : 1), why = fits(p.x, p.y, zz);
      return why ? no(why, {ghost: it, z: zz}) : place(zz, it === "roof" ? "Lay roof" : "Put planks on top");
    }
    if (it === "glass" && !isMe) { const zz = z + 1, why = fits(p.x, p.y, zz); return why ? no(why, {ghost: it, z: zz}) : place(zz, "Place glass"); }      // glass: a block on what you face, the ground or a block (#135)
    if (!c || isMe || (TORCH_AT[PLACEABLE_BLOCK[it]] && get(p.x, p.y, h + 1))) return null;      // (a torch aimed at the face of a block before you hangs on it, as on a wall: intent.js torchSpot)
    if (it && PLACEABLE_BLOCK[it] && c[0] === "stairs") return {text: "Not on a step", ghost: it, ok: false, z};
    const hd = it === "bed" && !on && HEAD[blockAs(it, p.x, p.y)], hx = hd && p.x + hd[0], hy = hd && p.y + hd[1], hc = hd && get(hx, hy, z);
    if (hd && (!hc || hc[1] || solidAt(hx, hy, z + 1))) return {text: "No room for its head", ghost: it, ok: false, z};   // (#542; on a step: the server says)
    if (it && PLACEABLE_BLOCK[it]) return on ? {text: "Something is there", ghost: it, ok: false, z} : tileOf(PLACEABLE_BLOCK[it]).upstairs ? place(z, `Place ${label(it)}`) : {text: "It needs the ground", ghost: it, ok: false, z};
    if (BED_FACE[on] && !shift) return {text: "Sleep", z, run: sleepIn};
    if (on && !shift) return {text: label(CH[on]), info: true, quiet: true, z};      // (shift: X's verb, intent.js: E takes nothing down)
    if (on) { const tool = TOOL_FOR[on], w = inHand(); return {text: (HARVEST[on] || "Take down " + label(CH[on])) + (tool && toolKind(w) !== tool ? " (slow)" : ""), z, run: (d) => act("dig", {dir: d, z, ...(w ? {with: w} : {})})}; }
    if (shift) return {text: c[0] === "roof" ? "Take the roof block" : c[0] === "stairs" ? "Take up the step" : c[0] === "glass" ? "Take the glass" : "Take up the planks", z, ground: Math.abs(z - h) <= 1 || !get(p.x, p.y, z - 1), run: (d) => act("dig", {dir: d, z})};
    return {text: "Walk here", walk: true, run: () => act("move_to", {x: p.x, y: p.y, z})};
  }
  return intent;
};

const Floors = (() => {
  const STOREY = RULES.storey, K = .03;
  let ver = 0, over = {key: "-", z: 99, tiles: new Set()};
  const colOf = (x, y) => { const b = blockOf(x, y); return b && b.built ? b.built.get((y - b.by * B) * B + (x - b.bx * B)) : undefined; };   // z -> [kind, the char of what stands on it]
  const get = (x, y, z) => { const c = colOf(x, y); return c ? c.get(z) : undefined; };
  function put(b, i, z, kind, ch) { let c = b.built.get(i); if (!c) b.built.set(i, c = new Map()); c.set(z, [kind, ch === " " ? "" : ch || ""]); }
  function set(x, y, z, kind, ch) {
    const t = tileIdx(x, y); if (!t) return;
    if (!t[0].built) t[0].built = new Map();
    const c = t[0].built.get(t[1]);
    if (kind) put(t[0], t[1], z, kind, ch); else if (c) { c.delete(z); if (!c.size) t[0].built.delete(t[1]); }
    ver++;
  }
  function load(b, d) {                               // a region's blocks (an old server's roof tiles: a storey over their ground)
    const had = !!(b.built && b.built.size); b.built = new Map();
    for (const [i, z, kind, ch] of d.floors || []) put(b, i, z, kind, ch);
    for (const i of d.roofs || []) put(b, i, b.lv[i].charCodeAt(0) - SEA + STOREY, "roof", "");
    if (had || b.built.size) ver++;   // (a block with nothing built, come in: nothing built changed: no new version, which makes the HD look's whole land again)
  }
  // The built cells of the tile's column (cells.js: what you walk on is the land and these): all of them, by height; is there one at z?
  const cells = (x, y) => (FLOORS && colOf(x, y)) || null, built = (x, y, z) => { const c = FLOORS && colOf(x, y); return !!c && c.has(z); };
  // What stands at height z of the tile: on a built block, what was put on it; on the land, the tile's own
  const thingAt = (x, y, z) => { const c = get(x, y, z); return c ? c[1] : z === groundAt(x, y) ? combAt(x, y) || "" : ""; };
  const {WHY, UNHELD, no, fits} = floorsFits({STOREY, get, thingAt});

  const {standOf, between, rise} = floorsStand({colOf});

  // What is over your head: with a block over you, the lowest one over your height on your tile or the next (on the
  // steps, the floor you are climbing to), and every tile that goes on from yours with a block that high or higher
  // Whose window it is, the cell the view opens for: your body's; in build mode the cursor's cell (#465: "the block
  // selection becomes the player's x-ray"), so in the open nothing is cut and under a roof the room opened is the cursor's
  const eye = () => { if (Build.on && Build.S.at) return {x: Build.S.at.x, y: Build.S.at.y, z: Build.level()}; const P = HdLevel.place; return P && !P.free ? {x: P.tx, y: P.ty, z: P.L} : null; };
  function mine() {
    const s = eye(), key = s ? [s.x, s.y, s.z, ver].join() : "";   // (where your body is: hd_level.js place)
    if (key === over.key) return over;
    const zs = (x, y) => { const c = colOf(x, y); return c ? [...c.keys()] : []; }, tiles = new Set();
    let z = 99;
    if (s && zs(s.x, s.y).some((v) => v > s.z)) for (const [dx, dy] of [[0, 0], ...Object.values(DIRV)]) for (const v of zs(s.x + dx, s.y + dy)) if (v > s.z && v < z && !((dx || dy) && stands(s.x + dx, s.y + dy, v, s.z))) z = v;   // (a wall of blocks beside you is not over your head: it stands on your floor, #457)
    const line = z < 99 ? [[s.x, s.y]] : [];
    if (line.length) tiles.add(s.x + "," + s.y);
    for (let i = 0; i < line.length && i < 900; i++) for (const [dx, dy] of Object.values(DIRV)) {
      const x = line[i][0] + dx, y = line[i][1] + dy, k = x + "," + y;
      if (!tiles.has(k) && zs(x, y).some((v) => v >= z)) { tiles.add(k); line.push([x, y]); }
    }
    return (over = {key, z, tiles});
  }
  // How much of what is at height z of the tile is drawn: over you, or over the cursor's floor, as the view has it
  // (cut away: none of it)
  const alpha = (x, y, z) => (mine().tiles.has(x + "," + y) && z >= over.z ? 0 : 1);      // (in build mode too: the cursor's level alone cuts nothing, #465)
  // A step of a flight, painted (climbing.js: its own picture). Planks and a roof are data the land's painter lays: hd_things.js block
  // (drawn with the land, not on a 2D canvas here)
  function cell(kind, x, y, z, sx, sy, S, a) { return Climb.drawStep(x, y, z, sx(x), syUp(sy, y, shOf(z) * zoom), a); }
  const intent = floorsIntent({STOREY, get, fits, no, colOf});
  // a wall of blocks (#457): the blocks that stand on the floor at L, one on the other, up to z, of any kind (shingles as planks: #525, a roof is a block as the others) but a step, which is walked up; wall: one on the tile's own ground, two high or more
  const stands = (x, y, z, L) => { for (let v = L + 1; v <= z; v++) { const c = get(x, y, v); if (!c || c[0] === "stairs") return false; } return true; };
  const wall = (x, y) => { const L = floorAt(x, y); return stands(x, y, L + 2, L); };
  return {STOREY, K, WHY, UNHELD, no, stands, wall, any: (x, y) => !!colOf(x, y), get, set, load, cells, built, thingAt, fits, standOf, between, rise, alpha, eye, cell, intent, get ver() { return ver; }};
})();
