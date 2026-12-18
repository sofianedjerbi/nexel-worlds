// A person drawn (characters.js drawBody's): what they are doing, their pose for it, then their sheet's frame with what
// they hold and wear, or in a boat.
// drawBody's person: what they are doing, their pose, then their sheet's frame with what they hold and wear
function drawAgent(p, e, x, y, z, S, t, now, sx, sy, pl, j, cl, moving) {
    const mine = me && e.id === myId; p.look = null;   // (the facing drawn while you aim: lookAt)
    const action = agentAction(p, e, mine, now);
    const sheetImg = wornReady(agentTint(e.name), e.worn, e.race, e.bot); if (!sheetImg) return;        // (wear.js: their sheet, dressed; not made yet: they show once it is, made between frames)
    let bob = j ? Math.round(j.body * z) : 0, anim = "idle", frame, lunge = 0, blow = null;
    const tool = action && action.tool, k = action ? (now - action.t0) / 1000 : 0;
    // (the pale mark under you. With the sun's shadows you have a shadow of your own: no mark, hd_sun.js)
    if ((mine || e.name === follow) && !(cl && cl.on) && !(opt("depth") && opt("shadows") > 0)) {
      ctx.fillStyle = mine ? "rgba(255,248,232,.55)" : "rgba(255,200,120,.55)";
      pixelOval(x + S / 2, y - (j ? Math.round(j.ground * z) : 0) + S - 2 * z, 6, 2.5, 0, .5);   // (on the ground under you)
    }
    if (j) jumpShadow(j, x, y, S, z);
    ({bob, anim, frame, lunge, blow} = toolPose(p, e, action, tool, k, now, z, bob));
    ({anim, frame} = movePose(p, e, mine, action, pl, j, cl, now, anim, frame));
    if (tool === "sleep" && action.dir && DIRV[action.dir]) {
      // tucked into the bed: head on the pillow, the bed's blanket drawn over the body
      const [bx, by] = bedFoot(Math.round(p.tx) + DIRV[action.dir][0], Math.round(p.ty) + DIRV[action.dir][1]);   // (lain in from its head: #542)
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
    if (pl.mode === "boat") return drawBoat(p, sheetImg, x, y, z, S, now);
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
}
// what a person is doing this frame (drawAgent): you, as your own screen has it; the others, as the server says
function agentAction(p, e, mine, now) {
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
    return action;
}
// a person's pose for the tool at work (drawAgent): a swing and its strike, pouring, milking, a bite, a hand put out
function toolPose(p, e, action, tool, k, now, z, bob) {
    let anim = "idle", frame, lunge = 0, blow = null;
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
    return {bob, anim, frame, lunge, blow};
}
// a person's frame when no tool sets it (drawAgent): on the rungs, walking or running and its steps, breathing, aiming; a hop's or a fall's
function movePose(p, e, mine, action, pl, j, cl, now, anim, frame) {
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
    return {anim, frame};
}
// a person in a boat (drawAgent): the hull, a wake when moving, the sailor sitting in it
function drawBoat(p, sheetImg, x, y, z, S, now) {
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
