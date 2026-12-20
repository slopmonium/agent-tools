"""Decides the SCons options for a project from what project_scan found and the engine's class model.

Rules, in order of trust:
  1. Engine classes the project names (code identifiers that aren't its own declarations, and types
     in scenes/resources/project settings) are used, with all their parents.
  2. Engine members the project uses (obj.move_and_slide(), body_entered) imply one of the classes
     defining them. A member only counts when every class defining it is feature-specific; then,
     unless one of those classes is already used, all of them are kept (we can't tell which).
  3. A used class keeps every option its registration is guarded by (from the engine source).
  4. Option-specific rules (audio, gamepad, text, ...) for features that aren't guarded classes.
  5. Pins (pins.py) keep the classes, features and modules they name.
Strings never switch an engine feature on (only their text can ask for complex text layout). Lines that
pick classes or methods at run time (dynamic_sites.py) are errors until a pin covers them; so are pins
naming nothing in this Godot version. GDExtensions are reported as warnings."""
import re
from dataclasses import dataclass, field

import pins

GUARDED_OPTIONS = ["disable_physics_2d", "disable_physics_3d", "disable_navigation_2d",
                   "disable_navigation_3d", "disable_xr", "disable_advanced_gui"]
FEATURE_LABEL = {"disable_physics_2d": "2D physics", "disable_physics_3d": "3D physics",
                 "disable_navigation_2d": "2D navigation", "disable_navigation_3d": "3D navigation",
                 "disable_xr": "XR", "disable_advanced_gui": "advanced GUI controls", "disable_3d": "3D nodes"}
# Not guarded in the engine source, so named here.
AUDIO_ROOTS = {"AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D", "AudioStream",
               "AudioStreamPlayback", "AudioServer", "AudioEffect", "AudioEffectInstance",
               "AudioListener2D", "AudioListener3D", "AudioBusLayout"}
JOYPAD_CLASSES = {"InputEventJoypadButton", "InputEventJoypadMotion"}
JOYPAD_MEMBER = re.compile(r"^(get_joy_\w+|is_joy_\w+|start_joy_vibration|stop_joy_vibration|get_connected_joypads|joy_connection_changed)$")
TLS_CLASSES = {"HTTPRequest", "HTTPClient", "StreamPeerTLS", "TLSOptions", "Crypto", "CryptoKey",
               "X509Certificate", "HMACContext", "AESContext", "DTLSServer", "PacketPeerDTLS"}
NET_ROOTS = {"HTTPRequest", "HTTPClient", "StreamPeerTCP", "PacketPeerUDP", "UDPServer", "TCPServer",
             "MultiplayerAPI", "MultiplayerPeer", "WebSocketPeer", "WebRTCPeerConnection", "UPNP", "ENetConnection"}
SYSTEM_FONT = {"classes": {"SystemFont"}, "members": {"get_system_fonts", "get_system_font_path", "get_system_font_path_for_text"}}
ZIP = {"classes": {"ZIPReader", "ZIPPacker"}, "members": {"load_resource_pack"}}
# Asset files the game loads at run time -> the engine class that loads them (its module follows).
ASSET_CLASSES = {".ogg": "AudioStreamOggVorbis", ".oga": "AudioStreamOggVorbis", ".mp3": "AudioStreamMP3",
                 ".wav": "AudioStreamWAV", ".ogv": "VideoStreamTheora"}
# Image formats have no classes; importers keep them as-is only in some cases, so stay conservative.
ASSET_MODULES = {".webp": ["webp"], ".jpg": ["jpg"], ".jpeg": ["jpg"], ".tga": ["tga"], ".bmp": ["bmp"],
                 ".hdr": ["hdr"], ".exr": ["tinyexr"], ".dds": ["dds"], ".ktx": ["ktx"], ".svg": ["svg"]}
