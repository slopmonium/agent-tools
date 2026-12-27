# Bodies and parts

## Layers

`kit/` has folders that only depend on those before them: `shapes` (points, faces, patterns), `body` (measurements, weights, joining), `parts` (hair, armour, clothes ...), `rig`, `moves`, `output` and `reference`, `commands`. `kit/` is replaced by an update. What only one project needs goes into its character scripts, `settings.py`, or files of its own.

## The standard body

Everything is modelled on one body, 1.74 m tall, standing straight with its arms down: metres, Y up, looking along -Z, its right hand at +X. `body/standard.py` has its joints and the outline of its trunk. Parts know nothing about other proportions.

`Body(bulk, size, head, neck, trunk, shoulders, hips, upper_arm, forearm, hand, thigh, shin, foot)` says how a character differs, 1 being the standard. Every joint gets a scale and a shift, and whatever hangs on it goes along by its weights. So longer legs stretch boots and trousers alike. `bulk` is how broad it is for its height, and parts take it as an argument. Weapons keep their size.

Below about 0.8 or above 1.25 for one value, look closely at the joints next to it.

`Build(neck, chest, bust, waist, hips, seat, arms, forearms, thighs, calves)` says how much is on those bones, 1 being the standard. It moves the surface and everything worn on it, but no joint. So a character can try on a build without any change to clothes or moves. Only where a hand rests on the body, as on a hip, does the pose have to follow.

To let the user choose a build, make about four that differ clearly, in the same outfit and pose, and show them side by side on one floor line, true to scale (`look` fits each figure into its picture, which hides that one is taller), once dressed and once bare in a plain suit. Clothes hide the waist, and the bare one shows mistakes. Keep the numbers of a build that was shown: changes are asked for relative to what was seen.

## The body is one skin

The actual body, meaning neck, trunk, arms, hands, fingers and legs, is **one contiguous mesh with the topology of a character model**. Never build it from tubes and balls that stick into each other: a shoulder made that way looks dislocated as soon as the arm moves, hands look like cylinders, and no weights can repair it. `figure.body` makes it, and what a body of your own needs is the same:

- Every point is joined to its neighbours. The skin is open only where nobody sees it: at the neck inside the head, and at the ankles inside the shoes.
- Four-sided faces throughout, nearly all points joining four edges. The few that do not lie where a limb begins, never on a joint.
- Loops run around each limb and lie closer together where it bends: shoulder, elbow, wrist, hip, knee, knuckles.
- Arms and legs grow out of openings in the trunk with as many points as they have. Fingers and thumb grow out of the palm, with webs between them.
- All faces are wound the same way. If two parts disagree, a dark seam shows where they meet.
- A neck has a throat, muscles that run to the collarbones, and slopes into the shoulders. An arm has a deltoid, biceps and a forearm that narrows to the wrist.

Clothes that lie close are the body in another stuff: `figure.body(bulk, stuff, hands, handle, ease, borders)` asks `stuff` for each `Place(part, side, degrees, along)`. Tight gloves and stockings are stuffs, `ease` gives trousers room (`legs.creased()`), `borders` puts a loop where a stuff ends. Where something always covers the body the answer is `None`, which leaves the faces out so that they cannot poke through. Leave a margin, or a hole shows in motion.

What makes it bend like a body:

- A raised arm lifts its collarbone by about a quarter to a third of the angle, and the collarbone takes chest and shoulder blade along. Without that the shoulder looks torn off, above all from the back.
- Weights change over a hand's breadth around shoulders and hips, across the borders of neck, trunk and limb. `Net.spread` does that along the surface. If one part is left out, a kink shows exactly at its border.
- Between chest and arm lies a joint that turns 0.6 as far (`pauldron`), and one that swings with the arm but does not twist (`swing`). Blending straight from still to fully raised makes the shoulder collapse.
- What lies on top of the shoulder's joint stays with the collarbone. If it follows the arm, a raised arm presses it down into a notch.
- At most four joints for a point. Engines drop the rest.
- Clothes that lie close to the trunk follow `figure.on_trunk(bulk)`, the skin's own weights, or the skin comes through beside the armpit.

