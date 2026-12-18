// What the world tells the page happened (state.js's socket hands each event to onEvent): the sound of a tile
// changing, and each event's dust, sparks, sounds and lines.
// The sound of a tile changing: what broke, what was placed, what was picked.
function tileSound(old, now, e) {
  if (old === now) return;
  const {x, y, cause} = e, oldBlock = !GROUND.has(old);
  if (cause === "pick") return sfx("rustle", x, y);
  if (cause === "dig") {
    if (old === "T" || old === "U") return;                                   // felling has its own creak and thud
    return sfx(oldBlock ? BREAK[material(old)] : "dig", x, y);
  }
  if (cause === "place") return sfxPlaced(e.block, e.ground, x, y);        // each kind of thing has its own sound
  if (cause === "burnt") return sfx("crackle", x, y);
  if (cause === "flood") return sfx("flood", x, y);
  if (cause === "grew") return sfx("grow", x, y, 5);                        // only what grows right beside you
}
function onEvent(e) {
  const t = performance.now() / 1000;
  if (e.type === "tile") {
    const g = CHAR[e.ground], blk = e.block === "none" ? g : CHAR[e.block], old = combAt(e.x, e.y);
    for (const k in e.ores || {}) { const [dx, dy] = k.split(",").map(Number); oresAt(e.x + dx, e.y + dy, e.ores[k]); }   // (a cell dug or filled: the ore that shows round it now)
    if (g && blk) { stoodAt(e.x, e.y, e.at); setTile(e.x, e.y, blk, g, e.by, e.col === undefined ? null : colIn(e.col), e.mat === undefined ? null : e.mat); }
    if (old && blk) tileSound(old, blk, e);
    return;
  }
  if (e.type === "floor") {                         // (a block built or taken, or what stands on it: floors.js)
    Floors.set(e.x, e.y, e.z, e.kind, e.thing);
    if (e.cause === "dig") sfx("snap", e.x, e.y); else sfxPlaced(CH[e.thing] || "", "floor", e.x, e.y);
    return;
  }
  if (e.type === "water") { Flow.set(e.cells); return; }        // (water that runs, a step of it: flow.js)
  if (e.type === "roof") { Floors.set(e.x, e.y, floorAt(e.x, e.y) + Floors.STOREY, e.on ? "roof" : null); sfx(e.on ? "plant" : "rustle", e.x, e.y); return; }     // (a server from before blocks)
  eventMarks(e, t);
  eventSounds(e);
  eventChat(e);
}
// What shows on the bodies and round them: a face, a bubble, a blow, a hop, a fall, a death, a creature gone
function eventMarks(e, t) {
  if (e.type === "say" || e.type === "shout") { const em = emoteFor(e.text); if (em) setTimeout(() => emote(e.from, em), 2500); }
  if (e.type === "give") { emote(e.to, "love"); emote(e.from, "happy"); }
  if (e.type === "craft") emote(e.name, "star");
  if (e.type === "attack" && e.whom && e.whom.kind === "agent") emote(e.whom.name, "bang");
  if (e.type === "death") emote(e.name, "skull");
  if (e.type === "say" || e.type === "shout") {
    bubbles.push({name: e.from, text: e.text, t, shout: e.type === "shout"});      // (drawn, piled and let go by bubbles.js)
  }
  if (e.type === "attack") {
    noteFight(e);
    const who = e.who && e.who.kind === "agent" ? ents.get(refKey(e.who)) : null;
    if (who && !refIsMe(e.who)) who.swing = {t0: performance.now(), with: e.weapon !== "fists" ? e.weapon : null};
    const tgt = ents.get(refKey(e.whom));
    const tx = tgt ? tgt.x : e.x, ty = tgt ? tgt.y : e.y;
    if (tgt) flashes.set(tgt.e.kind === "agent" ? "agent" + tgt.e.id : tgt.e.kind + tgt.e.id, performance.now());
    if (tgt && ANIMALS[tgt.e.kind]) {             // a hit animal: a startled "!" and a few feathers or tufts of its own colour
      emote(tgt.e.kind + tgt.e.id, "bang");
      const fw = ANIMALS[tgt.e.kind].fw;
      debris(tgt.x, tgt.y - .2, [animalSheet(tgt.e.kind, tgt.e.id), 0, 0, fw, fw], 6, {});
      sfx(tgt.e.kind === "chicken" || tgt.e.kind === "chick" ? "squawk" : animalVoice(tgt.e.kind), tx, ty);
    }
    wildBlow(e, tgt, tx, ty);                                                               // (whose sound: world_decor.js CRY)
    burst(tx, ty, "hit", 6, {dy: -.4}); if (refIsMe(e.whom)) sfx("hurt"); floats.push({x: tx, y: ty, text: "-" + hearts(e.damage), heart: true, color: "#ff8a7a", t});      // (in hearts, whoever is hit)
  }
  if (e.type === "jump" && e.name !== me && !e.step) {   // somebody hops (on the level: jump.js HOP; up a step, its own arc shows as it goes: a hop where it stood first, then the step's, was one jump drawn as two)
    const q = [...ents.values()].find((q) => q.e && q.e.kind === "agent" && q.e.name === e.name);
    if (q) BodyPlace.state(q).hop = performance.now();
  }
  if (e.type === "fall") {                          // a fall that hurt: shown as they land (jump.js), or now if they are not seen falling
    const q = [...ents.values()].find((q) => q.e && q.e.kind === "agent" && q.e.name === e.name);
    const st = q && BodyPlace.state(q);
    if (st && performance.now() - (st.told || -1e9) < 2000) st.told = null;            // (your own landing showed it already, as you touched down: leap.js land)
    else if (st) { st.hurt = e.damage; setTimeout(() => fallHurts(q, performance.now(), e.name === me), 700); }   // (shown as they land, jump.js landed; if nothing landed by then)
  }
  if (e.type === "death" && e.name === me) {
    sfx("die");
    showDeath(e);                                     // (death.js)
  }
  if (e.type === "silk") {                                // a redknee's pounce pinned someone: threads round them, and you can't step
    burst(e.x, e.y - .3, "silk", 16, {up: .5, spread: 1.1, g: 1.5, life: e.seconds});
    sfx("silk", e.x, e.y);
    if (e.name === me) silkUntil = performance.now() + e.seconds * 1000;     // (walk.js)
  }
  if (e.type === "creature_died" || e.type === "fade") {   // it flashes, lifts and fades away in a puff of smoke
    const key = e.kind + e.id, p = ents.get(key) || (recentlyGone.get(key) || {}).p;
    bossDied(e);                                          // (its bar shatters: bossbar.js)
    if (e.kind === "nyxwing") Nyx.died(e);                // (it breaks into stars: nyxwing.js)
    else if (p && p.e) dyingPoof(p, performance.now()); else smoke(e.x, e.y, 8);
    if (e.drops) dropLoot(e.x, e.y, e.drops, performance.now());
    ents.delete(key);
    if (e.kind !== "nyxwing") sfx("poof", e.x, e.y);
  }
  if (e.type === "death") { smoke(e.x, e.y, 10); sfx("poof", e.x, e.y); dropLoot(e.x, e.y, e.dropped, performance.now()); }
}
// The sound and the dust of what was done
function eventSounds(e) {
  const warn = e.type === "windup" && (CRY[e.kind] || {}).warn;
  if (warn) sfx(warn, e.x, e.y);                       // a wild creature warns (the wisp's call is a sigh)
  if (e.type === "boss") bossEvent(e);                 // (boss.js)
  if (e.type === "wear") sfx("rustle", e.x, e.y); if (e.type === "broke") Worn.broke(e);      // someone puts something on, or takes it off; a tool or a piece of armour at its end (worn.js)
  if (e.type === "enrage") { burst(e.x, e.y, "dust", 8, {up: 1.3, spread: 2.6, g: 3}); burst(e.x, e.y, "rage", 12, {up: 4.5, spread: 4.5, g: 9, life: .6, dy: -.3}); sfx("thud", e.x, e.y); flashes.set(e.kind + e.id, performance.now()); }   // a tusker that was hit stamps: it is angry now
  wildEvent(e);                                                                           // what the wild ones do: world_decor.js
  if (e.type === "bonk") { burst(e.x, e.y, "dust", 8, {up: 1, spread: 2, g: 3}); sfx("thud", e.x, e.y); }          // a tusker rams something
  if (e.type === "xp") spawnOrbs(e);
  if (e.type === "pick_up" && e.magnet) magnetItems(e);
  else if (e.type === "pick_up") { burst(e.x, e.y, "spark", 6, {dy: -.5, g: 3}); sfx("collect", e.x, e.y); }
  if (e.type === "chest") { chestOpen.set(e.x + "," + e.y, performance.now()); sfx("chest", e.x, e.y); chestSeen(e); } if (e.type === "works") worksSeen(e);
  if (e.type === "milk" || e.type === "shear") { burst(e.x, e.y, "spark", 4, {dy: -.2, g: 5}); emote(e.name, "happy"); sfx(e.type === "milk" ? "milk" : "rustle", e.x, e.y); if (e.type === "shear") sfx("baa", e.x, e.y); }   // (the fleece comes off with the sound of cut grass, and the sheep says so)
  if (e.type === "love") { emote(e.by, "love"); sfx(animalVoice(e.kind), e.x, e.y); sfx("love", e.x, e.y); }
  if (e.type === "lay") { burst(e.x, e.y, "dust", 5, {up: 1, spread: 1.5, g: 3}); sfx("lay", e.x, e.y); }
  if (e.type === "ignite") { sfx("whoosh", e.x, e.y); sfx("crackle", e.x, e.y); }
  if (e.type === "fill") { burst(e.x, e.y, "water", 8, {up: 1.5, spread: 1.5}); sfx("fill", e.x, e.y); }
  if (e.type === "trough") { burst(e.x, e.y, "food", 3, {dy: -.4, g: 3}); sfx(animalVoice(e.kind), e.x, e.y); }
  if (e.type === "picnic") { emote(e.name, "love"); burst(e.x, e.y, "food", 6, {dy: -.6, g: 3}); }
  if (e.type === "mail" && e.to === me && e.from !== me) sfx("mail");
  if (e.type === "shout" && e.from !== me) sfx("shout", e.x, e.y, 30);
  if (e.type === "say" || e.type === "shout") babble(e.from, e.text, e.x, e.y, e.type === "shout", e.bot);      // (babble.js: a run of syllables, yours too; an AI player's in its robot voice)
  if (e.type === "give" && e.to === me) sfx("give");
  if ((e.type === "join" || e.type === "leave") && e.name !== me) sfx(e.type);
  if (e.type === "sign") sfx("write", e.x, e.y);
  if (e.type === "mail" && e.to === me && e.from !== me) toast(`**${e.from}** left you a letter\nin the mailbox at ${e.x}, ${e.y}`);
  if (e.type === "mail_opened" && e.owner === me && e.by !== me) toast(`**${e.by}** opened your mailbox\nand took ${e.n} letter${e.n > 1 ? "s" : ""}`, true);
  if (e.type === "board" || e.type === "moor") { burst(e.x, e.y, "water", 8, {up: 1.5, spread: 2}); sfx("water", e.x, e.y); }
  if (e.type === "hatch") { burst(e.x, e.y, "spark", 8, {dy: -.3, g: 4}); sfx("hatch", e.x, e.y); }
  if (e.type === "born") { burst(e.x, e.y, "food", 8, {dy: -.5, g: 3}); sfx("love", e.x, e.y); }
  if (e.type === "craft") { burst(e.x, e.y, "spark", 10, {dy: -.6, g: 4}); sfx("craft", e.x, e.y); }
  if (e.type === "drop") dropLoot(e.x, e.y, e.items, performance.now(), e.ox, e.oy);      // (let go of: it hops from the hands down to where it lies, loot.js)
}
// Its line in the chat, if it has one
function eventChat(e) {
  if (["xp", "pick_up", "drop", "chest", "works", "milk", "shear", "love", "lay", "fill", "picnic", "trough"].includes(e.type)) return;
  if (e.type === "attack") return;                     // hits show on screen; the chat only tells of deaths
  let text;
  switch (e.type) {
    case "say": text = e.text; break;
    case "shout": text = e.text; break;
    case "death": text = deathLine(e, (n) => `**${n}**`) || `**${e.name}** died (${whyDied(e)})`; break;      // (its line, the same for all: death.js)
    case "give": if (e.from !== me && e.to !== me) return; text = `**${e.from}** gave **${e.to}** ${fmt(e.items)}`; break;
    case "join": text = `**${e.name}** ${e.new ? "washed ashore" : "woke up"}`; break;
    case "leave": text = `**${e.name}** fell asleep`; break;
    case "named": text = `**${e.by}** named a ${e.kind} **${e.name}**`; break;
    case "sleep": sleepSaid(e); return;                // (its line over the hearts: sleeping.js)
    default: return;
  }
  chatLine(text, e.type === "say" ? "" : e.type === "shout" ? "shout" : e.type === "death" ? "bad" : "sys",
    e.type === "say" || e.type === "shout" ? e.from : null);
}