MODULE_DEPENDS = {"vorbis": ["ogg"], "theora": ["ogg", "vorbis"]}
ALWAYS_MODULES = {"gdscript": "GDScript", "freetype": "font rasterising; any text needs it",
                  "svg": "the default theme's icons are SVGs rendered at run time (~140 KB)"}
COMPLEX_SCRIPT = re.compile("[\u0590-\u06ff\u0750-\u077f\u0900-\u0dff\u0e00-\u0e7f\u1000-\u109f\u1780-\u17ff]")
CANDIDATE = "#candidate"
# Unguarded classes that compile physics/navigation inside themselves: they need the feature only when
# a scene/resource property or a member says so (a TileSet with a physics layer, CSG with collision).
PROPERTY_NEEDS = [
    ("disable_physics_2d", re.compile(r"(^|/)physics_layer_\d+/"), None, "TileSet physics layer"),
    ("disable_navigation_2d", re.compile(r"(^|/)navigation_layer_\d+/"), None, "TileSet navigation layer"),
    ("disable_physics_3d", re.compile(r"^use_collision$"), re.compile(r"^true$"), "CSG collision"),
    ("disable_physics_3d", re.compile(r"^item/\d+/shapes$"), re.compile(r"\S.*\S"), "MeshLibrary collision shapes"),
]
MEMBER_NEEDS = [
    ("disable_physics_2d", {"TileSet", "TileData", "TileMapLayer", "TileMap"}, re.compile(r"physics|collision")),
    ("disable_navigation_2d", {"TileSet", "TileData", "TileMapLayer", "TileMap"}, re.compile(r"navigation")),
    ("disable_physics_3d", {"GridMap", "MeshLibrary", "MeshInstance3D", "CSGShape3D"}, re.compile(r"collision|physics")),
]


@dataclass
class Pinned:
    """What the project's pins keep, each with where it was pinned (profile_check.py enforces it)."""
    classes: dict = field(default_factory=dict)  # class -> Where
    options: dict = field(default_factory=dict)  # disable_* option that must stay off -> Where
    modules: dict = field(default_factory=dict)  # module that must be enabled -> Where


@dataclass
class Decision:
    options: dict = field(default_factory=dict)  # option -> (value, reason); value CANDIDATE = commented out
    findings: list = field(default_factory=list)  # (feature, verdict, evidence text)
    warnings: list = field(default_factory=list)
    used_classes: dict = field(default_factory=dict)  # class -> evidence text
    errors: list = field(default_factory=list)  # (Where, message): the audit fails on these
    pins: Pinned = None

    def set(self, opt, value, reason=""):
        self.options[opt] = (value, reason)


def _show(wheres, n=2):
    ws = sorted(set(wheres), key=lambda w: (w.path, w.line))
    return ", ".join(str(w) for w in ws[:n]) + (f" (+{len(ws) - n})" if len(ws) > n else "")


