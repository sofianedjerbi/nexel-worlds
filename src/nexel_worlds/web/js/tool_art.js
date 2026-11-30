// Swings for the tools the character sheet has no drawing of. The sheet (Sprout Lands) has an axe, a hoe and a watering
// can; a pickaxe, a sword and a spear were all swung as the axe. Each gets its own rows, made from the axe's: the same
// frames, hand and arc, with only the tool redrawn where the axe was (its handle gives the direction it points).
// The rows are added under the sheet once, when it loads (assets.js), so everything built from the sheet afterwards
// (a person's colour, their race, their clothes) has them too. ANIM in sprites.js names the rows.
// (This file comes before assets.js in the page: after it, a sheet already in the browser's cache could be loaded
// before this was read, "ToolArt is not defined", and the page never started.)

// The colours a tool is drawn in, the pad it is drawn on and the two passes that put it on a frame (ToolRedraw's).
const ToolInk = (() => {
  const HEAD = new Set(["129,129,129", "183,183,183"]), HANDLE = new Set(["170,121,89", "144,98,93"]);
  const C = {wood: [170, 121, 89], dark: [144, 98, 93], iron: [129, 129, 129], steel: [183, 183, 183], edge: [158, 170, 182], blade: [226, 232, 236], gold: [222, 178, 86]};
  const pad = document.createElement("canvas"); pad.width = pad.height = CELL * 8;

  // The tool drawn `UP` times too big on `big`, onto the frame's pixels `d` (`was`: where the axe was; redraw)
  function toolOnto(d, was, big, UP) {
    const px = big.getImageData(0, 0, CELL * UP, CELL * UP).data, PAL = Object.values(C);
    for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) {
      const votes = new Array(PAL.length).fill(0); let n = 0;
      for (let sy = 0; sy < UP; sy++) for (let sx = 0; sx < UP; sx++) { const j = ((y * UP + sy) * CELL * UP + x * UP + sx) * 4;
        if (px[j + 3] < 128) continue; n++;
        let best = 0, bd = 1e9; PAL.forEach((c, q) => { const dd = (c[0] - px[j]) ** 2 + (c[1] - px[j + 1]) ** 2 + (c[2] - px[j + 2]) ** 2; if (dd < bd) { bd = dd; best = q; } });
        votes[best]++; }
      if (n < UP * UP * .42) continue;
      const i = y * CELL + x; if (d[i * 4 + 3] && !was[i]) continue;          // never over the body or the arc: the tool passes behind
      const c = PAL[votes.indexOf(Math.max(...votes))];
      d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255; was[i] = 2;
    }
  }
  // The body under where the axe lay, on the frame's pixels `d` (`all`: the axe's pixels; `key`: a pixel's colour; redraw)
  function bodyThrough(d, was, all, key) {
    // Where the axe lay over the body and the new tool does not, the body shows through: the commonest colour around.
    for (let pass = 0; pass < 2; pass++) for (const i of all) {
      if (was[i] === 2 || d[i * 4 + 3]) continue;
      const x = i % CELL, y = Math.floor(i / CELL), seen = {}; let n = 0, best = null;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const j = (y + dy) * CELL + x + dx;
        if ((dx || dy) && x + dx >= 0 && x + dx < CELL && y + dy >= 0 && y + dy < CELL && d[j * 4 + 3] && was[j] !== 2) { n++; const k = key(j); seen[k] = (seen[k] || 0) + 1; if (!best || seen[k] > seen[best]) best = k; } }
      if (n >= 5) { const c = best.split(",").map(Number); d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255; }
    }
  }
  return {HEAD, HANDLE, C, pad, toolOnto, bodyThrough};
})();

