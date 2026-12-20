extends Node
## Exits 0 when the running template has every class named in the list file
## (the first argument after --), else prints the missing ones and exits 1.


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not FileAccess.file_exists(args[0]):
		printerr("usage: <template with check.pck> --headless -- <absolute path of pinned-classes.txt>")
		get_tree().quit(2)
		return
	var missing := PackedStringArray()
	var count := 0
	for line in FileAccess.get_file_as_string(args[0]).split("\n"):
		var name := line.get_slice("#", 0).strip_edges()
		if name == "":
			continue
		count += 1
		if not ClassDB.class_exists(name):
			missing.append(name)
	if missing.is_empty():
		print("All %d pinned classes are in the template." % count)
		get_tree().quit(0)
	else:
		printerr("Pinned classes missing from the template: %s" % ", ".join(missing))
		get_tree().quit(1)
