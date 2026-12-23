"""How colours and shade reach the game. A project chooses one of these, or writes its own: a class
with put_on(model), which gives a copy of the model that is ready to be exported, and clean_up()."""
from contextlib import contextmanager

import bpy
import numpy as np

from kit.body.model import SHADE

LAYER = "Color"


@contextmanager
def painted(paint, model):
    copy = paint.put_on(model)
    try:
        yield copy
    finally:
        mesh = copy.data
        bpy.data.objects.remove(copy)
        bpy.data.meshes.remove(mesh)
        paint.clean_up()


class Materials:
    """A material for each stuff, which any engine can show, and the shade as vertex colours, which
    glTF multiplies with it."""

    def __init__(self):
        self._renamed = []

    def put_on(self, model):
        copy = _copied(model)
        mesh = copy.data
        shade = _by_corner(mesh) ** 2.2 # vertex colours are linear
        _color(mesh, np.column_stack([shade, shade, shade, np.ones(len(shade))]))
        for slot in range(len(mesh.materials)):
            mesh.materials[slot] = self._plain(mesh.materials[slot])
        return copy

    def clean_up(self):
        for plain, old, name in self._renamed:
            bpy.data.materials.remove(plain)
            old.name = name
        self._renamed.clear()

    def _plain(self, old):
        """The exporter only understands a surface without anything clever before it."""
        name = old.name
        old.name = f"{name} in Blender"
        plain = bpy.data.materials.new(name)
        self._renamed.append((plain, old, name))
        plain.use_nodes, plain.use_backface_culling = True, old.use_backface_culling
        surface, before = (next(node for node in each.node_tree.nodes if node.type == "BSDF_PRINCIPLED") for each in (plain, old))
        surface.inputs["Base Color"].default_value = old.diffuse_color
        for value in ("Roughness", "Metallic", "Emission Color", "Emission Strength"):
            surface.inputs[value].default_value = before.inputs[value].default_value
        picture = next((node for node in old.node_tree.nodes if node.type == "TEX_IMAGE"), None)
        if picture:
            shown = plain.node_tree.nodes.new("ShaderNodeTexImage")
            shown.image, shown.extension = picture.image, picture.extension
            plain.node_tree.links.new(shown.outputs["Color"], surface.inputs["Base Color"])
        return plain


class OneMaterial:
    """The whole figure in one draw call: colour times shade as vertex colours, for a shader that
    takes the colour from there. The alpha says what a surface is made of, if the shader knows
    [kinds], as {stuff: alpha}. Colours are sRGB, as they were chosen. A drawn face needs a texture,
    so with this one the shader has to lay it over the skin itself, by the first UV map."""

    def __init__(self, kinds=None, other=0.0):
        self.kinds, self.other = kinds or {}, other

    def put_on(self, model):
        copy = _copied(model)
        mesh = copy.data
        paints = np.array([(*material["paint"], self.kinds.get(material.name, self.other)) for material in mesh.materials])
        stuff, sizes = np.zeros(len(mesh.polygons), int), np.zeros(len(mesh.polygons), int)
        mesh.polygons.foreach_get("material_index", stuff)
        mesh.polygons.foreach_get("loop_total", sizes)
        colors = paints[np.repeat(stuff, sizes)]
        colors[:, :3] = np.clip(colors[:, :3] * _by_corner(mesh)[:, None], 0, 1)
        _color(mesh, colors)
        mesh.polygons.foreach_set("material_index", np.zeros(len(mesh.polygons), int))
        while len(mesh.materials) > 1:
            mesh.materials.pop()
        mesh.materials[0] = bpy.data.materials.get("figure") or bpy.data.materials.new("figure")
        return copy

    def clean_up(self):
        bpy.data.materials.remove(bpy.data.materials["figure"])


def _copied(model):
    copy = model.copy()
    copy.data = model.data.copy()
    bpy.context.scene.collection.objects.link(copy)
    return copy


def _by_corner(mesh):
    corners, shade = np.zeros(len(mesh.loops), int), np.zeros(len(mesh.vertices))
    mesh.loops.foreach_get("vertex_index", corners)
    mesh.attributes[SHADE].data.foreach_get("value", shade)
    return shade[corners]


def _color(mesh, colors):
    layer = mesh.color_attributes.new(LAYER, "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", colors.ravel())
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find(LAYER)
