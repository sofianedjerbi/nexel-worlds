// A furnace's window, and a campfire's (#506): the chest's window (chest.js: its paper, its cells, your pack under, its
// line of words) with the works in place of the chest's things. What goes in lies over what burns; the flame between
// them is the piece burning (it burns down as it is used up); the arrow fills as a thing is made; what is made comes
// out in the lighter cell. It works over the world's time, the window open or not, with you near or far.
//   a click on a thing of yours (a tap, E)   the whole stack goes to the place that takes it; a right-click (X): half
//   a click on a place                       what lies there comes back to you; "take all": what is made
// The server says its state at each change (sim/working.py works_said; the world's "works" event: state.js), with the
// seconds the work going on still takes: between two of its words the arrow goes on by the clock.
$("chestin").insertAdjacentHTML("beforebegin", `<div class="well" id="worksin"><div class="works"><div class="stack"></div></div></div>`);
const WORK_PLACES = ["in", "fuel", "out"], WORK_VERB = {furnace: "smelt", campfire: "cook"};
// the flame (16 x 16): k its outline, r o y w the fire from its edge to its heart
const FLAME = `................|........k.......|.......krk......|.......krrk.....|......krrrk.....|.....krrorrk....|....krroorrk....|....krooyorrk...|...krroyyoork...|...kroyyyyork...|...kroywwyork...|...kroywwyork...|....kroyyork....|.....kkkkkk.....|................|................`.split("|");
let worksTile = null, works = null, worksAt = {zone: "pack", i: 0}, worksBusy = false, worksSaidAt = 0;   // the open one's tile; its state, the server's; the cursor; an action of its own is on its way; when the state came
const worksFlame = Object.assign(document.createElement("canvas"), {width: FLAME.length, height: FLAME.length}), worksArrow = Object.assign(document.createElement("canvas"), {width: 22, height: 15, className: "arrow"});

const worksOf = (c) => RULES.workers[CH[c]];                 // a tile's letter -> "furnace", "campfire", or nothing
const worksOffer = (p) => ({text: capital(WORK_VERB[worksOf(combAt(p.x, p.y))]), run: () => openWorks(actTarget || p)});   // (intent.js)
const worksHeld = (place) => Object.entries((works && works[place]) || {})[0] || [null, 0];      // a place holds one kind: [its name, how many]
function worksTold(w) { works = w; worksSaidAt = performance.now(); chestDraw(); }
async function openWorks(p) {
  const r = await act("take", {x: p.x, y: p.y, list: true}, true); if (!r || !r.ok) { if (r) toast(errorText(r), true); return; }
  closeChest(); chestMoved = {}; worksTile = {x: p.x, y: p.y}; worksAt = {zone: chestPack().length ? "pack" : "works", i: 0};
  $("worksin").style.display = ""; $("chestin").style.display = $("chestalike").style.display = "none";
  $("chest").style.display = "block"; sfx("open"); worksTold(r.result.works); requestAnimationFrame(worksFrame);
}
function worksShut() { worksTile = works = null; $("worksin").style.display = "none"; $("chestin").style.display = $("chestalike").style.display = ""; }   // (chest.js closeChest)
worksShut();
// A stack across: `n` of a kind of yours in ("store": the server finds its place), or out of a place ("take"; no kind named: all that is made)
async function worksMove(tool, item, n) {
  if (worksBusy || !worksTile || (item ? n < 1 : tool === "store")) return false;
  worksBusy = true;
  const r = await act(tool, {...worksTile, ...(item ? {item, n} : {})}, true);
  worksBusy = false;
  if (!r || !r.ok) { if (r) toast(errorText(r), true); return false; }
  sfx("ui"); if (worksTile) worksTold(r.result.works); return true;
}
const worksGo = (at, half) => { const [name, n] = at.zone === "pack" ? [chestPack()[at.i], chestCount("pack", chestPack()[at.i])] : worksHeld(WORK_PLACES[at.i]);
  return name ? worksMove(at.zone === "pack" ? "store" : "take", name, half ? Math.ceil(n / 2) : n) : false; };