After any change to it, look at `figure.py bends <name>`: the arm hanging, on the hip, raised to the side, overhead, ahead and behind, and the leg, from five sides. Judge the line from the neck over the shoulder into the arm, and the back. Do that with a bare body too, since clothes hide mistakes that the next outfit will show. `tests/inside_body.py` checks the mesh and the weights.

## On four legs

`kit/body/beast.py` is the body of a beast. A script says `body=Beast(joints=HOUND | {...})`: `HOUND` are the joints that every beast has, moved where this one needs them, and the script adds its own, such as `jaw`, `ear_r` and `tail_root` (a joint ending in `_r` gets a left one). No name of a joint may end in a digit, that is for cloth.

- Parts are modelled where they belong, measured from `"floor"`, because there is no standard beast to fit them to. `bulk` and `size` still scale it.
- Joints are called as a person's: `arm`, `fore`, `hand`, `fingers` are the front legs, `leg`, `shin`, `foot`, `toes` the hind ones. It walks on fingers and toes, so `foot` is the long bone from the heel, high above the floor, to the ball.
- The skin is one mesh as well: rings from the tail to the neck, and legs that grow out of openings in its side, with `shapes/net.py`. Let the edge of an opening go halfway with the leg.
- `rig/paws.py` adds the controls: `ctl_hand_*` and `ctl_foot_*` lie at the ball of each paw, so turning one lifts the heel. `ctl_body` moves the trunk over planted paws, `ctl_hips`, `ctl_chest` and `ctl_head` turn parts of it, and everything of its own is turned directly.
- `pose`, `still`, `sheet`, `film` and `export` work on its moves, see "On four legs" in moves.md. The commands that mend arms and weapons (`reach`, `roll`, `untangle`, ...), and `take`, `give`, `borrow`, `bends` and `compare`, know only two legs and say so.

## A character script

`characters/<name>.py` makes one `CHARACTER`. The template is a complete example. It has:

- `body`, `palette(...)`: colours by what things are made of. More stuffs can be added by name.
- `pieces()`: a list of parts. Order does not matter.
- `sheets`: joints for what swings, `cloth.cape_sheet`, `skirt_sheet` and `ribbon_sheet`. The same sheet goes to the part that hangs on it. Joints are called `title_column_row`.
- `weapon`: what the tools have to know about it, see `body/weapon.py`. Two `edges` if it looks the same after half a turn. `near` is negative if it also reaches out behind the hand, like a spear.
- `face`: `None` if the game draws it. The model then only has the UV square it lies on.
- `modelled_face`: a `FaceLook` for a face made of shapes instead of a picture, see look.md. `pieces()` then leaves out `head.head()`.
- `companion`: a book in the left hand that can float, see moves.md.
- `follow_ups`: moves of a combo that begin where another is cut short.
- `shell`: a function that gives pieces, like `pieces`, for what breaks off in a fight, such as a cage or a door. It becomes a mesh of its own on the same skeleton, `<Name>_shell`, that a game can hide. Weigh what should fly off separately to different joints. `look`, `sheet`, `film` and `touch` show and check the figure without it if they are given `--bare`. How it moves then are moves of their own: name them `walk_bare` and so on, and give them a ready pose of their own.

## Parts there are

