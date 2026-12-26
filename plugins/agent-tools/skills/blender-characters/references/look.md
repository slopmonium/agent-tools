# The look

What makes a character read like those of current anime action games, and how the kit does it. Sources are at the end. Numbers without a source were measured on a finished character and checked in a game.

## Shape before detail

- **Silhouette first.** From behind, at the size the game shows, two things should tell who it is: hair and one large shape such as a cape, a coat or a weapon. Judge in a pose, never in the rest pose.
- **Heads:** 6 to 7 for full-size figures. 5% on the head already changes the apparent age. The standard body has 6.4 without hair.
- **Limbs:** forearm shorter than the upper arm, shin shorter than the thigh. Longer ones look elegant standing and break in action poses. Thin ankles and wrists, calves fullest at their upper third.
- **Rest and detail:** detail gathers at the face, chest, belt and hands. Thighs, upper arms and backs stay plain. A few large folds that start where cloth is pulled, no even ripples.
- **Triangles:** 20,000 to 30,000 for a main figure, of which hair 4,000 to 7,000 and the face 700 to 1,500. Weapon about 1,500.

## Face

- The three-quarter view counts most. Four things decide it: the line of the cheek, relief of brow and eye, corners of the mouth set back, and the jaw.
- Behind the tip of the nose, in half face widths: eye line 0.15 to 0.22, mouth 0.15 to 0.20, chin 0.40. A flat profile is the usual mistake, and `parts/head.py` has these.
- Eyes, brows and mouth are drawn, not modelled (`parts/gaze.py`): iris taller than wide and cut by the upper lid, dark on top and light below, one large and one small glint, a heavy upper lash, shade on the white under the lid. `Face(eyes, ink, GAZES["calm"])`, and `replace(GAZES["calm"], tall=190)` for one's own. Lashes in a dark tone of the hair look softer than black.
- **Or modelled:** a `FaceLook` (`face/look.py`) says where lids, lashes, brows and mouth run, in millimetres, and the kit builds them as shapes with a blend shape for each expression (`face/expression.py`: calm, determined, surprised, blink, smile, grin, breath ...). It stays sharp in a close-up and can blink. Skin, eyes and ink are vertex colours, so it needs no texture. `faces` shows all expressions in one picture: look at each from the front and from three quarters.
- **A man's face** differs in few things: no points on the lashes and a thin upper lid (`lashes` about 0.5, `wing=0`), eyes lower and a little narrower with a smaller iris, straight thick brows close above them, a longer nose, and a wider jaw with a flat chin (`JawShape`). Lashes alone turn him into a girl, whatever the jaw does.
- **Normals of the face come from an egg**, not from its shape. So nose and lips throw no shade, and light crosses the face as one clean curve.

## Hair

- A base combed from the parting or crown (`hair.scalp`, `hair.short`), and over it locks (`hair.lock`): thick at the root, widest at a third, ending in a curved point.
- Large, medium and small, never evenly spaced or equally long. The gaps between the tips of the fringe are what people recognise. A few thin strands leave the outline.
- Normals of locks lean 60% toward one round shape (`hair.as_one`), or every lock gets its own patch of light. Knots and buns keep their own.
- Every lock gets an ink line, also a flat one, so many thin locks look busier than a few thick ones. For calm hair that is combed to a knot use one surface, `hair.drawn_back`. If a dark crease runs across it, the hairline runs toward the knot somewhere: `hair.folds` says where.
- The colour must be light enough to tell locks apart in shade. Very dark hair merges into one blot: raise it until the locks show.
- Fringe ends above the eyes, unless the engine can draw eyes through hair.

## Colour

- One main garment (`cloth`), one darker tone below, one trim, one `accent` that catches the eye. The largest area of the warmest colour is where people look: do not give it to a cape hem.
- Skin turns red in the shade, white turns lilac. Never grey, never only darker.
- Skin that is painted too saturated runs into the red limit under a warm sun, and light and shade become one flat orange. Check the lit colour in a screenshot, not the painted one.
- Creases are painted into the model (`shading.creases`), so it has depth where no light reaches.

## Light, in the engine

1. Two tones with a narrow edge, on half-Lambert. Shade is another hue.
2. For skin, bend both the normal and the light 85% toward the horizontal, so that light comes from the side.
3. Skin ignores the shadow map: shadows of hair and shoulders cut faces to pieces. One ray from the chest to the sun says whether the figure stands in the shade of something.
4. Metal is a drawn reflection by view normal: bright sky, dark horizon, warm floor.
5. A band of light across the hair that moves with the view, and a thin rim on the side of the sun.
6. Outlines about 1.1 mm for each metre of distance, between 1.6 and 7 mm, 0.6 of that around skin and 0.7 around hair, in a dark shade of the surface instead of black.

## Sources

Arc System Works' public slides are the best there are: [modelling](https://www.docswell.com/s/ASW_Academy/5D2VY6-GG-Modeling), [bone placement](https://www.docswell.com/s/ASW_Academy/KMVEWW-GG-BonePlacement), [skinning](https://www.docswell.com/s/ASW_Academy/56JDMV-GG-Skinning), [rigging](https://www.docswell.com/s/ASW_Academy/Z6JXM7-GG-RiggingBasics), [outlines](https://www.docswell.com/s/ASW_Academy/5LVY67-GG-Toonline-Eng). Also [miHoYo at Unite Tokyo 2018](https://www.docswell.com/s/UnityJapan/KWLQP5-unite-tokyo-20183rd), [Tian on stylised rendering](https://tianc377.github.io/posts/StylizedCharacterRendering), and the measured proportions in [maquette's CRAFT.md](https://github.com/Francesco149/maquette/blob/master/kit/CRAFT.md). Shaders that fans rebuilt from games show techniques and numbers, but mind their licences (StarRailNPRShader is GPLv3): take no code.
