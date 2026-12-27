# Moves

## Where they come from

- `take <name> file.json [moves]`: neutral moves, a plain list of places for each frame (`kit/moves/neutral.py` describes the format). `tools/figures/moves/` has `sword.json` and `bare.json`: ready, walk, run, fall, climb, defeat, and dodge with a sword. Any engine can write such a file, see converting.md.
- `borrow <name> <other> [moves]`: from another character's file. Proportions are adjusted: steps by the length of the legs, reaches by the arms. Hands and feet that touch something in the world have to be looked at again.
- `pose <name> [moves]`: from key poses in `characters/<name>_moves.py`. The best way to a new attack.
- By hand in Blender with the controls (`ctl_...`): hands and feet are places, elbows and knees point somewhere, the weapon belongs to the right hand, and `both` on `ctl_hand_l` puts the left hand on it too.

A move is an action. A marker named `blow` says when a hit lands. The properties `loop` and `stride` say that it repeats and how much ground a round covers, `planted` in which frames the weapon rests on the ground.

## Key poses

`moves/poses.py` lists the parts. Each has its own keys, and that is the point: **a body does not do everything at once.**

1. **Order:** hips, chest, arm, then weapon, each two or three frames later than the one before. On the way back too.
2. **Wind-up:** a third to half of the time before the blow, moving away from the target. The last moment before it turns is slow.
3. **Blow:** 3 to 6 frames from the highest point to the hit. Mark the keys there `HIT`: the part arrives at full speed and stops dead. Without that the hit is soft, whatever the pose.
4. **After it:** hips and chest sink 2 or 3 frames further while the weapon stays. That is where weight comes from.
5. **Hold** the end for 8 to 15 frames, then come back slowly. Feet move while they carry no weight, never slide. If the effect of the blow lasts longer, the way back does too: one slow motion, neither a frozen pose nor several jolts.

If a blow looks floaty, look at the frames around it before making it faster. The usual causes: the wind-up never stops, so nothing announces the blow. The weapon eases into the target. The body goes on drifting after the hit. What helps: hold the wind-up for 3 to 4 frames, stamp the front foot down 1 to 2 frames before the hit, drop the hips with it, let everything overshoot within 3 frames and spring back a little, then keep still for 6 to 10. A lunge covers its ground in the last frames before the hit, not during the wind-up. Judge it with an opponent in the picture and the freeze of the hit shown at its real length.

Hands without a weapon take the same care: `aim` is then the side of the thumb, and `curl` opens and closes the fist. A push ends with open, stretched fingers, a throw goes from a fist to an open hand in the three frames of the blow.

A hand goes on from the forearm and only the side of its thumb is asked for: right for a handle, wrong for a palm on the ground or a claw. With `laid` (or `left_laid`) at 1 it lies exactly as `aim` and `flat` say: fingers and claws point against `flat`, and the back of the right hand looks along `aim` x `flat`, that of the left the other way. Two helpers that take where the fingers point and where the back looks save much guessing. Blend `laid` in and out over 4 frames.

On all fours the chest leans 80 to 100 degrees and the hips are as high as an arm is long. A gallop has the hands down for a sixth of a round, then the feet, which land ahead of where the hands were, and both move with the ground meanwhile. The head stays level. A game that mixes walk and run by speed shows every pose in between, and with an upright walk that is a figure dragging itself along half kneeling. Film the change of pace in the game before you settle on such a run: either it gets moves that lead into and out of it, or the run stays upright.

A long shaft must not run along the forearm: keep 25 degrees between them, also on the way from one pose to the next. In a spin its point trails the hand by about 60 degrees. If it points outward, its other end goes through the trunk.

A heavy weapon leads and the body follows. It strikes first, while the figure is still in the air or up on its toes, and stays where it struck: key the hand from the weapon's head backwards, so that only the shaft tips over, and give the move `planted=[(first, last)]`, or the cleaning lifts it off the ground to make room for an arm. In the end `still` says how far its lowest point is from the ground in those frames. The front foot lands 5 or 6 frames after the blow, the back foot 2 later, and the hips sink 3 or 4 more. If all of it arrives in one frame, the blow looks light. Give the fast way down a key in every frame, or the hands take a short cut across the face.

