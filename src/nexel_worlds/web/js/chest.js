// A chest's window (#503: "a proper chest inventory UI, intuitive"), drawn as the inventory is (bag.js: its paper,
// its sunk cells, its cursor): the chest's things over yours, a cell a kind, and under them one line that tells what
// the cell pointed at is and what a click does there, so no key has to be known.
//   a click (a tap, E or Enter)   the whole stack goes across: out of the chest into your pack, or the other way
//   a right-click (X)             half of it (the bigger half)
//   a cell dragged                onto the other grid: the whole stack
//   "take all"                    everything in the chest; "put alike": every kind of yours the chest already holds
//   the arrows                    move the cursor through both grids; Esc (or the x) closes
// Closing says once what changed, all in all ("Chest: took 12 wood, put 9 iron ore"). What someone else puts in or
// takes out while it is open shows at once (the world's "chest" event, state.js).
// A basket opens the same window; a trough does not (it only takes feed: intent.js).
// (Before: "Open chest" took everything out and said it in a line of words; a thing went in only from your hand.)

// (its window is made here: index.html is at its 300 lines)
$("craft").insertAdjacentHTML("beforebegin", `<div id="chest"><div class="b paper" id="chestclose" title="Esc">x</div><div class="bhead"><b id="chesttitle">Chest</b><div class="b" id="chestall">take all</div><div class="b" id="chestalike">put alike</div></div><div class="well bgrid" id="chestin"></div><div class="blabel">Your pack</div><div class="well bgrid" id="chestpack"></div><div id="chestsays"></div></div>`);
const CHEST = {get cols() { return document.body.classList.contains("upright") ? 5 : 10; }};      // (a phone held upright: five cells a row, phone.css)
let chestTile = null, chestItems = {}, chestAt = {zone: "chest", i: 0}, chestMoved = {}, chestBusy = false;   // the open chest's tile; what it holds; the cursor; what went in (-) and out (+) since it opened; an action of its own is on its way

