"""Gives moves to a character."""
import bpy

from kit.body.beast import Beast
from kit.body.body import Body
from kit.commands import beasts
from kit.commands.job import READY, Stop
from kit.moves import carry, fit, loops, neutral, poses, read, strapped
from kit.rig import record

FAR = 0.02 ## metres beyond its reach that a hand or foot may be asked to go without a word


def take(job):
    """From a file with neutral moves."""
    moves, made_for = neutral.load(job.source, job.project.fps)
    hand_over(job, moves, made_for, job.moves)


def borrow(job):
    """From another character's file."""
    path = job.place.file(job.source) if job.place.file(job.source).exists() else job.source
    own = str(job.place.file(job.name))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rig = job.rig
    fps, made_for = bpy.context.scene.render.fps, vars(record.body(rig))
    chosen = job.moves or [action.name for action in bpy.data.actions]
    missing = [title for title in chosen if title not in bpy.data.actions]
    if missing:
        raise Stop(f"{path} has no move {', '.join(missing)}")
    moves = {title: read.move(rig, bpy.data.actions[title]) for title in chosen}
    moves = {title: neutral.at_rate(neutral.checked(title, move), fps, job.project.fps) for title, move in moves.items()}
    bpy.ops.wm.open_mainfile(filepath=own)
    hand_over(job, moves, made_for)


def give(job):
    """Writes the moves of a character down for others."""
    moves = {action.name: read.move(job.rig, action) for action in job.actions()}
    body = {name: value for name, value in vars(record.body(job.rig)).items() if value != 1.0}
    neutral.save(job.target, moves, bpy.context.scene.render.fps, body)
    job.say(f"{job.target}: {', '.join(moves)}")


def pose(job):
    """From key poses and loops in the character's own script. A list is done one after another, such
    as a pose and then the breathing in it."""
    all_moves = job.place.moves(job.name)
    unknown = set(job.moves) - set(all_moves)
    if unknown or not all_moves:
        raise Stop(f"characters/{job.name}_moves.py has {', '.join(all_moves) or 'no moves'}")
    # The ready pose first, because the others start from it.
    titles = sorted(job.moves or all_moves, key=lambda title: title != READY)
    if isinstance(record.body(job.rig), Beast):
        beasts.pose(job, all_moves, titles)
        return
    for title in titles:
        steps = all_moves[title]
        for step in steps if isinstance(steps, (list, tuple)) else [steps]:
            _take_step(job, title, step)
            if record.strapped(job.rig):
                strapped.follow(job.rig, bpy.data.actions[title])
    _done(job, titles)


def _take_step(job, title, step):
    rig = job.rig
    if isinstance(step, poses.Keyed):
        if READY not in bpy.data.actions:
            raise Stop(f"Key poses start from the move {READY}, which {job.name} does not have yet. Take or borrow one first.")
        move, beyond = poses.drawn(step, read.pose(rig, READY), record.body(rig), record.weapon(rig), record.strapped(rig))
    elif title not in bpy.data.actions:
        raise Stop(f"{title} changes a move that is there, but {job.name} has none of that name")
    elif isinstance(step, poses.Altered):
        move, beyond = poses.altered(step, read.move(rig, bpy.data.actions[title]), record.body(rig), record.weapon(rig), record.strapped(rig))
    else:
        loops.swing(rig, bpy.data.actions[title], step)
        return
    _warn(job, title, beyond)
    # What key poses say is what is wanted. Untangle moves only what touches.
    carry.carry(rig, {title: move}, clear=False)


def _warn(job, title, beyond):
    for part, (distance, frame) in beyond.items():
        if distance > FAR:
            job.say(f"{title}: {part} is asked to go {distance * 100:.0f} cm beyond its reach in frame {frame}")


def hand_over(job, moves, made_for, titles=()):
    """Moves in the neutral format to the open character, whatever its proportions are."""
    chosen = titles or list(moves)
    missing = [title for title in chosen if title not in moves]
    if missing:
        raise Stop(f"There is no move {', '.join(missing)}. There are {', '.join(moves)}")
    old, new = Body(**made_for), record.body(job.rig)
    fitting = {title: fit.fit(moves[title], old, new) for title in chosen}
    _look_at_hands(job, fitting)
    carry.carry(job.rig, fitting, job.character.follow_ups)
    _done(job, chosen)


def _look_at_hands(job, moves):
    """Two hands always hold a weapon as far apart as it says."""
    apart, weapon = neutral.hands_apart(moves), record.weapon(job.rig)
    if apart and weapon and abs(apart - weapon.second) > 0.03:
        job.say(f"These moves hold the weapon with hands {apart:.2f} m apart, but in the script it says second={weapon.second}")


def _done(job, titles):
    job.rig.animation_data.action = bpy.data.actions.get(READY)
    for title in titles:
        action = bpy.data.actions[title]
        job.say(f"{title}: {int(action.frame_range[1])} frames, blows at {[marker.frame for marker in action.pose_markers]}")
