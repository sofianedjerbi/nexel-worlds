// Your room under a roof, for the HD look's things (hd_things.js): what is built over it is not drawn.
//   HdRoom() -> {hid(x, y, z): not drawn, south(): the room's southmost row, key(): the room, as words}
const HdRoom = () => {
  // inside a house, the land's own rule (your space, vox_style_land.js): what is built over YOUR ROOM is not drawn (the roofed tiles walked to from yours on your level; a wall, a door stop it),
  // nor what is over the tiles right beside it and south of it (the eye's side); the north wall, its storeys and the roof over it stand whole: the room's back. (Round your body: hd_level.js place, one tile, not the walk's goal and key()'s tile apart) (Not all that is over your head: that leaves the house a low tray.) Build mode: the same room, the cursor's (floors.js eye, #465).
  let roomK = "", room0 = null, roomZ = 0, roomS = 0, roomTop = 0, roomRim = new Set();
  function roomNow() { const p = Floors.eye(); if (!p) return null; const L = p.z, k = [p.x, p.y, L, Floors.ver, landVer].join(); if (k === roomK) return room0; roomK = k; room0 = null; roomZ = L; roomS = -1e9; roomTop = 1e9; roomRim = new Set();
    const over = (x, y) => { const c = Floors.cells(x, y); if (c) for (const z of c.keys()) if (z > L) return true; return false; }; if (!over(p.x, p.y)) return null;
    const seen = new Set([p.x + "," + p.y]), q = [[p.x, p.y, 0]];
    // THE SILL (#515): in a doorway the room is the one the door opens into, the doorway's own tile not of it: the same room, to the tile, from the sill as from inside. (The doorway counted as the room's
    // southmost row: its south wall stood whole there and dropped to a stub a step further in, the roof gone a step before it: "blocks spam in and out")
    const sill = (x, y) => [0, 1, 2, 3].some((dz) => Structures.WALLS.includes(Floors.thingAt(x, y, L - dz) || "-"));
    if (sill(p.x, p.y)) return null;   // (you standing IN the doorway, in plain view: the house stays whole; the room opens one step inside, where the blocks hide you)
    for (let n = 0; n < q.length && q.length < 120; n++) { const [x, y, d] = q[n]; if (d < 10) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + dx, Y = y + dy, k2 = X + "," + Y; if (seen.has(k2) || !over(X, Y) || stands(X, Y, L + 1, L) || [0, 1, 2, 3].some((dz) => Structures.WALLS.includes(Floors.thingAt(X, Y, L - dz) || "-"))) continue; seen.add(k2); q.push([X, Y, d + 1]); } }
    room0 = new Map(); for (const [x, y] of q) { if (sill(x, y)) continue; roomS = Math.max(roomS, y); for (const z of Floors.cells(x, y).keys()) if (z > L) roomTop = Math.min(roomTop, z); for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) roomRim.add((x + dx) + "," + (y + dy)); for (let dx = -1; dx <= 1; dx++) room0.set(x + dx, Math.min(room0.has(x + dx) ? room0.get(x + dx) : 1e9, y)); } return room0; }   // (a column -> the room's northmost row in it or beside it)
  // a wall of blocks (#457): the blocks that stand on the room's floor, one on the other, up to z (not shingles, not a step). It stops the room as a wall does; the room's own stand whole, east and west of you, and the south one, between the eye and you, is not drawn
  const stands = Floors.stands;
  // THE LID (#515, #525, the owner: "cut by geometry, not by kind"): what is at the room's ceiling or over it (roomTop: the lowest thing over its floor) on the room's tiles and on its rim (roomRim: the
  // tiles round them, its walls' own, the north wall's and the corners' too) is not drawn, whatever it is: a roof, a block put on the wall, a slab, a storey. Under the ceiling the north wall stands whole
  const hid = (x, y, z) => { const r = roomNow(); if (!r || z <= roomZ) return false; if (z >= roomTop && roomRim.has(x + "," + y)) return true; const n = r.get(x); return n !== undefined && y >= n && y - n <= 14 && (!stands(x, y, z, roomZ) || y > roomS); };
  // what the room is, for the boxes' key (hd_things.js key): it changes when the room does, not at each step in it (your tile was in the key: every chunk with something built made again a step, a tile a frame)
  const key = () => { const r = roomNow(); return r ? [roomZ, roomS, roomTop, ...[...r].sort((a, b) => a[0] - b[0])].join() : ""; };
  return {hid, south: () => roomS, key};
};
