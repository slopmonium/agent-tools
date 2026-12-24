"""Which bones make up which part of a figure, for tools that ask what touches what."""
from kit.rig.armature import LOOSE

ITEM, LEFT_ITEM = "item_r", "item_l"
TRUNK = ("torso", "waist", "hips", "neck", "head")
JOINED = {"fingers": "hand", "tips": "hand", "thumb": "hand", "roll": "fore", "shoulder": "pauldron", "swing": "arm"} ## what is carried by another bone counts to it


def hangs(rig, bone):
    """Whether a bone belongs to cloth or hair, which swing by themselves in a game."""
    return bone in rig.data.collections[LOOSE].bones


def owners(model):
    """The bone that holds each vertex most."""
    names = [group.name for group in model.vertex_groups]
    return [names[max(vertex.groups, key=lambda each: each.weight).group] for vertex in model.data.vertices]
