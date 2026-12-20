#!/usr/bin/env python3
"""Set up size-optimized, pinned Godot CI/CD in a project.

    scaffold.py <project dir> --godot 4.7.2 [--game my_game] [--title "My Game"]
                [--platforms linux,windows,web] [--dpi] [--generate-profile] [--no-source-check] [--force]

What it does (see SKILL.md for the reasoning):
  1. copies templates/ into the project (build/, .github/), filling in names and keeping only the
     selected platforms in the workflow;
  2. resolves every pin for that Godot release (resolve_godot.py) -> build/versions.env, requirements.txt;
  3. copies the audit (AUDIT_MODULES) into build/audit/ for CI's pin check, audits the project ->
     build/custom.py and build/pinned-classes.txt, and checks the option names against the pinned
     Godot source (check_options.py --fix) unless --no-source-check;
  4. points export_presets.cfg at the custom templates and embeds the pck on desktop;
  5. pins every GitHub Action to a commit SHA (pin_actions.py);
  6. with --generate-profile, downloads the official editor and generates build/<game>.gdbuild
     (otherwise CI's first job fails until you do).
Nothing is committed or pushed. It refuses to overwrite existing files without --force.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TPL = os.path.join(SKILL, "templates")
PY = sys.executable
PLAT_KEYS = {"linux": "linuxbsd", "windows": "windows", "web": "web", "macos": "macos"}
PRESET_PLATFORM = {"Linux": "linux", "Windows Desktop": "windows", "Web": "web", "macOS": "macos"}
# The audit and everything it imports, copied into the game for CI (standard library only).
AUDIT_MODULES = ["audit_project.py", "godot_source.py", "engine_api.py", "gdscript_tokenizer.py", "resource_parser.py",
                 "project_scan.py", "pins.py", "dynamic_sites.py", "feature_rules.py", "profile_writer.py",
                 "profile_check.py"]
AUDIT_ERRORS = 3  # audit_project.py's exit status when it found errors (and still wrote its outputs)
TEMPLATE_FILE = {
    "linux": "build/templates/godot.linuxbsd.template_release.x86_64",
    "windows": "build/templates/godot.windows.template_release.x86_64.exe",
    "web": "build/templates/godot.web.template_release.wasm32.nothreads.zip",
    "macos": "build/templates/macos.zip",
}


def sh(*cmd, **kw):
    print("+ " + " ".join(cmd), file=sys.stderr)
    return subprocess.run(cmd, check=True, **kw)


def fill(text, subs, platforms):
    # keep only blocks whose platform is selected (#@if X ... #@endif), then substitute tokens
    keep = set(platforms) | ({"dpi"} if "dpi" in platforms else set())
    out, stack = [], []
    for line in text.split("\n"):
        m = re.match(r"^\s*#@if (\w+)\s*$", line)
        if m:
            stack.append(m.group(1) in keep)
            continue
        if re.match(r"^\s*#@endif\s*$", line):
            stack.pop()
            continue
        if all(stack):
            out.append(line)
    text = "\n".join(out)
    for k, v in subs.items():
        text = text.replace(k, v)
    return text


def edit_presets(path, platforms):
    text = open(path).read()
    sections = re.split(r"(?m)^(?=\[)", text)
    plat_by_idx, names = {}, {}
    for s in sections:
        m = re.match(r"\[preset\.(\d+)\]\n", s)
        if m:
            pm = re.search(r'(?m)^platform="([^"]+)"', s)
            nm = re.search(r'(?m)^name="([^"]*)"', s)
            plat_by_idx[m.group(1)] = PRESET_PLATFORM.get(pm.group(1)) if pm else None
            names[PRESET_PLATFORM.get(pm.group(1)) if pm else None] = nm.group(1) if nm else None
    out = []
    for s in sections:
        m = re.match(r"\[preset\.(\d+)\.options\]\n", s)
        if m:
            plat = plat_by_idx.get(m.group(1))
            if plat in platforms:
                for key, val in [("custom_template/release", f'"{TEMPLATE_FILE[plat]}"'),
                                 ("custom_template/debug", '""')]:
                    if re.search(rf"(?m)^{re.escape(key)}=", s):
                        s = re.sub(rf"(?m)^{re.escape(key)}=.*$", f"{key}={val}", s)
                    else:
                        s = s.replace("]\n", f"]\n\n{key}={val}\n", 1)
                if plat in ("linux", "windows", "macos"):
                    if re.search(r"(?m)^binary_format/embed_pck=", s):
                        s = re.sub(r"(?m)^binary_format/embed_pck=.*$", "binary_format/embed_pck=true", s)
                    else:
                        s = s.replace("]\n", "]\n\nbinary_format/embed_pck=true\n", 1)
                if plat == "web" and re.search(r"(?m)^variant/thread_support=", s):
                    s = re.sub(r"(?m)^variant/thread_support=.*$", "variant/thread_support=false", s)
        out.append(s)
    open(path, "w").write("".join(out))
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--godot", required=True, help="Godot release, e.g. 4.7.2 or 4.5-stable")
    ap.add_argument("--game", help="snake_case name for files (default: from project.godot)")
    ap.add_argument("--title", help="display name for releases (default: project name)")
    ap.add_argument("--platforms", help="comma list of linux,windows,web,macos (default: from export_presets.cfg, else linux,windows)")
    ap.add_argument("--dpi", action="store_true", help="include the optional Windows per-monitor DPI manifest patch (Godot 4.7 only)")
    ap.add_argument("--generate-profile", action="store_true", help="download the official editor and generate build/<game>.gdbuild")
    ap.add_argument("--no-source-check", action="store_true", help="skip fetching Godot source to validate custom.py option names")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    pg = os.path.join(proj, "project.godot")
    if not os.path.isfile(pg):
        sys.exit(f"error: no project.godot in {proj}")
    text = open(pg, errors="ignore").read()
    nm = re.search(r'(?m)^config/name="([^"]*)"', text)
    title = a.title or (nm.group(1) if nm else os.path.basename(proj))
    game = a.game or re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") or "game"
    slug = game.replace("_", "-")

    presets_path = os.path.join(proj, "export_presets.cfg")
    detected = []
    if os.path.isfile(presets_path):
        for pm in re.finditer(r'(?m)^platform="([^"]+)"', open(presets_path).read()):
            p = PRESET_PLATFORM.get(pm.group(1))
            if p and p not in detected:
                detected.append(p)
    platforms = [p.strip() for p in a.platforms.split(",")] if a.platforms else (detected or ["linux", "windows"])
    bad = [p for p in platforms if p not in PLAT_KEYS]
    if bad:
        sys.exit(f"error: unknown platform {bad}; use linux, windows, web, macos")
    if "linux" not in platforms:
        print("note: no Linux template: the Linux smoke test is skipped. Add linux if you can; it's the cheapest check.", file=sys.stderr)
    missing = [p for p in platforms if p not in detected]
    if missing and os.path.isfile(presets_path):
        print(f"warning: export_presets.cfg has no preset for {missing}; create them in the editor (Project > Export) first.", file=sys.stderr)
    if not os.path.isfile(presets_path):
        print("warning: no export_presets.cfg: create presets for the chosen platforms in the editor (Project > Export), then re-run with --force.", file=sys.stderr)

    # preset names (for --export-release)
    pnames = {"linux": "Linux", "windows": "Windows", "web": "Web", "macos": "macOS"}
    if os.path.isfile(presets_path):
        for idx_sec in re.split(r"(?m)^(?=\[preset\.\d+\]\n)", open(presets_path).read()):
            pm, nmm = re.search(r'(?m)^platform="([^"]+)"', idx_sec), re.search(r'(?m)^name="([^"]*)"', idx_sec)
            if pm and nmm and PRESET_PLATFORM.get(pm.group(1)):
                pnames[PRESET_PLATFORM[pm.group(1)]] = nmm.group(1)
    subs = {"@GAME@": game, "@SLUG@": slug, "@TITLE@": title, "@PRESET_LINUX@": pnames["linux"],
            "@PRESET_WINDOWS@": pnames["windows"], "@PRESET_WEB@": pnames["web"], "@PRESET_MACOS@": pnames["macos"]}
    sel = list(platforms) + (["dpi"] if a.dpi and "windows" in platforms else [])

    # 1. copy templates
    plan = []
    for d, dirs, files in os.walk(TPL):
        dirs[:] = [x for x in dirs if x != "__pycache__"]  # left behind by running a template script
        for f in files:
            if f.endswith((".pyc", ".pyo")):
                continue
            rel = os.path.relpath(os.path.join(d, f), TPL)
            if f in ("web-smoke-test.mjs", "get-emsdk.sh") and "web" not in platforms:
                continue
            if f == "windows-dpi-manifest.py" and "dpi" not in sel:
                continue
            if (f == "check-pinned-classes.sh" or rel.startswith(os.path.join("build", "pin-check"))) and "linux" not in platforms:
                continue  # the runtime pin check runs on the Linux template
            plan.append(rel)
    plan_audit = [os.path.join("build", "audit", m) for m in AUDIT_MODULES]
    clash = [r for r in plan + plan_audit if os.path.exists(os.path.join(proj, r)) and not a.force]
    if clash:
        sys.exit("error: would overwrite (use --force): " + ", ".join(clash))
    for rel in plan:
        src, dst = os.path.join(TPL, rel), os.path.join(proj, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        body = fill(open(src, encoding="utf-8").read(), subs, sel)
        open(dst, "w").write(body)
        if rel.endswith((".sh", ".py")):
            os.chmod(dst, 0o755)
    for rel in plan_audit:
        dst = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, os.path.basename(rel)), dst)
    open(os.path.join(proj, "build", ".gdignore"), "w").close()
    # detect_classes.gd keeps game-specific names out of the profile it generates
    # 2. resolve pins
    sh(PY, "-I", os.path.join(HERE, "resolve_godot.py"), a.godot, "--out", os.path.join(proj, "build"), *(["--web"] if "web" in platforms else []))
    env = open(os.path.join(proj, "build", "versions.env")).read()
    tag = re.search(r"(?m)^GODOT_VERSION=(.*)$", env).group(1)
    # 3. audit -> custom.py
    custom = os.path.join(proj, "build", "custom.py")
    commit = re.search(r"(?m)^GODOT_COMMIT=(.*)$", env).group(1)
    audit = [PY, "-I", "-B", os.path.join(HERE, "audit_project.py"), proj, "--emit", custom, "--godot-version", tag,
             "--godot-commit", commit, "--emit-pins", os.path.join(proj, "build", "pinned-classes.txt"), "--game", title]
    print("+ " + " ".join(audit), file=sys.stderr)
    audit_status = subprocess.run(audit).returncode
    if audit_status not in (0, AUDIT_ERRORS):
        sys.exit(f"error: the audit failed (exit {audit_status})")
    if not a.no_source_check:
        src = tempfile.mkdtemp(prefix="godot-src-")
        sh("git", "init", "-q", src)
        sh("git", "-C", src, "fetch", "-q", "--depth", "1", "https://github.com/godotengine/godot.git", commit)
        sh("git", "-C", src, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD")
        r = subprocess.run([PY, "-I", os.path.join(HERE, "check_options.py"), src, custom, "--fix"])
        shutil.rmtree(src, ignore_errors=True)
        print("custom.py option check:", "clean" if r.returncode == 0 else "adjusted (see output above)", file=sys.stderr)
    # 4. presets, .gitignore
    if os.path.isfile(presets_path):
        edit_presets(presets_path, platforms)
    gi = os.path.join(proj, ".gitignore")
    cur = open(gi).read() if os.path.isfile(gi) else ""
    add = [l for l in ("/build/templates/", "/dist/") if l not in cur]
    if add:
        open(gi, "a").write(("\n" if cur and not cur.endswith("\n") else "") + "\n".join(add) + "\n")
    # 5. pin actions
    sh(PY, "-I", os.path.join(HERE, "pin_actions.py"), os.path.join(proj, ".github/workflows/build.yml"))
    # 6. profile
    if a.generate_profile:
        ed = subprocess.run(["bash", os.path.join(proj, "build/get-godot-editor.sh"), os.path.join(tempfile.mkdtemp(prefix="godot-ed-"))],
                            check=True, capture_output=True, text=True).stdout.strip()
        sh(ed, "--headless", "--path", proj, "--import")
        sh(ed, "--headless", "--path", proj, "--script", "res://build/detect_classes.gd", "--", f"build/{game}.gdbuild")
    print(f"\nDone. Scaffolded {title} ({game}) for Godot {tag}, platforms: {', '.join(platforms)}.", file=sys.stderr)
    if not a.generate_profile:
        print(f"NEXT: generate build/{game}.gdbuild (see SKILL.md step 'Generate the build profile').", file=sys.stderr)
    if audit_status == AUDIT_ERRORS:
        print("NEXT: fix the audit's errors above (pin each dynamic line with `# godot-ci: keep ...`), then rerun "
              "build/audit/audit_project.py with --emit-pins build/pinned-classes.txt; CI's pin check fails until then.",
              file=sys.stderr)
    print("NEXT: review build/custom.py (candidates are commented out), then verify per SKILL.md before tagging.", file=sys.stderr)


if __name__ == "__main__":
    main()
