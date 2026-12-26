"""Builds a character from its script."""
import bpy

from kit.body import model
from kit.commands.job import READY, Stop
from kit.commands.moves import hand_over
from kit.face import mesh as face
from kit.moves import neutral
from kit.parts import gaze
from kit.body.beast import Beast
from kit.rig import armature, controls, paws, record

def start(job):
    """A new file, with moves given by others if there are any."""
    if job.place.file(job.name).exists():
        raise Stop(f"{job.place.file(job.name)} exists and is the source from now on. Delete it first if you really want to start over, or use remodel to keep its moves.")
    character = job.character
    rig = _build(job)
    if job.moves_from:
        hand_over(job, *neutral.load(job.moves_from, job.project.fps))
    _open_with(rig, job.project.fps)
    job.save()
    job.say(f"{job.place.file(job.name)}: {len(job.model.data.polygons)} faces, {len(rig.data.bones)} bones, moves {', '.join(sorted(bpy.data.actions.keys())) or 'none'}")


def remodel(job):
    """The model and skeleton again, while the moves of the file stay as they are."""
    path = job.place.file(job.name)
    if not path.exists():
        raise Stop(f"There is no {path} yet. Use start.")
    rig = _build(job)
    with bpy.data.libraries.load(str(path)) as (there, here):
        here.actions = there.actions
    for action in here.actions:
        action.use_fake_user = True
    for library in list(bpy.data.libraries):
        bpy.data.libraries.remove(library)
    rig.animation_data_create()
    _open_with(rig, job.project.fps)
    job.save()
    job.say(f"{path}: {len(job.model.data.polygons)} faces, {len(rig.data.bones)} bones, {len(bpy.data.actions)} moves kept")


def _build(job):
    character = job.character
    bpy.ops.wm.read_factory_settings(use_empty=True)
    picture = character.face and gaze.draw(character.face, character.palette["skin"].color, job.face_size)
    figure = model.build(job.name.capitalize(), character.pieces(), character.body, character.build, character.sheets, character.palette, picture)
    joints = character.body.skeleton(character.sheets)
    if character.companion:
        joints |= character.companion.joints(joints)
    rig = armature.build("Rig", joints, figure)
    if character.shell:
        shell = model.build(f"{figure.name}_shell", character.shell(), character.body, character.build, character.sheets, character.palette)
        shell[record.SHELL] = True
        armature.hang(shell, rig)
    if character.modelled_face:
        armature.hang(face.build(f"{figure.name}_face", character.modelled_face, character.body), rig)
    record.write(rig, character.body, character.weapon, character.companion, character.open_hands, character.strapped)
    if isinstance(character.body, Beast):
        paws.add(rig, character.body)
    else:
        controls.add(rig, character.body, character.weapon.second if character.weapon else 0.0, character.companion)
    rig.show_in_front = True
    return rig


def _open_with(rig, fps):
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = fps, 1.0
    ready = bpy.data.actions.get(READY)
    if rig.animation_data:
        rig.animation_data.action = ready
    scene.frame_start, scene.frame_end = 0, int(ready.frame_range[1]) if ready and ready.frame_range[1] > 0 else fps
