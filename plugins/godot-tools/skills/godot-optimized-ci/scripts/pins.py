"""Pins: names the project asks the audit to keep, because no scan can see they are needed.

In GDScript, a comment on a dynamic line, or on the comment lines directly above it:

    # godot-ci: keep Area2D, RegEx
    var body = ClassDB.instantiate(kind)

    var data = str_to_var(text)  # godot-ci: keep none

and one name per line in build/keep.txt (# starts a comment) for needs that come from data.

A name is an engine class (Area2D), a feature (physics_2d, navigation_3d, xr, advanced_gui, 3d) or a
module (regex, webp). `keep none` marks a dynamic line as checked without keeping anything.
This module only reads pins; feature_rules.py decides what they keep."""
import re

from engine_api import GUARD_OPTIONS

KEEP_FILE = "build/keep.txt"
_PIN = re.compile(r"^#*\s*godot-ci\s*:\s*(.*)$")
_KEEP = re.compile(r"^keep\s+(.+)$")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# feature name -> the option that removes it (disable_physics_2d -> physics_2d)
FEATURES = {opt[len("disable_"):]: opt for opt in GUARD_OPTIONS.values() if opt.startswith("disable_")}


def parse_comment(text):
    """A COMMENT token's text -> None (not a pin), [] (keep none), [names], or a str (what's wrong)."""
    m = _PIN.match(text.strip())
    if not m:
        return None
    k = _KEEP.match(m.group(1).strip())
    if not k:
        return "expected `godot-ci: keep <names>` or `godot-ci: keep none`"
    names = [n for n in re.split(r"[,\s]+", k.group(1).strip()) if n]
    if names == ["none"]:
        return []
    bad = [n for n in names if not _NAME.match(n) or n == "none"]
    if bad:
        return f"not a name: {', '.join(bad)}"
    return names


def parse_keep_file(text):
    """build/keep.txt -> [(name or error str, line)]: one name per line, # comments, blank lines."""
    out = []
    for n, raw in enumerate(text.split("\n"), 1):
        name = raw.split("#", 1)[0].strip()
        if name:
            out.append((name if _NAME.match(name) else f"not a name: {name}", n))
    return out


def pin_comments(tokens):
    """[(line, parse_comment result)] for the pin comments in a token list."""
    out = []
    for t in tokens:
        if t.kind == "COMMENT":
            parsed = parse_comment(t.value)
            if parsed is not None:
                out.append((t.line, parsed))
    return out


def covered_lines(tokens):
    """Lines of code a well-formed pin applies to: its own line when it trails code, else the first
    code line after it, across comment-only lines (a blank line ends the reach)."""
    code = {t.line for t in tokens if t.kind not in ("COMMENT", "NEWLINE")}
    comment_only = {t.line for t in tokens if t.kind == "COMMENT"} - code
    out = set()
    for line, parsed in pin_comments(tokens):
        if isinstance(parsed, str):
            continue
        if line in code:
            out.add(line)
            continue
        k = line + 1
        while k in comment_only:
            k += 1
        if k in code:
            out.add(k)
    return out


def resolve(name, api):
    """('class', name) | ('feature', option) | ('module', name) | None when this version has no such thing."""
    if api.is_class(name) and not name.startswith("@"):
        return "class", name
    if name in FEATURES and FEATURES[name] in api.options_with_guards():
        return "feature", FEATURES[name]
    if name in api.modules:
        return "module", name
    return None
