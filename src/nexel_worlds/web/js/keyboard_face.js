// What the keys act on (keyboard.js's): the tile you face, the one you're fighting, what E and X do to what is
// around you without turning, the tile the hints are drawn for and what the keys and the mouse aim at.
function facingTile() {
  const p = ents.get("agent" + myId), s = myPos(); if (!p || !s) return null;
  return {x: s.x + (p.fx || 0), y: s.y + (p.fy || (p.fx ? 0 : 1))};
}
// Things done in passing, without stopping: hits, picking flowers, mushrooms, berries, fruit and crops, small
// decorations (the server makes these instant: no tool and hardness <= 3, or picking), picking up items.
function isQuick(f) {
  if (f.it.attack || f.it.here) return true;
  const c = combAt(f.p.x, f.p.y);
  return !placingItem() && !!c && !!tileOf(c).quick;
}
const useful = (it) => it && !it.walk && !it.info && it.ok !== false;
// Who you're fighting: set when you hit someone or someone hits you, so X keeps hitting them, not the tree beside.
let foe = null;   // {key: entity key, until: ms}
const FOE_MS = 8000;
// Who an event names, {kind, id, name} (sim/entities.py ref; #6: told apart by kind, never by the words for people):
// its key in `ents`, and whether it is you
const refKey = (r) => (r ? (r.kind === "agent" ? "agent" : r.kind) + r.id : null);
const refIsMe = (r) => refKey(r) === "agent" + myId;
function noteFight(e) {
  if (refIsMe(e.who)) foe = {key: refKey(e.whom), until: performance.now() + FOE_MS};
  else if (refIsMe(e.whom)) foe = {key: refKey(e.who), until: performance.now() + FOE_MS};
}
// What E (alt = false) or X (alt = true) does, without having to turn first. X's fighting comes first: the one
// you're fighting, then any wild enemy within reach; then the tile you face; then other creatures within reach; then
// anything next to you, preferring the direction you last walked. Falls back to a hint about the faced tile.
// Holding something to place (a block, path, planks, dirt, seeds): E puts it on the tile in front of you, and
// only there (the ghost shows it, green or red). Walk to aim: a tap turns you and moves you a tile.
const placingItem = () => selected && placeable(selected);
// It is asked three times a frame (the corner's rows, the hint beside the tile, the aim): worked out once for a tick
// of the world, a place, a way faced, a thing in hand and a state of the land, and kept till one of them changes (it
// made a sixth of the memory the page went through: the collector's work).
const FACED = [{}, {}];
function facingIntent(alt) {
  const m = FACED[alt ? 1 : 0], p = ents.get("agent" + myId), s = myPos(), hot = !!foe && performance.now() < foe.until;
  if (p && s && m.clock === clock && m.obs === meObs && m.land === landVer && m.built === Floors.ver && m.sel === selected && m.x === s.x && m.y === s.y && m.fx === p.fx && m.fy === p.fy && m.foe === foe && m.hot === hot) return m.out;
  const out = facingNow(alt);
  Object.assign(m, {clock, obs: meObs, land: landVer, built: Floors.ver, sel: selected, x: s && s.x, y: s && s.y, fx: p && p.fx, fy: p && p.fy, foe, hot, out});
  return out;
}
// Food or clothes in hand, E eats or wears them, unless what you face takes that very thing (`uses`: intent.js)
const eatsInHand = () => { const w = inHand(); return w && (FOODS.includes(w) || RULES.wear[w]) ? w : null; };
function facingNow(alt) {
  const f = facingAny(alt), w = !alt && eatsInHand(), q = facingTile();
  if (!w || (f && f.it.uses && (f.it.uses !== "faced" || (q && f.p.x === q.x && f.p.y === q.y)))) return f;
  const s = myPos();
  return s && {p: {x: s.x, y: s.y}, it: {text: `${RULES.wear[w] ? "Wear" : "Eat"} ${label(w)}`, self: true, run: () => useSelected(w)}};
}
function facingAny(alt) {
  const q = facingTile(), s = myPos(); if (!q || !s) return null;
  if (!alt && placingItem()) {
    const it = intent(q, false);
    if (it && it.own) return it.none ? null : {p: it.own, it};          // (a ladder, facing a wall: it goes where you stand, against it: climbing.js)
    if (entityAt(q)) return {p: q, it: {text: "Something is in the way", ok: false, ghost: selected}};
    return it ? {p: q, it: it.ok === false || inReach(q, it) ? it : {...it, ok: false, text: TOO_HIGH}} : null;
  }
  const dist = (o) => Math.abs(o.tx - s.x) + Math.abs(o.ty - s.y);
  const near = [...ents.values()]                // (within reach: a circle, height counted: intent.js reaches)
    .filter((o) => o.e && !(o.e.kind === "agent" && o.e.id === myId) && reaches(o.tx, o.ty, reach("melee", inHand(), o.e && o.e.kind), standsAt(o)))
    .sort((a, b) => dist(a) - dist(b));
  const hit = (o) => { const p = {x: o.tx, y: o.ty}, it = intent(p, true); return useful(it) && it.attack ? {p, it} : null; };
  if (alt && foe && performance.now() < foe.until) {      // (X hits: E hits nobody, intent.js)
    const o = ents.get(foe.key), r = o && near.includes(o) && hit(o);
    if (r) return r;
  }
  if (alt) for (const o of near) if (WILD[o.e.kind] && o.e.kind !== "wisp" && o.e.kind !== "hob") { const r = hit(o); if (r) return r; }
  const here = {x: s.x, y: s.y}, under = combAt(s.x, s.y);           // something growing under your feet
  if (!alt && under && !GROUND.has(under) && !SOLID.has(under)) { const it = intent(here, false); if (useful(it)) return {p: here, it}; }
  const faced = intent(q, alt);
  const hs = myZ(s.x, s.y), level = (t, it) => it.flat || it.ent || it.z !== undefined || it.at !== undefined || Math.abs(settleNear(t.x, t.y, hs) - hs) <= 2;   // (what grows on ground three levels over or under you is not offered: "Pick flower" from the bottom of a shaft, under the flower)
  if (useful(faced) && inReach(q, faced) && level(q, faced)) return {p: q, it: faced};
  // X and nothing else to take apart: the block you face, the one its box is on (it dug the one under you, with no mark:
  // "it should dig the selected highlighted block, not under the player"), with the pickaxe in hand or by hand (slower:
  // the server always allowed it). A wall at your feet: that cell; else the ground in front, a layer down. (Cutting
  // into a wall was a pickaxe's E: E digs nothing now, "why do I break rocks with E?")
  for (const o of near) { const p = {x: o.tx, y: o.ty}, it = intent(p, alt); if (useful(it) && inReach(p, it)) return {p, it}; }      // (a creature within reach before the ground: X hits the hen you pass, it did not dig)
  if (alt) { const d = digAhead(q, hs, s); if (d) return d; }
  // then anything within reach: nearest first, in front of you before behind
  const p0 = ents.get("agent" + myId), ring = [];
  for (let R = reach("use"), dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) {
    if ((!dx && !dy) || !reaches(s.x + dx, s.y + dy, R)) continue;
    ring.push({x: s.x + dx, y: s.y + dy, d: Math.max(Math.abs(dx), Math.abs(dy)) + Math.abs(dx) * .01 + Math.abs(dy) * .01 - (dx * p0.fx + dy * p0.fy) * .1});
  }
  ring.sort((a, b) => a.d - b.d);
  for (const q of ring) { const p = {x: q.x, y: q.y}, it = intent(p, alt); if (useful(it) && level(p, it) && inReach(p, it)) return {p, it}; }      // (inReach: not through the land: "Chop tree" from a tunnel four layers under it)
  // (what is in front of you but up a cliff or down one is not offered, and not refused in red either ("Out of
  // reach" for a flower three layers up): nothing is said of what your hand cannot get to)
  return faced && !faced.walk && !useful(faced) && inReach(q, faced) ? {p: q, it: faced} : null;
}
const facedOnly = (a) => (a && a.it.self ? null : a);      // (E eats what you hold: nothing you face is marked for it, target.js; its row is in the corner)
function digAhead(q, hs, s) {
  const wall = landSolid(q.x, q.y, hs + 1), z = wall ? hs + 1 : settleNear(q.x, q.y, hs), top = z === topAt(q.x, q.y), g = combAt(q.x, q.y);
  const elsewhere = wall && thingZ(q.x, q.y) !== z;      // (what stands on it stands elsewhere: on the hill over your tunnel)
  if (z < hs - 2 || entityAt(q) || (top && !elsewhere && !(g && GROUND.has(g) && !":n".includes(g) && !wet(g)))) return null;
  const pick = toolKind(inHand()) === "pickaxe" ? inHand() : null;      // (its name: in a hole there is no hill; under the land the tunnel goes on)
  const text = !wall ? "Dig down" : s && topAt(s.x, s.y) > hs ? "Dig on" : s && inHole(s, q, hs) ? "Dig into the wall" : "Dig into the hill";
  return {p: q, it: {text, flat: true, cell: z, low: !wall, run: () => act("dig", {dir: dirTo(q), z, ...(pick ? {with: pick} : {})})}};
}
// You stand in a hole: land at your body's height behind you too, or on both sides (a pit, a trench: not a hill's foot)
function inHole(s, q, h) {
  const dx = q.x - s.x, dy = q.y - s.y, wall = (x, y) => landSolid(s.x + x, s.y + y, h + 1);
  return wall(-dx, -dy) || (wall(dy, dx) && wall(-dy, -dx));
}
// The tile hints are drawn for: where the mouse points, or the tile you face when playing by keyboard.
function aimedTile() {
  if (!me) return null;
  if (Build.on) return Build.aim();                  // (build mode: the cursor's tile, whatever you play with)
  if (byKeys()) { const a = keyAim(); return a && wayHides(WayShow.offer(), a, "use") ? null : a; }      // (the way out is shown: no bracket on a wall to dig: "two brackets, two Space")
  if (!mouse.in) return null;
  return mouseAim();
}
const marked = (a) => !!a && !a.it.info && !a.it.walk;
// What a key acts on that is marked, its keys beside it: what you face first (E's, else X's: a tree, a rock, a wall),
// then E's (what you use) elsewhere, then X's. (X's "Dig down" on open meadow: its row in the corner, unchanged)
function keyAim() {
  const m = facedOnly(facingIntent(false)), x0 = facingIntent(true), x = marked(x0) && x0.it.ok !== false && !x0.it.low ? x0 : null, q = facingTile();
  const at = (a) => !!a && !!q && a.p.x === q.x && a.p.y === q.y;
  const r = marked(m) && (at(m) || m.it.own || placingItem()) ? m : at(x) ? x : marked(m) ? m : x || m; return r && r === x ? {...r, brk: true} : r;      // (own: a ladder against the wall you face goes where you stand; brk: X's thing, its brackets orange: hd.js)
}
// Where the mouse points: what a right click there does (E's verb), else a left click (X's): mouse.js. alt: the left one's alone
function mouseAim(alt) {
  const p = tileAtScreen(mouse.x, mouse.y); if (!p) return null;   // (the pointer on the sky)
  const b = clickIntent(p, "break");
  if (alt) return b;
  const u = clickIntent(p, "use");
  return u.it && !u.it.walk && !u.it.info ? u : b && {...b, brk: true};
}
// The keys are what you play with: once pressed, or while the mouse is not over the land (on arrival nothing was
// aimed until the first press or step, and E acted on the tile you face all the same)
const byKeys = () => inputMode === "keys" || !mouse.in;
// While the way out of the ground is shown (wayshow.js) nothing else is offered for what you face: "Space Dig into the
// wall" two levels under the grass, "Space Dig on / X Dig down" written on its dots, "Lay floor" in the pocket with a
// plank in hand. But what also gets you up: a ladder or stairs in hand, where they can go (the keys still do what
// they did: only the words are put away).
const wayHides = (way, f, key) => !!way && !(way.key !== key && f.it.ok !== false && /ladder|stairs/i.test(f.it.text));
