# Bursts

The big move of a character, as in Genshin Impact, Zenless Zone Zero or Wuthering Waves: three to four seconds in which the camera leaves the player, the world changes and one blow decides. It is a move, a camera scene and a show of effects on one clock. What follows was learned by making two of them, mostly from what their first versions got wrong.

## Settle first

- **One idea** that only this character could have, in a sentence: a champion holds court, an archivist strikes her foes from the record. Everything in the scene serves it. Offer two or three as sentences.
- **Does the fight go on?** If it does, make the performer invulnerable until the end: the burst is then also a dodge. If not, enemies must not move at all.
- **Does time stop at the hit?** Ask. It is common, but the user of the first two bursts wanted none, and it is cheap to try late.
- **A setting** that keeps the camera with the player and leaves the effects.

## One clock

The time of the ability drives everything: the move, the shots, the effects, the sounds. Nothing runs on a timer of its own, or a slow phone tears them apart. After moving the blow or changing the length, go through the move, the ability (blow, when it may be cut short, end, invulnerability), the shots, the moments of the show, and the sounds. A test should compare them.

## Beats

At 60 frames a second, for 3.5 seconds with the blow at about 2.2:

| Seconds | Beat | What it needs |
|---|---|---|
| 0 - 0.9 | Drawing near | The camera travels to the face and slows down there. The body does one clear thing, such as planting the sword |
| 0.9 - 1.15 | Eyes | Nearly still. Without this moment the rest has nothing to break |
| - 1.35 | Winding up | Low and away from the target, slow at its end |
| 1.35 - 1.5 | The act | A stroke of 0.12 s, or a leap. The camera whips along |
| - 2.2 | Silence | Hardly any motion or sound while its result shows. Then the last wind-up, high |
| 2.2 | The blow | 3 to 6 frames, down with the whole body |
| - 3.2 | Impact | Effects at their largest for about 0.7 s, then they fall apart. The body recovers all the while |
| - 3.5 | Home | The camera glides to the player's own view, who may act from here on |

**If it lacks weight, look at the pacing before the poses.** Even motion from beginning to end is weightless, however large it is. Weight is the contrast: stillness, a crack, silence, a slam.

**Several blows** have to grow, or the last one is only one more. Let each differ in how it is swung (short, all the way around, then from as high as she can reach), in what it leaves behind, and in how far back the camera stands. The pause before the last is the longest of all, more than a second of wind-up against half a second for the others: she leans back over the rear leg until the weapon hangs down behind her, and holds that. The first must not be a tap either. If the camera is still travelling during its wind-up, make that wind-up larger, or nobody sees it. The show asks the ability when each blow lands, so that they cannot drift apart, and every blow gets its jolt.

## The body after the blow

- One recovery, as long as the impact: she sinks 5 frames further, stays low with the head bowed, lifts the eyes, then rises slowly and draws the weapon up. Hips, chest, head and hands each turn once and do not go back.
- A pose that is held for a second while the light burns looks like a doll.
- A body thrown about anew by each wave of the effect looks as if it were in pain. The sinking is all the shock it has to show.
- The feet stay where they landed until the hips are high enough to step.

## Camera

- **One hard cut** in the whole burst, two at most. Between other shots move the camera, 0.3 s for a turn around the figure and 0.07 s for a whip. Six shots with a cut each were "too many cuts too quickly".
- The last shot ends close to the player's own view and way of looking, so that the return is not a cut either.
- **Show the ones who are hit.** From behind the performer's shoulder, performer to one side and all foes in the picture. A face at the moment of the blow is worth less than what the blow does. Show the face before, once and near: a grin or a narrowed eye there says who is about to strike. Expressions made for a talk are too small for it: `grin` shows teeth under lowered brows, `smile` does not. **Hold the face for at least half a second after the camera has arrived.** A third of a second, travel included, was "only a split second".
- **An opening that worked:** 0.75 s on the weapon while it wakes, a whip of 0.2 s up to the face, 0.55 s there, then a swing of 0.25 s around and out to the side, starting as she lifts the weapon. No cut at all, and the weapon leads the eye into the first blow.
- Head and body may face different ways, but the eyes belong on the foes, also when the body turns to the camera. In key poses the head turns in the space of the figure, not of the chest.
- During the impact the camera lingers: a slow drift, no new shot. Low and wide makes effects tall. If the figure is too small there to be seen, that is fine as long as her motion is quiet.
- Measure shots from the performer (right, up, back), and from a joint for close-ups, so that they work anywhere. Test that the joints they name exist: a wrong name may fall back to the feet without a word.
- Plan for walls: play the shot from the other side or leave it out. Hide whoever stands between the lens and the performer.

## Effects

