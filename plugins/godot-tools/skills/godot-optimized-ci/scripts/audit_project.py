#!/usr/bin/env python3
"""Audit a Godot 4 (GDScript) project and draft the SCons profile (custom.py) for a size-minimised
export template. Implements step 1 of references/playbook.md.

    audit_project.py <project dir> [--emit custom.py] [--godot-version 4.7.2-stable] [--game NAME]

Prints what it found, with evidence, then (with --emit) writes a custom.py. It is conservative: a
feature is switched off only when nothing in the project hints at it. It cannot see GDExtensions,
run-time-built class names (`ClassDB.instantiate(name)`) or data-driven features, so it flags those.
ALWAYS verify by running the whole game on the custom template (playbook step 8).
Option names differ between Godot versions: run check_options.py against the pinned source after.
"""
import argparse, os, re, sys

TEXT_EXT = {".gd", ".tscn", ".tres", ".godot", ".cfg", ".gdshader", ".gdshaderinc", ".csv", ".po", ".json", ".txt"}
SKIP_DIRS = {".git", ".godot", ".import", "build", "node_modules", "addons-dev"}

# class-name patterns (matched against whole identifiers found in scripts/scenes/resources)
P2D = r"\w*Body2D|Area2D|Collision\w*2D|RayCast2D|ShapeCast2D|\w*Joint2D|PhysicsServer2D|Physics\w*2D|TileMap\w*|move_and_slide|PhysicsDirectSpaceState2D"
P3D = r"\w*Body3D|Area3D|Collision\w*3D|RayCast3D|ShapeCast3D|\w*Joint3D|PhysicsServer3D|Physics\w*3D|GridMap|SpringArm3D|PhysicsDirectSpaceState3D"
N2D = r"Navigation\w*2D|NavigationPolygon|TileMap\w*"
N3D = r"Navigation\w*3D|NavigationMesh\w*"
XR = r"XR\w+|OpenXR\w*|WebXR\w*"
AUDIO = r"AudioStream\w*|AudioServer|AudioEffect\w*|AudioBus\w*|AudioListener\w*"
JOY = r"JoyButton|JoyAxis|InputEventJoypad\w*|get_joy_\w+|joy_\w+|joypad"
ADV_GUI = r"PopupMenu|RichTextLabel|TextEdit|CodeEdit|Tree|TreeItem|GraphEdit|GraphNode|ColorPicker\w*|FileDialog|ItemList|MenuBar|MenuButton|OptionButton|SpinBox|LineEdit|TabBar|TabContainer|SplitContainer|HSplitContainer|VSplitContainer|Popup|PopupPanel|ConfirmationDialog|AcceptDialog|HSlider|VSlider|Slider|ProgressBar|TextureProgressBar"
NET = r"HTTPRequest|HTTPClient|WebSocket\w*|ENet\w*|MultiplayerAPI|MultiplayerPeer\w*|SceneMultiplayer|Multiplayer\w+|TLSOptions|StreamPeerTLS|StreamPeer\w*|PacketPeer\w*|UDPServer|TCPServer|WebRTC\w*|UPNP\w*"
# class -> module (only modules whose classes the game needs at run time)
MODULE_CLASSES = {
    "regex": r"RegEx|RegExMatch",
    "noise": r"FastNoiseLite|Noise|NoiseTexture\w*",
    "gridmap": r"GridMap|MeshLibrary",
    "csg": r"CSG\w+",
    "zip": r"ZIPReader|ZIPPacker",
    "multiplayer": r"SceneMultiplayer|MultiplayerSpawner|MultiplayerSynchronizer|MultiplayerAPI\w*",
    "enet": r"ENet\w*",
    "websocket": r"WebSocket\w*",
    "upnp": r"UPNP\w*",
    "jsonrpc": r"JSONRPC",
    "camera": r"CameraFeed|CameraServer|CameraTexture",
    "theora": r"VideoStream\w*",
    "lightmapper_rd": r"LightmapGI|Lightmapper\w*",
    "raycast": r"OccluderInstance3D|Occluder3D\w*",
    "gltf": r"GLTF\w*",
    "openxr": r"OpenXR\w*",
    "webxr": r"WebXR\w*",
    "mbedtls": r"HTTPRequest|HTTPClient|TLSOptions|StreamPeerTLS|Crypto\w*|AESContext|HMACContext",
    "mobile_vr": r"MobileVRInterface",
    "vhacd": r"VHACD",
    "text_server_adv": r"TextServerAdvanced",
}
ASSET_MODULES = {".ogg": ["ogg", "vorbis"], ".oga": ["ogg", "vorbis"], ".mp3": ["minimp3"], ".webp": ["webp"],
                 ".jpg": ["jpg"], ".jpeg": ["jpg"], ".tga": ["tga"], ".bmp": ["bmp"], ".hdr": ["hdr"],
                 ".exr": ["tinyexr"], ".dds": ["dds"], ".ktx": ["ktx"], ".ogv": ["theora", "ogg", "vorbis"],
                 ".svg": ["svg"], ".glb": ["gltf"], ".gltf": ["gltf"]}
