"""How the wanderer moves, beyond what tools/figures/moves/sword.json gives. See kit/moves/poses.py."""
from kit.moves.loops import breathing, drifting
from kit.moves.poses import HIT, REST, Keyed, by

## A slash from the right shoulder down to the left hip, stepping into it. Hips lead, then the
## chest, then the arm, and the blade comes last.
SLASH = Keyed(50, blows=[17], keys={
    "hips": [(0, REST), (9, by(0.03, 0.02, 0.06)), (17, by(-0.02, -0.10, -0.20), HIT), (22, by(-0.02, -0.13, -0.22)), (32, by(-0.01, -0.08, -0.14)), (50, REST)],
    "pelvis": [(0, REST), (9, (2, -40, 0)), (16, (-4, 14, 0), HIT), (30, (-4, 8, 0)), (50, REST)],
    "chest": [(0, REST), (10, (4, -58, -4)), (17, (-16, 26, 4), HIT), (22, (-20, 34, 4)), (32, (-14, 20, 2)), (50, REST)],
    "head": [(0, REST), (10, (-2, -4, 0)), (18, (-6, 2, 0)), (34, (-3, 0, 0)), (50, REST)],
    "hand": [(0, REST), (6, (0.38, 1.22, 0.00)), (11, (0.36, 1.50, 0.08)), (14, (0.30, 1.46, -0.30)), (17, (0.04, 1.06, -0.62), HIT), (22, (-0.20, 0.86, -0.44)), (33, (-0.12, 0.92, -0.42)), (50, REST)],
    "aim": [(0, REST), (6, (0.20, 0.85, 0.20)), (11, (0.10, 0.62, 0.78)), (14, (0.55, 0.62, 0.05)), (17, (0.10, -0.10, -0.98)), (20, (-0.72, -0.40, -0.40)), (24, (-0.80, -0.42, 0.10)), (33, (-0.70, -0.10, -0.50)), (42, (-0.30, 0.40, -0.80)), (50, REST)],
    "flat": [(0, REST), (11, (-0.80, 0.35, -0.20)), (17, (-0.66, 0.70, -0.10)), (24, (-0.45, 0.80, 0.10)), (50, REST)],
    "left": [(0, REST), (10, (-0.26, 1.22, -0.34)), (17, (-0.42, 1.12, 0.10)), (30, (-0.40, 1.08, 0.12)), (50, REST)],
    "ball_l": [(0, REST), (8, by(0, 0.05, 0.02)), (15, by(-0.02, 0, -0.24), HIT), (36, by(-0.02, 0, -0.24)), (43, by(0, 0.04, -0.10)), (49, REST), (50, REST)],
    "sole_l": [(0, REST), (8, (-14, 4, 0)), (15, (0, 4, 0), HIT), (37, (0, 4, 0)), (42, (-12, 6, 0)), (50, REST)],
    "sole_r": [(0, REST), (10, (0, -46, 0)), (17, (-34, -26, 0)), (32, (-30, -28, 0)), (46, REST), (50, REST)],
})

MOVES = {
    "ready": breathing(),
    "fall": drifting(),
    "slash": SLASH,
}