Arms are stretched when the blow lands, about 98 percent of their length, and bend only when the body comes down after it. With two hands on a hammer that takes shoulders above the hands and a flat shaft: a steep one leaves both elbows bent. Turning the chest toward the side of the second hand lengthens that arm as well. Keep the front knee back until then, or it hides the arms from the side.

Weight for something heavy: sink before lifting it, go up on the toes, fall with it instead of pushing it, sit back and strain to pull it free, and be thrown back a little when it comes. Take at least a second. The head looks at the target all the time.

`pose` says when a hand or foot is asked to go beyond its reach, the second hand on a weapon included. Take that seriously: a limb out of reach goes completely straight, its hand leaves the handle, and the elbow snaps when it bends again. Move the hips or the chest toward it, or the weapon closer.

Moves of a combo flow into each other: the next one begins in the pose that the one before has when it may be cut short, for every part, or something jumps.

Between two opposite aims of a weapon put a key that says which way around it goes, or it passes through the body.

The great move of a character, with a camera and effects of its own, has its own guide: bursts.md.

## Elbows and knees that stay calm

Hands, feet, elbows and knees all have IK targets already. A joint that fidgets does not need more of them. It has one of these causes:

| What you see | Cause | What to do |
|---|---|---|
| the elbow flips from side to side | its target jumps, or was meant for a hand that is somewhere else, such as the left one on the weapon | `steady`, and few keys for `elbow_r` and `elbow_l` that change slowly |
| it trembles after cleaning | `untangle` moves it frame by frame | `steady` after `untangle`, every time |
| it snaps straight or out of it | the hand is asked to go further than the arm can. The last centimetre of the way opens the elbow by about 20 degrees | `reach`, or better, bring the hips, the chest or the weapon closer |
| the hand leaves the handle | the same, for the second hand on a weapon | the same |
| a knee snaps straight or out of it | the foot is asked to go further than the leg can. No command mends it | lower the hips, or bring the foot closer |
| a walk looks stiff, or the trunk seems to throw the arms | the elbow keeps its angle | `swinging(...)`, below |
| the arm stops dead twice in a walk | keys only where it turns around | `pendulum(...)` |

Avoid it from the start:

1. Take every warning of `pose` about reach seriously, even 2 cm.
2. An arm looks straight at 170 degrees. Never key it straighter, not even for a thrust.
3. Point elbows down and out, away from the line from shoulder to hand. Where the target lies on that line, the elbow has no side to choose.
4. When a hand lets go of the weapon or takes it, give it 8 to 12 frames.
5. Run `still` when a move is done. It names the elbows and knees that jolt although their hand or foot hardly moves, and the frames. Then look at those in a film at half speed. If it says that an elbow goes all the way around the arm, `steady` does not help, it only spreads the turn over more frames: put the elbow of the frames after it where the short way leads. A still picture does not show any of this. `reach` prints how far hands were asked to go beyond their reach, and `steady` the worst jolt of an elbow, whatever its hand does: in a slow part more than 20 mm is seen, in a blow 100 mm is normal.

## Changing a part of a move

`Altered(keys)` in `<name>_moves.py` gives new keys to a few parts of a move that is there, such as one arm of a walk, and leaves the rest as it is. In a loop the keys go round.

## Walking and running

`Gait(stride=1.09, ...).keyed({"hand": [...], ...})` from `moves/gait.py` makes the feet, hips and chest of a walk or run, and the arms get keys that go round. A foot that carries weight moves exactly with the ground, so it cannot slide. Character is in the numbers: `bounce` and `sway` for weight, `twist` and `turn` for a stride from the hips, `lean`, `width`. Someone small needs a smaller `heel`, or the feet land too high. For a run `stance` goes below a half, so that there is a moment in the air, `lowest` to about 0.16, and `lift` up with `highest` early.

A move that travels, such as a leap back before a charge, takes `"away": [(0, (0, 0, 0)), (13, (0, 0, 2.8)), …]`: the whole body with all its places is that far away, in metres, so that hands and feet are still keyed as if it stood in the middle. If the game moves the body as well, both have to add up to where it should be.

