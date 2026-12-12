#!/usr/bin/env python3
"""Check a custom.py SCons profile against a Godot source tree, so options that do not exist in that
Godot version are caught before a 4-minute build (or silently ignored).

    check_options.py <godot source dir> <custom.py> [--fix]

An option is "known" when its name appears quoted in SConstruct, platform/*/detect.py, methods or
SCons helper files, or (module_X_enabled) when modules/X exists. With --fix, unknown options are
commented out with a note, and known renames are applied (navigation_2d/3d -> navigation before
Godot split the module; optimize=size_extra -> size where size_extra does not exist).
Exit status: 0 all known, 1 some unknown (fixed or not), 2 usage error.
"""
import os, re, sys


def collect_names(src):
    blob = []
    for d, dirs, files in os.walk(src):
        dirs[:] = [x for x in dirs if x not in (".git", "thirdparty", "editor", "tests", "doc", "scene", "servers", "core", "drivers")
                   or x in ("drivers",) and False]
        for f in files:
            if f in ("SConstruct", "SCsub", "detect.py", "methods.py", "config.py", "platform_methods.py") or (
                    f.endswith(".py") and os.path.relpath(d, src).startswith("misc")):
                try:
                    blob.append(open(os.path.join(d, f), errors="ignore").read())
                except OSError:
                    pass
    return "\n".join(blob)


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    fix = "--fix" in sys.argv
    if len(args) != 2:
        sys.exit(__doc__)
    src, profile = args
    if not os.path.isfile(os.path.join(src, "SConstruct")):
        sys.exit(f"error: {src} is not a Godot source tree")
    names = collect_names(src)
    modules = set(os.listdir(os.path.join(src, "modules")))
    lines = open(profile).read().split("\n")
    out, bad = [], 0
    for line in lines:
        m = re.match(r'^(\w+)\s*=\s*"([^"]*)"(.*)$', line)
        if not m:
            out.append(line)
            continue
        k, v, rest = m.groups()
        if k == "optimize" and v == "size_extra" and "size_extra" not in names:
            print(f"fix: optimize=size_extra does not exist here -> size")
            out.append(f'optimize = "size"{rest}' if fix else line)
            bad += 1
            continue
        mm = re.fullmatch(r"module_(\w+)_enabled", k)
        if mm:
            mod = mm.group(1)
            known = mod in modules
            if not known and mod in ("navigation_2d", "navigation_3d") and "navigation" in modules:
                print(f"fix: module {mod} does not exist here (single 'navigation' module)")
                if fix:
                    new = 'module_navigation_enabled = "yes"' + rest
                    if new not in out:
                        out.append(new)
                bad += 1
                continue
        else:
            known = re.search(rf"""['"]{re.escape(k)}['"]""", names) is not None or k in ("target", "production", "optimize", "deprecated", "modules_enabled_by_default")
        if known:
            out.append(line)
        else:
            bad += 1
            print(f"unknown: {k} is not an option of this Godot version")
            out.append(f"# NOT IN THIS GODOT VERSION: {line}" if fix else line)
    if fix:
        open(profile, "w").write("\n".join(out))
    print("all options known" if not bad else f"{bad} option(s) need attention" + (" (fixed in place)" if fix else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
