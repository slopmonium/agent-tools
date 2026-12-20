import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

from engine_api import ClassInfo, EngineAPI  # noqa: E402


def fake_api():
    """A tiny engine: enough classes, members and guards to exercise every rule."""
    def c(name, parent="", module="", members=()):
        return ClassInfo(name, parent, module, set(members))

    classes = [
        c("Object"), c("Node", "Object", members=["add_child", "set_physics_process", "play"]),
        c("CanvasItem", "Node"), c("Node2D", "CanvasItem", members=["position"]),
        c("Node3D", "Node", members=["position"]),
        c("CollisionObject2D", "Node2D"), c("Area2D", "CollisionObject2D", members=["body_entered"]),
        c("PhysicsBody2D", "CollisionObject2D"), c("CharacterBody2D", "PhysicsBody2D", members=["move_and_slide", "velocity"]),
        c("CollisionObject3D", "Node3D"), c("Area3D", "CollisionObject3D", members=["body_entered"]),
        c("PhysicsBody3D", "CollisionObject3D"), c("CharacterBody3D", "PhysicsBody3D", members=["move_and_slide", "velocity"]),
        c("RigidBody2D", "PhysicsBody2D"),
        c("Resource", "Object"), c("PhysicsMaterial", "Resource", members=["bounce"]),
        c("Control", "CanvasItem", members=["text"]), c("Label", "Control", members=["text"]),
        c("PopupMenu", "Control", members=["add_item"]), c("CharFXTransform", "Object", members=["range"]),
        c("AnimationPlayer", "Node", members=["play"]),
        c("AudioStream", "Resource"), c("AudioStreamPlayer", "Node", members=["play", "stream"]),
        c("AudioStreamOggVorbis", "AudioStream", "vorbis"), c("AudioStreamWAV", "AudioStream"),
        c("RegEx", "Object", "regex", ["search"]),
        c("InputEvent", "Resource"), c("InputEventJoypadButton", "InputEvent"),
        c("Input", "Object", members=["get_joy_name", "is_action_pressed"]),
        c("JavaScriptBridge", "Object", members=["eval"]), c("ClassDB", "Object", members=["instantiate"]),
        c("TileMapLayer", "Node2D", members=["get_cell_tile_data"]), c("TileData", "Object", members=["get_collision_polygons_count"]),
        c("Camera3D", "Node3D"), c("TileMap", "Node2D"),
        c("@GDScript", "", "gdscript", ["range", "print"]),
        c("Script", "Resource"), c("GDScript", "Script", "gdscript", ["new"]), c("CSharpScript", "Script", "mono", ["new"]),
    ]
    guards = {
        "Area2D": [frozenset(["disable_physics_2d"])], "CollisionObject2D": [frozenset(["disable_physics_2d"])],
        "PhysicsBody2D": [frozenset(["disable_physics_2d"])], "CharacterBody2D": [frozenset(["disable_physics_2d"])],
        "RigidBody2D": [frozenset(["disable_physics_2d"])],
        "Area3D": [frozenset(["disable_physics_3d"]), frozenset(["disable_3d"])],
        "CollisionObject3D": [frozenset(["disable_physics_3d"]), frozenset(["disable_3d"])],
        "PhysicsBody3D": [frozenset(["disable_physics_3d"]), frozenset(["disable_3d"])],
        "CharacterBody3D": [frozenset(["disable_physics_3d"]), frozenset(["disable_3d"])],
        "Camera3D": [frozenset(["disable_3d"])], "Node3D": [frozenset(["disable_3d"])],
        "PhysicsMaterial": [frozenset(["disable_physics_2d", "disable_physics_3d"])],
        "PopupMenu": [frozenset(["disable_advanced_gui"])], "CharFXTransform": [frozenset(["disable_advanced_gui"])],
        "TileMap": [frozenset(["deprecated"])],
        "XRNode3D": [frozenset(["disable_xr"])], "NavigationAgent2D": [frozenset(["disable_navigation_2d"])],
        "NavigationAgent3D": [frozenset(["disable_navigation_3d"])],
    }
    return EngineAPI({x.name: x for x in classes}, guards, {"godot_physics_2d", "godot_physics_3d", "webp"})


def make_project(files):
    """Write {relative path: text} into a temp project; returns its path."""
    root = tempfile.mkdtemp(prefix="gdtest-")
    files = {"project.godot": "config_version=5\n", **files}
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return root
