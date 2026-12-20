extends SceneTree
## Writes a Godot build profile listing the engine classes this project never
## uses, so the export templates can leave them out. Keeps a class whenever in
## doubt. Run with the official editor of the pinned version, after --import:
##
##     godot --headless --path . --import
##     godot --headless --path . --script res://build/detect_classes.gd -- build/game.gdbuild

## The editor always keeps these and everything deriving from them.
const ALWAYS_KEEP_TREES: Array[String] = ["Font", "InputEvent", "ShaderInclude", "StyleBox", "Window"]

## Classes the engine needs that a project doesn't name: loaders registered by
## class, defaults every viewport creates, and classes created inside nodes the
## game uses (a disabled class created by the engine skips its constructor's
## project settings). Extend by testing the whole game on the custom template.
const ALWAYS_KEEP: Array[String] = [
	"Image",  # Registers the image loaders.
	"Shader",  # Registers the .gdshader loader.
	"World2D",
	"World3D",
	"StandardMaterial3D",  # Default material.
	"Label",  # Tooltips.
	"ImageTexture",  # SVG theme icons are rendered into it.
	# Inside PopupMenu and its ScrollContainer (remove if no PopupMenu is used).
	"HScrollBar", "LineEdit", "Panel", "PanelContainer", "ScrollContainer",
	"TextureRect", "Timer", "VBoxContainer", "VScrollBar",
]

## Classes the project pins (`# godot-ci: keep ...` comments, build/keep.txt),
## listed by audit_project.py --emit-pins.
const PINNED_LIST := "res://build/pinned-classes.txt"

var _used := {}
var _words := {}
var _members := {}


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		printerr("usage: godot --headless --path . --script res://build/detect_classes.gd -- <output.gdbuild>")
		quit(2)
		return

	var files: Array[String] = []
	_walk("res://", files)
	for path in files:
		_scan_file(path)
	for word in _words:
		_use(word)
	for root in ALWAYS_KEEP_TREES:
		_use(root)
		for c in ClassDB.get_inheriters_from_class(root):
			_use(c)
	for c in ALWAYS_KEEP:
		_use(c)
	for c in _pinned_classes():
		_use(c)

	_index_members()
	var changed := true
	while changed:
		changed = false
		for c in _used.keys():
			var p := String(ClassDB.get_parent_class(c))
			if p != "" and not _used.has(p):
				_used[p] = true
				changed = true
			var members: Dictionary = _members.get(c, {})
			for member in members:
				if not _words.has(member):
					continue
				for k in members[member]:
					if not _used.has(k):
						_used[k] = true
						changed = true

	var disabled: Array[String] = []
	for c in ClassDB.get_class_list():
		if not _is_runtime(c) or _used.has(c):
			continue
		if c != "Node" and c != "Resource" and not ClassDB.is_parent_class(c, "Node") and not ClassDB.is_parent_class(c, "Resource"):
			continue
		var parent := String(ClassDB.get_parent_class(c))
		if parent == "" or _used.has(parent):
			disabled.append(c)
	disabled.sort()

	var out_path := args[0]
	if out_path.is_relative_path():
		out_path = ProjectSettings.globalize_path("res://").path_join(out_path)
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	if f == null:
		printerr("Can't write %s: %s" % [out_path, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	f.store_string(JSON.stringify({"type": "build_profile", "disabled_classes": disabled}, "\t") + "\n")
	f.close()
	print("Kept %d classes; disabled %d unused class trees in %s" % [_used.size(), disabled.size(), out_path])
	quit(0)


func _pinned_classes() -> PackedStringArray:
	var out := PackedStringArray()
	if not FileAccess.file_exists(PINNED_LIST):
		return out
	for line in FileAccess.get_file_as_string(PINNED_LIST).split("\n"):
		var name := line.get_slice("#", 0).strip_edges()
		if name != "":
			if not ClassDB.class_exists(name):
				printerr("%s names %s, which this Godot version doesn't have." % [PINNED_LIST, name])
			out.append(name)
	return out


func _is_runtime(c: String) -> bool:
	return ClassDB.class_exists(c) and ClassDB.class_get_api_type(c) == ClassDB.API_CORE


func _use(c: String) -> void:
	if _is_runtime(c):
		_used[c] = true


func _walk(dir_path: String, out: Array[String]) -> void:
	if FileAccess.file_exists(dir_path.path_join(".gdignore")):
		return
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	for file in dir.get_files():
		if file.get_extension() not in ["import", "uid"]:
			out.append(dir_path.path_join(file))
	for sub in dir.get_directories():
		if not sub.begins_with("."):
			_walk(dir_path.path_join(sub), out)


func _scan_file(path: String) -> void:
	var import := ConfigFile.new()
	var importer := ""
	if import.load(path + ".import") == OK:
		importer = import.get_value("remap", "importer", "")
	if importer not in ["keep", "skip"] and ResourceLoader.exists(path):
		var res := ResourceLoader.load(path)
		if res != null:
			_use(res.get_class())

	var ext := path.get_extension()
	if ext not in ["gd", "tscn", "tres"]:
		return
	var text := FileAccess.get_file_as_string(path)
	if ext != "gd":
		var types := RegEx.create_from_string("(?:type=\"|Object\\()(\\w+)")
		for m in types.search_all(text):
			_use(m.get_string(1))
	var ident := RegEx.create_from_string("[A-Za-z_][A-Za-z0-9_]*")
	for m in ident.search_all(text):
		_words[m.get_string()] = true


func _index_members() -> void:
	for c in ClassDB.get_class_list():
		if not _is_runtime(c):
			continue
		var members := {}
		for m in ClassDB.class_get_method_list(c, true):
			_index(members, m.name, m.return)
		for p in ClassDB.class_get_property_list(c, true):
			_index(members, p.name, p)
		for s in ClassDB.class_get_signal_list(c, true):
			for a in s.args:
				_index(members, s.name, a)
		if not members.is_empty():
			_members[String(c)] = members


func _index(members: Dictionary, member: String, info: Dictionary) -> void:
	var names: Array[String] = [String(info.get("class_name", ""))]
	for part in String(info.get("hint_string", "")).split(",", false):
		names.append(part.get_slice(":", part.get_slice_count(":") - 1).strip_edges())
	for n in names:
		if _is_runtime(n):
			if not members.has(member):
				members[member] = []
			if not members[member].has(n):
				members[member].append(n)
