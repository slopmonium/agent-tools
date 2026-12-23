"""Looks for mistakes in moves and mends them."""
import bpy
import numpy as np

from kit.commands.job import READY
from kit.moves import ends, roll, solids, touch, untangle

NEAR, TURNED = 0.08, 20.0 ## metres and degrees


def touches(job):
    figure = job.model
    for action in job.actions():
        job.say(f"{action.name}: {touch.told(touch.look(job.rig, figure, action))}")


def calm(job):
    """Weapon and fists take the short way when they roll."""
    for action in job.actions():
        told = [f"{np.abs(np.diff(angles)).sum():.0f} ({np.abs(np.diff(angles)).max(initial=0):.0f})" for angles in roll.calm(job.rig, action)]
        job.say("{}: the weapon rolled {} and now {}, the fist {} and now {} degrees (at most in a frame)".format(action.name, *told))


def apart(job):
    """Arms and weapon out of each other and the body. Takes minutes for a long move."""
    parts = solids.of(job.rig, job.model)
    for action in job.actions():
        untangle.Untangler(job.rig, parts, action).run(job.say)
        job.save() # so that nothing is lost if it is stopped


def settle(job):
    """The moves that go back to the ready pose end exactly there. Which ones do is guessed from
    how close they come, unless they are named."""
    ready = bpy.data.actions[READY]
    for action in job.actions():
        if action == ready or action.get("loop", False):
            continue
        metres, degrees = ends.gap(job.rig, action, ready)
        away = f"{action.name}: ended {metres * 100:.1f} cm and {degrees:.1f} degrees from {READY}"
        if not job.moves and (metres > NEAR or degrees > TURNED):
            job.say(f"{away}, so it was left alone")
        else:
            ends.settle(job.rig, action, ready, job.frames)
            job.say(f"{away}, and now ends there")
