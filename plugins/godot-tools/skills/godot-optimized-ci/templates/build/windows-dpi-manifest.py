#!/usr/bin/env python3
"""Makes an exported Windows build per-monitor DPI aware.

    python3 build/windows-dpi-manifest.py dist/windows/@SLUG@.exe

Godot only asks Windows for *system* DPI awareness. On a monitor whose scale
(125%, 150%...) differs from the main monitor's, Windows then stretches the
game's window like a bitmap, which blurs it, and the game is never told the
real scale. With per-monitor awareness the window gets real pixels on every
monitor; only use this if the game scales its own UI per monitor.

OPTIONAL and tied to Godot's manifest text: written against Godot 4.7.x. On
another version it fails (by design) until the expected manifest is updated.

The awareness is set in the application manifest inside the .exe. Godot's
export writes its own manifest there (application/modify_resources), so this
runs after the export. It swaps that manifest for one that declares
PerMonitorV2 in place of long-path awareness (the game never uses paths
longer than 260 characters). The new manifest is padded to exactly the same
length, so nothing else in the file moves. If the export's manifest isn't
the one expected (a Godot update changed it), this fails rather than guess.

Standard library only.
"""

import sys

# What Godot 4.7's Windows export writes (platform/windows/export/
# template_modifier.cpp, _create_manifest_info()).
GODOT_MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
\t<application xmlns="urn:schemas-microsoft-com:asm.v3">
\t\t<windowsSettings xmlns:ws2="http://schemas.microsoft.com/SMI/2016/WindowsSettings">
\t\t\t<ws2:longPathAware>true</ws2:longPathAware>
\t\t</windowsSettings>
\t</application>
\t<dependency>
\t\t<dependentAssembly>
\t\t\t<assemblyIdentity type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'/>
\t\t</dependentAssembly>
\t</dependency>
</assembly>""".encode()

# The same, minus indentation, with dpiAwareness instead of longPathAware.
# "PerMonitorV2" needs Windows 10 version 1703 or later, as Godot 4 does.
OUR_MANIFEST = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">'
    '<application xmlns="urn:schemas-microsoft-com:asm.v3">'
    '<windowsSettings xmlns:ws2="http://schemas.microsoft.com/SMI/2016/WindowsSettings">'
    "<ws2:dpiAwareness>PerMonitorV2</ws2:dpiAwareness>"
    "</windowsSettings>"
    "</application>"
    "<dependency>"
    "<dependentAssembly>"
    "<assemblyIdentity type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' "
    "processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'/>"
    "</dependentAssembly>"
    "</dependency>"
    "{pad}</assembly>"
)


def patched_manifest() -> bytes:
    bare = OUR_MANIFEST.format(pad="").encode()
    room = len(GODOT_MANIFEST) - len(bare)
    if room < 1:
        sys.exit("The DPI manifest doesn't fit in the space of Godot's.")
    # Whitespace between elements means nothing in XML.
    return OUR_MANIFEST.format(pad="\n" + " " * (room - 1)).encode()


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    with open(path, "rb") as f:
        exe = f.read()
    ours = patched_manifest()
    if exe.count(ours) == 1 and exe.count(GODOT_MANIFEST) == 0:
        print(f"{path}: already per-monitor DPI aware")
        return
    found = exe.count(GODOT_MANIFEST)
    if found != 1:
        sys.exit(
            f"{path}: expected Godot's export manifest exactly once, found it {found} times. "
            "If Godot was updated, copy the new manifest from template_modifier.cpp into this script."
        )
    assert len(ours) == len(GODOT_MANIFEST)
    with open(path, "wb") as f:
        f.write(exe.replace(GODOT_MANIFEST, ours))
    print(f"{path}: now per-monitor DPI aware (PerMonitorV2)")


if __name__ == "__main__":
    main()
