// Wear on the screen (#505: "the tools should break when used too much. Design mid-used and used tools inventory
// images"). What the server keeps is in your observation (self.used: item -> what is gone of the one in use, in
// uses for a tool, in half hearts turned for armour; RULES.life: what each lasts, sim/durability.py). From it:
//   its picture    the thing's own icon, chipped by a rule (the owner's pick: look 1): new; mid-used, under 2/3
//                  left: 2 bites out of its edge; used, under 1/3 left: 5 bites and a crack. The bites of a thing
//                  are always at the same places (drawn from its name): the used one has the mid-used one's and more
//   its bar        under it once it has been used (the pick: bar 4): as long as what is left, green over 2/3,
//                  yellow over 1/3, red under
//   when it breaks a line of words and a snap ("broke": the world's event)
const Worn = (() => {
  const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]], COLOUR = ["#7ec850", "#f6c45a", "#e8554a"];
  const used = () => (typeof meObs !== "undefined" && meObs && meObs.self.used) || {};
  const left = (name) => { const life = RULES.life[name], u = used()[name]; return life && u ? Math.max(0, 1 - u / life) : 1; };
  const state = (name) => { const l = left(name); return l < 1 / 3 ? 2 : l < 2 / 3 ? 1 : 0; };
  const rng = (name) => { let h = 2166136261; for (const ch of name) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return () => ((h = Math.imul(h ^ (h >>> 15), 2246822507) ^ Math.imul(h ^ (h >>> 13), 3266489909)) >>> 0) / 4294967296; };
  // A thing's picture (a canvas of any size: the pack's 16, a slot's 11), worn to a state: 1 mid-used, 2 used
  function chip(c, name, st) {
    if (!st) return c;
    const W = c.width, H = c.height, g = c.getContext("2d", {willReadFrequently: true}), im = g.getImageData(0, 0, W, H), d = im.data, R = rng(name);
    const on = (x, y) => x >= 0 && y >= 0 && x < W && y < H && d[(y * W + x) * 4 + 3] > 127;
    const dark = (x, y, f) => { const o = (y * W + x) * 4; for (let k = 0; k < 3; k++) d[o + k] = Math.round(d[o + k] * f); };
    const edge = []; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (on(x, y) && N4.some(([i, j]) => !on(x + i, y + j) && on(x - i, y - j) && on(x - 2 * i, y - 2 * j))) edge.push([x, y]);   // (only where it is 3 px thick: a handle keeps its line)
    const picks = []; for (let t = 0; edge.length && t < 200 && picks.length < 5; t++) { const p = edge[Math.floor(R() * edge.length)]; if (picks.every((q) => Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]) > 4)) picks.push(p); }
    const gone = [];
    picks.slice(0, [0, 2, 5][st]).forEach(([x, y], k) => { gone.push([x, y]); if (st === 2 && k < 3) { const [i, j] = N4.find(([i, j]) => on(x + i, y + j)) || [0, 0]; gone.push([x + i, y + j]); } });
    for (const [x, y] of gone) d[(y * W + x) * 4 + 3] = 0;
    for (const [x, y] of gone) for (const [i, j] of N4) if (on(x + i, y + j)) dark(x + i, y + j, .72);   // (the bite's rim: its own colour, darker)
    if (st === 2) { const inner = []; for (let y = 2; y < H - 2; y++) for (let x = 2; x < W - 2; x++) if (on(x, y) && N4.every(([i, j]) => on(x + i, y + j))) inner.push([x, y]);
      if (inner.length) { let [x, y] = inner[Math.floor(R() * inner.length)]; const sx = R() < .5 ? 1 : -1; for (let k = 0; k < 4 && on(x, y); k++) { dark(x, y, .55); k % 2 ? (x += sx) : y++; } } }   // (the crack: a dark line down through it)
    g.putImageData(im, 0, 0); c.dataset.worn = st; return c;
  }
  const icon = (c, name) => chip(c, name, state(name));
  // The bar under it (none on a new thing), and what a tip adds
  const bar = (name) => { if (!used()[name] || !RULES.life[name]) return ""; const l = left(name); return `<span class="wearbar" data-state="${state(name)}"><i style="width:${Math.max(6, Math.round(l * 100))}%;background:${COLOUR[state(name)]}"></i></span>`; };
  const tip = (name) => (used()[name] && RULES.life[name] ? ` · ${Math.max(1, Math.round(left(name) * 100))}% left before it breaks` : "");
  const sig = () => Object.keys(used()).map((n) => n + Math.round(left(n) * 50)).join();      // (what a redraw is due on: a 50th of a life)
  // The world's "broke": yours says so; anyone's snaps where it broke
  function broke(e) { sfx("snap", e.x, e.y); if (e.name === me) toast(`Your ${label(e.item)} broke`, true); }
  return {left, state, chip, icon, bar, tip, sig, broke};
})();
