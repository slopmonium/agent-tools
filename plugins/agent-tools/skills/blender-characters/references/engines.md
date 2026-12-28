# In the engine

## What the file holds

- One mesh on one skeleton, bones named like the joints, cloth joints `title_column_row`. `item_r` is what the weapon hangs on.
- An animation for each move. The extras of the node above the skeleton hold `moves`: `blows` in seconds, `stride` in metres, `loop`.
- With `Materials`: one material for each stuff by name, the drawn face as the texture of `face`, and the painted shade as vertex colour, which has to be multiplied with the colour.

Look at the file in the engine after every change of materials or bones. Colours and normals come out differently than in Blender.

## Godot

`scaffold.py --godot src/figures` writes six files, tried with Godot 4.8 in the Compatibility renderer. Cloth needs 4.4 or newer. They belong to the project afterwards.

```gdscript
var figure: Node3D = preload("res://assets/figures/mira.glb").instantiate()
add_child(figure)
var paint := FigureLook.paint(figure)                     # cel shading and ink lines
var skeleton: Skeleton3D = figure.find_children("*", "Skeleton3D")[0]
skeleton.add_child(FigureSway.new(skeleton, [FigureFabric.cape(), FigureFabric.skirt()], 0.95, 0.97))
var moves := FigureMoves.new(figure)                      # blows_of("slash"), pace_for("run", speed)
```

- Export with `front="-Z"`, or turn the figure half round: Godot's nodes look along -Z, glTF along +Z.
- With a sun of energy 1 the lit colours are those of the palette. Brighter suns push skin into white or orange. The shader leaves ambient light out, because its shade stands for that: Compatibility adds a sun that casts shadows after gamma correction, so that even a little ambient light would bleach the figures there. A place with darker or coloured shade sets `shade` and `skin_shade`.
- Set `sunlit` on the materials from one ray from the chest to the sun, and let it change over 0.15 seconds.
- Many figures at once: `OneMaterial` and one shader make each a single draw call instead of twelve. In a browser every kind of material also costs shader programs that compile at the start.
- Compatibility and Forward+ add light differently, and the sun may need another energy in each. Look at both if the game ships both.
- `get_bone_global_pose` answers with its first result for the rest of the frame. Tools and tests that pose a skeleton several times in a frame have to multiply the local poses themselves.
- SpringBoneSimulator3D applies stiffness, drag and gravity once per frame, whatever its length. `FigureSway` corrects that.

## Cloth

- **A capsule pushes to its nearest side.** After a violent move a cape slips past a narrow capsule around the body and stays in front of it. Hold it with thick bars that lie across the back, hips and legs, and limit how high it can go at the shoulders. Test it: after each move the middle of the cape has to be behind the chest or the hips.
- **A long skirt or waist-long hair is more than chains can do.** Side by side they know nothing of each other, so a knee pokes between two of them, and one capsule per leg makes the skirt stand out like a bell. Treat the joints as a net of points instead: keep lengths, let neighbours give way a little, push points *and the middles between them* out of the legs, and turn the joints to where the points went. What helped there: a push to the outside counts only for columns on that side of the leg, fading instead of switching; pushes are mostly not kept as speed, or cloth flutters; no push directly below the pinned row, or it bulges at the hips; hair is kept behind the shoulders when leaning, but not past the end of the back.
- Layers over each other need different thickness, or the skirt pokes through the cape.
- **Look closely at what pokes out before changing anything.** Dark shapes in the front of a running skirt looked like the leg, and were its own petticoat. For each picture measure both: how many points of the legs, and how many of the inner layer, are outside of the outer cloth.
- **Joints have to turn with the cloth, not only bend with it.** Pointing each joint to the next place leaves its roll as it was. Where cloth folds, the joint then still faces the old way, and what is sewn on its inside comes out on the outside. After pointing it, roll it until it faces where the net does there (across the neighbouring columns, times down the column), compared to how it was modelled.
- **A leg's capsule ends at the knee.** If the push out of the thigh also counts past its end, cloth that rightly hangs in front of the shin is on the thigh's wrong side and is thrown up, and the shin does the same to what lies in the lap. Compare the way out over the side with the way past the end, counted one and a half times (three times at the hip): if the end is nearer, let go, over 3 times the thickness. Sooner, and cloth never climbs onto a leg that is already raised. More abruptly, and it flutters between both.
- **Cloth that jumps in a run is seldom too soft or too stiff.** Settings and smaller time steps changed nothing there. Print the largest pushes, with the capsule and the place they come from, and the wrong one shows itself.
- **A test of moving cloth has a range, not a result**, as it begins somewhere in the wind and the stride. Take the limit from a hundred rounds or more with the old code and with the new, put it between the two, and let the test judge the middle one of three rounds. One that passed eight times in a row failed on the build server. Other characters use the same cloth: measure them too, and look at pictures of kneeling and landing before choosing a setting by its numbers.
- Between two columns the cloth is straight. If a leg that is lifted high fits between them, more columns help (14 instead of 10 for a full dress: `gown_sheet(columns=14)`), at a cost that grows with the number of points.
- **A braid must not fold like cloth.** Pulled down by its weight and held out by a shoulder, one joint takes the whole bend, up to a right angle in mid-air. Limit how far each joint bends, about 30 degrees, the first one compared to how it was modelled. Then it swings in one curve. Measure it: the largest bend, how far it points up, and how deep it gets into the clothes.
- **A cape in fast turns needs the net too.** Chains cross each other when the body turns 100 degrees within a few frames, and the lining shows. As a net it stays one piece of cloth. Order the layers from the inside: skirt, cape, mantle, hair, each lying on the one before.
- A skirt that flutters while its owner kneels has two rules that contradict each other, such as a limit that makes the hem hang down over a shin that lifts it, or a layer between the knees. Find the points that jump and drop one of the two. What flips does so by chance: run every setting several times, over a few seconds, before trusting it.
- Cloth that lies on the thighs needs room at the hem, not at the hips: let its thickness grow toward the hem, or it bulges at the belt.
- Heavy, slow cloth: low stiffness, high gravity. A skirt needs three times the stiffness of a cape.
- A figure that is moved far in one frame has to `reset()` its simulation.

## Playing moves

- **Fit blows, not lengths.** Stretch the time before the blow so that it lands when the game says so. Clip and ability should not differ by more than a third, or it looks hurried.
- **Walk and run**: blend them by speed, but do not follow the speed at once. A character of a fast game goes from walking to running speed within 3 or 4 pictures, and arms and blade are flung over in that time. Ease the share of the run over about 0.2 seconds, while the pace of the steps follows the real speed, so that feet do not slide. What to test: how far the blade turns between walk and run at the same share of a round (below 60 degrees), and between two pictures while the pace changes (below 16). A test that counts steps has to wait until the pace has settled.
- Crossfade 0.1 seconds into an attack, 0.2 out of it. Blend the hand of a two-edged sword to whichever half turn is closer.
- Walks and runs go by the ground covered (`stride`), so that feet do not slide.
- A hit pause of 0.05 to 0.1 seconds, with cloth and camera shake going on, does more for a blow than another pose.
- Draw the trace of a swing from the tip's real path around the blow, never from a direction chosen by hand.

A burst needs a camera scene and effects on the clock of the ability: bursts.md.

## Unity and Unreal

Not tried. The `.glb` follows the standard, and `joints=HUMANOID` gives names that Unity's Humanoid recognises. The rules for light in look.md hold in any engine.