function worksSeen(e) { if (worksTile && e.x === worksTile.x && e.y === worksTile.y) worksTold(e.works); }      // (one made, or someone else's hand in it)
function worksCell(zone, i, name, n, cls) {
  const d = name ? craftCell(name, n > 1 ? n : null, cls) : Object.assign(document.createElement("div"), {className: "cell " + cls});
  if (zone === worksAt.zone && i === worksAt.i && (name || zone === "works")) d.classList.add("cur");
  d.dataset.zone = zone; d.dataset.i = i; d.title = "";
  if (!name && zone === "pack") return d;
  d.onmouseenter = () => { if (worksAt.zone !== zone || worksAt.i !== i) { worksAt = {zone, i}; chestDraw(); } };
  d.onclick = () => { worksAt = {zone, i}; worksGo(worksAt, false); };
  d.oncontextmenu = (e) => { e.preventDefault(); worksAt = {zone, i}; worksGo(worksAt, true); };
  return d;
}
// How far the work going on is (0 to 1), and how much of the piece burning is left (1 to 0), now
function worksNow() {
  const left = works.left == null ? null : Math.max(0, works.left - (performance.now() - worksSaidAt) / 1000), done = left == null ? 0 : 1 - left / works.takes;
  return {done, fuel: works.of ? Math.max(0, (works.burn - done) / works.of) : 0};
}
function worksPaint() {
  const {done, fuel} = worksNow(), ink = "#754c60", off = "#cfad84", col = {k: ink, r: "#e8613a", o: "#f08a3c", y: "#f6c45a", w: "#fff1a8"};
  let g = worksFlame.getContext("2d"); g.clearRect(0, 0, FLAME.length, FLAME.length);
  const rows = FLAME.map((r, y) => /[royw]/.test(r) ? y : -1).filter((y) => y >= 0), cut = rows[0] + (1 - fuel) * rows.length;      // (it burns down from its tip)
  FLAME.forEach((r, y) => [...r].forEach((ch, x) => { if (ch === ".") return; g.fillStyle = ch !== "k" && y < cut ? off : col[ch]; g.fillRect(x, y, 1, 1); }));
  g = worksArrow.getContext("2d"); g.clearRect(0, 0, 22, 15);
  const inside = (x, y) => x >= 0 && (x < 13 ? y >= 5 && y <= 9 : Math.abs(y - 7) <= 21 - x);
  for (let y = 0; y < 15; y++) for (let x = 0; x < 22; x++) { if (!inside(x, y)) continue;
    const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
    g.fillStyle = edge ? ink : x < done * 22 ? col.y : off; g.fillRect(x, y, 1, 1); }
}
function worksFrame() { if (!worksTile || !works) return; worksPaint(); requestAnimationFrame(worksFrame); }
function worksSays() {
  const kind = works.kind, verb = WORK_VERB[kind], table = RULES.works[kind], keys = document.body.classList.contains("bykeys") && !TOUCH, click = TOUCH ? "Tap" : keys ? "E" : "Click";
  const names = (o) => Object.keys(o).map((k) => label(k)).join(", "), head = (name, n) => `${capital(label(name))}${n > 1 ? ", " + n : ""}. ${click}: `;
  if (worksAt.zone === "works") {
    const place = WORK_PLACES[worksAt.i], [name, n] = worksHeld(place);
    if (name) return `${head(name, n)}take ${n > 1 ? "them" : "it"} out.`;
    return place === "in" ? `What it ${verb}s goes here: ${names(table)}.` : place === "fuel" ? `What burns goes here: ${names(RULES.fuel)}.` : `What it makes comes out here.`;
  }
  const name = chestPack()[worksAt.i], n = chestCount("pack", name), it = n > 1 ? "them" : "it";
  if (!name) return "";
  if (table[name]) return `${head(name, n)}put ${it} in to ${verb}.${table[name].n > 1 ? ` ${table[name].n} make one ${label(table[name].out)}.` : ""}`;
  if (RULES.fuel[name]) return `${head(name, n)}put ${it} under to burn. A piece ${verb}s ${RULES.fuel[name]}.`;
  return `${capital(label(name))}. A ${kind} does not take it.`;
}
function worksDraw() {      // (chest.js chestDraw, while one of these is open)
  if (!meObs || !works) return;
  if (!worksOf(combAt(worksTile.x, worksTile.y))) return closeChest();      // (broken under your hands)
  const list = chestPack(), cols = CHEST.cols, n = Math.max(2, Math.ceil(list.length / cols)) * cols, stack = $("worksin").firstChild.firstChild;
  if (worksAt.zone === "pack") worksAt = list.length ? {zone: "pack", i: Math.max(0, Math.min(list.length - 1, worksAt.i))} : {zone: "works", i: 0};
  const cells = WORK_PLACES.map((p, i) => worksCell("works", i, ...worksHeld(p), p === "out" ? "res" : ""));
  stack.replaceChildren(cells[0], worksFlame, cells[1]); stack.parentNode.replaceChildren(stack, worksArrow, cells[2]);
  $("chestpack").replaceChildren(...[...Array(n)].map((_, i) => worksCell("pack", i, list[i] || null, list[i] ? chestCount("pack", list[i]) : 0, "")));
  $("chesttitle").textContent = capital(works.kind); $("chestall").classList.toggle("off", !worksHeld("out")[0]);
  $("chestsays").textContent = worksSays(); worksPaint();
}
// Keys while it is open (chest.js chestKey)
function worksKey(k, e) {
  const dir = KEYDIR[k], list = chestPack(), cols = CHEST.cols, i = worksAt.i;
  if (dir) {
    if (worksAt.zone === "works") {      // the three places: in over fuel, out to their east; under them, your pack
      if (dir === "S") worksAt = i === 0 ? {zone: "works", i: 1} : list.length ? {zone: "pack", i: 0} : worksAt;
      else worksAt.i = dir === "E" ? 2 : dir === "W" ? (i === 2 ? 0 : i) : i === 1 ? 0 : i;
    } else if (dir === "E" || dir === "W") worksAt.i = Math.max(0, Math.min(list.length - 1, i + (dir === "E" ? 1 : -1)));
    else if (dir === "S") worksAt.i = Math.min(list.length - 1, i + cols);
    else worksAt = i >= cols ? {zone: "pack", i: i - cols} : {zone: "works", i: 1};
    sfx("ui");
  } else if (k === "enter" || k === " " || k === "e") { if (!e.repeat) worksGo(worksAt, false); return true; }
  else if (k === "x") { if (!e.repeat) worksGo(worksAt, true); return true; }
  else return false;
  chestDraw();
  return true;
}
