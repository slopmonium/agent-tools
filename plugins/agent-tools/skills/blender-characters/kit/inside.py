"""Begins inside Blender: blender -b [file] --python-exit-code 1 -P kit/inside.py -- <request as JSON>"""
import importlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kit.body.beast import Beast
from kit.commands import table
from kit.commands.job import Job, Stop
from kit.project import Place
from kit.rig import record


def main(request):
    command = table.find(request["command"])
    options = request["options"]
    job = Job(Place(Path(request["tools"])), options.get("name", ""), options)
    module, function = command.does.split(".")
    try:
        if command.upright and isinstance(record.body(job.rig), Beast):
            raise Stop(f"{command.name} knows only bodies that walk on two legs")
        getattr(importlib.import_module(f"kit.commands.{module}"), function)(job)
    except (Stop, FileNotFoundError, ValueError) as problem:
        job.say(problem)
        sys.exit(2)
    if command.saves:
        job.save()


main(json.loads(sys.argv[sys.argv.index("--") + 1]))
