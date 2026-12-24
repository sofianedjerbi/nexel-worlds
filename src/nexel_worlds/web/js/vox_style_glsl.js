// VOX: the 2.5D look's shaders (vox_style.js draws with them): the land's (VS, FS: every face from the atlas of paints,
// AW px a side; a face's kind says how it is lit: 0 a wall, 1 a top, 3 water,
// 7 far land, 8 a model's face, 9 a ghost, 10 a shadow) and the sprites' (SV, SF: px for px). No game global.
// THE X-RAY WINDOW (WIN, in both painters; vox_style_win.js makes the mask mk: tiles from the eye to your space's air, and to the same a tile wider): land nearer than your space is left out (xr > 0: the window open, its mask whole from that frame on: a solid edge, never a dither in or out);
// DEPTH is told inside it by the floors' own light (vox_style_fs.js: a floor dimmer the deeper it lies under the land round your hole, rz); the land is not cut for it: no section over the window's top edge, no strata, no lit lip:
// what the window shows is your space as it is, seen through the land (#716); along its sides the land kept beside it (side, B and C below);
// what stands there (a model, a sprite) is cut with it, as the land (#701, one rule: a bush, a wall's edge kept one px in two, the land cut, a disc's checker round you, in one frame); what stands over your window, a body, a creature, a tree, is not in it: drawn wholly or not at all (hd_stands.js, the cut). Nothing is cut: outside the mask every px is the surface's.
// HIGHP in FS and SF: a phone's GPU (Apple, Mali, Adreno) runs mediump as half floats (11 bits, 65504 at most); a desk runs it as full ones. A face's bits (ve, to 262144) and its paint's px (vu, to 1024) were rounded there:
// a top's lip and rim bits read wrong, a lit or dark line along whole rows of tiles at fixed rows of the screen, and px of the next paint ("line artefacts everywhere", the owner's phone). tests/e2e/test_e2e_hd_precision.py plays a phone's mediump here.
// What stands in the window (SF): as dim as its floor (vk.x), and what the window takes away goes whole, in one frame (vk.y). A paint that is not there: the land's mean colour (em), its px marked (raw).
const VoxStyleGLSL = (() => {
  // A LEVEL IS A CUBE: H tiles high (1: as tall as a tile is wide, the player's height), LV rows of paint a level (a side's slot is all of it: rows 16 - LV to 15)
  // (AW: the paints' sheet, px a side: 128 x 128 paints of 16 px. With 64 x 64, sprinting about, the land asked for more than its 4096 on a
  //  desk (1920 x 1080 as on 1800 x 1042 at 2) and on a phone (390 x 844 at 3) and on 960 x 540 too: the sheet was emptied and made again
  //  over and over, and faces were drawn with places given to other paints: grass tops as stone, stone fronts as grass. 16 MB of px)
  const AW = typeof window === "object" && window.SHEET_AW || 2048, H = 1,   // (SHEET_AW: tests, a sheet of their own size)
    LV = 16, LVC = `const float H = ${H.toFixed(1)}, LV = ${LV.toFixed(1)}, LV0 = ${(16 - LV).toFixed(1)};`;
  // THE BEND (the curved world: the land north of the eye's point sinks away to a horizon; vox_style.js project and vox_style_win.js sink it the same): FLAT FACETS 4 tiles long on the
  // curve dn squared (dn: tiles north of where the bend begins), straight between their corners: a straight block deep in the bend has straight edges. The corners are rows of the WORLD
  // (y = 4m - .5), so a crease stays on the land as you walk (#86); near you, up to the first corner 4 tiles off or more, the curve itself. On a row a multiple of 4 the corners are 4, 8, 12 ... tiles north.
  // sink(c, z): how far row z sinks, c: the row the bend begins at (the eye's point less 1); sinkd: its slope a tile north. JS: sinkAt(c, z); sink(dn): the eye on a corner row (hd.js viewOf)
  const SINK = "float knot(float c, float z) { return c + .5 - 4. * floor((z + .5) / 4.); } float sink(float c, float z) { float a = knot(c, z), n = a - 4., dn = max(0., c - z); return n < 4. ? dn * dn : n * n + (a + n) * (dn - n); } float sinkd(float c, float z) { float a = knot(c, z), n = a - 4.; return n < 4. ? 2. * max(0., c - z) : a + n; }",
    sinkAt = (c, z) => { const a = c + .5 - 4 * Math.floor((z + .5) / 4), n = a - 4, dn = Math.max(0, c - z); return n < 4 ? dn * dn : n * n + (a + n) * (dn - n); }, sink = (dn) => sinkAt(-.5, -.5 - dn);
  // THE CIRCLE OF SIGHT (PORT, in the land's and the sprites' painters; #716): the x-ray window is your whole space (vox_style_land.js: the flood of your cave, room, gorge, as far as it goes), the mask boxes (mk, vox_style_win.js) say how deep it is a px.
  // Land nearer than that, inside the circle round your body, has the circle's opacity (lens): 0 in the middle, 1 at the edge, one value a px, nothing stepped; the faded px are laid last (vox_style.js paintFrame, cp). Nothing is cut, no side, no section.
  const PORT = "uniform vec4 ci; uniform float ce; " +   // (ci: the circle of sight on the screen, art px, y up: its centre, clear to r0, gone from the land at r1: vox_style.js circleOf; ce: how open it is, eased 0..1)
    "float lens(vec2 f) { return 1. - ce * (1. - clamp((distance(f, ci.xy) - ci.z) / (ci.w - ci.z), 0., 1.)); } " +   // (the land's opacity here: 0 in the clear middle, 1 outside the edge; one value a px, nothing stepped)
    "float foot(float u) { return u < 2. ? .55 : u < 4. ? .78 : 1.; }";
  const VS = `#version 300 es
  in vec3 p; in vec2 uv; in vec4 a; in float e; uniform mat4 m; uniform vec3 ctr, go; uniform float bend; uniform sampler2D gw; out vec2 vu; out vec4 va, vs; flat out float ve; out vec3 wp; out highp float vw; flat out highp float vo;
  ${SINK}
  void main() { vec3 q = p; q.y -= bend * sink(ctr.z - 1., q.z); gl_Position = m * vec4(q, 1.); vw = gl_Position.w; vu = uv; vo = uv.y; va = a; ve = e; wp = p; vs = vec4(0.);
    if ((a.z > .5 && a.z < 1.5) || a.z > 9.5) { vec2 tl = floor(p.xz - step(8., mod(uv, 16.)) + .5) - go.xy; if (tl.x >= 0. && tl.y >= 0. && tl.x < go.z && tl.y < go.z) vs = texelFetch(gw, ivec2(tl), 0); } }`;   // (vs: the light of your space on this tile (vox_style.js `light`), for a floor and a shadow on one: its tile is its corner less where in its paint that corner is)
  const SV = `#version 300 es
  in vec3 p; in vec2 uv, k; in float s; out vec2 vu, vk; out float sil; void main() { gl_Position = vec4(p, 1.); vu = uv; sil = s; vk = k; }`;
  const SF = `#version 300 es
  precision highp float; in vec2 vu, vk; in float sil; uniform sampler2D t, mk; uniform float xr, hid; out vec4 o; ${PORT} void main0() { vec4 c = texture(t, vu); if (c.a < .5) discard;
    if (hid > .5) { if (distance(gl_FragCoord.xy, ci.xy) < ci.w) { o = c; return; } discard; }   // (hid: you are behind blocks and the circle of sight is open: inside it you are whole, past it not drawn (the one look for a body hidden is the x-ray, #729))
    if (vk.y < .5) discard;   // (vk.y: is it there: what the window takes away or gives back goes and comes whole, in one frame, never in steps of a dither; vk.x: as dim as the floor it stands on)
    o = sil > .5 && sil < 1.5 ? vec4(.95, .8, .55, .4) : sil > 2.5 ? vec4(mix(c.rgb, vec3(1., .97, .8), .45), 1.) : vec4(c.rgb * vk.x, c.a); } uniform vec4 hwash; void main() { main0(); o.rgb = mix(o.rgb, hwash.rgb * o.a, hwash.a); }`;   // (hwash: the hour's wash, on the px as it is drawn, vox_style_fs.js)   // (sil 3: a ghost: what would be put, pale)   // (a thing in front of you covers you whole, #729: no px of it is left out)
  return {AW, H, LV, LVC, SINK, sink, sinkAt, PORT, VS, SV, SF};      // (the land's fragment shader, FS: vox_style_fs.js)
})();
