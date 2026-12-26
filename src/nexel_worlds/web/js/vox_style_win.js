// VOX: the X-RAY WINDOW of the 2.5D look (vox_style.js draws with it). No game global.
// Under the land nothing is taken out of the land's faces: the land is whole, as on the surface. What lets you see in is a MASK: the air of your space
// (a box a tile: its floor up to its ceiling; vox_style_land.js `win`) seen from the eye, drawn first into a picture of its own, a px a px of the land's:
// how far from the eye the nearest of those boxes is (two numbers a px: the boxes as they are, and the same a little wider: the window's rim).
// The land's painter (vox_style_glsl.js) then leaves out what is nearer than that: you look through a hole of your cave's own shape, straight to its floor
// and walls; outside it the world is untouched. Walking moves nothing but the eye; a space that changed changes these few boxes, never the land.
//   VoxStyleWin.create(gl) -> {set(tiles: [[x, y, lo, hi, sky: 1 under the open sky]...], per), n, ver, tiles, pass(m, ctr, bend, w, h): the mask's picture is made (unit 4 holds it after), back(rgb, wash): what is behind the land taken away, under the hour's wash}
// FLOORS FIRST (the mask's depth a px): a floor of your space where one is seen there (a box's floor, a quad of its own), else the box nearest the
// eye; of two floors, the nearest the eye. So at a stair's foot the passage beside its tall last tread shows its floors, not the tread's wall over
// them (#716). The order is the boxes' own and the eye's, never where you stand in them: walking or dropping inside your space moves no px from one
// box to another (counted from your tile, a drop between two levels met no box for a frame and the whole order flipped: a quarter of the picture).
// Nothing is cut away: what is left out is land in front of that floor or box.
const VoxWinGLSL = (() => {   // (the window's shaders: the mask's (MV, MF) and what is behind the land left out (BV, BF))
  const FAR = "255.9";
  const MV = `#version 300 es
  in vec3 p; in float s; uniform mat4 m; uniform vec3 ctr; uniform float bend; out highp float vw; flat out float st;
  ${VoxStyleGLSL.SINK}
  void main() { vec3 q = p; q.y -= bend * sink(ctr.z - 1., q.z); gl_Position = m * vec4(q, 1.); vw = gl_Position.w; st = s; }`;   // (bent north of you as the land is)
  const MF = `#version 300 es
  precision highp float; in highp float vw; flat in float st; uniform float ns; out vec4 o;
  void main() { float f = clamp(vw, 0., ${FAR}) * 256., hi = floor(f / 256.), lo = floor(f - hi * 256.); o = vec4(hi / 255., lo / 255., hi / 255., lo / 255.);
    gl_FragDepth = ns > 0. ? (st + clamp(vw / ${FAR}, 0., .999)) / ns : gl_FragCoord.z; }`;   // (tiles from the eye, a 256th of a tile exact, in two bytes) (ns: by rank first, a floor before a wall, then by how near the eye: set)
  const BV = `#version 300 es
  in vec3 p; void main() { gl_Position = vec4(p.xy, .9999, 1.); }`;
  const BF = `#version 300 es
  precision mediump float; uniform sampler2D mk; uniform vec3 bc; uniform vec4 hwash; out vec4 o;
  void main() { vec4 k = texelFetch(mk, ivec2(gl_FragCoord.xy), 0); if (k.b + k.a == 0.) discard; o = vec4(mix(bc, hwash.rgb, hwash.a), 1.); }`;   // (hwash: the hour's wash, vox_style_fs.js)
  return {MV, MF, BV, BF};
})();
const VoxStyleWin = (() => {
  const H = VoxStyleGLSL.H, VB = 4 * Float32Array.BYTES_PER_ELEMENT;   // (VB: a vertex's bytes: x, y, z and its rank: a floor 0, a wall or top 1)
  const {MV, MF, BV, BF} = VoxWinGLSL;
  function create(gl, unit = 4) {   // (unit: the texture unit the mask is left on: 4 for your space, 5 for the one it was before a change of kind: vox_style.js K.W2)
    const prog = (vs, fs) => { const p = gl.createProgram(); for (const [ty, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const sh = gl.createShader(ty); gl.shaderSource(sh, s); gl.compileShader(sh); if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh)); gl.attachShader(p, sh); } gl.bindAttribLocation(p, 0, "p"); gl.bindAttribLocation(p, 1, "s"); gl.linkProgram(p); return p; };
    const mp = prog(MV, MF), bp = prog(BV, BF), U = {}, u = (p, n) => U[n] || (U[n] = gl.getUniformLocation(p, n));
    const buf = gl.createBuffer(), vao = gl.createVertexArray(), fb = gl.createFramebuffer(), tx = gl.createTexture(), rb = gl.createRenderbuffer();
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, VB, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, VB, 3 * Float32Array.BYTES_PER_ELEMENT); gl.bindVertexArray(null);
    let w = 0, h = 0, n = 0, nf = 0, ns = 2, tiles = [], boxes = [], ver = 0;
    // a tile's box, g tiles wider each way: its top and its four sides (the eye never comes in from under it)
    function box(d, o, x, y, lo, hi, g, sky, gs, s, fs) {   // (fs: its floor's rank, a quad of its own: undefined, no floor)   // (g: wider by g to the north (the section's rows lie there), half of it west, east and south: the rim) (sky: a tile under the open sky: wider to the south only: north and beside it stand the walls of its hole, seen and not looked through: the rim lay on a gorge's far cliff)
      const x0 = x - (sky ? 0 : gs), x1 = x + 1 + (sky ? 0 : gs), y0 = y - (sky ? 0 : g), y1 = y + 1 + gs, a = lo * H, b = hi * H, q = (...c) => { for (const i of [0, 1, 2, 0, 2, 3]) { d[o++] = c[i][0]; d[o++] = c[i][1]; d[o++] = c[i][2]; d[o++] = s; } };
      q([x0, b, y0], [x1, b, y0], [x1, b, y1], [x0, b, y1]); q([x0, b, y1], [x1, b, y1], [x1, a, y1], [x0, a, y1]); q([x0, b, y0], [x1, b, y0], [x1, a, y0], [x0, a, y0]);
      q([x0, b, y0], [x0, b, y1], [x0, a, y1], [x0, a, y0]); q([x1, b, y0], [x1, b, y1], [x1, a, y1], [x1, a, y0]);
      if (fs !== undefined) { s = fs; q([x0, a, y0], [x1, a, y0], [x1, a, y1], [x0, a, y1]); } return o;
    }
    function set(list, per, mask = list) {   // (per(tile) -> tiles its box is wider to the north: the rim) (list: the window's tiles, what the tile-keyed things read; mask: the boxes the mask is drawn from, where they differ: the box that slides with your body, vox_style.js slideOf)
      tiles = list; boxes = mask; n = mask.length * 30; nf = mask.length * 36; ns = 2; ver++; const d = new Float32Array((6 + nf + n) * 4); let o = 0;
      for (const i of [0, 1, 2, 0, 2, 3]) { d[o++] = [-1, 1, 1, -1][i]; d[o++] = [1, 1, -1, -1][i]; d[o++] = 0; d[o++] = 0; }   // (the whole picture, for `back`)
      for (const g of [0, 1]) for (const t of mask) o = g ? box(d, o, t[0], t[1], t[2], t[3], per(t), t[4], .25, 0) : box(d, o, t[0], t[1], t[2], t[3], 0, t[4], 0, 1, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW);
    }
    function pass(m, ctr, bend, W, Hh) {
      gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tx); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      if (W !== w || Hh !== h) { w = W; h = Hh; gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const a of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, a, gl.NEAREST);
        gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb); }
      gl.viewport(0, 0, w, h); gl.disable(gl.BLEND); gl.disable(gl.STENCIL_TEST); gl.disable(gl.CULL_FACE); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(true); gl.colorMask(true, true, true, true);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(mp); gl.uniformMatrix4fv(u(mp, "m"), false, m); gl.uniform3fv(u(mp, "ctr"), ctr); gl.uniform1f(u(mp, "bend"), bend); gl.bindVertexArray(vao);
      gl.colorMask(true, true, false, false); gl.uniform1f(u(mp, "ns"), ns); gl.drawArrays(gl.TRIANGLES, 6, nf);      // the boxes as they are: a floor, else the nearest the eye, a px (set)
      gl.clear(gl.DEPTH_BUFFER_BIT); gl.colorMask(false, false, true, true); gl.uniform1f(u(mp, "ns"), 0); gl.drawArrays(gl.TRIANGLES, 6 + nf, n);   // and a tile wider: the rim, the nearest the eye
      gl.colorMask(true, true, true, true); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.activeTexture(gl.TEXTURE0);
    }
    // behind land that was left out and has nothing behind it (rock has no faces inside): the dark of the earth, as far as anything
    function back(rgb, wash) { gl.useProgram(bp); gl.uniform1i(u(bp, "mk"), 4); gl.uniform3fv(u(bp, "bc"), rgb); gl.uniform4fv(u(bp, "hwash"), wash); gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLES, 0, 6); }
    return {set, pass, back, get n() { return boxes.length; }, get ver() { return ver; }, get tiles() { return tiles; }, get boxes() { return boxes; }};
  }
  return {create};
})();