- **Longer must not mean slower.** An effect whose shader runs from 0 to 1 over its life moves in slow motion when its life is stretched, and the player reads it as time slowing down. Give it two clocks: one for appearing and fading, one for how its pattern flows, at its usual speed.
- What bursts apart once, such as splinters and rings, comes again in two or three waves 0.4 s apart, each about 0.8 as large, at full speed.
- **Marks on the ground start where the weapon strikes**, not at the performer's feet, and so do rings, dust and the area that is hit. Take the place from the weapon, not from a number.
- **What comes out of the ground needs a reason to be there.** Fire that rises from the cracks themselves, ring after ring outwards, reads as one event. The same fire at even distances reads as a curtain. Leave out the part between camera and performer, or it hides both.
- **A crack is a channel, not a stripe.** A flat strip with a glowing pattern looks painted on. In the shader follow the line of sight down from the surface until it meets a wall or the bottom: give the mesh its half width and the direction across it, and it takes a few lines instead of the many steps of a height map. Dark walls lit from below, melt that creeps along the bottom and a crisp rim do the rest. Limit how flat the line of sight may get, or cracks far away show only their near wall. Raise the melt with each blow and let it sink at the end.
- **A swung weapon can leave fire behind.** In Godot 4.8 `Trail3D` draws it in every renderer, which trails of particles do not. Move it several times in one picture along the arc, or it gets corners at a low frame rate, hold it like the weapon, or it thins to a thread, and stop it from growing while the weapon turns around. Let it get wider and brighter from blow to blow.
- Everything in the show ends together or in an order: light, then the things it built, then marks on the ground.
- An effect over the whole screen (ink, paper, negative) can leave the performer as they are: a second camera, exactly where the first one is, draws only the figure onto a clear texture of half size, without lights, sky or haze, and the shader skips where it is not clear. It exists only during the burst. Copy the camera right before drawing, or the outline lags a frame behind.
- **Light in such a screen effect can lie in the world,** even without the depth of the picture. Tell the shader the camera's place and directions, so that it knows along which line each point is seen: where that line meets the ground says how much light falls there and whether a wave has passed, and how close it comes to a lamp gives the glow in the air. A night with one lantern costs one shader and no lights.
- **A darkened picture darkens the effects too.** Sparks and slivers become dark blue shapes in it. Throw few, put them where it is light, or lay the light into the screen effect itself.
- **Shadows need a light behind them.** Black creatures in a dark scene are one black mass. Sink the scene to a single strong colour with a bright sky and floor instead, leave gaps between them, and let one pure colour that nothing else has, such as the yellow of their eyes, through the screen effect untouched.
- **A crowd needs lanes.** Give each member a path of places at moments and keep them on the far side of the performer. Let one at a time pass close to the lens: it gives the scene depth, two of them black it out.
- **A change of light should travel.** Over the ground first, then from the horizon upwards. If ground and sky change apart from each other, the sky seems to be switched.
- **Nothing sharp may cross a face in a close-up.** A flame that grows and falls back says more than flying splinters.
- **Whoever flies does so in the clip, not in the world** (`away` in a pose). The game's own body stays on the ground, so blows, foes and shadows need no special case, and shots that follow the flight are anchored to a joint.
- **Seen from below, a flyer has to lie flat.** Upright they are a dot of boot soles. Pitch the body forward by about 50 degrees with the arms spread, and a cape opened to both sides reads as wings. A bright disc behind them, placed along the line from the lens and shut off before the landing, does more than any light. Look steeply enough that the real sun is out of the picture.
- **For "suddenly close", let the fall do it.** The camera stays low and in front, the performer comes from 11 m to 4 m in half a second, face first, and the lens widens only at the end. Whoever stands between is hidden for that shot.
- **A whirlwind is lines, not fog.** A few dozen ribbons, set in the vertex shader by height and angle, with a dark edge and white core, a faint veil inside and petals or leaves that use the same formula. Its width follows its height, so that a young one is slim. Fade whatever passes between performer and lens, and everything right before the lens, or the first second is white.
- **Do not blend between two low views from opposite sides.** The short way around the performer leads through the ground. Travel along the side.
- The interface fades out. Hide touch controls by making them clear, as hidden ones let go of the fingers on them.

## Shaders

Whatever is drawn for the first time stalls a browser. Show every material of the burst for one picture behind the loading screen, those of the screen effect and the second camera too: without lights and haze the same figure needs other shader programs. Count them: wrap `WebGL2RenderingContext.prototype.linkProgram` in the page and look for calls while the burst runs.

## Making and showing it

1. Film the plain move from two sides first (`film`), then the scene in the game.
2. Look at a sheet of every 5th frame of the scene. Is the face free? Who is in the picture at the blow? What moves in the silence?
3. Send the user a GIF of the scene in the game at real speed. Software rendering is slower than real time, so film at a fixed frame rate and join the frames. A stop measured in real time does not show in such a film.
4. Expect several rounds, and change one of pacing, camera, body or effects in each. When the user likes a part, say that it stays, and keep the version before.
5. Then `roll` and `touch` once more, as every change of keys can turn the weapon.

Cloth: a cape flies over the head when a figure falls 3 m in a quarter of a second. Watch for it from the front.
