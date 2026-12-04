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
function sleeperIn(x, y) {
  for (const p of ents.values()) { const e = p.e; if (!e || e.kind !== "agent") continue;
    const a = me && e.id === myId ? myAction : e.doing === "sleep" ? e : null, d = a && (a.tool || a.doing) === "sleep" && DIRV[a.dir];
    if (d && Math.round(p.tx) + d[0] === x && Math.round(p.ty) + d[1] === y) return p; }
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
    const mine = me && e.id === myId; p.look = null;   // (the facing drawn while you aim: lookAt)
    if (e.eats && !p.eatSince) p.eatSince = now;
    if (!e.eats) p.eatSince = 0;
    // what they are doing: you, as your own screen has it; the others, as the server says. Eating is done with the
    // hands, beside walking (the walk's legs go on under it)
    let action = mine && (myAside || myAction) ? myAside || myAction
      : !mine && e.eats ? {tool: "eat", item: e.eats, t0: p.eatSince}
      : e.doing ? {tool: e.doing, dir: e.dir, at: e.at, tid: e.tid, with: e.with, item: e.item, t0: p.doingSince || now} : null;
    if ((!action || action.tool === "walk" || action.tool === "move_to") && p.swing && now - p.swing.t0 < 320)
      action = {tool: "attack", t0: p.swing.t0, with: p.swing.with};   // a swing, even on the move
    if (e.doing && !p.doingSince) p.doingSince = now;
    if (!e.doing) p.doingSince = 0;
    if (!mine) p.running = !!e.run;
    const sheetImg = wornReady(agentTint(e.name), e.worn, e.race, e.bot); if (!sheetImg) return;        // (wear.js: their sheet, dressed; not made yet: they show once it is, made between frames)
    let bob = j ? Math.round(j.body * z) : 0, anim = "idle", frame, lunge = 0, blow = null;
    const tool = action && action.tool, k = action ? (now - action.t0) / 1000 : 0;
    // (the pale mark under you. With the sun's shadows you have a shadow of your own: no mark, hd_sun.js)
    if ((mine || e.name === follow) && !(cl && cl.on) && !(opt("depth") && opt("shadows") > 0)) {
      ctx.fillStyle = mine ? "rgba(255,248,232,.55)" : "rgba(255,200,120,.55)";
      pixelOval(x + S / 2, y - (j ? Math.round(j.ground * z) : 0) + S - 2 * z, 6, 2.5, 0, .5);   // (on the ground under you)
    }
    if (j) jumpShadow(j, x, y, S, z);
    if (tool === "dig" || tool === "attack" || tool === "craft") {
      // full 8-frame tool swings: wind-up, strike (frame 4, with the arc), follow-through
      const [tx, ty] = action.at || [Math.round(p.tx) + p.fx, Math.round(p.ty) + p.fy], target = combAt(tx, ty);   // the tile worked on
      // the sheet's swings show a tool: only use them when one is in hand; bare hands reach out and back
      const held = action.with && SWING_ROW[toolArt(action.with)];
      anim = held || "idle";
      const fps = tool === "attack" ? 20 : 13, n = Math.floor(k * fps);
      frame = n % 8;
      if (!held) lunge = Math.round(Math.sin(Math.min(1, frame / 6) * Math.PI) * 3) * z;
      // a sword cuts and a spear is thrust (swing_art.js), where the sheet's swing is a chop: the body stands and steps in
      if (tool === "attack" && SwingArt.KINDS.includes(toolArt(action.with))) { blow = [toolArt(action.with), frame]; anim = "idle"; lunge = SwingArt.STEP[toolArt(action.with)][frame] * z; }
      // the strike lands (frame 4 of each swing): debris, a shake and its sound on the target. Counted from the action's
      // start, not from the frames drawn: on a slow device a frame can skip a swing's fourth, and the axe was silent (#47)
      const strikes = n >= 4 ? Math.floor((n - 4) / 8) + 1 : 0;
      if (p.struck == null || p.struckAt !== action.t0) { p.struckAt = action.t0; p.struck = 0; }
      if (strikes > p.struck) {
        p.struck = strikes;
        if (tool === "dig" && target) {
          const spr = GROUND.has(target) ? null : objectSprite(target, tx, ty, now / 1000);
          debris(tx, ty, spr, GROUND.has(target) ? 5 : 4, {kind: "o", dy: "TFU".includes(target) ? -.5 : 0, dust: "M*%Y".includes(target) || GROUND.has(target)});
          shakes.set(tx + "," + ty, now);
          p.strikeAt = now; sfx(strikeSound(target, held), tx, ty);   // (when: agent.js struckOnce, whichever action it was drawn from)
        } else if (tool === "craft") burst(Math.round(p.tx), Math.round(p.ty), "spark", 5, {dy: -.6, g: 4});
      }
      if (blow) frame = 0;
    } else if (tool === "water") {
      anim = "water"; const n = Math.floor(k * 10); frame = n % 8;
      if (frame >= 3 && frame <= 6 && p.lastDrop !== n) { p.lastDrop = n; const [tx, ty] = action.at || [Math.round(p.tx) + p.fx, Math.round(p.ty) + p.fy];
        parts.push({x: tx + .3 + Math.random() * .4, y: ty - .1, vx: (Math.random() - .5) * .6, vy: 1.5, g: 9, life: .35, age: 0, c: "#8fd3f4", s: 1});
        if (n % 3 === 0) sfx("pour", tx, ty); }
    } else if (tool === "milk" || tool === "shear" || tool === "feed" || tool === "sleep") {
      bob = tool === "sleep" ? 0 : Math.round(Math.abs(Math.sin(k * 8)) * 2) * z;
      if (tool === "sleep" && !emotes.has(e.name)) emote(e.name, "sleep");
    } else if (tool === "eat") {                      // three bites (see eatPose): a small nod on each, crumbs fall
      const pose = eatPose(k);
      if (k < .05) p.lastBite = -1;                  // a new meal
      bob += pose.biting ? z : 0;                    // (on top of a hop: you may be walking)
      if (pose.biting && p.lastBite !== pose.n) {
        p.lastBite = pose.n; sfx("eat", p.x, p.y);
        const mx = p.x + .5 + (p.fx || 0) * .28, cols = spriteColors([fullIcon(action.item), 0, 0, 16, 16]);
        for (let i = 0; i < 4; i++) parts.push({x: mx + (Math.random() - .5) * .25, y: p.y + .35 - UP, vx: (Math.random() - .5) * .8,
          vy: -.3 - Math.random() * .6, g: 9, floor: p.y + .85 - UP + Math.random() * .1, life: .5 + Math.random() * .3, age: 0, c: cols[i % cols.length], s: 1});
      }
    } else if (tool === "place" || tool === "pick_up" || tool === "give" || tool === "store" || tool === "take" || tool === "drop") {
      bob = Math.round(Math.sin(Math.min(1, k * 5) * Math.PI) * 3) * z;
    }
    if (frame === undefined && cl && cl.on) {         // on the rungs: facing the ladder, hand over hand
      anim = "walk"; frame = Math.floor(cl.u * 24) % 8;
      if (mine && p.lastStep !== Math.floor(cl.u * 6)) { p.lastStep = Math.floor(cl.u * 6); sfx("tock"); }   // (a rung reached since the last frame drawn, not a frame drawn on it: below)
    }
    if (frame === undefined) {
      const moving = p.walking || (e.doing === "walk" && !mine) || now - p.moved < 220 || Math.abs(p.x - p.tx) + Math.abs(p.y - p.ty) > .05;
      const running = moving && (p.running || (mine && sprinting()));
      if (moving) {
        anim = running ? "run" : "walk";
        const ms = running ? 60 : 85;                 // 8-frame cycles
        frame = Math.floor(now / ms) % 8;
        // a step: each time the cycle has come to a foot down (its frames 0 and 4) since the last frame drawn, not only when
        // a frame drawn falls on one: frames 100 ms apart can fall on 1, 2, 3, 5, 6, 7 all through a 0.7 s walk, a walk
        // with no step heard, #372. (A swimmer has no footsteps: swim.js; nor has a hop)
        if (p.lastStep !== Math.floor(now / ms / 4) && pl.mode !== "swim" && !j) {
          p.lastStep = Math.floor(now / ms / 4);
          if (running) kickDust(p); else burst(p.x, p.y + .35 - UP, "dust", 2, {up: .6, spread: 1.2, g: 2, life: .35});   // (effects.js)
          { const P = HdLevel.place, C = HdLevel.cover; if (mine && P) sfx(P.L > C.top ? "tock" : STEP[gndAt(P.tx, P.ty)] || "step"); }      // (over the land: planks under your feet, or a ladder's rungs. Where your body is: hd_level.js place)
        }
      } else {
        frame = Math.floor(now / 140 + e.id * 3) % 8;   // idle: the sheet's 8-frame breathing
        // standing with a target: your face and paw at it, up, ahead or down (aim_art.js; the cell: target.js). Kept a moment when it goes: no flicker
        const a = mine && !action && !j && !cl && typeof Target !== "undefined" ? Target.aim : null; if (a) { p.aimK = a; p.aimT = now; }
        const k = a || (mine && !action && !j && !cl && now - (p.aimT || 0) < 150 ? p.aimK : null); if (k) { anim = "aim"; frame = AimArt.COL[k]; p.look = lookAt(p, a ? Target.sel : null, now); }
      }
    }
    if (j && j.pose && ANIM[anim] <= ANIM.run) { anim = "jump"; frame = JPOSE[j.pose]; }   // a hop: crouch, push off, tuck, over the top, reach down, land, settle (jump_art.js)
    if (j && j.air && ANIM[anim] <= ANIM.run) { anim = "run"; frame = Math.floor(now / FALL.flail) % 2 ? 2 : 6; }   // falling: its legs going
    if (tool === "sleep" && action.dir && DIRV[action.dir]) {
      // tucked into the bed: head on the pillow, the bed's blanket drawn over the body
      const bx = Math.round(p.tx) + DIRV[action.dir][0], by = Math.round(p.ty) + DIRV[action.dir][1];
      if (combAt(bx, by) === "B") {
        const bed = objectSprite("B", bx, by, t), px0 = sx(bx), py0 = sy(by, bx);
        ctx.drawImage(sheetImg, (Math.floor(now / 400) % 2) * 48, 0, 48, 48, px0 - 16 * z, py0 - 26 * z, 48 * z, 48 * z);
        ctx.drawImage(bed[0], bed[1], bed[2] + 14, 16, 18, px0, py0 + (bed[6] + 14) * z, 16 * z, 18 * z);
        return;
      }
      if (BED_AT[combAt(bx, by)]) return;             // (a bed turned another way: their head is in the bed's own picture, sleptIn)
    }
    if (pl.mode === "swim") { drawSwimmer(p, e, sheetImg, x, y, z, now, sx, sy); return; }      // (swim.js; still in the air of a fall over water: not swimming yet: the swimmer lay on the water at once, its name still coming down from the rim)
    BodyPlace.state(p).swam = false;
    drawWake(p, now, sx, sy, z);                      // (just out of the water: their wake fades where it lies)
    if (pl.mode === "boat") {                        // in a boat: the hull, a wake when moving, and the sailor sitting in it
      y += STAND * z;                                 // (the boat is where a moored one is drawn: in the middle of its water)
      const movingB = now - p.moved < 300 || Math.abs(p.x - p.tx) + Math.abs(p.y - p.ty) > .05;
      const bf = movingB ? Math.floor(now / 140) % 3 : Math.floor(now / 600) % 2, brow = movingB ? 64 : 32;
      ctx.save();
      if (p.fx < 0) { ctx.translate(x + S / 2, 0); ctx.scale(-1, 1); ctx.translate(-(x + S / 2), 0); }
      ctx.drawImage(IMG.boats, bf * 48, brow, 48, 32, x - 16 * z, y - 10 * z, 48 * z, 32 * z);
      ctx.restore();
      ctx.drawImage(sheetImg, (Math.floor(now / 500) % 2) * 48, DIR_ROW(p) * 48, 48, 28, x - 16 * z, y - 22 * z, 48 * z, 28 * z);
      return;
    }
    const sxx = frame * 48, syy = (ANIM[anim] + DIR_ROW(p)) * 48;
    const fl = flashes.get("agent" + e.id), hitK = fl ? (now - fl) / 1000 : 9;
    const kb = hitK < .15 ? Math.round((1 - hitK / .15) * 2) * z : 0;
    const cellX = x - 16 * z - p.fx * (kb - lunge), cellY = y - 18 * z - bob - p.fy * (kb - lunge), fi = syy / 48 * 8 + frame; p.fi = fi;   // (fi: the frame drawn, tests)
    wearFx("back", e, sheetImg, fi, cellX, cellY, z, now, moving, [-p.fx, -p.fy]);      // a charm's effect (wear_items.js)
    // the weapon of a cut or a thrust: in front of the body, behind it when they face away
    const arm = () => blow && ctx.drawImage(...ToolArt.inTier(SwingArt.sheetFor(blow[0], sheetImg), blow[1] * 48, DIR_ROW(p) * 48, action.with), 48, 48, cellX, cellY, 48 * z, 48 * z);   // (in its tier's metal: tool_art.js)
    const inPaw = (ANIM[anim] <= ANIM.run || anim === "jump" || anim === "aim") && !blow && tool !== "eat" && tool !== "sleep" && !(cl && cl.on) ? mine ? selected : e.held : null, hand = Held.art(inPaw);   // what is in the paw (held.js)
    if (DIR_ROW(p) === 1) { arm(); if (hand) Held.draw(hand, p, cellX, cellY, z, sheetImg, sxx, syy, inPaw); }
    ctx.drawImage(...(blow || ANIM[anim] <= ANIM.run || !action || !action.with ? [sheetImg, sxx, syy] : ToolArt.inTier(sheetImg, sxx, syy, action.with)), 48, 48, cellX, cellY, 48 * z, 48 * z);   // feet at frame y 32 (a chop's tool in its tier's metal)
    if (blow || Held.one(inPaw)) Held.cover(cellX, cellY, z, sheetImg, sxx, syy);   // (a sword, a spear: in one hand, the sheet's own paws not beside it: held.js)
    wearFx("front", e, sheetImg, fi, cellX, cellY, z, now, moving, [-p.fx, -p.fy]);
    if (DIR_ROW(p) !== 1) { arm(); if (hand) Held.draw(hand, p, cellX, cellY, z, sheetImg, sxx, syy, inPaw); }
    if (tool === "eat" && action.item && p.fy >= 0) {   // the food, half size and crisp, held up to the mouth
      const pose = eatPose(k), food = biteIcon(action.item, pose.bites);
      if (food) {
        // the mouth is at frame row 22 (screen y + 4z); side-on it is at the edge of the face
        const mx = Math.round(x + S / 2 + (p.fx || 0) * 4 * z), my = Math.round(y + 5 * z);
        const fx = mx - 4 * z + (p.fx || 0) * z * Math.round(2 * (1 - pose.lift)), fy = my - 3 * z + z * Math.round(5 * (1 - pose.lift));
        ctx.drawImage(food, fx, fy - bob, 8 * z, 8 * z);
      }
    }
    if (hitK < .12) { ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = .7; ctx.drawImage(sheetImg, sxx, syy, 48, 48, cellX, cellY, 48 * z, 48 * z); ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over"; }   // (over the body where it is drawn: at its feet's place, a hurt landing drew a second, white body under the jump's, 15 px off)
  } else if (ANIMALS[e.kind]) {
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
  } else if (WILD[e.kind]) {
    drawWild(p, x, y, now);                           // (world_decor.js)
  }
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
