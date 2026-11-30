"""Wear in Chrome (#505): a used tool's picture is chipped and a bar under it tells what is left, in the hotbar and in
the pack; when it breaks, a line of words says so."""

from test_e2e_wild import shot

# The hotbar's slot of a thing, as read: [the state its picture is worn to, its bar's state and width, the picture's
# solid pixels as "x,y" words], or null when it has no slot
SLOT = """(name) => { const d = [...document.querySelectorAll('#hotbar .slot')].find((d) => d.querySelector('.tip') && d.querySelector('.tip').textContent.startsWith(label(name)));
  if (!d) return null; const c = d.querySelector('canvas'), px = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, on = [], b = d.querySelector('.wearbar');
  for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 127) on.push((i / 4) % c.width + ',' + Math.floor(i / 4 / c.width));
  return [+(c.dataset.worn || 0), b ? [+b.dataset.state, b.firstChild.style.width] : null, on, d.querySelector('.tip').textContent]; }"""
# The whole of what the page knows of it, as words (a red prints it)
STATE = """(name) => JSON.stringify({used: meObs && meObs.self.used, life: RULES.life[name], inv: meObs && meObs.self.inventory[name], left: Worn.left(name), state: Worn.state(name),
  bar: [...document.querySelectorAll('#hotbar .slot')].map((d) => (d.querySelector('.tip') || {}).textContent + '|' + (d.querySelector('canvas') || {dataset: {}}).dataset.worn + '|' + (d.querySelector('.wearbar') || {outerHTML: ''}).outerHTML)})"""


def worn_to(game, name, used, state):
    """`used` of its life gone, and the hotbar drawn from it: the slot as read."""
    game.rpc("dev_used", items={name: used})
    game.until(f"meObs.self.used[{name!r}] === {used} && (({SLOT})({name!r}) || [])[0] === {state}")
    return game.js(SLOT, name)


def test_a_used_tool_shows_its_wear(game):
    game.clear_area(6)
    name, life = "iron_pickaxe", game.js("RULES.life.iron_pickaxe")
    assert life == 600, life
    game.give(**{name: 1})
    game.until(f"!!({SLOT})({name!r})")
    new = game.js(SLOT, name)
    assert new[0] == 0 and new[1] is None and "left" not in new[3], str(new[:2]) + new[3] + game.js(STATE, name)      # new: its own picture, no bar
    mid = worn_to(game, name, life // 2, 1)                   # half of it left: under 2/3
    assert mid[1] == [1, "50%"] and "50% left" in mid[3], str(mid[:2]) + mid[3] + game.js(STATE, name)
    used = worn_to(game, name, life * 5 // 6, 2)              # a sixth left: under 1/3
    assert used[1] == [2, "17%"] and "17% left" in used[3], str(used[:2]) + used[3] + game.js(STATE, name)
    # (the bites: the mid-used one has lost pixels of the new one, the used one has the mid-used one's bites and more)
    assert set(used[2]) < set(mid[2]) < set(new[2]), f"{len(new[2])} {len(mid[2])} {len(used[2])} " + game.js(STATE, name)
    assert len(new[2]) - len(mid[2]) == 2 and len(new[2]) - len(used[2]) >= 5, f"{len(new[2])} {len(mid[2])} {len(used[2])}"
    shot(game, "worn_hotbar")
    game.press("i", 400)                                      # the pack's cell: the same picture rule, and its bar
    game.until("$('bag').style.display === 'block' && !!document.querySelector('#bag .cell .wearbar')")
    cell = game.js("(() => { const b = document.querySelector('#bag .cell .wearbar'), c = b.parentNode.querySelector('canvas'); return [+c.dataset.worn, +b.dataset.state, b.firstChild.style.width]; })()")
    assert cell == [2, 2, "17%"], str(cell) + game.js(STATE, name)
    shot(game, "worn_pack")
    game.press("i", 400)


def test_a_tool_at_its_end_breaks_with_a_word(game):
    game.clear_area(6)
    life = game.js("RULES.life.hoe")
    game.give(hoe=1)
    had = game.inv("hoe")                                     # (one more if the world gave you one to start with)
    game.rpc("dev_used", items={"hoe": life - 1})
    game.until(f"meObs.self.used.hoe === {life - 1}")
    r = game.act("dig", dir="N", **{"with": "hoe"})           # the last tile it tills
    assert r and r.get("ok"), str(r) + game.js(STATE, "hoe")
    game.until(f"(meObs.self.inventory.hoe || 0) === {had - 1} && !(meObs.self.used || {{}}).hoe")      # (it is gone, and the next of the stack is new; with nothing in use the world sends no `used` at all: sim/observe.py)
    game.until("$('toastt').textContent.includes('broke')")
    assert game.js("$('toastt').textContent") == "Your hoe broke", game.toast() + game.js(STATE, "hoe")
    assert game.inv("hoe") == had - 1
