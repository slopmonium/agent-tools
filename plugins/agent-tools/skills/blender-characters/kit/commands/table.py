"""What figure.py can do and what each command can be told. This runs outside of Blender."""
import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Command:
    name: str
    help: str
    ## Module and function in kit.commands.
    does: str
    ## Whether it needs the character's file open, changes that, and takes pictures.
    opens: bool = True
    saves: bool = False
    draws: bool = False
    ## Whether it knows only bodies that walk on two legs.
    upright: bool = False


COMMANDS = [
    Command("new", "write a script to begin a character from", "script.new", opens=False),
    Command("start", "build the .blend of a new character from its script", "body.start", opens=False),
    Command("remodel", "build model and skeleton again from the script, keeping the moves", "body.remodel", opens=False),
    Command("take", "give it moves from a file of neutral moves", "moves.take", saves=True, upright=True),
    Command("borrow", "give it moves of another character", "moves.borrow", saves=True, upright=True),
    Command("pose", "make the moves described in its characters/<name>_moves.py", "moves.pose", saves=True),
    Command("give", "write its moves down as neutral moves", "moves.give", upright=True),
    Command("roll", "stop weapon and fists from spinning, and land blows on the edge", "clean.calm", saves=True, upright=True),
    Command("untangle", "move arms and weapon apart where they go through things. Takes minutes for each move", "clean.apart", saves=True, upright=True),
    Command("reach", "keep arms from snapping straight where a hand should go further than it can", "clean.within_reach", saves=True, upright=True),
    Command("steady", "stop elbows from fidgeting, after untangle", "clean.even", saves=True, upright=True),
    Command("strap", "lay a shield along the forearm it is strapped to, after everything that moves the arm", "clean.strap", saves=True, upright=True),
    Command("settle", "let moves end exactly in the ready pose", "clean.settle", saves=True, upright=True),
    Command("touch", "tell which parts go through each other", "clean.touches", upright=True),
    Command("still", "tell which elbows and knees fidget, and how far planted weapons are off the ground", "clean.restless"),
    Command("look", "a picture of the figure from several sides", "show.look", draws=True),
    Command("bends", "a picture of shoulder, elbow, hip and knee bent as far as they go", "show.bent", draws=True, upright=True),
    Command("sheet", "a picture with frames of moves", "show.sheet", draws=True),
    Command("faces", "a picture of a modelled face with each of its expressions", "show.faces", draws=True),
    Command("film", "a GIF of moves", "show.film", draws=True),
    Command("measure", "put a ruler over a reference picture and read its widths and colours", "script.measure", opens=False),
    Command("compare", "lay the model over a reference picture", "show.compare", draws=True, upright=True),
    Command("export", "write the .glb for the game", "ship.ship"),
]


def parser():
    result = argparse.ArgumentParser(prog="figure.py", description="Makes and changes characters in Blender files.")
    each = result.add_subparsers(dest="command", required=True, metavar="command")
    parts = {command.name: each.add_parser(command.name, help=command.help, description=command.help) for command in COMMANDS}
    for name, part in parts.items():
        if name == "measure":
            part.add_argument("drawing")
        else:
            part.add_argument("name", help="of the character, as its script is called")
    for name in ("take", "borrow", "pose", "reach", "roll", "untangle", "steady", "strap", "settle", "touch", "still", "sheet", "film"):
        if name == "take":
            parts[name].add_argument("source", help="the .json")
        if name == "borrow":
            parts[name].add_argument("source", help="the other character, or a .blend")
        parts[name].add_argument("moves", nargs="*", help="all if none are named")
    parts["give"].add_argument("target", help="the .json")
    parts["give"].add_argument("moves", nargs="*", help="all if none are named")
    parts["new"].add_argument("--like", default="example", help="the template to begin with")
    parts["start"].add_argument("--moves", dest="moves_from", metavar="FILE", help="neutral moves to begin with")
    for name in ("start", "remodel"):
        parts[name].add_argument("--face-size", type=int, default=512, help="pixels of the drawn face, if it has one")
    parts["settle"].add_argument("--frames", type=int, default=12, help="how long before the end it may begin to")
    for name in ("look", "bends", "sheet", "faces", "film", "compare", "export", "measure"):
        parts[name].add_argument("--to", metavar="FILE", help="where to write it")
    for name, views, size in (("look", ["front", "half", "left", "back"], 420), ("sheet", ["half", "backhalf"], 260), ("film", ["half", "backhalf"], 420), ("faces", ["front", "half", "left"], 420)):
        parts[name].add_argument("--views", nargs="+", default=views, help="front, half, left, backhalf, back, righthalf, right or degrees", type=_view)
        parts[name].add_argument("--size", type=int, default=size, help="pixels of one picture")
    parts["bends"].add_argument("--size", type=int, default=300, help="pixels of one picture")
    parts["look"].add_argument("--move", help="stand as in the first frame of this")
    for name in ("look", "sheet", "film", "touch"):
        parts[name].add_argument("--bare", action="store_true", help="without what breaks off in a fight, see Character.shell")
    parts["sheet"].add_argument("--count", type=int, default=8, help="frames of each move")
    parts["film"].add_argument("--pace", type=float, default=1.0, help="0.5 for half speed")
    parts["compare"].add_argument("drawing")
    parts["compare"].add_argument("--view", default="front", type=_view)
    parts["compare"].add_argument("--arms", type=float, default=0.0, help="degrees the drawing's arms are away from the body")
    parts["compare"].add_argument("--legs", type=float, default=0.0, help="the same for its legs")
    parts["compare"].add_argument("--weapon", action="store_true", help="the drawing shows the weapon too")
    for name in ("compare", "measure"):
        parts[name].add_argument("--box", nargs=4, type=float, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"), help="the part of the picture to use, as shares from 0 to 1")
    return result


def find(name):
    return next(command for command in COMMANDS if command.name == name)


def _view(text):
    try:
        return float(text)
    except ValueError:
        return text
