// Keyboard: the whole game is playable without a mouse. Keys by place where it matters (options.js keyId: an AZERTY's ZQSD walk).
//   WASD / arrows walk (Shift sprints), Space jumps, Alt+direction turns on the spot. Two verbs, as in Minecraft (intent.js): E uses
//   what you face (open, talk, place, plant, feed, harvest; or eats, wears what you hold: facingNow), the key over A (A on an AZERTY), or X, breaks it.
//   The hand is a slot of the bar, always one, like Minecraft: 1-9 and 0 pick it (an empty one: empty hands), Tab and the wheel over
//   the bar the next one (Tab held: who is awake), ` the first empty one. (The keys are the settings': options.js KEY_ACTIONS.)
//   C crafting and I inventory: the arrows, Enter uses, Esc closes; their keys are their own (craft.js, bag.js) but BOOK_KEYS, none
//   acts on the world behind; one open at a time; each key's cap on its button (`kbd`) while you play by keys (body.bykeys).
//   Z (the key under A, by place) or B: build mode (build.js): the arrows move a cursor, Space plans, your character builds (keys its own).

const KEYDIR = {w: "N", arrowup: "N", s: "S", arrowdown: "S", a: "W", arrowleft: "W", d: "E", arrowright: "E"};
const CODEDIR = {KeyW: "N", ArrowUp: "N", KeyS: "S", ArrowDown: "S", KeyA: "W", ArrowLeft: "W", KeyD: "E", ArrowRight: "E"};
const keys = new Set();
let runKey = false;
const sprinting = () => runKey && !(meObs && meObs.self.hunger <= SPRINT_FOOD);   // (three pieces of food or fewer: no sprinting, as the server has it)
let inputMode = "mouse";     // "keys" once you play with the keyboard: hints then follow the tile you face