If someone says a walk looks stiff, look at the arms first, and at their joints instead of their hands. Measure the elbow over a round: if it bends by less than 25 degrees between its straightest and most bent, the arm is one stiff piece, and whatever the trunk does then looks as if it threw that piece around. Turning the trunk more makes it worse. Pose the arm by its joints, with `"hang_l": swinging(32, ahead=(-28, 20), bend=(8, 50), out=11, wrist=14)` from `moves/hanging.py`: the shoulder swings, the elbow gives way later, and the wrist comes last. A run takes about `ahead=(-56, 26), bend=(36, 98), out=15`. An arm that carries something swings less, and what it holds still points where `aim` says. Turn that a little outwards behind, or `untangle` bends the whole swing around the hip.

Then the leg that carries: it has to get nearly straight in the middle of its step (10 to 20 degrees at the knee). Hips that are too low make every step a creep, so raise `height` until `pose` complains or `still` finds a knee that jolts, then go 1 cm lower. Last the trunk, which stays calm: `turn` and `twist` of 8 or 9, `drop` of 5 and `bend` of 1.2 are enough for someone easy-going, with a `lag` of 0.05, so that it does not turn as one piece, and a `shrug` of 3. In keys of other moves `shrug_l` and `shrug_r` are degrees up and ahead.

**Look at the leg behind too.** At the push-off it is easily pulled quite straight, to 0 degrees, for a frame or two. Then it snaps loose, by 20 to 30 degrees in one frame, which reads as a limp or a click in every step. `still` says "knee_l is pulled straight". What to change, in this order:

1. More `push`, by about 10 degrees (56 in a walk, 62 to 64 in a run): the heel lifts earlier, and that lends the leg length.
2. A shorter `stance`, by 0.01 to 0.03 (0.55 in a walk): the foot leaves the ground before it is too far behind.
3. In a run then lower `height` 2 cm at a time until `still` is content. There was a sharp edge: 34 degrees in a frame at one height, 21 at 1.5 cm less. Go 0.7 cm further than that. In a walk do not begin with this: lowering the hips alone made the jolts larger.

Afterward the knee should keep 15 to 25 degrees at the push-off.

**A free arm has to be thrown by its shoulder.** Three or four keys for `left` or `hand`, led along places, look right in each picture and wrong in motion: in runs made that way the hand rose to the chest (1.14 m with the shoulder at 1.28), the elbow folded to more than 125 degrees and snapped by 14 a frame, and in walks the elbow bent twice in a round, once at each end. Take `swinging` for every free arm from the start:

| | upper arm `ahead` | `bend` | `out` | others |
|---|---|---|---|---|
| walk, calm or in armour | -26 to 16 | 12 to 40 | 12 to 17 | `wrist=8` to 14 |
| walk, slouching | -36 to 10 | 16 to 46 | 12 | the shoulders are far ahead already, so shift the swing back, or she seems to reach for something |
| run | -56 to 15 | 40 to 85 | 15 to 18 | `late=0.02, gives=0.08, wrist=6` to 10 |

An elbow bends once in a round and by no more than about 8 degrees in a frame. In a run the hand passes low beside the hip and comes up to the waist ahead, not to the chest. In a wide skirt or coat give `out` more, until `touch` says `clear`. `still` counts how often elbows bend, and does not mind arms that carry something.

**The head hardly goes from side to side.** The hips shift 3 to 4 cm in all over the foot that carries, and the spine makes up for it, so the head goes no further than they do. A chest that leans over each leg throws the head instead, and the figure tips like a metronome: with `sway=0.026, bend=3.5` the head went 8.4 cm. Take `sway` of 0.015 to 0.018 and `bend` of 1 to 1.5, in a run 0.011 to 0.014 and 1.5. Only a prowler may take a little more. This does not make a walk stiff: looseness comes from `twist` and `turn` against each other, `drop`, `lag` and the arms. `still` tells when a head goes too far. Look from the front too: `width` below about 0.045 puts the feet on one line, as on a catwalk, and 0.055 to 0.06 suits a man or somebody sturdy.

Whatever is held against the chest belongs in `carried`, which takes it along with the chest, not into the other keys as well.

