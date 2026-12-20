"""The engine's class model for one Godot version, read from its source tree:
classes and their parents, the module each class lives in, their members, and the feature guards
each class is registered under (which SCons option removes it)."""
import glob
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

# Preprocessor guard -> SCons option that defines it.
GUARD_OPTIONS = {
    "PHYSICS_2D_DISABLED": "disable_physics_2d",
    "PHYSICS_3D_DISABLED": "disable_physics_3d",
    "NAVIGATION_2D_DISABLED": "disable_navigation_2d",
    "NAVIGATION_3D_DISABLED": "disable_navigation_3d",
    "XR_DISABLED": "disable_xr",
    "ADVANCED_GUI_DISABLED": "disable_advanced_gui",
    "_3D_DISABLED": "disable_3d",
    "DISABLE_DEPRECATED": "deprecated",
}
REGISTRATION_FILES = ["core/register_core_types.cpp", "scene/register_scene_types.cpp", "servers/register_server_types.cpp"]
_REGISTER = re.compile(r"GDREGISTER_(?:\w+_)?CLASS\((\w+)\)")


@dataclass
class ClassInfo:
    name: str
    parent: str = ""
    module: str = ""  # "" = core engine, else the modules/<name> it lives in
    members: set = field(default_factory=set)  # methods, properties, signals


class EngineAPI:
    def __init__(self, classes, guards, modules=None):
        self.classes = classes  # name -> ClassInfo
        # every module of this version (modules/<name>/config.py), with or without classes
        self.modules = set(modules or ()) | {c.module for c in classes.values() if c.module}
        # class -> list of requirements; each requirement is a frozenset of options, ANY of which
        # must stay enabled for the class to exist (#ifndef A -> {A}; #if !defined(A) || !defined(B) -> {A, B}).
        self.guards = guards
        # Global functions and constants (@GlobalScope, @GDScript: range(), print(), PI ...) are not
        # members of any object, so they're kept apart from the member index.
        self.globals = {m for c in classes.values() if c.name.startswith("@") for m in c.members}
        self.member_index = {}
        for c in classes.values():
            if c.name.startswith("@"):
                continue
            for m in c.members:
                self.member_index.setdefault(m, set()).add(c.name)

    @classmethod
    def from_source(cls, src):
        classes = {}
        for path in glob.glob(os.path.join(src, "doc", "classes", "*.xml")):
            info = _read_class_xml(path, "")
            classes[info.name] = info
        for path in glob.glob(os.path.join(src, "modules", "*", "doc_classes", "*.xml")):
            module = os.path.basename(os.path.dirname(os.path.dirname(path)))
            info = _read_class_xml(path, module)
            classes[info.name] = info
        if not classes:
            raise SystemExit(f"error: no class reference XML under {src}")
        guards = {}
        for rel in REGISTRATION_FILES:
            path = os.path.join(src, rel)
            if os.path.isfile(path):
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = f.read()
                for name, reqs in _guarded_registrations(text):
                    guards.setdefault(name, []).extend(reqs)
        modules = {os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(src, "modules", "*", "config.py"))}
        return cls(classes, guards, modules)

    def is_class(self, name):
        return name in self.classes

    def ancestors(self, name):
        """name and every parent up to Object."""
        out = []
        while name and name in self.classes and name not in out:
            out.append(name)
            name = self.classes[name].parent
        return out

    def inherits(self, name, root):
        return root in self.ancestors(name)

    def classes_removed_by(self, option):
        """Classes registered under a guard that names this option alone."""
        return {c for c, reqs in self.guards.items() if any(r == frozenset([option]) for r in reqs)}

    def options_with_guards(self):
        return {o for reqs in self.guards.values() for r in reqs for o in r}


def _read_class_xml(path, module):
    root = ET.parse(path).getroot()
    info = ClassInfo(root.get("name"), root.get("inherits") or "", module)
    for tag in ("methods/method", "members/member", "signals/signal"):
        for el in root.findall(tag):
            if el.get("name"):
                info.members.add(el.get("name"))
    return info


def _guarded_registrations(text):
    """Yield (class, [requirement, ...]) for each class registered inside feature guards.
    Only the guard forms Godot uses are understood; any other #if makes its block count as
    unguarded (the class is assumed always present, which never removes a needed feature)."""
    stack = []  # per open #if: requirement frozenset, or None for a block we don't interpret
    for line in text.split("\n"):
        s = line.strip()
        m = re.match(r"#\s*ifndef\s+(\w+)", s)
        if m:
            opt = GUARD_OPTIONS.get(m.group(1))
            stack.append(frozenset([opt]) if opt else None)
            continue
        m = re.match(r"#\s*if\s+(.*)$", s)
        if m:
            terms = [t.strip() for t in m.group(1).split("//")[0].split("||")]
            opts = []
            for t in terms:
                tm = re.fullmatch(r"!\s*defined\s*\(\s*(\w+)\s*\)", t)
                opts.append(GUARD_OPTIONS.get(tm.group(1)) if tm else None)
            stack.append(frozenset(opts) if opts and all(opts) else None)
            continue
        if re.match(r"#\s*ifdef\b", s):
            stack.append(None)
            continue
        if re.match(r"#\s*(else|elif)\b", s):
            if stack:
                stack[-1] = None  # the other branch: not interpreted
            continue
        if re.match(r"#\s*endif\b", s):
            if stack:
                stack.pop()
            continue
        for name in _REGISTER.findall(s):
            reqs = [r for r in stack if r]
            if reqs:
                yield name, reqs