// Bottom right: what you can do right now, each with its key. Rebuilt every frame, written only when it changes.
let actionsHtml = "", faceRows = [];               // (faceRows: what E and X do to what you face, beside it: prompts.js)
function availableActions() {
  if (!me || !meObs) return [];
  if (Build.on) return Build.rows();
  const s = myPos(), rows = [];
  const way = WayShow.offer(), m0 = facingIntent(false), a0 = facingIntent(true), main = m0 && wayHides(way, m0, "use") ? null : m0, alt = a0 && wayHides(way, a0, "alt") ? null : a0;
  if (way && way.key) rows.push([capOf(way.key), way.text, "way", true, true]);              // (the fifth: its cap is by its block; its word is in the corner, lit; a phone's button says it)
  const aim = keyAim(), on = (f) => !aim || (f.p.x === aim.p.x && f.p.y === aim.p.y);      // (beside what is marked: a key's row whose thing is elsewhere goes in the corner)
  if (main && main.it.self) rows.push([capOf("use"), main.it.text]);       // (eat, wear what you hold: in the corner, nothing faced is its)
  else if (main && !main.it.info && main.it.ok !== false) rows.push([capOf("use"), main.it.text, "", on(main)]);     // (the keys as the settings have them: options.js; true: what you face)
  else if (main && placingItem()) rows.push([capOf("use"), main.it.text, "bad", on(main)]);           // why it can't go there
  if (alt && !alt.it.info && alt.it.ok !== false && (!main || alt.it.text !== main.it.text)) rows.push([capOf("alt"), alt.it.text, "", on(alt)]);
  const up = way && way.key === "up" ? null : DigUp.aim();      // (the way out of a hole: the cell over your head, then the step: digup.js. Not hidden while the way out is shown: R digs all the same, and a phone's "Dig a step" was gone from under the finger)
  if (up) rows.push([capOf("up"), up.text, "", true]);
  if (!(way && way.key === "jump") && stepAhead()) rows.push([capOf("jump"), "Jump"]);      // (a step in front you can hop onto: walking into it stops you, walk.js)
  if (s && groundItems.some(([x, y]) => x === s.x && y === s.y)) rows.push([capOf("pick"), "Pick up"]);
  if (way) return rows;
  if (Build.waiting()) rows.push([capOf("build"), `Build: ${Build.waiting()} plans wait`]);      // (build.js: said where it helps, a piece in hand or plans left)
  else if (placingItem() && !FOOT[PLACEABLE_BLOCK[selected]]) rows.push([capOf("build"), "Build mode: plan a lot"]);
  return rows;   // only what you can do right here, right now (all the other keys are in the help, H)
}
// The corner: what is not beside what it acts on (prompts.js): in build mode its name and Esc; by keys, all but
// what you face
function updateActions() {
  const all = availableActions(), keys = byKeys(), aim = keys && !Build.on ? keyAim() : null;
  const beside = !!aim && !aim.it.info && !aim.it.walk;      // (something you face is marked: its keys go beside it. Nothing is: they stay in the corner. X's "Dig down" on open meadow was shown nowhere)
  faceRows = Build.on || !keys || !beside ? [] : all.filter((r) => r[3] && !r[4]);
  const corner = Build.on ? all.filter(([k]) => k === capOf("build") || k === "Esc") : keys && beside ? all.filter((r) => !r[3] || r[4]) : all;      // (the way out's key: on its block, and here with its word: "R Dig up": "which key ?")
  const html = corner.map(([k, t, cls]) => `<div class="${cls || ""}"><span class="key">${esc(k)}</span>${esc(t)}</div>`).join("");
  if (html === actionsHtml) return;
  actionsHtml = html;
  const el = $("actions"); el.innerHTML = html; el.style.display = html ? "block" : "none";
}
function useFacing(alt, again) {
  if (DigUp.route(alt ? "alt" : "use")) return;    // (the way out's next block is this key's: that block, whatever you hold or face: digup.js)
  WayShow.mine();
  const f = facingNow(alt);                        // (a key pressed: as things are this instant, not as kept)
  if (!f) return;                                  // (nothing there to act on: no row beside it, the button blank; it said "Nothing within reach." at each press, eight in a row in the chat)
  if (f.it.self) return again ? undefined : f.it.run();      // (eat, wear: walking or not; once a press, held or not)
  if (f.it.info) return f.it.quiet ? undefined : toast(f.it.text);      // (quiet: a rock under E: nothing done, nothing said)
  if (f.it.ok === false) return toast(f.it.text, true);
  if (walking && !isQuick(f)) return;             // E never stops you: work that takes time waits until you stand
  perform(f.p, f.it);
}
function turn(dir) {
  const p = ents.get("agent" + myId); if (!p) return;
  BodyPlace.face(p, ...DIRV[dir]);
}
function selectSlot(i) {                         // the bar's slot i in hand (ui.js handSync: what is in it, or empty hands)
  const was = selected; handSlot = ((i % BAR) + BAR) % BAR; localStorage.setItem("nexel-hand", handSlot);
  handWant = null; handSync();
  if (selected !== was) sfx("pick");
  $("hotbar").dataset.sig = ""; if (meObs) drawHotbar(meObs.self.inventory);
}
function selectItem(name) {                      // a thing in hand: the slot it is in; null: empty hands (the first empty slot)
  const inv = meObs ? meObs.self.inventory : {};
  if (meObs) slotOrder(inv);
  if (!name) { const free = slots.slice(0, BAR).indexOf(null); if (free >= 0) selectSlot(free); return; }      // (none empty: nothing)
  const i = slots.indexOf(name);
  if (i < 0 || !inv[name]) { handWant = name; return; }      // (not come yet: taken in hand when it comes)
  const was = selected; handTo(i); handWant = null; handSync();
  if (selected !== was) sfx("pick");
  $("hotbar").dataset.sig = ""; drawHotbar(inv);
}
function cycleHand(step) {                       // Tab (and the wheel over the bar): the next slot, empty ones too, round
  if (!meObs) return;
  selectSlot(handSlot + step);      // (no line in the chat: the name over the bar says what is in hand: "no need to broadcast what the player have in hand in the chat")
}
let barWheel = 0;                                // (counted in distance: a mouse notch a slot, a trackpad swipe a few)
$("hotbar").addEventListener("wheel", (e) => { e.preventDefault(); barWheel += e.deltaY; if (Math.abs(barWheel) >= 50) { cycleHand(Math.sign(barWheel)); barWheel = 0; } }, {passive: false});
const BOOK_KEYS = new Set(["c", "i", "m", "h", "?", "g", "f3", "t", "/", "+", "=", "-"]);   // what still does its usual thing with the recipe book open
let capAt = null;
addEventListener("mousemove", (e) => {
  if (capAt && Math.abs(e.clientX - capAt.x) + Math.abs(e.clientY - capAt.y) > 4) document.body.classList.remove("bykeys");
  capAt = {x: e.clientX, y: e.clientY};
});
function closePanels() {
  closeChest(); for (const id of ["bag", "mail", "craft"]) $(id).style.display = "none";
  drawGoals();
}

const HELD = new Set(["e", "keyq", "x", "r"]);       // held down, these go on (a row of hits, of digs); the others act once a press
const SHORTCUTS = {        // key -> what it does (when no panel takes the key)
  e: (ev) => useFacing(false, ev && ev.repeat),      // (food, clothes in hand: eaten, worn: facingNow)
  keyq: () => useFacing(true), x: () => useFacing(true),       // (break: the key over A, by place; X too)
  r: () => DigUp.run(),
  " ": () => jumpKey(),                              // (walk.js: up onto the step in front, or a hop)
  f: () => act("pick_up", {}),
  keyy: (ev) => dropHeld(!!(ev && ev.shiftKey)),     // (drop: by place, options.js)
  tab: (ev) => cycleHand(ev && ev.shiftKey ? -1 : 1),
  "`": () => { selectItem(null); },
  c: () => { $("bag").style.display = "none"; toggleCraft(); },
  i: () => { if (isOpen("craft")) toggleCraft(); toggleBag(); },
  m: () => { setMuted(!muted); toast(`Sound **${muted ? "off" : "on"}** \`${capOf("mute")}\``); },
  h: () => $("helpbtn").click(), "?": () => $("helpbtn").click(),
  g: () => toggleGoals(),                            // (goals.js: the goals' card, or away again)
  keyz: () => Build.toggle(), b: () => Build.toggle(),       // (build.js: plan with a cursor, your character builds. keyz: the key under A, by place)
  f3: () => F3.toggle(),                             // (f3.js: the debug screen)
  t: () => openChat(),
  enter: () => openChat(),
  "/": () => openChat("/"),
};