def decide(facts, api):
    d = Decision()
    declared = facts.declared
    if facts.csharp:
        raise SystemExit(f"error: C# project ({facts.csharp[0]}). This tooling assumes GDScript.")

    # 1. classes named directly
    used = {}
    for name, wheres in facts.names.items():
        if api.is_class(name) and name not in declared:
            used[name] = f"{name} at {_show(wheres)}"
    for ext, cls in ASSET_CLASSES.items():
        if ext in facts.assets and api.is_class(cls):
            used.setdefault(cls, f"{len(facts.assets[ext])} {ext} file(s), e.g. {facts.assets[ext][0]}")

    # pins (pins.py): classes join the used ones; features and modules are applied below
    d.pins = _resolve_pins(facts, api, d.errors)
    for c, where in d.pins.classes.items():
        used.setdefault(c, f"{c} pinned at {where}")
    for site in facts.dynamic_sites:
        if not site.pinned:
            hint = f" (it names \"{site.hint}\")" if site.hint else ""
            d.errors.append((site.where, f"{site.what} can need engine features no scan sees{hint}: add "
                             "`# godot-ci: keep <classes, features or modules>` on or above the line, "
                             "or `# godot-ci: keep none`"))

    # 2. classes implied by members
    # A member is evidence only if every class defining it is optional: when one of them is always
    # compiled in (e.g. GDScript.new, also defined by CSharpScript), the call needs nothing extra.
    feature_classes = (set(api.guards) | {c for c in api.classes if api.classes[c].module} |
                       {c for c in api.classes if any(api.inherits(c, r) for r in AUDIO_ROOTS)}) - \
        {c for c in api.classes if api.classes[c].module in ALWAYS_MODULES}
    implied = []  # (candidate set, evidence)
    for member, wheres in facts.members.items():
        if member in declared or member in api.globals or api.is_class(member):
            continue
        cands = api.member_index.get(member)
        if cands and cands <= feature_classes:
            implied.append((cands, f".{member} at {_show(wheres)}"))
    kept = _with_ancestors(set(used), api)
    for cands, ev in implied:
        if not cands & kept:
            for c in cands:
                used.setdefault(c, f"{ev} (one of {', '.join(sorted(cands))})")
            kept |= _with_ancestors(cands, api)
    d.used_classes = used

    # 3. options guarded by the classes kept
    needs = {}  # option -> evidence
    pending_or = []
    for c in sorted(kept):
        for req in api.guards.get(c, []):
            if len(req) == 1:
                needs.setdefault(next(iter(req)), used.get(c) or f"{c} (parent of a used class)")
            else:
                pending_or.append((req, c))
    for req, c in pending_or:
        if not req & needs.keys():
            for opt in req:
                needs.setdefault(opt, f"{used.get(c) or c} (needs one of {', '.join(sorted(req))})")
    for opt, where in d.pins.options.items():
        needs.setdefault(opt, f"pinned at {where}")
    for opt, key_rx, val_rx, label in PROPERTY_NEEDS:
        for typ, key, value, where in facts.props:
            if key_rx.search(key) and (val_rx is None or val_rx.search(value.strip("[] ")) ):
                needs.setdefault(opt, f"{label}: {key} at {where}")
                break
    for opt, owners, rx in MEMBER_NEEDS:
        for member, wheres in sorted(facts.members.items()):
            defs = api.member_index.get(member, set())
            if member not in declared and rx.search(member) and any(api.inherits(c, o) for c in defs for o in owners):
                needs.setdefault(opt, f".{member} at {_show(wheres)}")
                break
    known = api.options_with_guards()
    for opt in GUARDED_OPTIONS:
        label = FEATURE_LABEL[opt]
        if opt not in known:
            d.findings.append((label, "n/a", f"{opt} does not exist in this Godot version"))
        elif opt in needs:
            d.findings.append((label, "USED", needs[opt]))
        elif opt == "disable_advanced_gui":
            # Removed controls are also created inside others (a LineEdit's context menu is a PopupMenu),
            # which no scan sees, and a missing one fails silently: leave it to a tested decision.
            d.findings.append((label, "unused", "none named; still check menus, dialogs and text fields"))
            d.set(opt, CANDIDATE, "no advanced controls used by name; try \"yes\", then test every menu, dialog and text field")
        else:
            d.findings.append((label, "unused", "no class this option removes is used"))
            d.set(opt, "yes", f"{label} not used")
    if "disable_3d" in known:
        d.findings.append(("3D nodes (disable_3d, not set here)", "USED" if "disable_3d" in needs else "unused",
                           needs.get("disable_3d", "no 3D class used")))
    if "deprecated" in needs:
        d.set("deprecated", "yes", f"a deprecated class is used: {needs['deprecated']}")
        d.findings.append(("deprecated classes", "USED", needs["deprecated"]))
    else:
        d.set("deprecated", "no", "no compatibility shims for removed APIs (no deprecated class used)")

    # renderer
    renderer = facts.settings.get("rendering/renderer/rendering_method", "forward_plus")
    d.findings.append(("renderer", renderer, "project.godot rendering/renderer/rendering_method"))
    compat = renderer == "gl_compatibility"
    d.set("opengl3", "yes", "Compatibility renderer (OpenGL)")
    d.set("vulkan", "no" if compat else "yes", "Compatibility renderer only" if compat else f"project uses {renderer}")
    d.set("angle", "no", "needs a prebuilt third-party SDK; native GL is used")

    # 4. feature rules
    def classes_in(roots):
        return sorted(c for c in kept if any(api.inherits(c, r) for r in roots))

    def members_matching(pred):
        return sorted(m for m in facts.members if m not in declared and api.member_index.get(m) and pred(m))

    audio = classes_in(AUDIO_ROOTS)
    d.findings.append(("audio", "USED" if audio else "unused", used.get(audio[0], audio[0]) if audio else "no audio class or file"))
    for drv in ("alsa", "pulseaudio"):
        d.set(drv, "yes" if audio else "no", "audio" if audio else "no audio: the engine falls back to a dummy driver")

    joy = classes_in(JOYPAD_CLASSES) or members_matching(JOYPAD_MEMBER.match)
    joy_ev = (used.get(joy[0]) or f".{joy[0]} at {_show(facts.members[joy[0]])}") if joy else "no joypad input"
    d.findings.append(("gamepad", "USED" if joy else "unused", joy_ev))
    d.set("sdl", "yes" if joy else "no", "gamepad input" if joy else "no gamepad input")
    d.set("udev", "yes" if joy else "no", "gamepad hotplug" if joy else "no gamepad hotplug needed")

    complex_hit = next(((s, w) for s, w in facts.strings if COMPLEX_SCRIPT.search(s)), None) or \
        next(((s, w) for s, w in facts.translations if COMPLEX_SCRIPT.search(s)), None)
    adv_api = classes_in({"TextServerAdvanced"}) or members_matching(lambda m: m == "opentype_features")
    if complex_hit or adv_api:
        ev = f"text at {complex_hit[1]}" if complex_hit else adv_api[0]
        d.findings.append(("complex text (RTL, Indic, Thai...)", "USED", ev))
        d.set("module_text_server_adv_enabled", "yes", "HarfBuzz/ICU shaping needed")
    else:
        d.findings.append(("complex text (RTL, Indic, Thai...)", "unused", "none found"))
        d.set("module_text_server_fb_enabled", "yes", "simple text layout, no HarfBuzz/ICU")

    for mod, why in ALWAYS_MODULES.items():
        d.set(f"module_{mod}_enabled", "yes", why)
    modules = {}
    for c in sorted(kept):
        m = api.classes[c].module
        if m and not m.startswith("text_server"):
            modules.setdefault(m, f"uses {used.get(c, c)}")
    if "disable_physics_2d" in needs:
        modules.setdefault("godot_physics_2d", "2D physics used")
    if "disable_physics_3d" in needs:
        if re.search(r"Jolt", facts.settings.get("physics/3d/physics_engine", "")):
            modules.setdefault("jolt_physics", "project selects Jolt")
        modules.setdefault("godot_physics_3d", "3D physics used")
    if "disable_navigation_2d" in needs:
        modules.setdefault("navigation_2d", "2D navigation used (single 'navigation' module before 4.5; check_options.py fixes)")
    if "disable_navigation_3d" in needs:
        modules.setdefault("navigation_3d", "3D navigation used")
    tls = classes_in(TLS_CLASSES)
    if tls:
        modules.setdefault("mbedtls", f"TLS/crypto: {used.get(tls[0], tls[0])}")
    for ext, mods in ASSET_MODULES.items():
        if ext in facts.assets:
            for m in mods:
                modules.setdefault(m, f"{len(facts.assets[ext])} {ext} file(s), e.g. {facts.assets[ext][0]}")
    force_png = facts.settings.get("rendering/textures/lossless_compression/force_png") == "true"
    if facts.lossless_imports and not force_png:
        modules.setdefault("webp", "textures import as lossless WebP; set rendering/textures/lossless_compression/force_png=true and re-import to drop it")
    d.findings.append(("lossless texture import", "WebP" if facts.lossless_imports and not force_png else "PNG/none",
                       "force_png=true set" if force_png else (facts.lossless_imports[0] if facts.lossless_imports else "no lossless imports")))
    for m, where in d.pins.modules.items():
        modules.setdefault(m, f"pinned at {where}")
    for m in list(modules):
        for dep in MODULE_DEPENDS.get(m, []):
            modules.setdefault(dep, f"needed by {m}")
    for m, why in modules.items():
        d.set(f"module_{m}_enabled", "yes", why)

    net = classes_in(NET_ROOTS)
    d.findings.append(("networking", "USED" if net else "unused", used.get(net[0], net[0]) if net else "none"))
    js_eval = facts.pairs.get(("JavaScriptBridge", "eval"))
    d.set("javascript_eval", "yes" if js_eval else "no",
          f"JavaScriptBridge.eval() at {_show(js_eval)}" if js_eval else "the game never calls JavaScriptBridge.eval()")
    zipuse = classes_in(ZIP["classes"]) or members_matching(lambda m: m in ZIP["members"]) or \
        ([facts.assets[".zip"][0]] if ".zip" in facts.assets else [])
    d.set("minizip", "yes" if zipuse else "no", f"uses {zipuse[0]}" if zipuse else "no run-time ZIP/PCK packs (data is embedded)")
    tts = members_matching(lambda m: m.startswith("tts_"))
    d.set("speechd", "yes" if tts else "no", f"text-to-speech (.{tts[0]})" if tts else "no TTS")
    sysf = classes_in(SYSTEM_FONT["classes"]) or members_matching(lambda m: m in SYSTEM_FONT["members"])
    d.set("fontconfig", "yes" if sysf else "no", "system fonts used" if sysf else "no system fonts")
    d.set("accesskit", "no", "screen-reader bridge; needs a prebuilt SDK. Turn on (and pin the SDK) if accessibility matters")
    d.set("dbus", "yes", "dark-mode/portal/screensaver support through D-Bus (libdbus loads at run time; costs nothing to build)")
    x11 = "x11" in facts.settings.get("display/display_server/driver.linuxbsd", "")
    d.set("x11", "yes", "")
    d.set("wayland", "no" if x11 else "yes", "project forces X11" if x11 else "native Wayland")
    d.set("libdecor", "no" if x11 else "yes", "")
    d.set("winrt", "no", "only used for Windows text-to-speech")
    video = classes_in({"VideoStream", "VideoStreamPlayer"})
    d.findings.append(("video", "USED" if video else "unused", used.get(video[0], video[0]) if video else "none"))
    d.findings.append(("GDExtensions", "FOUND" if facts.gdextensions else "none", ", ".join(facts.gdextensions) or "-"))

    # warnings
    if facts.gdextensions:
        d.warnings.append("GDExtensions call engine features that can't be detected from scripts: keep what they need on")
    d.errors.sort(key=lambda e: (e[0].path, e[0].line))
    return d


def _with_ancestors(classes, api):
    out = set()
    for c in classes:
        out.update(api.ancestors(c))
    return out


def _resolve_pins(facts, api, errors):
    pinned = Pinned()
    for where, problem in facts.pin_errors:
        errors.append((where, f"bad pin: {problem}"))
    for name, where in facts.pins:
        found = pins.resolve(name, api)
        if found is None:
            errors.append((where, f"pin `{name}` is not an engine class, feature ({', '.join(sorted(pins.FEATURES))}) "
                                  "or module in this Godot version"))
            continue
        kind, target = found
        getattr(pinned, {"class": "classes", "feature": "options", "module": "modules"}[kind]).setdefault(target, where)
    return pinned
