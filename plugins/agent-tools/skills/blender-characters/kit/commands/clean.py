"""Looks for mistakes in moves and mends them."""
import bpy
import numpy as np

from kit.body.beast import Beast
from kit.commands import beasts
from kit.commands.job import READY, Stop
from kit.moves import ends, fidgets, ground, reach, roll, solids, spans, steady, strapped, strides, touch, untangle, wobble
from kit.rig import record

NEAR, TURNED = 0.08, 20.0 ## metres and degrees


def touches(job):
    figure = job.model
    for action in job.actions():
        job.say(f"{action.name}: {touch.told(touch.look(job.rig, figure, action))}")


def restless(job):
    """What moves although it should not: joints that fidget or take the long way around, walks with legs that snap, arms
    that fold twice or a head that wobbles, and a planted weapon off the ground."""
    if isinstance(record.body(job.rig), Beast):
        beasts.restless(job)
        return
    for action in job.actions():
        told = [f"{joint} jolts by up to {max(frames.values()) * 1000:.0f} mm in {spans.told(frames)}" for joint, frames in fidgets.look(job.rig, action).items()]
        told += [f"elbow_{side} goes all the way around the arm in {first}-{last}" for side, (first, last) in steady.circling(job.rig, action).items()]
        if "stride" in action:
            told += strides.told(strides.look(job.rig, action)) + wobble.told(wobble.look(job.rig, action))
        told = told or ["joints are calm"]
        gap = ground.gap(job.rig, job.model, action)
        if gap:
            metres, frame = gap
            told.append(f"the planted weapon is at most {abs(metres) * 100:.1f} cm {'above' if metres > 0 else 'below'} the ground, in {frame}")
        job.say(f"{action.name}: {'; '.join(told)}")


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


def within_reach(job):
    """Hands slow down before an arm is straight, instead of pulling at it."""
    for action in job.actions():
        told = [f"{side} {before * 100:.0f} and now {after * 100:.0f}" for side, (before, after) in reach.ease(job.rig, action).items()]
        job.say(f"{action.name}: hands went beyond their reach by cm, {', '.join(told)}")


def even(job):
    """Elbows swing evenly. A jolt is how much an elbow's way changes from one frame to the next."""
    for action in job.actions():
        told = [f"{side} {before * 1000:.0f} and now {after * 1000:.0f}" for side, (before, after) in steady.calm(job.rig, action).items()]
        job.say(f"{action.name}: the worst jolt of an elbow in mm, {', '.join(told)}")


def strap(job):
    """A shield lies along the forearm again after that has moved."""
    if not record.strapped(job.rig):
        raise Stop(f"{job.name} has nothing strapped to an arm")
    for action in job.actions():
        job.say(f"{action.name}: the shield was up to {strapped.follow(job.rig, action):.0f} degrees away from the forearm")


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