addEventListener("keydown", (e) => {
  if (document.activeElement === $("name")) { if (e.key === "Enter") $("join").click(); return; }
  if (document.activeElement === $("say") || document.activeElement === $("letter") || !me) return;
  const k = keyId(e);                                 // (options.js: by place for walking, break, build, the numbers)
  if (k === "shift") { keys.add("shift"); if (Build.on) return; if (opt("sprint") === "hold") runKey = true; else if (!e.repeat) runKey = !runKey; syncWalk(); return; }      // (the settings' Sprint; in build mode your character walks by itself)
  inputMode = "keys"; document.body.classList.add("bykeys");
  if (k === " ") e.preventDefault();                   // (whatever it does: no scroll, no focused button pressed)
  if (k === "escape" && Build.on && !isOpen("craft") && !isOpen("bag") && !isOpen("mail") && !isOpen("chest")) { Build.onKey(k, e); return; }
  if (k === "escape") { if (isOpen("bag") && bagKey(k, e)) return; if (isOpen("craft") || isOpen("bag") || isOpen("mail") || isOpen("chest")) closePanels(); else if (!isOpen("ask")) openMenu(); return; }      // (nothing to shut: the menu, menu.js)
  // an open panel takes the arrows, Enter and Space
  const u = usualKey(k);                              // (options.js: the key's action as the settings have it, by its usual key)
  if (isOpen("craft") && (craftKey(k, e) || !BOOK_KEYS.has(u))) { e.preventDefault(); return; }
  if (isOpen("chest")) { chestKey(k, e); e.preventDefault(); return; }                          // (a chest's window: every key is its own, chest.js)
  if (isOpen("bag") && (bagKey(k, e) || !BOOK_KEYS.has(u))) { e.preventDefault(); return; }      // (the inventory's keys are its own too: bag.js)
  if (Build.onKey(k, e)) { e.preventDefault(); return; }                  // (build mode: the cursor's keys are its own, build.js)
  if (e.altKey && CODEDIR[e.code]) { e.preventDefault(); turn(CODEDIR[e.code]); return; }
  if (KEYDIR[k]) {   // only a real press counts: a held key's auto-repeat must not cancel a chop in progress
    e.preventDefault();
    if (!e.repeat) { keys.delete(k); keys.add(k); syncWalk(); }
    return;
  }
  if (/^[0-9]$/.test(k) && meObs) { selectSlot((+k + 9) % 10); return; }      // a slot of your bar (0: the tenth), an empty one too
  if (k === "tab") { e.preventDefault(); if (!e.repeat) tabDown(u, e); return; }
  const fn = SHORTCUTS[u];
  if (fn) { e.preventDefault(); if (!e.repeat || HELD.has(u) || (u === " " && walking && !autoJump())) fn(e); }      // (Space held while walking: a jump each step, auto-jump off; on, a hop: walk.js)
});
// Tab: the next thing in hand at once; held, the day, you, who is awake (who.js, style.css), and the hand unchanged
let tabWho = null; function tabDown(u, e) {
  const was = handSlot, who = () => { drawWho(); document.body.classList.add("tab"); };
  if (u !== "tab") return SHORTCUTS[u] ? SHORTCUTS[u](e) : who();      // (Tab given to another action, or none)
  SHORTCUTS.tab(e); clearTimeout(tabWho); tabWho = setTimeout(() => { tabWho = null; if (meObs && handSlot !== was) selectSlot(was); who(); }, 350);
}
addEventListener("keyup", (e) => {
  const k = keyId(e);
  if (k === " " && me && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) e.preventDefault();      // (Space is the jump: it presses no button that has the focus, scrolls nothing)
  keys.delete(k);
  if (k === "shift") { keys.delete("shift"); if (opt("sprint") === "hold") runKey = false; }
  if (k === "tab") { clearTimeout(tabWho); document.body.classList.remove("tab"); }
  syncWalk();
});
addEventListener("blur", () => { clearTimeout(tabWho); runKey = false; keys.clear(); document.body.classList.remove("tab"); syncWalk(); });
$("goalhide").onclick = $("goalhint").onclick = () => toggleGoals();
$("goals").onclick = (e) => { if (me && !e.target.closest(".gf")) { drawWho(); document.body.classList.toggle("tab"); } };   // (a phone has no Tab: a tap on the goals; who.js)
