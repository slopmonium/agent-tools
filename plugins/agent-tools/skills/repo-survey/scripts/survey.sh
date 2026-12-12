#!/usr/bin/env bash
# Print a short orientation summary for the repo in the current directory.
set -u

echo "== Top-level =="
ls -A | head -40

echo; echo "== Manifests / build files =="
for f in package.json pyproject.toml requirements.txt Cargo.toml go.mod pom.xml build.gradle Gemfile Makefile Dockerfile docker-compose.yml; do
  [ -e "$f" ] && echo "$f"
done

echo; echo "== CI =="
ls .github/workflows .gitlab-ci.yml .circleci 2>/dev/null

echo; echo "== Docs / agent config =="
ls README* CLAUDE.md .claude docs 2>/dev/null

echo; echo "== File counts by extension =="
git ls-files 2>/dev/null | sed -n 's/.*\.\([A-Za-z0-9]\+\)$/\1/p' | sort | uniq -c | sort -rn | head -10
