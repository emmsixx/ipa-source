#!/usr/bin/env python3
"""Print the upstream commit to build, or nothing if the iOS inputs are unchanged."""

import argparse
import json
import re
import subprocess
from tempfile import TemporaryDirectory


UPSTREAM = "https://github.com/pingdotgg/t3code"
ASSETS = {"M6Remote.ipa", "M6RemoteNitro.ipa"}
INPUTS = (
    "apps/mobile", "apps/mobile-nitro", "packages", "native", "assets", "patches",
    "scripts", ".github/actions/setup-ci-deps", ".pnpmfile.cjs", "package.json",
    "pnpm-lock.yaml", "pnpm-workspace.yaml", "third-party-licenses",
    "third-party-licenses.config.json", "tsconfig.base.json", "vite.config.ts", "LICENSE",
)


def published_revision(releases):
    for release in releases:
        if release["draft"] or not ASSETS.issubset(a["name"] for a in release["assets"]):
            continue
        source = re.search(
            rf"^Source {re.escape(UPSTREAM)}/commit/([0-9a-f]{{40}})\s*$",
            release.get("body") or "", re.MULTILINE,
        )
        if not source:
            raise ValueError(f"Missing source revision on {release['tag_name']}")
        return source[1]
    return None


def changed(previous, current):
    if previous is None:
        return True
    if previous == current:
        return False
    # Compare complete trees without fetching binaries or relying on a capped API diff.
    with TemporaryDirectory() as directory:
        git = ["git", "-C", directory]
        subprocess.run([*git, "init", "--bare", "--quiet"], check=True)
        subprocess.run([
            *git, "fetch", "--quiet", "--depth=1", "--no-tags", "--filter=blob:none",
            UPSTREAM + ".git", previous, current,
        ], check=True)
        diff = subprocess.run([*git, "diff", "--quiet", "--no-renames", previous, current, "--", *INPUTS])
        if diff.returncode != 1:
            diff.check_returncode()
        return diff.returncode == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="rebuild even if upstream is unchanged")
    args = parser.parse_args()
    current, _ = subprocess.check_output(
        ["git", "ls-remote", "--exit-code", UPSTREAM + ".git", "refs/heads/main"], text=True,
    ).split()
    if not re.fullmatch("[0-9a-f]{40}", current):
        raise ValueError("Unexpected upstream revision")
    if not args.force:
        releases = json.loads(subprocess.check_output(["gh", "api", "repos/{owner}/{repo}/releases?per_page=100"]))
        if not changed(published_revision(releases), current):
            return
    print(current)


if __name__ == "__main__":
    main()
