class_name FigureLook
## Paints an imported figure like a drawing. The names of its materials say what they are made of.

const BODY := preload("figure.gdshader")
const INK := preload("ink.gdshader")
const KINDS: Dictionary[String, int] = { "skin": 1, "face": 1, "hair": 2, "metal": 3, "trim": 3, "blade": 3, "glow": 4 }
## Lines around skin and hair are finer.
const FINE: Dictionary[int, float] = { 1: 0.6, 2: 0.7 }


## Gives the materials, for whoever wants to change a uniform such as sunlit.
static func paint(figure: Node) -> Array[ShaderMaterial]:
	var known: Dictionary[Material, ShaderMaterial] = {}
	for shape: MeshInstance3D in figure.find_children("*", "MeshInstance3D", true, false):
		for surface in shape.mesh.get_surface_count():
			var old := shape.mesh.surface_get_material(surface) as BaseMaterial3D
			if not known.has(old):
				known[old] = _painted(old)
			shape.set_surface_override_material(surface, known[old])
	return known.values()


static func _painted(old: BaseMaterial3D) -> ShaderMaterial:
	var kind: int = KINDS.get(old.resource_name, 0)
	var body := ShaderMaterial.new()
	body.shader = BODY
	body.set_shader_parameter(&"kind", kind)
	body.set_shader_parameter(&"color", old.albedo_color)
	if old.albedo_texture:
		body.set_shader_parameter(&"picture", old.albedo_texture)
	var ink := ShaderMaterial.new()
	ink.shader = INK
	ink.set_shader_parameter(&"color", (old.albedo_color * old.albedo_color).darkened(0.45))
	ink.set_shader_parameter(&"width", 0.0011 * FINE.get(kind, 1.0))
	ink.set_shader_parameter(&"finest", 0.0016 * FINE.get(kind, 1.0))
	ink.set_shader_parameter(&"widest", 0.007 * FINE.get(kind, 1.0))
	body.next_pass = ink
	return body