| Module | Parts |
|---|---|
| `figure` | `body`: neck, trunk, arms, hands and legs in one skin, see above. `on_trunk`: weights for what lies close to it |
| `head` | `head`. `placed` puts hair and jewellery, modelled around the chin, onto the head |
| `gaze` | the drawn face |
| `hair` | `scalp`, `short`, `lock`, `ribbon`, `braided_knot`, `as_one` |
| `hands` | `gauntlets` (plates over a fist), `cuffs` |
| `legs` | `creased`, `loose` and `Stockings` for `figure.body`, `leg_plates`, `boots`, `heels`, `sabatons` |
| `armour` | `breastplate`, `gorget`, `pauldrons`, `elbows`, `bracers`, `sleeves` |
| `cloth` | `jacket`, `shirt`, `sash`, `scarf`, `belt`, `skirt` (coat tails too), `tabard`, `tassets`, `cape` |
| `robes` | `gown` (long skirt, `gown_sheet`), `mantle` (`mantle_sheet`), `wide_sleeves`, `bodice` and `worn`, `collar`, `brooch` |
| `jackets` | `slipped` (off one shoulder), `cropped`, `wraps` |
| `workwear` | `bib` and `tails` of an apron, `rolled_sleeves`, `shoulder_guard` |
| `banners` | `torn` edges, `tied` |
| `tresses` | `strand` and `falling` for hair to the waist, on a `sheet` of joints |
| `trinkets` | `quill`, `bow`, `key`, `chain` |
| `books` | `tome` |
| `weapons` | `sword`, `greatsword` |
| `hammers` | `furnace_hammer` |
| `lanterns` | `lantern_mace` |
| `shields` | `kite` for a strapped left arm, with an emblem such as `cradle` |
| `braids` | `braid` along any line, also a closed one such as a wreath |
| `furs` | `roll` of fur along any line, `cuffs`, `tops` of boots |
| `coats` | `quilted` jacket, `padded_sleeves` |
| `hoods` | `lowered`, lying on the back over a mantle or cape |
| `weaves` | `diamonds` for the borders of cloth |
| `spears`, `wings` | a winged spear with a ribbon, small feathered wings for weapons and boots |
| `scarves`, `goggles` | a long scarf whose ends stream behind, goggles pushed up into the hair |
| `claws` | `bone_claws` over the knuckles, which leave the fingers free |
| `pelts` | `pelt` as a cape that swings, `forelegs` tied over the chest, `wolf_hood` |
| `wrappings` | `arm_wraps`, and `torn_hem` and `tears` for ragged cloth |

## Writing a part

A part is a `Piece(form, origin, follow, finish)`. `form` is a `Form` of points and faces, `origin` the joint its coordinates are measured from, `follow` the rule for its weights, `finish` how its edges are shaded (`shapes/shading.py`).

- **`wrap(Pattern(us, vs, stuff), surface)`** for whatever lies on a body. The pattern is cut flat, in degrees around and height, and `mark` cuts a shape into it (a border, an emblem) with clean edges. Do not colour single grid cells for a slanted border: it comes out as steps.
- **`sweep(path, sizes, stuff, up, section)`** for whatever follows a line: locks, handles, horns, cords.
- **`ball`, `Form().add(points, faces, stuff)`** for the rest. Call `.outward()` if faces may look inside.
- **Weights** are functions in `body/skin.py`. Hard plates follow one joint. Armour that lies over cloth needs the cloth's rule or it will be poked through. Several cloths over each other get the same rule.
- Make the right side and use `pair(...)` for both.
- Layers need 4 to 10 mm between them, or they poke through in motion. Give cloth a thickness and a rim: `wrap(..., thick, lining)`.
- What lies under a mantle has to be slim there: `legs.Stockings(end, thigh=0.5)` below a gown. Nobody sees it, and it no longer pokes through.
- The inside of a mantle or skirt shows in motion. Give it a colour of the dress, not a dark one, or it looks like a hole.
- Leave out what clothes always cover: `figure.body` takes `None` for the thighs under a long skirt and the trunk under a bodice. Nothing can poke through that is not there.
- A single braid or tail hangs on one column of joints. Two cross each other, and its tip turns inside out, which shows as black.
- Model a braid where it will lie: down from the nape, along the hood or the back, at the distance of its own thickness. `tresses.tail_sheet` puts the joints along the same path. One that begins further out leaves the head at a right angle and floats, whatever the engine does.
- What lies under a braid should be flat. A hood has less cloth with `hoods.lowered(full=...)`.
- An elbow that bends 90 degrees gets thin where weights are half and half. Keep that zone narrow on the inner side. Plates hide it.

- `wrap` also asks a surface for places a little outside of 0 to 1. Clip before raising to a fractional power: a negative number gives points that are nowhere, and a spike shoots out of the figure.
- Fur is a smooth sheet with few, grouped locks and a ragged edge. Many equal tufts look like scales. Its colours are close to grey, or it looks like a toy.

Look at a new part at `--size 700` from half, right and backhalf, and in a move that bends the joint it sits on.
