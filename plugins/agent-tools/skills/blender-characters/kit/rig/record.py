"""What a Blender file knows about its character: proportions, hands, weapon and
companion. Tools that open a file
read it from there and need no script."""
import json
from dataclasses import asdict

import bpy

from kit.body.beast import Beast
from kit.body.body import Body
from kit.body.companion import Companion
from kit.body.weapon import Weapon

KEY = "figure"
SHELL = "shell" ## what marks the mesh of what breaks off, which a game finds among its extras too
BODIES = {"person": Body, "beast": Beast}


def write(rig, body, weapon, companion=None, open_hands=False, strapped=False):
    rig[KEY] = json.dumps({"kind": next(kind for kind, each in BODIES.items() if isinstance(body, each)), "body": asdict(body), "weapon": weapon and asdict(weapon), "companion": companion and asdict(companion), "open_hands": open_hands, "strapped": strapped})


def body(rig):
    known = json.loads(rig[KEY])
    return BODIES[known.get("kind", "person")](**known["body"])


def weapon(rig):
    """None for empty hands."""
    known = json.loads(rig[KEY])["weapon"]
    return known and Weapon(**known)


def companion(rig):
    """None for most."""
    known = json.loads(rig[KEY]).get("companion")
    return known and Companion(**known)


def open_hands(rig, side):
    """Whether the hand on this side is modelled open."""
    known = json.loads(rig[KEY]).get("open_hands", False)
    return known if isinstance(known, bool) else side in known


def strapped(rig):
    """Whether what the left hand holds is strapped to its forearm."""
    return json.loads(rig[KEY]).get("strapped", False)


def rig():
    """The one skeleton in the open file."""
    return next(thing for thing in bpy.data.objects if thing.type == "ARMATURE")


def model(rig):
    return next(thing for thing in rig.children if thing.type == "MESH" and not thing.data.shape_keys and SHELL not in thing)


def shell(rig):
    """What breaks off, or None. See Character.shell."""
    return next((thing for thing in rig.children if SHELL in thing), None)


def face(rig):
    """The modelled face, or None. It is the one mesh with expressions."""
    return next((thing for thing in rig.children if thing.type == "MESH" and thing.data.shape_keys), None)
