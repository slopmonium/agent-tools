"""What a Blender file knows about its character: proportions and weapon. Tools that open a file
read it from there and need no script."""
import json
from dataclasses import asdict

import bpy

from kit.body.body import Body
from kit.body.weapon import Weapon

KEY = "figure"


def write(rig, body, weapon):
    rig[KEY] = json.dumps({"body": asdict(body), "weapon": weapon and asdict(weapon)})


def body(rig):
    return Body(**json.loads(rig[KEY])["body"])


def weapon(rig):
    """None for empty hands."""
    known = json.loads(rig[KEY])["weapon"]
    return known and Weapon(**known)


def rig():
    """The one skeleton in the open file."""
    return next(thing for thing in bpy.data.objects if thing.type == "ARMATURE")


def model(rig):
    return next(thing for thing in rig.children if thing.type == "MESH")
