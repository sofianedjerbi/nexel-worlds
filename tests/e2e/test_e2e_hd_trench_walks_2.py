"""Walks 3 and 4 of the ten down the stair and back (test_e2e_hd_trench.py `two_walks`), from a page of their own, in a
file of their own: a runner of their own; on a sheet of 4096 paints, where the brown meadow of db34745c comes back if its fix is undone."""

import pytest

from test_e2e_hd_trench import two_walks


@pytest.mark.timeout(900)   # (two walks there and back, about 770 frames: at 200 ms each 155 s, at a runner's 330 ms 255 s; a second walk up that never gets there is ~385 + 190 + 1200 frames, ~590 s at 330 ms and the setup: the cap's message comes first, and this guard is only for a hang)
def test_no_px_is_drawn_from_a_paint_that_is_not_there_on_walks_3_and_4_down_the_stair_and_back(browser, server):
    two_walks(browser, server)
