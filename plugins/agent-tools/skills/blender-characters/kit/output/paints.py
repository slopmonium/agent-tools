"""How colours and shade reach the game. A project chooses one of these, or writes its own: a class
with put_on(model) and put_on_face(face), which give a copy that is ready to be exported, and
clean_up(). A modelled face brings its colours as vertex colours."""
from contextlib import contextmanager

import bpy
import numpy as np

from kit.body.model import SECOND, SHADE

LAYER = "Color"


@contextmanager
def painted(paint, model, face=None, shell=None):
    """Copies of the body, and of the modelled face and the shell, if there are any."""
    copies = [paint.put_on(each) for each in (model, shell) if each] + ([paint.put_on_face(face)] if face else [])
    try:
        yield copies
    finally:
        for copy in copies:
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
        shade = _by_corner(mesh, SHADE)[:, None] ** 2.2 # vertex colours are linear
        _color(mesh, np.column_stack([shade * self._turned(mesh), np.ones(len(shade))]))
        for slot in range(len(mesh.materials)):
            mesh.materials[slot] = self._plain(mesh.materials[slot])
        return copy

    def put_on_face(self, face):
        copy = _copied(face)
        colors = _painted_face(copy.data)
        colors[:, :3] **= 2.2
        _color(copy.data, colors)
        copy.data.materials[0] = self._plain(copy.data.materials[0])
        return copy

    def clean_up(self):
        for plain, old, name in self._renamed:
            bpy.data.materials.remove(plain)
            old.name = name
        self._renamed.clear()

    def _turned(self, mesh):
        """What the first colour of a stuff has to be multiplied with to become the second."""
        stuff = _stuff_by_corner(mesh)
        first, last = (np.maximum(np.array([material.get(paint, material["paint"]) for material in mesh.materials]), 0.02) ** 2.2 for paint in ("paint", "second_paint"))
        return 1 + (last / first - 1)[stuff] * _by_corner(mesh, SECOND)[:, None]

    def _plain(self, old):
        """The exporter only understands a surface without anything clever before it."""
        known = next((plain for plain, before, _name in self._renamed if before == old), None)
        if known: # body and shell share it
            return known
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
    [kinds], as {stuff: alpha}. What shines in its own colour gets up to [shine] more alpha than its
    kind, except for the stuffs that are [tinted] by the shader. Colours are sRGB, as they were chosen. A drawn face needs a texture,
    so with this one the shader has to lay it over the skin itself, by the first UV map."""

    def __init__(self, kinds=None, other=0.0, shine=0.0, tinted=("glow",)):
        self.kinds, self.other, self.shine, self.tinted = kinds or {}, other, shine, tinted

    def put_on(self, model):
        copy = _copied(model)
        mesh = copy.data
        stuff, turned = _stuff_by_corner(mesh), _by_corner(mesh, SECOND)[:, None]
        first, last = (np.array([(*material.get(paint, material["paint"]), self._alpha(material, glow)) for material in mesh.materials])[stuff] for paint, glow in (("paint", "glow"), ("second_paint", "second_glow")))
        colors = first + (last - first) * turned
        colors[:, :3] = np.clip(colors[:, :3] * _by_corner(mesh, SHADE)[:, None], 0, 1)
        _color(mesh, self._stored(colors))
        mesh.polygons.foreach_set("material_index", np.zeros(len(mesh.polygons), int))
        while len(mesh.materials) > 1:
            mesh.materials.pop()
        mesh.materials[0] = bpy.data.materials.get("figure") or bpy.data.materials.new("figure")
        return copy

    def put_on_face(self, face):
        """After the body, whose material it shares. All of it is lit like skin."""
        copy = _copied(face)
        colors = _painted_face(copy.data)
        colors[:, 3] = self.kinds.get("skin", self.other)
        _color(copy.data, self._stored(colors))
        copy.data.materials[0] = bpy.data.materials["figure"]
        return copy

    def clean_up(self):
        bpy.data.materials.remove(bpy.data.materials["figure"])

    def _alpha(self, material, glow):
        return self.kinds.get(material.name, self.other) + (0.0 if material.name in self.tinted else self.shine * material.get(glow, 0.0))

    def _stored(self, colors):
        return colors


class Painted(OneMaterial):
    """For Blender's own pictures, which take vertex colours to be linear."""

    def _stored(self, colors):
        return colors ** (2.2, 2.2, 2.2, 1.0)


def _copied(model):
    copy = model.copy()
    copy.data = model.data.copy()
    bpy.context.scene.collection.objects.link(copy)
    return copy


def _by_corner(mesh, what):
    corners, values = np.zeros(len(mesh.loops), int), np.zeros(len(mesh.vertices))
    mesh.loops.foreach_get("vertex_index", corners)
    if what in mesh.attributes: # files from before there was a second colour have none
        mesh.attributes[what].data.foreach_get("value", values)
    return values[corners]


def _stuff_by_corner(mesh):
    """The place of its material in the mesh's list."""
    stuff, sizes = np.zeros(len(mesh.polygons), int), np.zeros(len(mesh.polygons), int)
    mesh.polygons.foreach_get("material_index", stuff)
    mesh.polygons.foreach_get("loop_total", sizes)
    return np.repeat(stuff, sizes)


def _painted_face(mesh):
    """RGBA by corner, taken off the mesh."""
    layer = mesh.color_attributes[LAYER]
    colors = np.zeros(len(mesh.loops) * 4)
    layer.data.foreach_get("color", colors)
    mesh.color_attributes.remove(layer)
    return colors.reshape(-1, 4)


def _color(mesh, colors):
    layer = mesh.color_attributes.new(LAYER, "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", colors.ravel())
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find(LAYER)
