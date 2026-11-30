// Sleeping's line (#502, the owner's pick: "a line over the hearts"), in the spot the game's short notes show
// (ui.js overBar). The server tells everyone who lies down and the count (sim/sleeping.py, the event "sleep"); what
// became of your own lying down is its answer. While you lie in a bed the line stays; any other is a note's moment.
const sleepLine = (text, stay) => overBar(rich(text), "note", stay ? 1e9 : BAR_NOTE_MS);
let abedNow = false;      // you lie in a bed (the server said so), until your lying down's answer
const abed = () => abedNow;
const sleepCount = (e) => `${e.asleep} of ${e.players} asleep, ${e.needed} needed`;
function sleepSaid(e) {
  if (e.what === "passed") sleepLine("The night passes");
  else if (e.what === "up") { if (abed() && e.name !== me) sleepLine(`You lie down. ${sleepCount(e)}`, true); }
  else if (e.name === me) { abedNow = true; sleepLine(e.players < 2 ? "You fall asleep..." : `You lie down. ${sleepCount(e)}`, true); }
  else sleepLine(`**${e.name}** is asleep (${e.asleep} of ${e.players}, ${e.needed} needed)`, abed());
}
// Lie down in the bed that way (the prompt's Sleep: floors.js, intent.js), and say its answer
async function sleepIn(dir) {
  const r = await act("sleep", {dir}), lay = abedNow;
  abedNow = false;
  if (!r) return;
  if (r.ok) sleepLine(r.result.slept ? "Morning. You slept the night" : r.result.why === "day" ? "You can only sleep at night" : "You can't sleep: something prowls near");
  else if (lay) sleepLine(clock.night ? "You get up. It is still night" : "You get up");
}
