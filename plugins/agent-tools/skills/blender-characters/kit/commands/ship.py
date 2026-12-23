"""Hands a character to the game."""
import bpy

from kit.output.export import export
from kit.output.paints import Materials


def ship(job):
    path = job.to or str(job.place.exported(job.name))
    project = job.project
    export(path, project.paint() if project.paint else Materials(), project.front, project.joints)
    job.say(f"{path}: {len(bpy.data.actions)} moves")
