"""Moves of what walks on four legs."""
import bpy

from kit.commands.job import READY, Stop
from kit.moves import acts, fidgets, footing, loops, prowling, spans
from kit.moves.poses import Keyed
from kit.moves.sheet import Sheet
from kit.rig import record


def pose(job, moves, titles):
    """From key poses. Each move is a Keyed, maybe followed by loops as from loops.py."""
    rig, beast = job.rig, record.body(job.rig)
    rig.animation_data_create()
    for title in titles:
        for step in moves[title] if isinstance(moves[title], (list, tuple)) else [moves[title]]:
            if isinstance(step, Keyed):
                at = prowling.drawn(step, beast, _ready(rig, beast, title))
                acts.written(title, prowling.channels(rig, beast, at), step.last, prowling.about(step))
            else:
                loops.swing(rig, bpy.data.actions[title], step)
        action = bpy.data.actions[title]
        job.say(f"{title}: {int(action.frame_range[1])} frames, blows at {[marker.frame for marker in action.pose_markers]}, {footing.told(footing.look(rig, job.model, action))}")
    rig.animation_data.action = bpy.data.actions[READY]


def restless(job):
    for action in job.actions():
        jolts = [f"{joint} jolts by up to {max(frames.values()) * 1000:.0f} mm in {spans.told(frames)}" for joint, frames in fidgets.look(job.rig, action).items()]
        job.say(f"{action.name}: {'; '.join([*jolts, footing.told(footing.look(job.rig, job.model, action))])}")


def _ready(rig, beast, title):
    if title == READY:
        return prowling.at_ease(beast)
    if READY not in bpy.data.actions:
        raise Stop(f"Key poses start from the move {READY}. Make that one first.")
    return prowling.described(rig, beast, Sheet(rig, bpy.data.actions[READY]))
