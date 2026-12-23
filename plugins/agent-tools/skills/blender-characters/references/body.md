# Bodies and parts

## Layers

`kit/` has folders that only depend on those before them: `shapes` (points, faces, patterns), `body` (measurements, weights, joining), `parts` (hair, armour, clothes ...), `rig`, `moves`, `output` and `reference`, `commands`. `kit/` is replaced by an update. What only one project needs goes into its character scripts, `settings.py`, or files of its own.

## The standard body

Everything is modelled on one body, 1.74 m tall, standing straight with its arms down: metres, Y up, looking along -Z, its right hand at +X. `body/standard.py` has its joints and the outline of its trunk. Parts know nothing about other proportions.

`Body(bulk, size, head, neck, trunk, shoulders, hips, upper_arm, forearm, hand, thigh, shin, foot)` says how a character differs, 1 being the standard. Every joint gets a scale and a shift, and whatever hangs on it goes along by its weights. So longer legs stretch boots and trousers alike. `bulk` is how broad it is for its height, and parts take it as an argument. Weapons keep their size.

Below about 0.8 or above 1.25 for one value, look closely at the joints next to it.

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

## Parts there are

| Module | Parts |
|---|---|
| `head` | `head`, `neck`. `placed` puts hair and jewellery, modelled around the chin, onto the head |
| `gaze` | the drawn face |
| `hair` | `scalp`, `short`, `lock`, `ribbon`, `braided_knot`, `as_one` |
| `hands` | `hands` (bare or gloved), `gauntlets`, `cuffs` |
| `legs` | `trousers`, `stockings`, `leg_plates`, `boots`, `heels`, `sabatons` |
| `armour` | `breastplate`, `gorget`, `pauldrons`, `elbows`, `bracers`, `sleeves` |
| `cloth` | `jacket`, `shirt`, `sash`, `scarf`, `belt`, `skirt` (coat tails too), `tabard`, `tassets`, `cape` |
| `robes` | `gown` (long skirt, `gown_sheet`), `mantle` (`mantle_sheet`), `wide_sleeves`, `arms`, `bodice`, `collar`, `brooch` |
| `tresses` | `strand` and `falling` for hair to the waist, on a `sheet` of joints |
| `trinkets` | `quill`, `bow`, `key`, `chain` |
| `books` | `tome` |
| `weapons` | `sword`, `greatsword` |

## Writing a part

A part is a `Piece(form, origin, follow, finish)`. `form` is a `Form` of points and faces, `origin` the joint its coordinates are measured from, `follow` the rule for its weights, `finish` how its edges are shaded (`shapes/shading.py`).

- **`wrap(Pattern(us, vs, stuff), surface)`** for whatever lies on a body. The pattern is cut flat, in degrees around and height, and `mark` cuts a shape into it (a border, an emblem) with clean edges. Do not colour single grid cells for a slanted border: it comes out as steps.
- **`sweep(path, sizes, stuff, up, section)`** for whatever follows a line: locks, handles, horns, cords.
- **`ball`, `Form().add(points, faces, stuff)`** for the rest. Call `.outward()` if faces may look inside.
- **Weights** are functions in `body/skin.py`. Hard plates follow one joint. Armour that lies over cloth needs the cloth's rule or it will be poked through. Several cloths over each other get the same rule.
- Make the right side and use `pair(...)` for both.
- Layers need 4 to 10 mm between them, or they poke through in motion. Give cloth a thickness and a rim: `wrap(..., thick, lining)`.
- What lies under a mantle has to be slim there: `sleeves(shoulder=0.72)`, `stockings(thigh=0.5)` below a gown. Nobody sees it, and it no longer pokes through.
- The inside of a mantle or skirt shows in motion. Give it a colour of the dress, not a dark one, or it looks like a hole.
- An elbow that bends 90 degrees gets thin where weights are half and half. Keep that zone narrow on the inner side. Plates hide it.

Look at a new part at `--size 700` from half, right and backhalf, and in a move that bends the joint it sits on.
