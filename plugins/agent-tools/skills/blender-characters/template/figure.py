#!/usr/bin/env python3
"""Makes and changes this project's characters: python3 tools/figures/figure.py --help

Blender does the work, without a window. BLENDER_BIN names its program if it is not on the path."""
import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.dont_write_bytecode = True

from kit.commands import table
from kit.project import Place

MARK = "\x1e" ## what a command says to us begins with this, the rest is Blender's


def main():
    options = vars(table.parser().parse_args())
    command, place = table.find(options.pop("command")), Place(TOOLS)
    for name in ("source", "target", "to", "drawing", "moves_from"): # Blender has another current folder
        if options.get(name) and (name != "source" or Path(options[name]).suffix):
            options[name] = os.path.abspath(options[name])
    module, function = command.does.split(".")
    if module == "script":
        return getattr(importlib.import_module(f"kit.commands.{module}"), function)(place, options)
    file = place.file(options["name"])
    if command.opens and not file.exists():
        sys.exit(f"There is no {file} yet. Use start first.")
    request = json.dumps({"tools": str(TOOLS), "command": command.name, "options": options})
    call = [_blender(), "-b", *([str(file)] if command.opens else []), "--python-exit-code", "1", "-P", str(TOOLS / "kit" / "inside.py"), "--", request]
    if command.draws and not os.environ.get("DISPLAY") and sys.platform.startswith("linux"):
        if not shutil.which("xvfb-run"):
            sys.exit("Pictures need a screen. Install xvfb for a virtual one.")
        call = ["xvfb-run", "-a", "-s", "-screen 0 1600x1200x24", *call]
    sys.exit(_told(call))


def _blender():
    program = os.environ.get("BLENDER_BIN") or shutil.which("blender")
    return program or sys.exit("Blender was not found. Install it, or set BLENDER_BIN to its program.")


def _told(call):
    """Passes on what the command says, and everything if it fails."""
    # Many threads only get in each other's way for the small matrices used here.
    work = subprocess.Popen(call, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=os.environ | {"OMP_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    rest = []
    for line in work.stdout:
        if line.startswith(MARK):
            print(line[1:], end="", flush=True)
        else:
            rest.append(line)
    code = work.wait()
    if code == 1 or code < 0:
        sys.stderr.write("".join(rest[-60:]))
    return code


if __name__ == "__main__":
    main()