**A long weapon carried in a swinging hand stays nearly level.** Its tip shows every degree: a spear that tipped by 22 degrees in each round of a run looked like a seesaw, at 7 it looks carried. Keep what `pendulum` does to its `aim` that small. The forearm then has to stay out of its line, so bend that elbow less than the free one (22 to 51 degrees in a run), or the shaft goes through the forearm where the hand is ahead.

**`still` saying "calm" does not mean that it looks right.** It knows nothing of a hand that rises too high, a weapon that seesaws or legs that creep. Film each walk and run from the side before calling it good, also those that nobody complained about.

**Walk and run are seen blended**, so make them as a pair:

- A weapon with two edges has to be turned alike in both. If the blade is a quarter turn further in the run, neither way is shorter, and it jumps over in every step while the two blend. Take the `flat` of the walk, turn it along the shortest way to where the run points the weapon, and use that as the `flat` of the run. Under 60 degrees apart is safe.
- Let both feet land at the same shares of a round (`Gait` does), or legs cross in between.
- Film the change of pace too, not only each move by itself. See "Walk and run" in engines.md for what the game has to do.

`pose` says when a leg is too short. Then make `reach` or `stride` smaller, or the hips are pulled into a crouch and a run looks like a row of lunges.

What a swinging hand holds goes round with `pendulum(...)` from `moves/pendulum.py`. With keys only where it turns around it stops dead there, twice in a round, and the whole walk seems to stutter.

An arm that swings: shoulders lead, the hand comes 1 or 2 frames after the opposite foot, what it holds 3 to 5 after. The hand hangs almost at the arm's full length. If it stays at one height or the elbow is as high as the shoulder, the arm looks nailed to the body.

## On four legs

The moves of a beast (`kit/body/beast.py`) are key poses too, with the same `Keyed`, `HIT` and `REST`, but with parts of their own, which `kit/moves/prowling.py` lists. Nothing has to exist before: in the move `ready`, `REST` is the way it was modelled.

- Places are said as distances from where the beast stands: `"body": (0, -0.05, 0.1)` crouches and draws back while all paws stay put. `lean` turns all of it about its middle, `hips` and `chest` bend the back, and joints of its own (`jaw`, `tail_root`) go by their names. `nape` slides the neck and the head out of the trunk or, along +Z, into it. Raising the front with `lean` lifts the shoulders, so lower `body` too, or the front paws leave the ground.
- `both("ear", keys)` does the same on both sides, `swaying(...)` swings around a value in whole rounds. Give each part of a tail a later `late` than the one before.
- In a leap or a fall paws hang from the trunk: `carried(beast, paw, body, lean, further)` says where that is.
- `kit/moves/pace.py` makes a walk, trot or gallop with paws that move exactly with the ground. Give the back keys of its own: in a gallop `hips` and `chest` open while the hind legs push, and fold while they come forward.
- A charge is one action with a few rounds of a gallop in the middle: `joined(windup, rounds(GALLOPING, first, 3), braking)`. The first keys of the braking have to follow on the last of the gallop.
- Places are real metres. A beast three times as large needs offsets three times as large, while its degrees stay the same.
- A bite is a wind-up with the jaw opening late, a snap that closes exactly on the blow, and a head that shakes afterward. Aim it at the height of a leg, not at the floor.
- `pose` tells where a paw cannot reach its place or something is below the floor. `still` also finds knees that jolt. A hind paw lifted so high that its heel comes near the hip makes the knee flip over: lower it, or lift the heel less.

## Spins and somersaults

Two keys on a circle are joined the short way, through the body, and a full turn looks to the figure like none at all. `kit.moves.turning` turns a few keys into one for each frame:

- `circling(keys)` takes a hand, a foot or a direction around the figure: frame, degrees to the left, how far out, how high.
- `tumbling(parts, hips, pitch, standing)` takes parts keyed as if the body stayed upright and turns them about the hips. Key the pose of a high jump first, then turn it.
- `turned_on(degrees, over, around)` is the ready pose after full turns. End the move with it, or it unwinds at the end.

A spin needs steps: a foot that turns more than about 90 degrees on the spot has to be lifted. A move that ends turned hands its last pose on to the next one, so begin the next blow of a combo from the same constants.

Cloth is what goes wrong first in a somersault. A skirt that is held up only right on top of the thigh slips off beside it when the figure lands, and then hangs through the leg. In the game measure how much of the cloth is inside the legs, for each move, and compare settings with that before filming.

