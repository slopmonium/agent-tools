class_name FigureSway
extends SpringBoneSimulator3D
## Swings cloth and hair of a figure, and keeps them out of its body. Make one for each figure and
## add it to its Skeleton3D. Joints are found by their names, title_column_row, such as cape_0_2.
##
## A capsule pushes away to its nearest side. A cape that is thrown past a narrow one would stay in
## front of the body, so capes are held by thick bars that lie across the back instead, and a
## limit at the shoulders keeps them from falling over to the front.

## The kit's names for joints and those of Godot's humanoids.
const JOINTS: Dictionary[String, String] = { "torso": "Chest", "hips": "Hips", "leg_l": "LeftUpperLeg", "leg_r": "RightUpperLeg", "shin_l": "LeftLowerLeg", "shin_r": "RightLowerLeg" }
## Joint, half-length without the round ends, radius, and how far along the joint the middle is.
const PARTS: Dictionary[String, Array] = {
	"torso": ["torso", 0.115, 0.105, 0.14], "hips": ["hips", 0.015, 0.115, 0.0],
	"leg_l": ["leg_l", 0.156, 0.094, 0.22], "leg_r": ["leg_r", 0.156, 0.094, 0.22], "shin_l": ["shin_l", 0.165, 0.065, 0.18], "shin_r": ["shin_r", 0.165, 0.065, 0.18],
}
## The same, and how far behind the joint a bar ends, which leaves room for a skirt.
const BARS: Dictionary[String, Array] = {
	"back": ["torso", 0.10, 0.30, 0.12, 0.115], "seat": ["hips", 0.12, 0.34, -0.04, 0.165],
	"thigh_l": ["leg_l", 0.08, 0.22, 0.34, 0.150], "thigh_r": ["leg_r", 0.08, 0.22, 0.34, 0.150], "calf_l": ["shin_l", 0.08, 0.18, 0.22, 0.125], "calf_r": ["shin_r", 0.08, 0.18, 0.22, 0.125],
}
## From this place on the torso a cape can go so many degrees higher than straight back.
const SHOULDERS_AT := Vector3(0, 0.30, -0.02)
const HIGHEST := 15.0
## The engine applies its settings once a frame. They are meant for this many a second.
const TUNED_FOR := 60.0
const TOLERANCE := 0.2

## Wind, in the same measure as a fabric's gravity.
var push := Vector3.ZERO

var _tuning: Array[FigureFabric] = [] # for each chain
var _pace := 0.0
var _blocks: Dictionary[String, SpringBoneCollision3D] = {}
var _titles: Dictionary[String, String] = {}


## [param bulk] and [param size] are those of the Body in the character's script.
func _init(skeleton: Skeleton3D, fabrics: Array[FigureFabric], bulk := 1.0, size := 1.0) -> void:
	for ours in JOINTS:
		_titles[ours] = ours if skeleton.find_bone(ours) >= 0 else JOINTS[ours]
	for title in PARTS:
		var part := PARTS[title]
		_block(title, part[0], part[1] * size, part[2] * bulk * size, Vector3(0, part[3], 0) * size)
	for title in BARS:
		var bar := BARS[title]
		_block(title, bar[0], bar[1] * size, bar[2] * size, Vector3(0, bar[3], bar[2] - bar[4] * bulk) * size)
		_blocks[title].rotation_offset = Quaternion(Vector3.BACK, PI / 2.0)
	var limit := SpringBoneCollisionPlane3D.new()
	limit.rotation_offset = Quaternion(Vector3.UP, Vector3.FORWARD.rotated(Vector3.LEFT, deg_to_rad(HIGHEST)))
	_add("shoulders", limit, "torso", SHOULDERS_AT * size)
	for fabric in fabrics:
		_hang(skeleton, fabric)


## Keeps cloth as heavy at 30 frames a second as at 120.
func _process(delta: float) -> void:
	var pace := clampf(delta, 0.0001, 1.0 / 24.0) * TUNED_FOR
	external_force = push * pace
	if absf(pace - _pace) > _pace * TOLERANCE:
		_pace = pace
		for chain in _tuning.size():
			var fabric := _tuning[chain]
			set_stiffness(chain, fabric.stiffness * pace)
			set_gravity(chain, fabric.gravity * pace)
			set_drag(chain, 1.0 - pow(1.0 - fabric.drag, pace))


func _hang(skeleton: Skeleton3D, fabric: FigureFabric) -> void:
	var column := 0
	while skeleton.find_bone("%s_%d_0" % [fabric.title, column]) >= 0:
		var last := 0
		while skeleton.find_bone("%s_%d_%d" % [fabric.title, column, last + 1]) >= 0:
			last += 1
		var end := "%s_%d_%d" % [fabric.title, column, last]
		var chain := setting_count
		setting_count += 1
		_tuning.append(fabric)
		set_root_bone_name(chain, "%s_%d_0" % [fabric.title, column])
		set_end_bone_name(chain, end)
		set_extend_end_bone(chain, true) # so that the hem swings too
		set_end_bone_direction(chain, BONE_DIRECTION_FROM_PARENT)
		set_end_bone_length(chain, skeleton.get_bone_rest(skeleton.find_bone(end)).origin.length())
		set_radius(chain, fabric.thickness)
		set_enable_all_child_collisions(chain, false)
		set_collision_count(chain, fabric.blocked_by.size())
		for index in fabric.blocked_by.size():
			set_collision_path(chain, index, NodePath(_blocks[fabric.blocked_by[index]].name))
		column += 1


func _block(title: String, joint: String, half: float, radius: float, offset: Vector3) -> void:
	var block := SpringBoneCollisionCapsule3D.new()
	block.radius = radius
	block.mid_height = half * 2.0
	_add(title, block, joint, offset)


func _add(title: String, block: SpringBoneCollision3D, joint: String, offset: Vector3) -> void:
	block.name = "Block_" + title
	block.bone_name = _titles[joint]
	block.position_offset = offset
	add_child(block)
	_blocks[title] = block
