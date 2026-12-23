extends SceneTree
## Shows how a character of the built-in figure looks, so that a sculpted one can be made after it:
##   xvfb-run -a godot --path . --rendering-method gl_compatibility --audio-driver Dummy --script res://tools/figures/read_look.gd -- res://data/characters/wren.tres <folder>
##
## Writes a first script for the character with its colours and proportions, and pictures of it
## standing straight, from the front, the side and the back, to compare the model with.

const SIZE := Vector2i(900, 1100)
const VIEWS: Dictionary[String, float] = { "front": 180.0, "left": -90.0, "back": 0.0 }
const TALL := 2.4 ## metres in the height of a picture
## What the kit has for each outfit. The rest is up to whoever sculpts.
const OUTFITS: Dictionary[FigureDefinition.Outfit, String] = {
	FigureDefinition.Outfit.TUNIC: "*cloth.jacket(outline), *armour.sleeves(b), *cloth.skirt(b, SKIRT, 0.55, opening=20), *cloth.belt(b), *legs.trousers(b), *legs.boots(b), *hands.hands(b, \"leather\")",
	FigureDefinition.Outfit.COAT: "*cloth.jacket(outline), *armour.sleeves(b), *cloth.skirt(b, SKIRT, 0.9, opening=35), *cloth.belt(b), *legs.trousers(b), *legs.boots(b), *hands.hands(b, \"leather\")",
	FigureDefinition.Outfit.ROBE: "*cloth.jacket(outline), *armour.sleeves(b), *cloth.skirt(b, SKIRT, 1.0, opening=12), *cloth.sash(b), *legs.trousers(b), *legs.boots(b), *hands.hands(b)",
	FigureDefinition.Outfit.PLATE: "*armour.breastplate(outline), *armour.gorget(), *armour.pauldrons(), *armour.sleeves(b), *armour.elbows(b), *armour.bracers(b), *cloth.shirt(outline), *cloth.belt(b), *legs.trousers(b), *legs.leg_plates(b), *legs.sabatons(b), *hands.gauntlets(b)",
}
const LENGTHS: Dictionary[FigureDefinition.Outfit, float] = { FigureDefinition.Outfit.TUNIC: 0.55, FigureDefinition.Outfit.COAT: 0.9, FigureDefinition.Outfit.ROBE: 1.0, FigureDefinition.Outfit.PLATE: 1.0 }

var _look: FigureDefinition


func _initialize() -> void:
	_read.call_deferred()


func _read() -> void:
	var arguments := OS.get_cmdline_user_args()
	var definition: ActorDefinition = load(arguments[0])
	_look = definition.figure
	var title := arguments[0].get_file().get_basename()
	var figure := FigureBuilder.build(_look, FigureMaterial.new(_look, Color.WHITE))
	_write(arguments[1].path_join(title + ".py"), _script_of(title, _weapon_of(figure)))
	if DisplayServer.get_name() == "headless":
		print("Pictures need a screen, a virtual one will do")
	else:
		await _picture(figure, arguments[1].path_join(title))
	quit()


func _picture(figure: Node3D, path: String) -> void:
	var stage := SubViewport.new()
	stage.size = SIZE
	stage.own_world_3d = true
	stage.transparent_bg = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-30, 160, 0)
	stage.add_child(light)
	stage.add_child(figure)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = TALL * _look.size
	stage.add_child(camera)
	for view in VIEWS:
		var turned := Basis(Vector3.UP, deg_to_rad(VIEWS[view]))
		camera.transform = Transform3D(turned, turned * Vector3(0, 0, 5) + Vector3.UP * 0.95 * _look.size)
		for frame in 4:
			await process_frame
		stage.get_texture().get_image().save_png("%s_%s.png" % [path, view])
		print("%s_%s.png" % [path, view])


## How far the weapon reaches from the hand, ahead and behind, read from the mesh.
func _weapon_of(figure: FigureRig) -> Vector2:
	var shape: MeshInstance3D = figure.find_children("*", "MeshInstance3D", true, false)[0]
	var bone := figure.bone_of(FigureRig.WEAPON)
	var hand := figure.get_bone_global_rest(bone).affine_inverse()
	var result := Vector2.ZERO
	for surface in shape.mesh.get_surface_count():
		var arrays := shape.mesh.surface_get_arrays(surface)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var each := bones.size() / points.size()
		for index in points.size():
			if bones[index * each] == bone:
				var along := -(hand * points[index]).z
				result = Vector2(minf(result.x, along), maxf(result.y, along))
	return result


func _script_of(title: String, reaches: Vector2) -> String:
	var kinds := { "hair": FigureDefinition.Hair, "outfit": FigureDefinition.Outfit, "collar": FigureDefinition.Collar, "weapon": FigureDefinition.Weapon, "gaze": FigureDefinition.Gaze }
	var said: Dictionary[String, String] = {}
	for kind: String in kinds:
		said[kind] = (kinds[kind] as Dictionary).find_key(_look.get(kind)).to_lower()
	var about := "%s, begun from the game's built-in figure. It has %s hair, a %s, %s as collar%s%s, and holds a %s." % [title.capitalize(), said.hair, said.outfit, said.collar, ", a cape" if _look.cape else "", ", a mask" if _look.masked else "", said.weapon]
	var length := LENGTHS[_look.outfit]
	return '''"""%s"""
from kit.body import standard
from kit.body.body import Body
from kit.body.skin import HEAD
from kit.body.weapon import Weapon
from kit.character import Character
from kit.parts import armour, cloth, hair, hands, head, legs, weapons
from kit.shapes.paint import palette, rgb
from kit.shapes.piece import Piece
from settings import TINTED

BODY = Body(bulk=%s, size=%s)
CAPE, SKIRT = cloth.cape_sheet(BODY.bulk), cloth.skirt_sheet(BODY.bulk, %s)
HAIRLINE = [(0, 0.178), (25, 0.176), (45, 0.162), (58, 0.136), (66, 0.105), (74, 0.075), (84, 0.090), (97, 0.112), (112, 0.095), (126, 0.055), (145, 0.036), (180, 0.026)]


def _hair():
    form = hair.short(HAIRLINE) # locks are missing, see templates/example.py
    return [Piece(head.placed(form), "head", HEAD)]


def pieces():
    b, outline = BODY.bulk, standard.trunk(BODY.bulk)
    return [
        *head.head(), *head.neck(), *_hair(), %s*weapons.sword(),
        %s,
    ]


CHARACTER = Character(
    body=BODY,
    palette=palette(skin=rgb("%s"), hair=rgb("%s"), cloth=rgb("%s"), under=rgb("%s"), metal=rgb("%s"), trim=rgb("%s"), **TINTED),
    pieces=pieces,
    sheets=[%sSKIRT],
    weapon=Weapon(near=%.2f, reach=%.2f, edges=%d),
)
''' % [about, _look.bulk, _look.size, length, "*cloth.cape(b, CAPE), " if _look.cape else "", OUTFITS[_look.outfit],
		_look.skin.to_html(false), _look.hair_color.to_html(false), _look.cloth.to_html(false), _look.under.to_html(false), _look.metal.to_html(false), _look.trim.to_html(false),
		"CAPE, " if _look.cape else "", 0.2 if reaches.x > -0.3 else reaches.x, reaches.y, 2 if _look.weapon == FigureDefinition.Weapon.GREATSWORD else 1]


func _write(path: String, text: String) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(text)
	print(path)
