// Characters and animals: drawing them with their animations (walking, tools, eating, fleeing), nameplates and the
// progress bar.

const BITES = 3, EAT_S = .9;   // sim constants EAT_SECONDS
// Eating, per bite: the food comes up from the hand (40%), is bitten (30%), goes back down (30%).
function eatPose(k) {
  const t = k * BITES / EAT_S, n = Math.min(BITES - 1, Math.floor(t)), ph = Math.min(1, t - n);
  const lift = ph < .4 ? ph / .4 : ph < .7 ? 1 : 1 - (ph - .7) / .3;
  return {n, lift: lift * lift * (3 - 2 * lift), biting: ph >= .4 && ph < .7, bites: n + (ph >= .55 ? 1 : 0)};
}
// A crisp 8x8 version of an item icon (each 2x2 block becomes one pixel), with round bites taken out of it.
const biteIcons = new Map();
const BITE_AT = [[6, 1, 2.6], [3, 0, 3.2], [4, 4, 9]];   // each bite: centre x, y and radius in the 8x8 icon
function biteIcon(name, bites) {
  const key = name + bites;
  if (biteIcons.has(key)) return biteIcons.get(key);
  const big = fullIcon(name).getContext("2d").getImageData(0, 0, 16, 16).data;
  // The pack's icons are stickers: a light rim round each, for the bag's slots, and not part of the thing (#408). The light
  // px reached from outside the icon through light px are that rim, left out here; a light px inside the thing's own
  // outline (an egg's shell) is not reached and stays.
  const I = 16, light = (x, y) => { const i = (y * I + x) * 4; return big[i + 3] > 128 && Math.min(big[i], big[i + 1], big[i + 2]) > 225; }, out = new Uint8Array(I * I), todo = [];
  for (let y = 0; y < I; y++) for (let x = 0; x < I; x++) if (big[(y * I + x) * 4 + 3] <= 128 || ((x % (I - 1) === 0 || y % (I - 1) === 0) && light(x, y))) { out[y * I + x] = 1; todo.push([x, y]); }
  while (todo.length) { const [x, y] = todo.pop(); for (const [X, Y] of [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]]) if (X >= 0 && Y >= 0 && X < I && Y < I && !out[Y * I + X] && light(X, Y)) { out[Y * I + X] = 1; todo.push([X, Y]); } }
  const rim = (x, y) => out[y * I + x] === 1 && light(x, y);
  const c = document.createElement("canvas"); c.width = c.height = 8; const g = c.getContext("2d"), img = g.createImageData(8, 8);
  let left = 0;
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    let best = -1;
    for (const [dx, dy] of [[1, 1], [0, 0], [1, 0], [0, 1]]) { const i = ((y * 2 + dy) * I + x * 2 + dx) * 4; if (big[i + 3] > 128 && !rim(x * 2 + dx, y * 2 + dy)) { best = i; break; } }
    if (best < 0 || BITE_AT.slice(0, bites).some(([bx, by, r]) => (x - bx) ** 2 + (y - by) ** 2 < r * r)) continue;
    img.data.set(big.slice(best, best + 4), (y * 8 + x) * 4); left++;
  }
  g.putImageData(img, 0, 0);
  biteIcons.set(key, left ? c : null); return left ? c : null;
}
// which swing of the character sheet each tool in hand uses: every tool has its own
const SWING_ROW = {axe: "axe", sword: "sword", spear: "spear", pickaxe: "pickaxe", hoe: "hoe", watering_can: "water"};
// What a body throws up as it is drawn (the dust of its steps, of a landing, of a tusker pawing the ground) is at the
// body's own height. It took the height of the ground drawn on its tile, and under someone on the roof of the place
// you are in that is the place's floor (cells.js standAt): a tusker over your tunnel pawed the ground, and its dust
// was down in the tunnel with you ("tf is the particles also going all the way down to the player")
function drawEntity(p, sx, sy, S, t, now) {
  const a = parts.length, b = puffs.length;
  drawBody(p, sx, sy, S, t, now);
  if (parts.length > a || puffs.length > b) { const up = liftOf(p); for (let i = a; i < parts.length; i++) parts[i].lift = up; for (let i = b; i < puffs.length; i++) puffs[i].lift = up; }
}
// Aiming, you turn to the selected cell (the owner: "player should face block direction"): east of you, you face east. Only
// the drawn facing: what the keys act on is the tile you face (p.fx, p.fy, keyboard.js facingTile), and it is not turned.
// A cell in your own column keeps the facing; diagonal, the longer side wins, a tie keeps it. A turn holds 150 ms: the
// cursor going back and forth between two columns does not flicker you. -> [fx, fy]
function lookAt(p, c, now) {
  const s = myPos(), cur = p.lookD && now - (p.lookT || 0) < 400 ? p.lookD : [p.fx || 0, p.fx ? 0 : p.fy || 0];
  p.lookT = now; p.lookD = cur;
  if (!c || !s || (c.x === s.x && c.y === s.y)) return cur;
  const dx = c.x - s.x, dy = c.y - s.y, ax = Math.abs(dx), ay = Math.abs(dy);
  const want = ax > ay ? [Math.sign(dx), 0] : ay > ax ? [0, Math.sign(dy)] : cur[0] === Math.sign(dx) && !cur[1] || cur[1] === Math.sign(dy) && !cur[0] ? cur : [Math.sign(dx), 0];
  if ((want[0] !== cur[0] || want[1] !== cur[1]) && now - (p.turnT || 0) >= 150) { p.lookD = want; p.turnT = now; }
  return p.lookD;
}
// WHO SLEEPS in the bed at (x, y), if someone does; and that bed's picture with their head on its pillow (#502: a bed
// whose head is not to the north. Its sleeper is in its picture, not drawn as a body beside it: a body stands on its
// own tile, behind a bed to its south and under the ground where that bed lies). One picture a bed, a blanket, a
// sleeper's sheet and a breath, kept: the HD look knows a picture by the canvas it is (hd_sheet.js pix).
function sleeperIn(x, y, c = combAt(x, y)) {      // (c: the bed's char there; turned east or west, lain in from beside its head too: #542)
  const h = HEAD[c] || [0, 0];
  for (const p of ents.values()) { const e = p.e; if (!e || e.kind !== "agent") continue;
    const a = me && e.id === myId ? myAction : e.doing === "sleep" ? e : null, d = a && (a.tool || a.doing) === "sleep" && DIRV[a.dir];
    const ax = d && Math.round(p.tx) + d[0], ay = d && Math.round(p.ty) + d[1];
    if (d && ((ax === x && ay === y) || (ax === x + h[0] && ay === y + h[1]))) return p; }
  return null;
}
const SLEPT = new WeakMap();
function sleptIn(c, v, p, t) {
  const e = p.e, sheet = wornReady(agentTint(e.name), e.worn, e.race, e.bot); if (!sheet) return null;
  const [s, bx, by, w, h, , , vx, vy, hx, hy, over] = BED_AT[c], f = Math.floor(t * 2.5) % 2, k = c + v + f, X = bx + v * vx, Y = by + v * vy;
  let m = SLEPT.get(sheet); if (!m) SLEPT.set(sheet, m = new Map());
  let cv = m.get(k); if (cv) return cv;
  cv = document.createElement("canvas"); cv.width = w; cv.height = h; const g = cv.getContext("2d"); g.imageSmoothingEnabled = false;
  g.drawImage(IMG[s], X, Y, w, h, 0, 0, w, h); g.drawImage(sheet, f * 48 + 17, 16, 14, 9, hx, hy, 14, 9);      // (their head: the sheet's first two frames, breathing)
  g.drawImage(IMG[s], X, Y + over, w, h - over, 0, over, w, h - over);                                        // (the bed's board and rail, over their chin)
  m.set(k, cv); return cv;
}
function drawBody(p, sx, sy, S, t, now) {
  const e = p.e, z = zoom;
  let x = Math.round(sx(p.x));
  let y = Math.round(bodyY(p, sy));                            // (relief.js: where a body stands in its tile)
  if (x < -S * 2 || x > W + S * 2 || y < -S * 2 || y > H + S * 2) return;
  const moving = now - p.moved < 300;
  const pl = BodyPlace.of(p), j = pl.jump, cl = pl.climb;       // where it is this frame: in a jump or a fall, on a ladder (body_place.js)
  if (cl) { x += Math.round(cl.dx * S); y += Math.round(cl.dy * S - cl.lift * z); }
  if (j && e.kind !== "agent") { jumpShadow(j, x, y, S, z, ANIMALS[e.kind] && ANIMALS[e.kind].fw === 32 ? 8 : 5); y -= Math.round(j.body * z); }
  if (e.kind === "agent") {
    drawAgent(p, e, x, y, z, S, t, now, sx, sy, pl, j, cl, moving);
  } else if (ANIMALS[e.kind]) {
    drawAnimal(p, e, x, y, z, S, now);
  } else if (WILD[e.kind]) {
    drawWild(p, x, y, now);                           // (world_decor.js)
  }
}
// drawBody's animal: its sheet's walk, love, sleep or whim, a flash when hit, hearts
function drawAnimal(p, e, x, y, z, S, now) {
    const A = ANIMALS[e.kind], img = e.shorn ? IMG.sheep_shorn : animalSheet(e.kind, e.id), fw = A.fw, big = fw === 32;
    const moving = now - p.moved < 350 || Math.abs(p.x - p.tx) + Math.abs(p.y - p.ty) > .05;
    let st;
    if (moving) st = A.walk;
    else if (e.love) st = A.love;
    else if (clock.night) st = A.sleep;
    else st = hash(e.id, Math.floor((now / 1000 + e.id) / 4), 7) < .45 ? A.idle : A.alt;   // a new whim every 4 s
    const [row, n, ms] = st, f = Math.floor(now / (e.scared ? ms / 2 : ms) + e.id) % n;   // running scared: quick steps
    const fl = flashes.get(e.kind + e.id), white = fl && now - fl < 120;
    const w = fw * z, dx = big ? x - S / 2 : x, dy = big ? y - S : y;
    ctx.save();
    const blit = (ox) => { ctx.drawImage(img, f * fw, row * fw, fw, fw, ox, dy, w, w); if (white) { ctx.globalCompositeOperation = "lighter"; ctx.drawImage(img, f * fw, row * fw, fw, fw, ox, dy, w, w); } };
    if (p.fx < 0) { ctx.translate(dx + w, 0); ctx.scale(-1, 1); blit(0); } else blit(dx);
    ctx.restore();
    if (e.love && A.hearts) ctx.drawImage(img, (Math.floor(now / 140) % A.hearts[1]) * 16, A.hearts[0] * 16, 16, 16, x, y - S + 2 * z, S, S);
}
function drawNameplate(p, sx, sy, S) {
  const e = p.e, o = BodyPlace.over(p, S), x = onArt(bodyX(p, sx) + S / 2 + o[0]); let y = onArt(bodyY(p, sy) + o[1] - 9 * artPx());   // (on the land's pixel, as the body: state.js onArt)
  { const r = e.kind === "agent" && e.id === myId && typeof HdLook !== "undefined" && HdLook.live && !Build.on && HdLook.aim, nw = e.name.length * 6; if (r && x - nw < r.x + r.w && r.x < x + nw && y - 18 < r.y + r.h && r.y < y + 6) y = onArt(r.y - 8); }   // (your name over the brackets of what you aim at, not in them: a bush north of you, its brackets and your name were one jumble on your head)
  if (e.kind === "agent" && e.id === myId) { const nw = opt("names") ? e.name.length * 5.5 + 2 : 0, top = y + 9 * zoom - Math.max(0, 12 - 3 * zoom);   // (you and your name, two boxes: no key's row is written there, prompts.js)
    Prompts.keep = [{x: x - S / 2, y: top, w: S, h: S + Math.max(0, 12 - 3 * zoom) + 2 * zoom}, {x: x - nw, y: y - 18, w: 2 * nw, h: 24}]; }
  if (!opt("names")) return;
  // (whole on the screen, or not at all: a name cut at its edge hung there over nobody, home audit)
  if (x - e.name.length * 6 < 0 || x + e.name.length * 6 > W || y - 18 < 0 || y + 6 > H || (typeof TitleScene !== "undefined" && TitleScene.hides(x - e.name.length * 6, y - 18, e.name.length * 12, 24))) return;      // (the first screen: no name under what it writes, title_scene.js)
  if (!(e.kind === "agent" && speaking(e.name)) && underBubble(x - e.name.length * 6, y - 18, e.name.length * 12, 24)) return;      // (under another's bubble: not a few letters of it past its edge, bubbles.js)
  if (e.kind === "agent" && e.id === myId && Target.over(x - e.name.length * 6, y - 18, e.name.length * 12, 24)) return;      // (your name on the block a key takes, the way's: a box with your name in it, you twice. You are the cat under it)
  ctx.font = "18px SproutPixel"; ctx.textAlign = "center";
  if (!(e.kind === "agent" && speaking(e.name))) outlined(e.name, x, y, me && e.name === me ? "#fff1a8" : "#fff8e8");   // (speaking: the name is on the bubbles, bubbles.js)
  if (e.kind === "agent" && e.hp < HP_MAX) { ctx.fillStyle = "#5b3f36"; ctx.fillRect(x - 16, y + 4, 32, 5); ctx.fillStyle = e.hp > .4 * HP_MAX ? "#6aa66f" : "#d9473a"; ctx.fillRect(x - 15, y + 5, 30 * e.hp / HP_MAX, 3); }
  ctx.textAlign = "start";
}
const AMBLE = {chicken: 1.6, chick: 1.4, cow: 1.2, sheep: 1.2, calf: 1.3, tusker: 1.2, pincer: 4, strawman: 1.2, wisp: 3.3, wyrm: 2.5, mossback: .9, sporeling: 2.2, nyxwing: 7, skeleton: 1.6, redknee: 2.2};   // tiles per second
function drawProgress(sx, sy, S) {
  if (!progress || !me) return;
  const p = ents.get("agent" + myId); if (!p) return;
  const k = Math.min(1, (performance.now() - progress.t0) / progress.ms);
  if (k >= 1) { progress = null; return; }
  const o = BodyPlace.over(p, S), x = onArt(bodyX(p, sx) + S / 2 - 18 + o[0]), y = onArt(bodyY(p, sy) + o[1] + S + 2);
  ctx.fillStyle = "#5b3f36"; ctx.fillRect(x - 2, y - 2, 40, 9);
  ctx.fillStyle = "#e9cfa2"; ctx.fillRect(x, y, 36, 5);
  ctx.fillStyle = "#6aa66f"; ctx.fillRect(x, y, Math.round(36 * k), 5);
}
