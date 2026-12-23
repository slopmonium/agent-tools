# Converting

## From reference pictures

Works best with a front view of somebody standing. A side view helps, a pose in action only gives colours and style.

1. `measure drawing.png` writes a copy with a ruler, prints how wide the figure is at each height, and its main colours. `--box 0 0 0.33 1` takes one view out of a sheet.
2. Look at the ruler picture and read the heights of: top of the head without hair or hat, chin, joints of the arms (a little below the top of the shoulder), top of the legs, knees, wrists. Bulky clothes hide joints: use what you know of bodies, and check that the forearm is not longer than the upper arm.
3. `fitted(tall, crown, chin, shoulders, hips, knees, wrists, shoulder_width)` in `kit/body/body.py` makes a `Body` out of them. `tall` is in metres, the rest as read. Copy the result into the character's script.
4. Colours: the darkest tones in the list are outlines and shade. Take the lit colour of each surface, and paint skin a little paler than it looks.
5. Begin with `figure.body`, which is one skin from neck to ankles, even if the original is made of separate limbs. Its joints that look like balls are not to be carried over. Then make the parts, large shapes first, then `compare <name> drawing.png`, with `--arms 40` if the arms are spread. Red is missing on the model, blue is too much. Above 90% the shapes are right, and the rest is judged by eye: proportions in an even drawing are never quite those of a body.
6. Show the user drawing and model side by side before starting on moves.

Say what you had to make up: the back, the soles, whatever the drawing hides. Do not copy a character that belongs to somebody else for a game that will be published: say so, and offer something of its own in that style.

## From figures built in code

Three things are worth taking: moves, colours and proportions. The mesh is not, as shapes made for code are what the user wants to replace. It serves as the reference picture.

1. **Moves.** Write a small script in the game's own language that poses the figure and writes neutral moves: 60 frames a second, blows on whole frames. Read places from the skeleton, not from the numbers that pose it, as only the skeleton knows what came out. Turns are relative to rest, standing straight with arms down.
2. **Look.** Let the game take pictures of the figure at rest, without perspective, from the front, the side and the back, on a transparent background. Write its colours and proportions into a first character script.
3. `start <name> --moves moves.json`, then `compare` with the pictures, and go on as with a drawing.
4. **Play them side by side in the game** before the old one goes. Blows must land at the same moment, or the game's balance changes.

`profiles/element-combat-system/` does this for a Godot game and is a pattern for others: `read_moves.gd`, `read_look.gd`, and settings with paint for its own shader. Install it with `scaffold.py --profile element-combat-system`:

```bash
R=res://tools/figures
godot --headless --path . --script $R/read_moves.gd -- res://data/characters/wren.tres /tmp/wren.json
xvfb-run -a godot --path . --rendering-method gl_compatibility --audio-driver Dummy --script $R/read_look.gd -- res://data/characters/wren.tres /tmp/wren
mv /tmp/wren/wren.py tools/figures/characters/
python3 tools/figures/figure.py start wren --moves /tmp/wren.json
python3 tools/figures/figure.py compare wren /tmp/wren/wren_front.png --weapon
```

If `take` says that hands hold the weapon further apart than the script, change `second` there and `remodel`, then `take` again.

What to expect: colours, proportions and moves are right at once. Hair, headwear and everything unusual in the outfit are the work that remains. Then clean the moves, because armour and hands are now thicker than they were.

## A profile for another project

Copy `settings.py` and change what differs. `joints=HUMANOID` or `MIXAMO` renames bones for retargeting. `paint` is a function that makes one of `kit/output/paints.py`: `Materials` (the default, one material for each stuff) or `OneMaterial` (a single draw call, colours in the vertices, the alpha says what a surface is). For something else, write a class with `put_on` and `clean_up` in the project.
