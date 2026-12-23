#!/usr/bin/env python3
"""Puts the character tools into a project:

    python3 scaffold.py <project folder> [--at tools/figures] [--profile element-combat-system] [--godot src/figures] [--update]

What belongs to the project (settings.py, characters/ and .blend files) is never touched once it
is there. --update brings kit/, figure.py and the templates to this version. --godot also writes
scripts and shaders that show figures in a Godot game, which belong to the project from then on."""
import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
OURS = ("figure.py", "templates", "moves") ## from template/, replaced by an update
THEIRS = ("settings.py",) ## written once


def main():
    parser = argparse.ArgumentParser(description=__doc__.split(":")[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--at", default="tools/figures", help="folder in the project")
    parser.add_argument("--profile", choices=sorted(path.name for path in (SKILL / "profiles").iterdir()), help="settings made for a certain project")
    parser.add_argument("--godot", metavar="FOLDER", help="folder in the project for the Godot scripts and shaders")
    parser.add_argument("--update", action="store_true", help="replace the tools of an earlier version")
    options = parser.parse_args()
    if not options.project.is_dir():
        sys.exit(f"There is no folder {options.project}")
    target = options.project / options.at
    if (target / "kit").exists() and not options.update:
        sys.exit(f"{target} has the tools already. Use --update to replace them.")
    told = install(target, options.profile, root=os.path.relpath(options.project, target))
    if options.godot:
        told += _written_once(sorted((SKILL / "godot").iterdir()), options.project / options.godot)
    print("\n".join(told))


def install(target, profile=None, root="../.."):
    """Says what it did. [root] is where the project begins, seen from [target]."""
    target.mkdir(parents=True, exist_ok=True)
    said = [_replaced(SKILL / "kit", target / "kit")]
    said += [_replaced(SKILL / "template" / name, target / name) for name in OURS]
    sources = {name: SKILL / "template" / name for name in THEIRS}
    if profile:
        sources |= {path.name: path for path in sorted((SKILL / "profiles" / profile).iterdir())}
    first = not (target / "settings.py").exists()
    said += _written_once(sources.values(), target)
    if first:
        settings = target / "settings.py"
        settings.write_text(settings.read_text().replace('root="../.."', f'root="{Path(root).as_posix()}"'))
    return said


def _written_once(sources, folder):
    said = []
    folder.mkdir(parents=True, exist_ok=True)
    for source in sources:
        target = folder / source.name
        if target.exists():
            said.append(f"kept     {target}")
        else:
            shutil.copyfile(source, target)
            said.append(f"wrote    {target}")
    return said


def _replaced(source, target):
    was = target.exists()
    if source.is_dir():
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        shutil.copyfile(source, target)
    return f"{'replaced' if was else 'wrote   '} {target}"


if __name__ == "__main__":
    main()
