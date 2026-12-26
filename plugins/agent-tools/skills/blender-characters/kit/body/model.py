"""Joins pieces into one Blender mesh: materials, painted shade, face coordinates, shading
directions and a vertex group for each joint."""
import bpy
import numpy as np

from kit.axes import to_blender
from kit.body.standard import CHIN, HEAD_SIZE
from kit.shapes.form import Form
from kit.shapes.shading import corner_normals, creases, leaning

## The side of the square on the face that the drawn face covers.
FACE_SIZE = 0.17
FACE = "face"
NO_FACE = (-1.0, 2.0)
SHADE = "shade"
SECOND = "second"
LIMBS = {"arm": ("arm", "fore", "roll", "hand", "fingers", "tips", "thumb", "pauldron", "swing", "shoulder"), "leg": ("leg", "shin", "foot", "toes")}


def build(title, pieces, body, flesh, sheets, palette, picture=None):
    """[pieces] are modelled on the standard body and take the shape of this one, with [flesh], a Build, on it. [picture] are the
    rows of colours of a drawn face, which then lies on the skin of pieces that are marked for it."""
    origins, hung = body.origins(), {sheet.title: sheet.parent for sheet in sheets}
    points, faces, stuff, shade, second, normals, groups, face_points, carried = [], [], [], [], [], [], {}, [], []
    for piece in pieces:
        form, first = piece.form, len(np.concatenate(points)) if points else 0
        on_standard = form.points + np.array(origins[piece.origin])
        weights = piece.follow(on_standard)
        placed = body.reshape(flesh.fill(on_standard, weights, body.bulk, hung), weights, sheets)
        shaped = form if body.is_standard and flesh.is_standard else Form().add(placed, form.faces, form.stuff, form.shade)
        points.append(placed)
        faces += [tuple(first + i for i in face) for face in form.faces]
        stuff += _with_face(form) if piece.face and picture is not None else form.stuff
        shade.append(form.shade)
        second.append(form.second)
        carried.append(_carriers(weights) if piece.whole else np.full(len(form.points), _carrier(weights)))
        normals.append(leaning(form, corner_normals(shaped, piece.finish, piece.normals), piece.rounded))
        face_points.append(form.points if piece.face else np.full((len(form.points), 3), np.nan))
        for joint, share in weights.items():
            groups.setdefault(joint, []).append((first, share))
    points, shade, normals, face_points = (np.concatenate(each) for each in (points, shade, normals, face_points))
    corners = np.concatenate([np.array(face) for face in faces])
    at_points = np.zeros_like(points)
    np.add.at(at_points, corners, normals)
    at_points /= np.maximum(np.linalg.norm(at_points, axis=1, keepdims=True), 1e-9)
    open_ = _open(points, at_points, faces, np.concatenate(carried))
    open_[~np.isnan(face_points[:, 0])] = 1.0 # a face stays clean
    shade = shade * (0.62 + 0.38 * np.clip(open_ * 1.15, 0, 1))

    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(to_blender(points).tolist(), [], faces)
    if picture is not None:
        palette = palette | {FACE: palette["skin"]}
    names = list(palette)
    for name in names:
        mesh.materials.append(_material(name, palette[name]))
    mesh.polygons.foreach_set("material_index", [names.index(name) for name in stuff])
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    painted = mesh.attributes.new(SHADE, "FLOAT", "POINT")
    painted.data.foreach_set("value", shade)
    turned = mesh.attributes.new(SECOND, "FLOAT", "POINT")
    turned.data.foreach_set("value", np.concatenate(second))
    _lay_face(mesh, face_points, corners)
    if picture is not None:
        _show_face(mesh.materials[names.index(FACE)], picture)
    if hasattr(mesh, "use_auto_smooth"): # needed before Blender 4.1
        mesh.use_auto_smooth = True
    mesh.normals_split_custom_set(to_blender(normals).tolist())
    mesh.validate(clean_customdata=False)
    model = bpy.data.objects.new(title, mesh)
    bpy.context.scene.collection.objects.link(model)
    for joint, parts in groups.items():
        group = model.vertex_groups.new(name=joint)
        for first, share in parts:
            for index in np.flatnonzero(share > 0.004):
                group.add([int(first + index)], float(share[index]), "REPLACE")
    return model


def _carrier(weights):
    """What a piece moves with: a limb, a sheet of cloth or hair, what is in a hand, or the trunk."""
    sheets = [name for name in weights if name[-1].isdigit()] # a mantle hangs from the arms, but swings
    if sheets:
        return sheets[0].partition("_")[0]
    joint = max(weights, key=lambda name: weights[name].sum())
    part, _, rest = joint.partition("_")
    if part == "item":
        return joint
    limb = next((limb for limb, parts in LIMBS.items() if part in parts), None)
    return f"{limb}_{rest}" if limb else "trunk"


