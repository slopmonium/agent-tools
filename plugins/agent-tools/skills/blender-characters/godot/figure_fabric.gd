class_name FigureFabric
extends Resource
## How one sheet of cloth or hair swings.

## The name of its joints before column and row, such as "cape".
@export var title := ""
## How strongly it returns to its shape, how much the air holds it back, how heavy it is, and how
## thick it is where it touches the body. Layers over each other need different thickness.
@export var stiffness := 0.4
@export var drag := 0.25
@export var gravity := 0.8
@export var thickness := 0.02
## Names of FigureSway's PARTS and BARS, or "shoulders".
@export var blocked_by: Array[String] = []


static func cape() -> FigureFabric:
	return _of("cape", 0.1, 0.16, 0.85, 0.035, ["shoulders", "back", "seat", "thigh_l", "thigh_r", "calf_l", "calf_r"])


static func skirt() -> FigureFabric:
	return _of("skirt", 0.75, 0.15, 0.55, 0.03, ["leg_l", "leg_r", "shin_l", "shin_r"])


static func hair() -> FigureFabric:
	return _of("hair", 0.35, 0.22, 0.45, 0.025, ["torso"])


static func _of(with_title: String, stiff: float, held: float, heavy: float, thick: float, blocks: Array[String]) -> FigureFabric:
	var result := FigureFabric.new()
	result.title = with_title
	result.stiffness = stiff
	result.drag = held
	result.gravity = heavy
	result.thickness = thick
	result.blocked_by = blocks
	return result
