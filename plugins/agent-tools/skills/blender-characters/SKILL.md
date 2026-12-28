---
name: blender-characters
description: Make stylised (anime, cel-shaded) game characters in Blender from scripts - model, skeleton, cloth, moves and glTF export - or convert characters built in code or drawn in reference pictures. Use when asked for a new character model, to rebuild a code-built figure as a real model, to model a character after a drawing, to make or fix character animations (clipping weapons, spinning swords, stiff blows), to stage a burst or ultimate with camera and effects, or to give one character's moves to another.
---

# Characters in Blender

A toolkit that goes into the project: `scripts/scaffold.py` copies it there, and `figure.py` runs it. A character is a script (proportions, colours, parts) and a `.blend` file. The script builds model, skeleton and controls. The `.blend` is the source of the moves. An export gives one `.glb` with one mesh, one skeleton and all moves, for any engine.

Needs Blender 4.0 or newer, and Pillow and numpy in its Python (`apt-get install blender python3-pil xvfb`). To look around in Blender by hand, use the `blender` skill beside this one.

## Begin

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/blender-characters/scripts/scaffold.py" <project> [--godot src/figures]
F="python3 tools/figures/figure.py"        # in the project. --help lists everything
$F new mira                                 # writes characters/mira.py and mira_moves.py, a complete example
$F start mira --moves tools/figures/moves/sword.json    # or bare.json for empty hands
$F look mira                                # prints the path of a picture: open it with Read
```

Then check `tools/figures/settings.py`: folders, frame rate, where figures look (`+Z` for glTF, `-Z` for Godot nodes), joint names, how colours are exported. Ask the user about these only if the project does not answer them.

## How characters are made

**Every character is made this way**, new ones and those that are converted, main or minor:

1. **A body first**: one contiguous mesh from neck to fingertips and ankles, made by `figure.body`. See "The body is one skin" in body.md.
2. **Its proportions and build**: `Body` for where the joints are, `Build` for how much is on them. Offer the user about four builds as pictures, bare and dressed, before details are worked out.
3. **Clothes on top**, which follow the skin's weights. What lies close is the body in another stuff.
4. **Bend it** (`bends`), bare and dressed, before the first move is made.

Never put a character together from separate limbs, not even for a quick draft: every later step would be done on shapes that have to go.

## Before modelling

Settle with the user, as each of these is dear to change later: who the character is and what gives them away as a silhouette, reference pictures if there are any, proportions, what they hold, and which moves the game needs with their lengths and blows. Offer two or three directions as pictures rather than in words.

| Task | Read first |
|---|---|
| Shape, face, hair, colours, light | `references/look.md` |
| Writing parts and proportions, for two legs or four | `references/body.md` |
| Making, borrowing and cleaning moves | `references/moves.md` |
| An ultimate with its own camera and effects | `references/bursts.md` |
| From a drawing, or from figures built in code | `references/converting.md` |
| Getting it to look and move right in the engine | `references/engines.md` |

## The loop

1. **Model.** Change `characters/<name>.py`, then `remodel` and `look`. It takes seconds and keeps all moves. With a reference, `compare` shows where shapes differ.
2. **Moves.** `take` neutral moves, `borrow` from another character, or `pose` your own from key poses in `<name>_moves.py`. Then `sheet`, and look.
3. **Clean**, in this order: `ready` first, because every move starts and ends there. Then for each move `reach`, `roll`, `untangle`, `steady`, `roll`, `strap` (only with a shield), `settle`, and `touch` has to say `clear`. Last, `still` names the joints that fidget, and in walks and runs legs that snap and arms that bend twice, and says whether a planted weapon is on the ground.
4. **Show the user** a `film` of new moves and ask before going on. Stills hide what is wrong with timing.
5. **Export**, and check in the game itself, from the game's own camera.

## Rules that were learned the hard way

- **Look at every result, large and from several sides.** Clipping arms, a sword through the back and a cape on the wrong side all passed as "done" in code. `touch` finds what goes through what, pictures find what looks wrong. Use both.
- **The body is one contiguous mesh** with good character topology: quads, loops around the joints, fingers grown from the palm. Never tubes and balls stuck into each other. `figure.body` makes it, `bends` shows whether it holds together, and body.md says why.
- **Script, `.blend` and `.glb` have to say the same.** After the last change to a script of moves, pose that move and `export` again before you commit. Otherwise the next export, for whatever reason, brings back something nobody has looked at.
- **Never `start` over a file that exists**, and never edit the `.glb`. Once somebody has sculpted on the model by hand, `remodel` would throw that away: from then on change the mesh in the `.blend`.
- **A sword with two edges looks the same after half a turn.** Whatever blends or turns one must go the short way, in the tools and in the engine. It is why swords spin at the start and end of a move.
- **Mirrored moves are not free.** Joints and weapon have sides. Pose the other side anew.
- **Do not animate cloth and hair.** They get joints here and swing by themselves in the engine.
- **Moves carried over from an old figure keep its stiffness.** They are a good way to get everything running, then every move wants key poses of its own. Ask the user which ones.
- **Skin takes no shadow map** of its own body, and the face is lit with bent normals. Nothing else does as much for the anime look.
- **Weight is pacing.** Stillness, a fast blow, and one long recovery. Larger poses do not help a move that is even from beginning to end.
- **Change one thing at a time** and keep the old picture, so that the user can compare before and after.

## Tests

`python3 -m unittest discover -s tests` in this folder. Those with Blender take two minutes.