COMPLEX_SCRIPT = re.compile("[֐-ۿݐ-ݿऀ-෿฀-๿က-႟ក-៿]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--emit")
    ap.add_argument("--godot-version", default="")
    ap.add_argument("--game", default="the game")
    a = ap.parse_args()
    root = a.project
    if not os.path.isfile(os.path.join(root, "project.godot")):
        sys.exit(f"error: no project.godot in {root}")

    words, exts, texts = {}, {}, []
    csharp = False
    gdext = []
    import_lossless = False
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        if os.path.exists(os.path.join(d, ".gdignore")):
            dirs[:] = []
            continue
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            path = os.path.join(d, f)
            rel = os.path.relpath(path, root)
            exts.setdefault(ext, []).append(rel)
            if ext in (".csproj", ".sln", ".cs"):
                csharp = True
            if ext == ".gdextension":
                gdext.append(rel)
            if ext == ".import":
                try:
                    if "compress/mode=0" in open(path, errors="ignore").read():
                        import_lossless = True
                except OSError:
                    pass
            if ext in TEXT_EXT:
                try:
                    t = open(path, errors="ignore").read()
                except OSError:
                    continue
                texts.append((rel, t))
                for w in set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", t)):
                    words.setdefault(w, rel)
    proj = open(os.path.join(root, "project.godot"), errors="ignore").read()

    def hit(pattern):
        rx = re.compile(rf"^(?:{pattern})$")
        found = sorted((w, rel) for w, rel in words.items() if rx.match(w))
        return found

    def show(found, n=3):
        return ", ".join(f"{w} ({rel})" for w, rel in found[:n]) + (" ..." if len(found) > n else "")

    findings = []  # (feature, decision, evidence)
    opts = {}  # option -> (value, comment)

    def setopt(k, v, why=""):
        opts[k] = (v, why)

    if csharp:
        sys.exit("error: C# project detected. This tooling assumes GDScript (C# needs module_mono and a different export).")

    # renderer
    m = re.search(r'rendering_method="?(\w+)"?', proj)
    renderer = m.group(1) if m else "forward_plus"
    findings.append(("renderer", renderer, "project.godot rendering/renderer/rendering_method"))
    compat = renderer == "gl_compatibility"
    setopt("opengl3", "yes", "Compatibility renderer (OpenGL)")
    setopt("vulkan", "no" if compat else "yes", "Compatibility renderer only" if compat else f"project uses {renderer}")
    setopt("angle", "no", "needs a prebuilt third-party SDK; native GL is used")

    for name, pat, opt_list in [("2D physics", P2D, ["disable_physics_2d"]), ("3D physics", P3D, ["disable_physics_3d"]),
                                ("2D navigation", N2D, ["disable_navigation_2d"]), ("3D navigation", N3D, ["disable_navigation_3d"]),
                                ("XR", XR, ["disable_xr"])]:
        f = hit(pat)
        findings.append((name, "USED" if f else "unused", show(f) if f else "no matching classes"))
        for o in opt_list:
            if not f:
                setopt(o, "yes", f"{name} not used")
    if hit(P2D):
        setopt("module_godot_physics_2d_enabled", "yes", "2D physics used")
    if hit(P3D):
        if re.search(r'physics_engine="?Jolt', proj):
            setopt("module_jolt_physics_enabled", "yes", "project selects Jolt")
        setopt("module_godot_physics_3d_enabled", "yes", "3D physics used")
    if hit(N2D):
        setopt("module_navigation_2d_enabled", "yes", "2D navigation used (name differs before 4.5; check_options.py fixes)")
    if hit(N3D):
        setopt("module_navigation_3d_enabled", "yes", "3D navigation used")

    audio = hit(AUDIO) or [(e, exts[e][0]) for e in (".ogg", ".wav", ".mp3", ".oga") if e in exts]
    findings.append(("audio", "USED" if audio else "unused", show(audio) if audio else "no AudioStream*/audio files"))
    joy = hit(JOY) or (["joypad"] if "InputEventJoypad" in proj else [])
    jf = [(j, "project.godot") if isinstance(j, str) else j for j in joy]
    findings.append(("gamepad", "USED" if jf else "unused", show(jf) if jf else "no joypad input"))
    if jf:
        setopt("sdl", "yes", "gamepad input (4.5+; check_options.py drops it on older Godot)")
        setopt("udev", "yes", "gamepad hotplug")
    else:
        setopt("sdl", "no", "no gamepad input")
        setopt("udev", "no", "no gamepad hotplug needed")
    if audio:
        setopt("alsa", "yes", "audio")
        setopt("pulseaudio", "yes", "audio")
    else:
        setopt("alsa", "no", "no audio: the engine falls back to a dummy driver")
        setopt("pulseaudio", "no", "no audio")

    # text server
    adv_text = [rel for rel, t in texts if rel.endswith((".gd", ".tscn", ".tres", ".csv", ".po")) and COMPLEX_SCRIPT.search(t)]
    adv_api = hit(r"TextServerAdvanced|opentype_\w+|font_features")
    findings.append(("complex text (RTL, Indic, Thai...)", "USED" if adv_text or adv_api else "unused",
                     (adv_text[0] if adv_text else show(adv_api)) if adv_text or adv_api else "none found"))
    setopt("module_text_server_adv_enabled" if adv_text or adv_api else "module_text_server_fb_enabled", "yes",
           "HarfBuzz/ICU shaping needed" if adv_text or adv_api else "simple text layout, no HarfBuzz/ICU")
    setopt("module_freetype_enabled", "yes", "font rasterising; any text needs it")
    setopt("module_svg_enabled", "yes", "the default theme's icons are SVGs rendered at run time (~140 KB)")
    setopt("module_gdscript_enabled", "yes", "GDScript")

    # modules from classes and assets
    for mod, pat in MODULE_CLASSES.items():
        f = hit(pat)
        if f:
            setopt(f"module_{mod}_enabled", "yes", f"uses {show(f, 2)}")
    for ext, mods in ASSET_MODULES.items():
        if ext in exts:
            for mod in mods:
                if f"module_{mod}_enabled" not in opts:
                    setopt(f"module_{mod}_enabled", "yes", f"{len(exts[ext])} {ext} file(s), e.g. {exts[ext][0]}")
    force_png = "force_png=true" in proj
    if import_lossless and not force_png:
        setopt("module_webp_enabled", "yes", "textures import as lossless WebP; set rendering/textures/lossless_compression/force_png=true and re-import to drop it")
    findings.append(("lossless texture import", "WebP" if import_lossless and not force_png else "PNG/none",
                     "force_png=true set" if force_png else ("compress/mode=0 imports found" if import_lossless else "no lossless imports")))

    # advanced GUI
    g = hit(ADV_GUI)
    findings.append(("advanced GUI classes", "USED" if g else "unused", show(g) if g else "none (still verify: the default LineEdit/TextEdit context menu is a PopupMenu)"))
    if not g:
        # Not switched on automatically: the controls it removes (menus, dialogs, context menus) are
        # also created indirectly, and a missing one fails silently. slime-pet's right-click menu needed it.
        setopt("disable_advanced_gui", "#candidate", "no advanced controls named in the project; try \"yes\", then test every menu, dialog and text field")

    # networking, js, zip, tts, system fonts, dbus
    n = hit(NET)
    findings.append(("networking", "USED" if n else "unused", show(n) if n else "none"))
    js = [(w, r) for w, r in words.items() if w == "JavaScriptBridge"]
    ev = any("JavaScriptBridge" in t and re.search(r"\.eval\s*\(", t) for _, t in texts)
    setopt("javascript_eval", "yes" if ev else "no", "JavaScriptBridge.eval() used" if ev else "the game never calls JavaScriptBridge.eval()")
    zipuse = hit(r"ZIPReader|ZIPPacker|load_resource_pack") or ([(".zip", exts[".zip"][0])] if ".zip" in exts else [])
    setopt("minizip", "yes" if zipuse else "no", f"uses {show(zipuse, 1)}" if zipuse else "no run-time ZIP/PCK packs (data is embedded)")
    tts = hit(r"tts_\w+")
    setopt("speechd", "yes" if tts else "no", "text-to-speech used" if tts else "no TTS")
    sysf = hit(r"SystemFont|get_system_fonts|font_names")
    setopt("fontconfig", "yes" if sysf else "no", "system fonts used" if sysf else "no system fonts")
    setopt("accesskit", "no", "screen-reader bridge; needs a prebuilt SDK. Turn on (and pin the SDK) if accessibility matters")
    setopt("dbus", "yes", "dark-mode/portal/screensaver support through D-Bus (libdbus loads at run time; costs nothing to build)")
    x11 = re.search(r'driver\.linuxbsd="x11"', proj) is not None
    setopt("x11", "yes", "")
    setopt("wayland", "no" if x11 else "yes", "project forces X11" if x11 else "native Wayland")
    setopt("libdecor", "no" if x11 else "yes", "")
    setopt("winrt", "no", "only used for Windows text-to-speech")
    video = hit(r"VideoStream\w*")
    findings.append(("video", "USED" if video else "unused", show(video) if video else "none"))
    findings.append(("GDExtensions", "FOUND" if gdext else "none", ", ".join(gdext) if gdext else "-"))

    # report
    print(f"== Audit of {os.path.abspath(root)} ==")
    for feat, dec, ev in findings:
        print(f"  {feat:<36} {dec:<9} {ev}")
    if gdext:
        print("\n  ! GDExtensions call engine features that cannot be detected from scripts. Keep what they need on.")
    if hit(r"ClassDB|instantiate|load|preload"):
        pass
    dyn = [rel for rel, t in texts if rel.endswith(".gd") and re.search(r"ClassDB\.instantiate\(", t)]
    if dyn:
        print(f"\n  ! ClassDB.instantiate() in {dyn[0]}: classes created by name can't be detected; keep them in detect_classes.gd ALWAYS_KEEP.")

    if a.emit:
        v = a.godot_version or "<Godot version>"
        out = [f"# SCons profile for {a.game}'s export templates (Godot {v}).",
               "# Drafted by audit_project.py from the project's contents. Every switched-off line says why;",
               "# if the game starts using that feature, switch it back on and regenerate the build profile.",
               "# Option names are checked against the pinned Godot source by check_options.py.", "",
               'target = "template_release"',
               'production = "yes"  # Static C++ runtime, no debug symbols.',
               'optimize = "size_extra"  # -Os / /O1, no forced inlining. ("size" on versions without size_extra)',
               "# lto=full, d3d12=no and metal=no are passed on the command line by build-template.sh: a profile",
               "# file can't set them reliably (see the playbook's gotchas).",
               'deprecated = "no"  # No compatibility shims for removed APIs.', ""]
        order = ["opengl3", "vulkan", "angle", None, "disable_physics_2d", "disable_physics_3d", "disable_navigation_2d", "disable_navigation_3d",
                 "disable_xr", "disable_advanced_gui", "minizip", "accesskit", "sdl", None]
        for k in order:
            if k is None:
                out.append("")
            elif k in opts:
                out.append(fmt(k, opts[k]))
        out += ['modules_enabled_by_default = "no"  # Start from nothing; add what the game needs.']
        mods = sorted(k for k in opts if k.startswith("module_"))
        out += [fmt(k, opts[k]) for k in mods]
        out += ["", "# Linux"]
        out += [fmt(k, opts[k]) for k in ["x11", "wayland", "libdecor", "dbus", "speechd", "fontconfig", "udev", "alsa", "pulseaudio"] if k in opts]
        out += ["", "# Windows", fmt("winrt", opts["winrt"]), "", "# Web", fmt("javascript_eval", opts["javascript_eval"]), ""]
        open(a.emit, "w").write("\n".join(out))
        print(f"\nWrote draft profile: {a.emit}")


def fmt(k, vw):
    v, why = vw
    if v == "#candidate":
        return f'# {k} = "yes"  # CANDIDATE: {why}'
    line = f'{k} = "{v}"'
    return f"{line}  # {why}" if why else line


if __name__ == "__main__":
    main()
