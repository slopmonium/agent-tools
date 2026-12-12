#!/usr/bin/env python3
"""Pin GitHub Actions to full commit SHAs.

    pin_actions.py .github/workflows/build.yml [more files...]

Rewrites `uses: owner/repo[/path]@vN` to `uses: owner/repo[/path]@<sha> # vN.x.y`, where the
SHA is that repo's newest release tag within major version N (git ls-remote; annotated tags
are peeled). Already-pinned lines are left alone. Look-ups are cached per repo.
"""
import re, subprocess, sys

cache = {}


def newest(repo, major):
    key = (repo, major)
    if key in cache:
        return cache[key]
    out = subprocess.run(["git", "ls-remote", "--tags", f"https://github.com/{repo}", f"refs/tags/{major}.*", f"refs/tags/{major}"],
                         check=True, capture_output=True, text=True).stdout
    tags = {}
    for line in out.splitlines():
        sha, ref = line.split()
        name = ref[len("refs/tags/"):]
        peeled = name.endswith("^{}")
        name = name.removesuffix("^{}")
        if re.fullmatch(rf"{re.escape(major)}(\.\d+){{0,2}}", name):
            if peeled or name not in tags:
                tags[name] = sha
    if not tags:
        sys.exit(f"error: no release tag {major}* in {repo}")
    best = max(tags, key=lambda t: [int(x) for x in t[1:].split(".")] + [0] * 3)
    cache[key] = (best, tags[best])
    return cache[key]


for path in sys.argv[1:]:
    text = open(path).read()

    def sub(m):
        repo = "/".join(m.group(2).split("/")[:2])
        tag, sha = newest(repo, m.group(3))
        return f"{m.group(1)}{m.group(2)}@{sha} # {tag}"

    new = re.sub(r"(uses:\s*)([\w.-]+/[\w./-]+)@(v\d+)\s*$", sub, text, flags=re.M)
    open(path, "w").write(new)
    print(f"pinned {path}", file=sys.stderr)