const chestPack = () => { const inv = meObs ? meObs.self.inventory : {}; return slots.filter((n) => n && inv[n] > 0); };   // your kinds, in your slots' order
const chestList = (zone) => zone === "chest" ? Object.keys(chestItems) : chestPack();
const chestCount = (zone, name) => (zone === "chest" ? chestItems : meObs.self.inventory)[name] || 0;
const chestName = () => chestTile && combAt(chestTile.x, chestTile.y) === "q" ? "Basket" : "Chest";
async function openChest(p) {
  const r = await act("take", {x: p.x, y: p.y, list: true}, true); if (!r || !r.ok) { if (r) toast(errorText(r), true); return; }
  chestTile = {x: p.x, y: p.y}; chestItems = r.result.chest || {}; chestMoved = {}; chestAt = {zone: Object.keys(chestItems).length ? "chest" : "pack", i: 0};
  $("chest").style.display = "block"; sfx("open"); chestDraw();
}
function closeChest() {
  if (!isOpen("chest")) return;
  $("chest").style.display = "none"; sfx("close");
  const took = Object.fromEntries(Object.entries(chestMoved).filter(([, n]) => n > 0)), put = Object.fromEntries(Object.entries(chestMoved).filter(([, n]) => n < 0).map(([k, n]) => [k, -n]));
  const said = [fmt(took) && "took " + fmt(took), fmt(put) && "put " + fmt(put)].filter(Boolean).join(", ");
  if (said) toast(`${chestName()}: ${said}`);
  chestTile = null; worksShut();      // (a furnace's window is this one too: works.js)
}
// One stack across: `n` of the kind out of the chest (zone "chest") or into it. One at a time: the next waits for the server's word
async function chestMove(zone, name, n) {
  if (chestBusy || !chestTile || !name || n < 1) return false;
  chestBusy = true;
  const r = await act(zone === "chest" ? "take" : "store", {...chestTile, item: name, n}, true);
  chestBusy = false;
  if (!r || !r.ok) { if (r) toast(errorText(r), true); return false; }
  chestItems = r.result.chest || {}; chestMoved[name] = (chestMoved[name] || 0) + (zone === "chest" ? n : -n); sfx("ui");
  chestDraw(); return true;
}
const chestGo = (at, half) => { const name = chestList(at.zone)[at.i], n = chestCount(at.zone, name); return chestMove(at.zone, name, half ? Math.ceil(n / 2) : n); };
async function chestTakeAll() { for (const name of Object.keys(chestItems)) if (!await chestMove("chest", name, chestItems[name])) return; }
async function chestPutAlike() { for (const name of chestPack().filter((n) => chestItems[n])) if (!await chestMove("pack", name, chestCount("pack", name))) return; }
// Someone else's hand in the open chest (the world's event: state.js)
function chestSeen(e) {
  if (!chestTile || e.x !== chestTile.x || e.y !== chestTile.y || e.name === me) return;
  const m = new Map(Object.entries(chestItems));      // (a Map: the names are the server's words, never written as an object's keys)
  for (const [k, n] of Object.entries(e.stored || {})) m.set(k, (m.get(k) || 0) + n);
  for (const [k, n] of Object.entries(e.took || {})) m.set(k, (m.get(k) || 0) - n);
  chestItems = Object.fromEntries([...m].filter(([, n]) => n > 0));
  chestDraw();
}
function chestCell(zone, name, i) {
  const d = name ? craftCell(name, chestCount(zone, name) > 1 ? chestCount(zone, name) : null) : Object.assign(document.createElement("div"), {className: "cell"});
  if (name && zone === chestAt.zone && i === chestAt.i) d.classList.add("cur");
  d.dataset.zone = zone; d.dataset.i = i; d.title = "";
  if (!name) return d;
  d.onmouseenter = () => { if (chestAt.zone !== zone || chestAt.i !== i) { chestAt = {zone, i}; chestDraw(); } };
  d.onclick = () => { chestAt = {zone, i}; chestGo(chestAt, false); };
  d.oncontextmenu = (e) => { e.preventDefault(); chestAt = {zone, i}; chestGo(chestAt, true); };
  d.draggable = true; d.ondragstart = (e) => e.dataTransfer.setData("text/plain", zone + ":" + i);
  return d;
}
function drawChest() { if (isOpen("chest")) chestDraw(); }      // (ui.js: what you carry changed)
function chestDraw() {
  if (worksTile) return worksDraw();
  if (!meObs || !chestTile) return;
  if (!"Cq".includes(combAt(chestTile.x, chestTile.y))) return closeChest();      // (broken open, or burnt, under your hands)
  for (const zone of ["chest", "pack"]) {
    const list = chestList(zone), cells = Math.max(2, Math.ceil(list.length / CHEST.cols)) * CHEST.cols, el = $(zone === "chest" ? "chestin" : "chestpack");
    if (zone === chestAt.zone) chestAt.i = Math.max(0, Math.min(list.length - 1, chestAt.i));
    el.replaceChildren(...[...Array(cells)].map((_, i) => chestCell(zone, list[i] || null, i)));
    el.ondragover = (e) => e.preventDefault();
    el.ondrop = (e) => { e.preventDefault(); const [from, i] = e.dataTransfer.getData("text/plain").split(":"); if (from !== zone && (from === "chest" || from === "pack")) chestGo({zone: from, i: +i}, false); };
  }
  if (!chestList(chestAt.zone).length) { const other = chestAt.zone === "chest" ? "pack" : "chest"; if (chestList(other).length) { chestAt = {zone: other, i: 0}; return chestDraw(); } }
  $("chesttitle").textContent = chestName();
  $("chestall").classList.toggle("off", !Object.keys(chestItems).length); $("chestalike").classList.toggle("off", !chestPack().some((n) => chestItems[n]));
  const name = chestList(chestAt.zone)[chestAt.i], n = name ? chestCount(chestAt.zone, name) : 0, out = chestAt.zone === "chest", verb = out ? "take" : "put";
  const keys = document.body.classList.contains("bykeys") && !TOUCH, all = TOUCH ? "Tap" : keys ? "E" : "Click", half = TOUCH ? "" : keys ? "X" : "Right-click";
  $("chestsays").textContent = !name ? (Object.keys(chestItems).length ? "" : `The ${chestName().toLowerCase()} is empty, and so is your pack.`)
    : `${capital(label(name))}${n > 1 ? ", " + n : ""}. ${all}: ${verb} ${n > 1 ? "them" : "it"} ${out ? "out" : "in"}.${half && n > 1 ? ` ${half}: ${verb} ${Math.ceil(n / 2)}.` : ""}`;
}
// Keys while it is open
function chestKey(k, e) {
  if (worksTile) return worksKey(k, e);
  const dir = KEYDIR[k], list = chestList(chestAt.zone);
  if (dir) {
    const c = chestAt.i % CHEST.cols, r = Math.floor(chestAt.i / CHEST.cols), other = chestAt.zone === "chest" ? "pack" : "chest", rows = Math.max(1, Math.ceil(list.length / CHEST.cols));
    if (dir === "E" || dir === "W") chestAt.i = Math.max(0, Math.min(list.length - 1, chestAt.i + (dir === "E" ? 1 : -1)));
    else if (dir === "S" ? r + 1 < rows : r > 0) chestAt.i = Math.min(list.length - 1, chestAt.i + (dir === "S" ? CHEST.cols : -CHEST.cols));
    else if ((dir === "S") === (chestAt.zone === "chest") && chestList(other).length) {      // off the chest's last row: onto your first; off your first row: onto the chest's last
      const n = chestList(other).length; chestAt = {zone: other, i: Math.min(n - 1, (dir === "S" ? 0 : Math.floor((n - 1) / CHEST.cols) * CHEST.cols) + c)}; }
    sfx("ui");
  } else if (k === "enter" || k === " " || k === "e") { if (!e.repeat) chestGo(chestAt, false); return true; }
  else if (k === "x") { if (!e.repeat) chestGo(chestAt, true); return true; }
  else return false;
  chestDraw();
  return true;
}
$("chestclose").onclick = () => closeChest();
$("chestall").onclick = () => worksTile ? worksMove("take") : chestTakeAll();
$("chestalike").onclick = () => chestPutAlike();
