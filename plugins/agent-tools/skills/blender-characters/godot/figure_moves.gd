class_name FigureMoves
## What a figure's file says about its moves: when blows land, what goes on in a loop, and how much
## ground a walk covers.

var player: AnimationPlayer

var _about: Dictionary


func _init(figure: Node) -> void:
	player = figure.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = figure.find_children("*", "Skeleton3D", true, false)[0]
	_about = (skeleton.get_parent().get_meta(&"extras", {}) as Dictionary).get("moves", {})
	for title: String in _about:
		if player.has_animation(title):
			player.get_animation(title).loop_mode = Animation.LOOP_LINEAR if _about[title].loop else Animation.LOOP_NONE


## Seconds after the start.
func blows_of(title: String) -> PackedFloat32Array:
	return PackedFloat32Array(_about.get(title, {}).get("blows", []))


## How fast to play a walk or run at a speed in metres a second, so that feet do not slide.
func pace_for(title: String, speed: float) -> float:
	var stride: float = _about[title].stride
	return speed * player.get_animation(title).length / stride