const ToolRedraw = (() => {
  const {HEAD, HANDLE, C, pad, toolOnto, bodyThrough} = ToolInk;
  // One frame (48 x 48 RGBA, changed in place): the axe out, `kind` in.
  function redraw(d, kind) {
    const key = (i) => d[i * 4 + 3] ? d[i * 4] + "," + d[i * 4 + 1] + "," + d[i * 4 + 2] : null;
    const head = [], handle = [];
    for (let i = 0; i < CELL * CELL; i++) { const k = key(i); if (HEAD.has(k)) head.push(i); else if (HANDLE.has(k)) handle.push(i); }
    if (!head.length) return;
    const xy = (i) => [i % CELL, Math.floor(i / CELL)], mean = (list) => { let x = 0, y = 0; for (const i of list) { x += i % CELL; y += Math.floor(i / CELL); } return [x / list.length, y / list.length]; };
    const ch = mean(head), cn = handle.length ? mean(handle) : null;
    // which way the tool points: from the middle of the handle to the middle of the head
    let ux, uy;
    if (cn && Math.hypot(ch[0] - cn[0], ch[1] - cn[1]) > .8) { ux = ch[0] - cn[0]; uy = ch[1] - cn[1]; }
    else { let bx = 0, by = 0, n = 0;                      // seen end on (no handle to speak of): away from the body
      for (let i = 0; i < CELL * CELL; i++) if (d[i * 4 + 3] && !HEAD.has(key(i)) && !HANDLE.has(key(i))) { bx += i % CELL; by += Math.floor(i / CELL); n++; }
      ux = ch[0] - bx / n; uy = ch[1] - by / n; }
    const len = Math.hypot(ux, uy) || 1; ux /= len; uy /= len;
    const vx = -uy, vy = ux, along = (i) => (i % CELL) * ux + Math.floor(i / CELL) * uy;
    const all = handle.concat(head), first = all.reduce((a, b) => along(a) <= along(b) ? a : b), last = all.reduce((a, b) => along(a) >= along(b) ? a : b);
    const grip = handle.length ? xy(handle.reduce((a, b) => along(a) <= along(b) ? a : b)) : xy(first);
    const reach = along(last) - (grip[0] * ux + grip[1] * uy);               // from the hand to the tip of the axe
    const was = new Uint8Array(CELL * CELL);              // 1: the axe was here (it may be painted on); 2: painted
    for (const i of all) was[i] = 1;
    // The tool is drawn eight times too big, as solid shapes along its own axis (x from the hand outwards, y across),
    // then each pixel takes the colour that covers most of it. Drawn straight onto the pixels, a thin tool at an angle
    // came out as a dotted line.
    const UP = 8, big = pad.getContext("2d", {willReadFrequently: true});
    big.setTransform(1, 0, 0, 1, 0, 0); big.clearRect(0, 0, CELL * UP, CELL * UP);
    big.setTransform(UP * ux, UP * uy, UP * vx, UP * vy, UP * (grip[0] + .5 - ux * .5), UP * (grip[1] + .5 - uy * .5));
    const box = (x0, x1, y0, y1, c) => { big.fillStyle = `rgb(${c})`; big.fillRect(x0, y0, x1 - x0, y1 - y0); };
    const shape = (pts, c) => { big.fillStyle = `rgb(${c})`; big.beginPath(); pts.forEach(([x, y], i) => i ? big.lineTo(x, y) : big.moveTo(x, y)); big.closePath(); big.fill(); };
    if (kind === "pickaxe") {                              // the handle stays; across its end, a bar bent back, pointed at both tips
      for (const i of head) d[i * 4 + 3] = 0;
      const k = Math.max(reach - 1, 3.5);
      shape([[k - 2.2, -4.8], [k - .1, -2.7], [k + 1.1, -1], [k + 1.1, 1], [k - .1, 2.7], [k - 2.2, 4.8], [k - 2.9, 3.5], [k - 1.6, 1.7], [k - 1.1, 0], [k - 1.6, -1.7], [k - 2.9, -3.5]], C.iron);
      shape([[k - 2.2, -4.8], [k - 1, -3.5], [k - 2, -2.7], [k - 2.9, -3.5]], C.steel);
      shape([[k - 2.2, 4.8], [k - 1, 3.5], [k - 2, 2.7], [k - 2.9, 3.5]], C.steel);
    } else if (kind === "sword") {                         // a short grip, a guard across, then the blade to past where the axe reached
      for (const i of all) d[i * 4 + 3] = 0;
      const tip = Math.max(reach + 2.5, 9);
      box(0, 2, -.6, .6, C.dark);
      shape([[2.9, -1], [tip - 1.6, -1], [tip, 0], [tip - 1.6, 1], [2.9, 1]], C.blade);
      shape([[2.9, .1], [tip - 1.6, .1], [tip - .8, .5], [tip - 1.6, 1], [2.9, 1]], C.edge);
      box(1.9, 2.9, -2.2, 2.2, C.gold);
    } else {                                               // spear: a long shaft through the hand, a leaf-shaped point at the end
      for (const i of all) d[i * 4 + 3] = 0;
      const tip = Math.max(reach + 4.5, 11);
      box(-3.5, tip - 3, -.6, .6, C.wood);
      box(tip - 4, tip - 3, -.9, .9, C.dark);
      shape([[tip - 3.2, 0], [tip - 2.2, -1.6], [tip + .6, 0], [tip - 2.2, 1.6]], C.steel);
      shape([[tip - 3.2, 0], [tip - 2.2, 1.6], [tip + .6, 0]], C.iron);
    }
    toolOnto(d, was, big, UP);
    bodyThrough(d, was, all, key);
  }
  return redraw;
})();

