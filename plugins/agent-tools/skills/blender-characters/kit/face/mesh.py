"""Turns a modelled face into a Blender mesh on the skeleton's head, with a shape key for each
expression. Those make every point dearer, so the face is a mesh of its own beside the body's."""
import bpy
import numpy as np

from kit.axes import to_blender
from kit.body import standard
from kit.body.model import FACE, NO_FACE
from kit.body.skin import HEAD
from kit.face.expression import EXPRESSIONS
from kit.face.whole import Face
from kit.parts.head import placed
from kit.shapes.form import Form

LAYER = "Color"


def build(title, look, body):
    """On a [body], as body/model.py builds the rest of it."""
    def place(points):
        moved = placed(Form().add(look.jaw.shaped(points), [], [])).points + np.array(standard.origins(body.bulk)["head"])
        return to_blender(body.reshape(moved, HEAD(moved), []))
    face = Face(look)
    calm = face.shaped()
    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(place(calm.points).tolist(), [], calm.faces)
    corners = np.concatenate([np.array(each) for each in calm.faces])
    layer = mesh.color_attributes.new(LAYER, "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", np.column_stack([calm.colors, np.ones(len(calm.colors))])[corners].ravel())
    mesh.color_attributes.active_color = layer
    # No drawn face may be laid on this one. Beside the picture there is room for how wide an ink
    # line is at each point, for games that draw one around figures: v is that less than NO_FACE.
    beside = np.column_stack([np.full(len(calm.ink), NO_FACE[0]), NO_FACE[1] - 1 + calm.ink])
    mesh.uv_layers.new(name=FACE).data.foreach_set("uv", beside[corners].ravel())
    mesh.materials.append(_material())
    mesh.polygons.foreach_set("use_smooth", [True] * len(calm.faces))
    if hasattr(mesh, "use_auto_smooth"): # needed before Blender 4.1
        mesh.use_auto_smooth = True
    mesh.normals_split_custom_set(to_blender(calm.normals)[corners].tolist())
    model = bpy.data.objects.new(title, mesh)
    bpy.context.scene.collection.objects.link(model)
    model.vertex_groups.new(name="head").add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    model.shape_key_add(name="Basis")
    for name, expression in EXPRESSIONS.items():
        key = model.shape_key_add(name=name, from_mix=False)
        key.data.foreach_set("co", place(face.shaped(expression).points).ravel())
        key.value = 0.0
    return model


def _material():
    """Shows the painted colours in Blender."""
    material = bpy.data.materials.new("face paint")
    material.use_nodes, material.use_backface_culling = True, True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    painted, linear = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeGamma")
    painted.layer_name, linear.inputs[1].default_value = LAYER, 2.2
    links.new(painted.outputs["Color"], linear.inputs[0])
    links.new(linear.outputs[0], surface.inputs["Base Color"])
    return material
