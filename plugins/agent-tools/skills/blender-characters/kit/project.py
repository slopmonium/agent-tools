"""What a project decides about its characters. The one file settings.py next to figure.py makes a
Project, and nothing else in the kit knows any project."""
import importlib
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Project:
    ## Where the project begins, seen from this folder.
    root: str = "../.."
    ## Folders for .blend files, which are the source, and for what the game loads.
    files: str = "art/figures"
    exports: str = "assets/figures"
    fps: int = 60
    ## Where figures look in exported files. "+Z" is what glTF says, "-Z" is ahead for Godot's nodes.
    front: str = "+Z"
    ## Other names for joints, such as output.joints.HUMANOID.
    joints: dict = field(default_factory=dict)
    ## How colours reach the game: a function that makes one of output.paints, called inside Blender.
    paint: object = None


@dataclass(frozen=True)
class Place:
    """Where a project is, seen from its tools."""
    ## The folder with figure.py.
    tools: Path

    @property
    def root(self):
        return (self.tools / self.project().root).resolve()

    def project(self):
        return self._module("settings").PROJECT

    def character(self, name):
        path = self.tools / "characters" / f"{name}.py"
        if not path.exists():
            raise FileNotFoundError(f"There is no {path}. Make one with: figure.py new {name}")
        return self._module(f"characters.{name}").CHARACTER

    def moves(self, name):
        """The key poses and loops of a character, nothing if it has no such file."""
        there = (self.tools / "characters" / f"{name}_moves.py").exists()
        return self._module(f"characters.{name}_moves").MOVES if there else {}

    def file(self, name):
        return self.root / self.project().files / f"{name}.blend"

    def exported(self, name):
        return self.root / self.project().exports / f"{name}.glb"

    def _module(self, name):
        if str(self.tools) not in sys.path:
            sys.path.insert(0, str(self.tools))
        return importlib.import_module(name)
