"""Writes a Decision (feature_rules.py) as a commented SCons profile, custom.py."""
from feature_rules import CANDIDATE

TOP = ["opengl3", "vulkan", "angle", None, "disable_physics_2d", "disable_physics_3d", "disable_navigation_2d",
       "disable_navigation_3d", "disable_xr", "disable_advanced_gui", "minizip", "accesskit", "sdl", None]
LINUX = ["x11", "wayland", "libdecor", "dbus", "speechd", "fontconfig", "udev", "alsa", "pulseaudio"]


def line(key, value_reason):
    value, why = value_reason
    if value == CANDIDATE:
        return f'# {key} = "yes"  # CANDIDATE: {why}'
    text = f'{key} = "{value}"'
    return f"{text}  # {why}" if why else text


def render(decision, game, godot_version):
    o = decision.options
    out = [f"# SCons profile for {game}'s export templates (Godot {godot_version or '<Godot version>'}).",
           "# Drafted by audit_project.py from the project's code, scenes and settings, checked against that",
           "# Godot version's class reference. Every switched-off line says why; if the game starts using that",
           "# feature, switch it back on and regenerate the build profile.",
           "# Option names are checked against the pinned Godot source by check_options.py.", "",
           'target = "template_release"',
           'production = "yes"  # Static C++ runtime, no debug symbols.',
           'optimize = "size_extra"  # -Os / /O1, no forced inlining. ("size" on versions without size_extra)',
           "# lto=full, d3d12=no and metal=no are passed on the command line by build-template.sh: a profile",
           "# file can't set them reliably (see the playbook's gotchas).",
           line("deprecated", o["deprecated"]), ""]
    for k in TOP:
        if k is None:
            out.append("")
        elif k in o:
            out.append(line(k, o[k]))
    out.append('modules_enabled_by_default = "no"  # Start from nothing; add what the game needs.')
    out += [line(k, o[k]) for k in sorted(k for k in o if k.startswith("module_"))]
    out += ["", "# Linux"] + [line(k, o[k]) for k in LINUX if k in o]
    out += ["", "# Windows", line("winrt", o["winrt"]), "", "# Web", line("javascript_eval", o["javascript_eval"]), ""]
    return "\n".join(out)