def _carriers(weights):
    """The same for each point of a body."""
    joints = list(weights)
    names = np.array([_carrier({joint: np.ones(1)}) for joint in joints])
    return names[np.stack([weights[joint] for joint in joints]).argmax(0)]


def _open(points, normals, faces, carried):
    """Only what moves together darkens each other. An arm that hangs beside the hip while the
    figure is modelled would leave its shadow there for good."""
    result = np.ones(len(points))
    for carrier in np.unique(carried):
        own = np.flatnonzero(carried == carrier)
        number = np.full(len(points), -1)
        number[own] = np.arange(len(own))
        near = [tuple(int(number[i]) for i in face) for face in faces if (number[list(face)] >= 0).all()]
        result[own] = creases(points[own], normals[own], near)
    return result


def _with_face(form):
    """What faces are made of, with the drawn face where its square reaches."""
    x, y, z = ((form.points - CHIN) / HEAD_SIZE).T
    inside = (np.abs(x) < FACE_SIZE / 2) & (y > -0.01) & (y < FACE_SIZE) & (z < 0)
    return [FACE if stuff == "skin" and inside[list(face)].all() else stuff for face, stuff in zip(form.faces, form.stuff)]


def _lay_face(mesh, face_points, corners):
    """Seen from the front. Behind the ears it runs on past the edge."""
    layer = mesh.uv_layers.new(name=FACE)
    x, y, z = ((face_points - CHIN) / HEAD_SIZE).T
    across = np.where(z > 0, np.sign(x + 0.0001) * (1.08 - np.abs(x / FACE_SIZE)), x / FACE_SIZE)
    at = np.stack([0.5 + across, y / FACE_SIZE], axis=-1)
    at[np.isnan(face_points[:, 0])] = NO_FACE
    layer.data.foreach_set("uv", at[corners].ravel())


def _material(name, stuff):
    """Shown with its painted shade."""
    if name in bpy.data.materials: # the shell is made of the same as the body
        return bpy.data.materials[name]
    material = bpy.data.materials.new(name)
    linear, last = _linear(stuff.color), stuff.second or stuff
    material["paint"], material["glow"] = stuff.color, stuff.glow
    material["second_paint"], material["second_glow"] = last.color, last.glow
    material.diffuse_color = (*linear, 1)
    material.metallic, material.roughness = stuff.metal, stuff.rough
    material.use_backface_culling = True
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    surface.inputs["Roughness"].default_value = stuff.rough
    surface.inputs["Metallic"].default_value = stuff.metal
    painted = nodes.new("ShaderNodeAttribute")
    painted.attribute_name = SHADE
    mix = nodes.new("ShaderNodeVectorMath")
    mix.operation = "SCALE"
    mix.inputs[0].default_value = linear
    if stuff.second:
        links.new(_turning(nodes, links, linear, _linear(last.color)), mix.inputs[0])
    linear_shade = nodes.new("ShaderNodeMath")
    linear_shade.operation, linear_shade.inputs[1].default_value = "POWER", 2.2
    links.new(painted.outputs["Fac"], linear_shade.inputs[0])
    links.new(linear_shade.outputs[0], mix.inputs["Scale"])
    links.new(mix.outputs[0], surface.inputs["Base Color"])
    if stuff.glow:
        surface.inputs["Emission Color"].default_value = (*linear, 1)
        surface.inputs["Emission Strength"].default_value = stuff.glow
    return material


def _linear(color):
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color)


def _turning(nodes, links, first, last):
    """The colour between two, by how far each point has turned."""
    turned, between = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeMix")
    turned.attribute_name, between.data_type = SECOND, "RGBA"
    colors = [socket for socket in between.inputs if socket.type == "RGBA"]
    colors[0].default_value, colors[1].default_value = (*first, 1), (*last, 1)
    links.new(turned.outputs["Fac"], between.inputs[0])
    return next(socket for socket in between.outputs if socket.type == "RGBA")


def _show_face(material, picture):
    """The picture replaces the plain colour, and the shade still darkens it."""
    rows = np.ones((*picture.shape[:2], 4), np.float32)
    rows[..., :3] = picture[::-1]
    image = bpy.data.images.new(FACE, picture.shape[1], picture.shape[0])
    image.pixels.foreach_set(rows.ravel())
    image.pack()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shown = nodes.new("ShaderNodeTexImage")
    shown.image, shown.extension = image, "EXTEND"
    links.new(shown.outputs["Color"], next(node for node in nodes if node.type == "VECT_MATH").inputs[0])
    nodes.active = shown
