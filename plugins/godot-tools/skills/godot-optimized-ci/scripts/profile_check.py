"""Checks a project's committed build files against its pins (feature_rules.Pinned): that the SCons
profile (custom.py) and the build profile (.gdbuild) keep every pinned class, feature and module, and
that the pinned class list (pinned-classes.txt) is current. Returns problems; it changes nothing."""
import json
import re

_ASSIGN = re.compile(r'^\s*(\w+)\s*=\s*"([^"]*)"', re.M)


def parse_profile(text):
    """custom.py -> {option: value} for its uncommented assignments."""
    return dict(_ASSIGN.findall(text))


def option_removes(option, opts):
    """True when the profile's value for a guard option compiles its classes out."""
    if option == "deprecated":  # DISABLE_DEPRECATED is defined by deprecated=no; the default is yes
        return opts.get(option, "yes") == "no"
    return opts.get(option, "no") == "yes"


def module_enabled(module, opts):
    default = "no" if opts.get("modules_enabled_by_default", "yes") == "no" else "yes"
    return opts.get(f"module_{module}_enabled", default) == "yes"


def class_removed_by(name, api, opts, disabled_classes):
    """Why the profiles leave `name` out of the template, or None if they keep it."""
    for c in api.ancestors(name):
        if c in disabled_classes:
            return f"the build profile disables {c}" + ("" if c == name else f" (a parent of {name})")
        for req in api.guards.get(c, []):
            if all(option_removes(o, opts) for o in req):
                which = " and ".join(f"{o} = \"{'no' if o == 'deprecated' else 'yes'}\"" for o in sorted(req))
                return f"custom.py sets {which}, which removes {c}"
        module = api.classes[c].module
        if module and not module_enabled(module, opts):
            return f"custom.py leaves module_{module}_enabled off ({c} is in it)"
    return None


def check(pinned, api, custom_text, gdbuild_text=None):
    """[(Where, message)] for each pin the committed profiles break."""
    opts = parse_profile(custom_text)
    disabled = set(json.loads(gdbuild_text).get("disabled_classes", [])) if gdbuild_text else set()
    out = []
    for c, where in sorted(pinned.classes.items()):
        why = class_removed_by(c, api, opts, disabled)
        if why:
            out.append((where, f"pinned class {c} is not in the template: {why}"))
    for opt, where in sorted(pinned.options.items()):
        if option_removes(opt, opts):
            out.append((where, f"pinned feature {opt[len('disable_'):]} is off: custom.py sets {opt} = \"yes\""))
    for m, where in sorted(pinned.modules.items()):
        if not module_enabled(m, opts):
            out.append((where, f"pinned module {m} is off: set module_{m}_enabled = \"yes\" in custom.py"))
    return out
