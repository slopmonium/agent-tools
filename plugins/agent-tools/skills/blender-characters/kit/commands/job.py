"""One call of figure.py, as commands inside Blender see it."""
import os
from dataclasses import dataclass, field
from pathlib import Path

import bpy

from kit.character import Character
from kit.project import Place, Project
from kit.rig import record

## Marks the lines meant for whoever called, among all that Blender says.
MARK = "\x1e"
## The move that a figure stands in, and that key poses start from.
READY = "ready"


class Stop(Exception):
    """Ends a command with a message instead of a trace."""


@dataclass
class Job:
    place: Place
    name: str
    options: dict
    project: Project = field(init=False)

    def __post_init__(self):
        self.project = self.place.project()

    def __getattr__(self, name):
        try:
            return self.__dict__["options"][name]
        except KeyError:
            raise AttributeError(name) from None

    @property
    def character(self) -> Character:
        return self.place.character(self.name)

    @property
    def rig(self):
        return record.rig()

    @property
    def model(self):
        return record.model(self.rig)

    def say(self, text):
        for line in str(text).splitlines():
            print(MARK + line, flush=True)

    def actions(self):
        """The moves that were asked for, or all."""
        titles = self.moves or sorted(action.name for action in bpy.data.actions)
        unknown = [title for title in titles if title not in bpy.data.actions]
        if unknown:
            raise Stop(f"{self.name} has no move {', '.join(unknown)}. There are {', '.join(sorted(action.name for action in bpy.data.actions))}")
        return [bpy.data.actions[title] for title in titles]

    def picture(self, ending):
        """Where a picture goes that was not given a place."""
        if self.to:
            return os.path.abspath(self.to)
        folder = Path(self.place.root, ".figure-previews")
        folder.mkdir(exist_ok=True)
        (folder / ".gitignore").write_text("*\n")
        return str(folder / f"{self.name}_{ending}")

    def save(self):
        path = self.place.file(self.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0 # no .blend1 beside it, the repository remembers
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
