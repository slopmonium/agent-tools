#!/usr/bin/env python3
"""Audit a Godot 4 (GDScript) project and draft the SCons profile (custom.py) for a size-minimised
export template. Implements step 1 of references/playbook.md.

    audit_project.py <project dir> --godot-version 4.7.2 [--emit custom.py] [--game NAME]
    audit_project.py <project dir> --godot-source <godot checkout> [--emit custom.py]

GDScript is tokenized and scenes/resources/project.godot are parsed, so comments, strings and the
project's own names never count as engine features. Engine classes, their members, modules and the
feature guard each class is registered under come from that Godot version's source (fetched sparsely
and cached under ~/.cache/godot-api when only --godot-version is given).
It still cannot see GDExtensions, classes created by name, or controls created inside other controls:
ALWAYS verify by running the whole game on the custom template (playbook step 8).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling modules, also under python3 -I

import godot_source  # noqa: E402
import project_scan  # noqa: E402
import profile_writer  # noqa: E402
from engine_api import EngineAPI  # noqa: E402
from feature_rules import decide  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--emit", help="write the draft profile here")
    ap.add_argument("--godot-version", default="", help="e.g. 4.7.2 (its class reference is fetched and cached)")
    ap.add_argument("--godot-source", help="a Godot checkout to read the class reference from instead")
    ap.add_argument("--game", default="the game")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(a.project, "project.godot")):
        sys.exit(f"error: no project.godot in {a.project}")
    if not (a.godot_source or a.godot_version):
        sys.exit("error: give --godot-version (or --godot-source): feature detection needs that version's class reference")

    src = a.godot_source or godot_source.fetch_api_sources(godot_source.godot_commit(a.godot_version))
    api = EngineAPI.from_source(src)
    facts = project_scan.scan(a.project)
    decision = decide(facts, api)

    print(f"== Audit of {os.path.abspath(a.project)} ({len(api.classes)} engine classes) ==")
    for feature, verdict, evidence in decision.findings:
        print(f"  {feature:<36} {verdict:<9} {evidence}")
    if decision.warnings:
        print("\nCheck by hand:")
        for w in decision.warnings:
            print(f"  ! {w}")
    if a.emit:
        tag = godot_source.normalize_tag(a.godot_version) if a.godot_version else os.path.basename(os.path.abspath(src))
        with open(a.emit, "w") as f:
            f.write(profile_writer.render(decision, a.game, tag))
        print(f"\nWrote draft profile: {a.emit}")


if __name__ == "__main__":
    main()
