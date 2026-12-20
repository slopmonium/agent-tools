#!/usr/bin/env python3
"""Audit a Godot 4 (GDScript) project and draft the SCons profile (custom.py) for a size-minimised
export template. Implements step 1 of references/playbook.md.

    audit_project.py <project dir> --godot-version 4.7.2 [--emit custom.py] [--emit-pins FILE] [--game NAME]
    audit_project.py <project dir> --godot-version 4.7.2 [--godot-commit SHA] --check
    audit_project.py <project dir> --godot-source <godot checkout> ...

GDScript is tokenized and scenes/resources/project.godot are parsed, so comments, strings and the
project's own names never count as engine features. Engine classes, their members, modules and the
feature guard each class is registered under come from that Godot version's source (fetched sparsely
and cached under ~/.cache/godot-api when only --godot-version is given).

Lines that pick classes or methods at run time (ClassDB.instantiate, load() of a built path,
str_to_var, ...) must carry a pin, `# godot-ci: keep <classes, features or modules>` or `keep none`;
build/keep.txt pins needs that come from data. --check (CI) also fails when the committed
build/custom.py or build/*.gdbuild would strip something pinned, or build/pinned-classes.txt is stale.

Exit status: 0 clean, 3 when there are errors (outputs are still written), 1 on a usage/setup error.
ALWAYS verify by running the whole game on the custom template (playbook step 8).
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling modules, also under python3 -I

import godot_source  # noqa: E402
import profile_check  # noqa: E402
import profile_writer  # noqa: E402
import project_scan  # noqa: E402
from project_scan import Where  # noqa: E402
from engine_api import EngineAPI  # noqa: E402
from feature_rules import decide  # noqa: E402


CUSTOM = "build/custom.py"
PINNED = "build/pinned-classes.txt"
EXIT_ERRORS = 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--emit", help="write the draft profile here")
    ap.add_argument("--emit-pins", help=f"write the pinned class list here (normally {PINNED})")
    ap.add_argument("--check", action="store_true",
                    help=f"check the committed {CUSTOM}, build/*.gdbuild and {PINNED} against the pins")
    ap.add_argument("--godot-version", default="", help="e.g. 4.7.2 (its class reference is fetched and cached)")
    ap.add_argument("--godot-commit", help="that version's commit, to skip looking the tag up (build/versions.env has it)")
    ap.add_argument("--godot-source", help="a Godot checkout to read the class reference from instead")
    ap.add_argument("--game", default="the game")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(a.project, "project.godot")):
        sys.exit(f"error: no project.godot in {a.project}")
    if not (a.godot_source or a.godot_version):
        sys.exit("error: give --godot-version (or --godot-source): feature detection needs that version's class reference")

    src = a.godot_source or godot_source.fetch_api_sources(a.godot_commit or godot_source.godot_commit(a.godot_version))
    api = EngineAPI.from_source(src)
    facts = project_scan.scan(a.project)
    decision = decide(facts, api)
    errors = list(decision.errors)
    if a.check:
        errors += check_committed(a.project, decision, api)

    print(f"== Audit of {os.path.abspath(a.project)} ({len(api.classes)} engine classes) ==")
    for feature, verdict, evidence in decision.findings:
        print(f"  {feature:<36} {verdict:<9} {evidence}")
    pins = decision.pins
    if pins.classes or pins.options or pins.modules:
        print("  pinned: " + ", ".join(sorted(pins.classes) + [o[len("disable_"):] for o in sorted(pins.options)] +
                                       [f"module {m}" for m in sorted(pins.modules)]))
    if decision.warnings:
        print("\nCheck by hand:")
        for w in decision.warnings:
            print(f"  ! {w}")
    if a.emit:
        tag = godot_source.normalize_tag(a.godot_version) if a.godot_version else os.path.basename(os.path.abspath(src))
        with open(a.emit, "w") as f:
            f.write(profile_writer.render(decision, a.game, tag))
        print(f"\nWrote draft profile: {a.emit}")
    if a.emit_pins:
        with open(a.emit_pins, "w") as f:
            f.write(profile_writer.render_pinned_classes(pins))
        print(f"Wrote pinned class list: {a.emit_pins}")
    if errors:
        report_errors(errors)
        sys.exit(EXIT_ERRORS)


def check_committed(project, decision, api):
    def read(rel):
        path = os.path.join(project, rel)
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8") as f:
            return f.read()

    custom = read(CUSTOM)
    if custom is None:
        return [(Where(CUSTOM, 1), "missing: run the audit with --emit to draft it")]
    gdbuilds = sorted(glob.glob(os.path.join(project, "build", "*.gdbuild")))
    gdbuild = read(os.path.relpath(gdbuilds[0], project)) if len(gdbuilds) == 1 else None
    out = profile_check.check(decision.pins, api, custom, gdbuild)
    if read(PINNED) != profile_writer.render_pinned_classes(decision.pins):
        out.append((Where(PINNED, 1), f"out of date with the pins: rerun the audit with --emit-pins {PINNED} and commit it"))
    return out


def report_errors(errors):
    print(f"\nErrors ({len(errors)}):")
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    for where, message in errors:
        print(f"  {where}: {message}")
        if github:
            text = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::error file={where.path},line={where.line}::{text}")


if __name__ == "__main__":
    main()
