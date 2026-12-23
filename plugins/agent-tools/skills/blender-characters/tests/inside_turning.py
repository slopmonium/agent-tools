"""Run by test_blender.py inside Blender: turning.py takes parts around the body, not through it."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])

from kit.moves.turning import circling, tumbling, turned_on

# All the way around, at the same distance from the middle and at an even height.
keys = circling([(8, 0, 0.5, 1.1), (28, 360, 0.5, 1.1)])
places = np.array([place for _frame, place in keys])
assert [frame for frame, _place in keys] == list(range(8, 29))
np.testing.assert_allclose(np.hypot(places[:, 0], places[:, 2]), 0.5, atol=1e-6)
np.testing.assert_allclose(places[[0, -1]], [(0, 1.1, -0.5)] * 2, atol=1e-6)
assert places[:, 0].min() < -0.45 and places[:, 0].max() > 0.45 and places[5, 0] < 0, "to the left first"

# Upside down in the middle, and back on the feet at the end. A direction only turns.
over = tumbling({"hand": [(0, (0.2, 1.4, -0.3)), (20, (0.2, 1.4, -0.3))], "hand_aim": [(0, (0, 1, 0)), (20, (0, 1, 0))]},
                [(0, (0, 1.0, 0)), (20, (0, 1.0, 0))], [(0, (0,)), (20, (-360,))], 1.0)
hand, aim = (np.array([value for _frame, value in over[name]]) for name in ("hand", "hand_aim"))
np.testing.assert_allclose(hand[10], (0.2, 0.6, 0.3), atol=1e-6)
np.testing.assert_allclose(hand[[0, -1]], [(0.2, 1.4, -0.3)] * 2, atol=1e-6)
np.testing.assert_allclose(aim[10], (0, -1, 0), atol=1e-6)

assert turned_on((5, 10, 0), over=-360, around=360) == (-355, 370, 0)