const ToolTier = (() => {
  // A TOOL OF A TIER takes its metal's colours, in the paw and in its swing (#393, the owner's yes): the four greys of a
  // tool's metal (its head's two, a blade's edge and face) become the tier's; iron keeps them (they are iron's). The same
  // four on every tool and every swing, held (hold_art.js), cut (swing_art.js) or chopped (the sheet's rows): one rule.
  const GREY = ["129,129,129", "183,183,183", "158,170,182", "226,232,236"];
  const METAL = {wood: ["7a5236", "b88a5c", "a0714a", "c99a6e"], stone: ["5d6260", "8a8f8c", "6e7470", "a3a8a0"],
    copper: ["93502c", "d9844f", "c06a3a", "f2b27e"], titanium: ["6f8db3", "a9c6e6", "7f9fc6", "e6f2ff"]};
  const rgb = (h) => [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  // the tier of a tool held: its name's, the plain axe and pickaxe stone's; none for what has no tier (a spear, a hoe)
  const tierOf = (item) => { const m = /^(wood|stone|copper|iron|titanium)_(?:axe|pickaxe|sword)$/.exec(item || ""); return m ? m[1] : item === "axe" || item === "pickaxe" ? "stone" : null; };
  const tinted = new WeakMap();
  // the 48 x 48 cell of `img` at (sx, sy) as `item` shows it: [img, sx, sy] to draw from, the same when its tier is iron's
  // or it has none. Made once a cell and tier, on a canvas of its own (the sheet itself is never read back: it stays on the GPU)
  function inTier(img, sx, sy, item) {
    const t = tierOf(item); if (!img || !METAL[t]) return [img, sx, sy];
    let m = tinted.get(img); if (!m) tinted.set(img, m = new Map());
    const key = sx + "," + sy + "," + t;
    if (!m.has(key)) {
      const c = document.createElement("canvas"); c.width = c.height = CELL; const g = c.getContext("2d", {willReadFrequently: true});
      g.drawImage(img, sx, sy, CELL, CELL, 0, 0, CELL, CELL); const f = g.getImageData(0, 0, CELL, CELL), d = f.data, to = METAL[t].map(rgb);
      for (let i = 0; i < d.length; i += 4) { const k = d[i + 3] ? GREY.indexOf(d[i] + "," + d[i + 1] + "," + d[i + 2]) : -1; if (k >= 0) d.set(to[k], i); }
      g.putImageData(f, 0, 0); m.set(key, c);
    }
    return [m.get(key), 0, 0];
  }
  return {tierOf, inTier};
})();

const ToolArt = (() => {
  const AXE_ROW = 16, KINDS = ["pickaxe", "sword", "spear"];
  const redraw = ToolRedraw, {tierOf, inTier} = ToolTier;
  // The sheet with the new rows under it: a canvas that stands in for the image (same width, taller).
  function extend(img) { const g = steps(img); let r; do r = g.next(); while (!r.done); return r.value; }
  // The same, a few frames at a time (assets.js, as the page loads): 8 ms of it, then the page's other work and a frame of the
  // wait (index.html #boot): as one task, 0.7 s on a phone's CPU (x4), the bar would stand still, the page not answer.
  // (the next piece as the next task, by a message: a chain of setTimeout(0) waits 4 ms each from the fifth on, idle)
  const soon = (img) => new Promise((ok) => { const g = steps(img), ch = new MessageChannel(), run = () => { const t = performance.now(); for (;;) { const r = g.next(); if (r.done) { ch.port1.close(); return ok(r.value); } if (performance.now() - t > 12) return ch.port2.postMessage(0); } };
    ch.port1.onmessage = run; run(); });
  function* steps(img) {
    const W = img.width, H = img.height, c = document.createElement("canvas");
    c.width = W; c.height = H + KINDS.length * 4 * CELL;
    const g = c.getContext("2d"); g.drawImage(img, 0, 0);
    // The axe's four rows are read once, from a small canvas made for reading, and each frame is cut out of that in
    // memory, not a frame at a time from the sheet's own canvas (96 reads: the browser warns of it, and
    // a canvas that is read back like that is moved off the GPU, where everything drawn from the sheet comes from.)
    const axe = document.createElement("canvas"); axe.width = W; axe.height = 4 * CELL;
    const ag = axe.getContext("2d", {willReadFrequently: true}); ag.drawImage(img, 0, AXE_ROW * CELL, W, 4 * CELL, 0, 0, W, 4 * CELL);
    const src = ag.getImageData(0, 0, W, 4 * CELL).data;
    for (const [n, kind] of KINDS.entries()) {
      for (let r = 0; r < 4; r++) for (let col = 0; col < W / CELL; col++) {
        const f = new ImageData(CELL, CELL);
        for (let y = 0; y < CELL; y++) f.data.set(src.subarray(((r * CELL + y) * W + col * CELL) * 4, ((r * CELL + y) * W + (col + 1) * CELL) * 4), y * CELL * 4);
        redraw(f.data, kind);
        g.putImageData(f, col * CELL, H + (n * 4 + r) * CELL);
        yield;                                             // (a frame of a tool done: soon() may stop here)
      }
    }
    c.complete = true; c.src = img.src;                    // (what the code asks of the image it replaces)
    return c;
  }
  return {extend, soon, KINDS, redraw, tierOf, inTier};
})();
