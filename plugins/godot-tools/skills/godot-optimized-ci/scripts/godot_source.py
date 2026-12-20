"""Godot source look-ups shared by the scripts: release tag -> commit, and a cached sparse checkout of
the files the audit needs (class reference XML and the class registration files)."""
import os
import subprocess

GODOT_REPO = "https://github.com/godotengine/godot.git"
# What engine_api.py reads: every class's reference page, and the files that register classes under
# feature guards (#ifndef PHYSICS_2D_DISABLED ...).
API_PATHS = [
    "/doc/classes/",
    "/modules/*/doc_classes/",
    "/modules/*/config.py",  # one per module: the module names pins may use
    "/core/register_core_types.cpp",
    "/scene/register_scene_types.cpp",
    "/servers/register_server_types.cpp",
]


def normalize_tag(version):
    """4.7.2 -> 4.7.2-stable; tags with a suffix (4.6-rc1, 4.5-stable) are kept as given."""
    return version if "-" in version else f"{version}-stable"


def ls_remote_tag(repo_url, tag):
    """Commit a tag points at (annotated tags peeled), or None."""
    out = subprocess.run(["git", "ls-remote", repo_url, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"],
                         check=True, capture_output=True, text=True).stdout
    rows = [line.split() for line in out.splitlines() if line.strip()]
    peeled = [sha for sha, ref in rows if ref.endswith("^{}")]
    plain = [sha for sha, ref in rows if not ref.endswith("^{}")]
    return (peeled or plain or [None])[0]


def godot_commit(version):
    commit = ls_remote_tag(GODOT_REPO, normalize_tag(version))
    if not commit:
        raise SystemExit(f"error: no tag {normalize_tag(version)} in godotengine/godot")
    return commit


def default_cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "godot-api")


def fetch_api_sources(commit, cache_dir=None):
    """Sparse, blob-filtered checkout of API_PATHS at `commit` (about 17 MB), reused when cached.
    Returns the checkout directory."""
    dest = os.path.join(cache_dir or default_cache_dir(), commit)
    marker = os.path.join(dest, ".complete")
    if os.path.exists(marker) and open(marker).read() == "\n".join(API_PATHS):
        return dest  # cached, with the same set of paths
    os.makedirs(dest, exist_ok=True)

    def git(*args):
        subprocess.run(["git", "-C", dest, *args], check=True, capture_output=True, text=True)

    if not os.path.isdir(os.path.join(dest, ".git")):
        git("init", "-q")
        git("remote", "add", "origin", GODOT_REPO)
    git("sparse-checkout", "set", "--no-cone", *API_PATHS)
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
    git("-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD")
    head = subprocess.run(["git", "-C", dest, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    if head != commit:
        raise SystemExit(f"error: Godot API checkout is at {head}, expected {commit}")
    with open(marker, "w") as f:
        f.write("\n".join(API_PATHS))
    return dest
