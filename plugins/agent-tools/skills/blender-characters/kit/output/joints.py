"""Names of joints that other programs know. Joints that are not listed keep their own names."""


def _both(names):
    return {f"{ours}_{side}": f"{word}{theirs}" for ours, theirs in names.items() for side, word in (("l", "Left"), ("r", "Right"))}


## Godot's SkeletonProfileHumanoid, which its importer retargets to. Unity's Humanoid finds them too.
HUMANOID = {"hips": "Hips", "waist": "Spine", "torso": "Chest", "neck": "Neck", "head": "Head"} | _both(
    {"shoulder": "Shoulder", "arm": "UpperArm", "fore": "LowerArm", "hand": "Hand", "leg": "UpperLeg", "shin": "LowerLeg", "foot": "Foot", "toes": "Toes"})
## Mixamo's, which many tools for retargeting know.
MIXAMO = {"hips": "mixamorig:Hips", "waist": "mixamorig:Spine", "torso": "mixamorig:Spine2", "neck": "mixamorig:Neck", "head": "mixamorig:Head"} | {
    ours: f"mixamorig:{theirs}" for ours, theirs in _both({"shoulder": "Shoulder", "arm": "Arm", "fore": "ForeArm", "hand": "Hand", "leg": "UpLeg", "shin": "Leg", "foot": "Foot", "toes": "ToeBase"}).items()}


def checked(names):
    """Two joints with one name would become one in some engines."""
    twice = {name for name in names.values() if list(names.values()).count(name) > 1}
    if twice:
        raise ValueError(f"Several joints are to be called {', '.join(sorted(twice))}")
    return names
