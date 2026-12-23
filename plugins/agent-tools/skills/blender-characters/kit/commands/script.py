"""Commands that need no Blender."""
import shutil
from pathlib import Path


def new(place, options):
    source = place.tools / "templates" / f"{options['like']}.py"
    if not source.exists():
        raise SystemExit(f"There is no template {options['like']}. There are {', '.join(sorted(path.stem for path in source.parent.glob('*.py') if not path.stem.endswith('_moves')))}")
    target = place.tools / "characters" / f"{options['name']}.py"
    if target.exists():
        raise SystemExit(f"{target} exists already")
    target.parent.mkdir(exist_ok=True)
    for ending in ("", "_moves"):
        template = source.with_name(f"{source.stem}{ending}.py")
        if template.exists():
            shutil.copyfile(template, target.with_name(f"{target.stem}{ending}.py"))
    print(f"{target}\nChange it, then: figure.py start {options['name']}")


def measure(_place, options):
    from kit.reference import measure as measuring
    drawing = Path(options["drawing"])
    target = options["to"] or str(drawing.with_name(f"{drawing.stem}_ruler.png"))
    print(measuring.said(measuring.ruler(drawing, target, options["box"])))
    print(f"{target}\nLook at it and read off the heights for kit.body.body.fitted")
