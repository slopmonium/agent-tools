extends SceneTree
## Writes down how a character of the built-in figure moves, so that Blender can start from it:
##   godot --headless --path . --script res://tools/figures/read_moves.gd -- res://data/characters/verity.tres moves.json
##
## Every move is read as its first ability plays it, 60 frames a second, with each blow moved
## to the nearest whole frame. The file is what kit/moves/neutral.py describes: places are the
## figure's own, facing -Z, as a position and the turn from rest as a quaternion.

const RATE := 60
const RUNNING_SPEED := 5.5
const EXTRAS: Dictionary[StringName, float] = { &"climb": 0.62, &"defeat": 1.0 } ## not abilities, with their seconds

var _rig: FigureRig
var _solver: PoseSolver


func _initialize() -> void:
	_read.call_deferred()


func _read() -> void:
	var arguments := OS.get_cmdline_user_args()
	var definition: ActorDefinition = load(arguments[0])
	# The game changes a figure's size as a whole, so moves are read at the ordinary one.
	var look: FigureDefinition = definition.figure.duplicate()
	look.size = 1.0
	var stance := PoseLibrary.stance_for(look.weapon)
	_rig = FigureRig.new(look)
	_solver = PoseSolver.new(_rig, stance.fit)
	var moves := { "ready": _still(stance.ready), "fall": _still(stance.falling), "dazed": _dazed(stance), "walk": _steps(stance, Gait.WALK, 0.62 / 0.58), "run": _steps(stance, RUNNING_SPEED, 0.80 / 0.29) }
	for ability in _abilities_of(definition):
		if not moves.has(ability.animation):
			var cues: PackedFloat32Array = []
			for cue in ability.cues:
				if not cues.has(cue.time):
					cues.append(cue.time)
			cues.sort()
			moves[ability.animation] = _played(PoseLibrary.find(ability.animation, look.weapon), ability.duration, cues)
	for title in EXTRAS:
		moves[title] = _played(PoseLibrary.find(title, look.weapon), EXTRAS[title], [])
	var written := { "fps": RATE, "body": { "bulk": look.bulk }, "moves": moves }
	FileAccess.open(arguments[1], FileAccess.WRITE).store_string(JSON.stringify(written))
	for title: String in moves:
		print(title, " ", moves[title].frames.size(), " frames, blows at ", moves[title].blows)
	_rig.free()
	quit()


func _abilities_of(definition: ActorDefinition) -> Array[AbilityDefinition]:
	var result: Array[AbilityDefinition] = []
	for property in definition.get_property_list():
		var value: Variant = definition.get(property.name)
		for item: Variant in value if value is Array else [value]:
			if item is AbilityDefinition:
				result.append(item)
			elif item is EnemyAttack:
				result.append(item.ability)
	return result


func _played(clip: PoseClip, seconds: float, cues: PackedFloat32Array) -> Dictionary:
	var last := roundi(seconds * RATE)
	var blows: Array[int] = []
	for index in mini(clip.beats.size(), cues.size()):
		blows.append(roundi(cues[index] * RATE))
	var frames := []
	var keys: Array[int] = []
	var next := 0
	for frame in last + 1:
		var place := _place_in(clip, frame, blows, last)
		while next < clip._times.size() and clip._times[next] <= place + 0.5 / last:
			keys.append(frame)
			next += 1
		frames.append(_at(clip.sample(place)))
	return { "frames": frames, "keys": keys, "blows": blows, "loop": false }


func _place_in(clip: PoseClip, frame: int, blows: Array[int], last: int) -> float:
	var cues: PackedFloat32Array = blows.map(func(blow: int) -> float: return float(blow) / RATE)
	return clip.progress(float(frame) / RATE, cues, float(last) / RATE)


func _still(pose: FigurePose) -> Dictionary:
	return { "frames": [_at(pose)], "keys": [0], "blows": [], "loop": true }


func _steps(stance: Stance, speed: float, stride: float) -> Dictionary:
	var gait := Gait.new()
	var frames := []
	var length := roundi(stride / speed * RATE / 4.0) * 4
	for frame in length + 1:
		gait._phase = float(frame % length) / length
		frames.append(_at(gait.stride(stance.running, Vector3(0, 0, -speed), stance.arm_swing, 0.0)))
	return { "frames": frames, "keys": range(0, length + 1, length / 4), "blows": [], "loop": true, "stride": stride }


func _dazed(stance: Stance) -> Dictionary:
	var bearing := Bearing.new(stance, Carriage.new())
	var frames := []
	const LENGTH := 96
	for frame in LENGTH + 1:
		bearing._breath = TAU / 1.9 * frame / LENGTH
		frames.append(_at(bearing._dazed()))
	return { "frames": frames, "keys": [0, LENGTH / 2, LENGTH], "blows": [], "loop": true }


func _at(pose: FigurePose) -> Dictionary:
	_solver.apply(pose)
	var turned := Basis.from_euler(pose.parts[FigurePose.BODY] * (PI / 180.0))
	var result := { "root": _written(Transform3D(turned, PoseSolver.MIDDLE + pose.parts[FigurePose.BODY_AT])), "hold": pose.parts[FigurePose.HOLD].x }
	var joints := {
		"hips": FigureRig.HIPS, "chest": FigureRig.TORSO, "head": FigureRig.HEAD, "foot_l": FigureRig.FOOT_L, "foot_r": FigureRig.FOOT_R, "hand_l": FigureRig.OFFHAND, "hand_r": FigureRig.WEAPON,
		"elbow_l": FigureRig.FORE_L, "elbow_r": FigureRig.FORE_R, "knee_l": FigureRig.SHIN_L, "knee_r": FigureRig.SHIN_R,
	}
	for title: String in joints:
		result[title] = _written(_place_of(joints[title]))
	return result


func _place_of(joint: StringName) -> Transform3D:
	var bone := _rig.bone_of(joint)
	var place := _rig.get_bone_pose(bone)
	while _rig.get_bone_parent(bone) >= 0:
		bone = _rig.get_bone_parent(bone)
		place = _rig.get_bone_pose(bone) * place
	return place


func _written(place: Transform3D) -> Array:
	var turn := place.basis.get_rotation_quaternion()
	return [place.origin.x, place.origin.y, place.origin.z, turn.x, turn.y, turn.z, turn.w].map(func(value: float) -> float: return snappedf(value, 0.00001))
