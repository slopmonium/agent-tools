"""Pictures to judge a figure by."""
import bpy
from PIL import Image

from kit.commands.job import Stop
from kit.output import bends, camera, preview, stance
from kit.reference import compare as comparing
from kit.reference import drawing
from kit.rig import record


def look(job):
    move = job.move or ("ready" if "ready" in bpy.data.actions else None)
    job.say(preview.look(job.picture("look.png"), tuple(job.views), move, job.size, not job.bare))


def bent(job):
    job.say(bends.show(job.picture("bends.png"), job.size))


def sheet(job):
    job.say(preview.moves(job.picture("moves.png"), [action.name for action in job.actions()], job.count, tuple(job.views), job.size, not job.bare))


def film(job):
    job.say(preview.film(job.picture("moves.gif"), [action.name for action in job.actions()], tuple(job.views), job.size, pace=job.pace, shell=not job.bare))


def faces(job):
    if not record.face(job.rig):
        raise Stop(f"{job.name} has no modelled face.")
    job.say(preview.faces(job.picture("faces.png"), tuple(job.views), job.size))


def compare(job):
    """With a reference picture, standing as it was modelled."""
    tall = stance.height(job.rig)
    eye = camera.Camera(1200, 1200, tall * 1.4, tall * 0.55, outline=False)
    stance.stand(job.rig, job.arms, job.legs, job.weapon)
    picture, agreement, differences = comparing.compare(drawing.load(job.drawing, job.box), eye.take(job.view))
    path = job.picture(f"compare_{job.view}.png")
    Image.fromarray(picture).save(path)
    job.say(f"{path}\n{comparing.said(agreement, differences)}")