## Loops

`breathing()` and `drifting()` in `moves/loops.py` turn a still pose into one that lives. A figure that stands perfectly still looks broken, one that sways more than a centimetre looks drunk.

A list of steps is done in order, such as `"ready": [READY, breathing()]`.

## Things that float

A character's `companion` (`body/companion.py`, `parts/books.py`) is a book on the left palm that can leave it. `free` is 1 while it is in the air at `item`, turned by `item_aim` and `item_flat`. `pages` turns its leaves and `shut` closes it. What floats while its owner swings both arms has to stay out of the way: past the shoulder and still, or eyes follow it instead of the blow. On the way back it should not cross the face.

## Shields

A shield is strapped to the forearm as well, so a hand cannot turn it freely. Say `strapped=True` in the `Character`. Then in key poses:

- `left_aim` is where its top points, mostly `(0, 1, 0)`. The elbow is put where the shield can stand like that, as near to `elbow_l` as possible. A shorter arrow counts less against `elbow_l`: where nobody cares how the shield leans, as in climbing, make it about 0.15 long, or the elbow may flip to the other side when two places suit the shield equally.
- The face looks away from the forearm, square to it. To turn it to the front, move `left` across the body; to the side, move it out. `left_flat` only has to differ from `left_aim`.
- To reach out with it, turn the chest (left shoulder ahead), or the arm is straight and the shield edge on.
- Give the thighs room: a tall shield before a bent knee needs the hand at least 0.45 m ahead of the hips, and its top must not lean far forward, or its foot goes into the shin.
- `left_blows=True` says that a move's blows land with the shield, so that a game draws its traces from there.

What moves the arm afterwards (`untangle`, `steady`) takes the forearm away from the shield, so finish with `strap`, which lays it along the forearm again. `touch` does not count the shield and its own forearm. To plant it on the ground, keep `left` at the height of the hand above the shield's foot and `left_aim` upright.

## Cleaning

Always in this order, `ready` before all others.

| Command | What it does |
|---|---|
| `touch` | lists which parts go through each other, in which frames. A handful of faces in one frame of a fast blow is nothing. Skirts and capes are not counted |
| `still` | lists the elbows and knees that jolt although their hand or foot hardly moves, in which frames, elbows that go all the way around the arm, in walks and runs also legs that are pulled straight, free arms that bend twice or snap and a head that goes too far from side to side, and how far a planted weapon is off the ground at worst. It changes nothing |
| `reach` | hands slow down before the arm is straight and stay within its length. A left hand on the weapon brings the weapon closer. The first and last frames stay, so that moves still join: if one begins out of reach, change the pose before it |
| `roll` | the weapon and fists roll the short way, and in a blow the edge leads |
| `untangle` | moves arms and weapon apart with the smallest change that works. A minute for a short move, three or four for one of 200 frames. It saves after every move |
| `steady` | elbows swing evenly around the line from shoulder to hand. After `untangle`, which finds them frame by frame. It says how much the worst jolt changed. Where a fast blow got worse, leave it out |
| `strap` | only for shields: lays them along the forearm again. After everything that moves the arm |
| `settle` | the end becomes exactly the ready pose. Moves that end elsewhere are left alone unless they are named |

`untangle` may turn the weapon again, so run `steady` and `roll` after it, then `touch` and `still`. If it cannot solve something, the pose is wrong: change the keys, usually by moving the hands 5 to 10 cm away from the body or turning the chest.

While a weapon is planted, `reach`, `roll` and `untangle` leave it where it is. If an arm is too short for that, move the hips or the chest.

If parts touch in `ready` already, change that pose or the part (a shorter pommel, a narrower cuff). Everything else inherits it.

Several files can be worked on at the same time, one Blender each. Use one process for each core.

## Showing them

`sheet` for yourself, `film` for the user, with `--pace 0.5` for blows. Name the moves in the message and ask for approval before the next step. If something is off, ask at which moment.

Before looking for a stutter in the move, look for one in the film: compare how far the ground goes from frame to frame. A camera in a game that interpolates physics must not be interpolated itself (in Godot `physics_interpolation_mode` off), or every few frames it stands still when the film's rate is not that of physics.
