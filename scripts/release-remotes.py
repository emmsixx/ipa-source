#!/usr/bin/env python3
"""Verify both unsigned iOS archives from a single build before publishing them."""

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from update import CONFIG_PATH, read_json


def verify(ipa, app, version):
    with ZipFile(ipa) as archive:
        files = archive.namelist()
        manifests = [p for p in files if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", p)]
        if len(manifests) != 1 or archive.testzip() is not None:
            raise ValueError(f"{ipa.name}: expected one intact app")
        manifest = manifests[0]
        root = manifest.removesuffix("Info.plist")
        info = plistlib.loads(archive.read(manifest))
        expected = {
            "CFBundleIdentifier": app["bundleIdentifier"],
            "CFBundleDisplayName": app["name"],
            "CFBundleShortVersionString": version,
            "MinimumOSVersion": app["minOSVersion"],
            "CFBundleSupportedPlatforms": ["iPhoneOS"],
            "UIDeviceFamily": [1, 2],
        }
        for field, value in expected.items():
            if info.get(field) != value:
                raise ValueError(f"{ipa.name}: unexpected {field} {info.get(field)!r}")
        if any(p.endswith("embedded.mobileprovision") or "/PlugIns/" in p for p in files):
            raise ValueError(f"{ipa.name}: found a provisioning profile or extension")
        if not any(root + name in files for name in ("main.jsbundle", "main.hbc")):
            raise ValueError(f"{ipa.name}: missing bundled JavaScript")
        with archive.open(root + info["CFBundleExecutable"]) as executable:
            # Little-endian Mach-O 64-bit magic, followed by CPU_TYPE_ARM64.
            if executable.read(8) != bytes.fromhex("cf fa ed fe 0c 00 00 01"):
                raise ValueError(f"{ipa.name}: expected an ARM64 executable")
        if b"T3 Tools" not in archive.read(root + "T3Code-LICENSE.txt"):
            raise ValueError(f"{ipa.name}: missing upstream notice")
    with ipa.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    print(f"{ipa.name} {version}  SHA-256 {digest}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", type=int)
    parser.add_argument("--publish", action="store_true", help="publish the verified pair to GitHub Releases")
    args = parser.parse_args()
    run_id = str(args.run_id)
    run = json.loads(subprocess.check_output([
        "gh", "run", "view", run_id, "--json", "workflowName,headBranch,headSha,number,conclusion,url",
    ]))
    if (run["workflowName"] != "Build both iOS remotes" or
            run["headBranch"] != "main" or run["conclusion"] != "success"):
        parser.error("expected a successful remotes build from main")
    workflow = subprocess.check_output([
        "git", "show", f"{run['headSha']}:.github/workflows/build-remotes.yml",
    ], text=True)
    upstream = re.search(r"repository: pingdotgg/t3code\s+ref: ([0-9a-f]{40})\b", workflow)
    if not upstream:
        parser.error("expected an upstream commit pinned in the build workflow")
    version = f"1.0.{run['number']}"
    apps = {entry["name"]: entry for entry in read_json(CONFIG_PATH)["apps"]}
    with TemporaryDirectory() as tmp:
        subprocess.run(["gh", "run", "download", run_id, "--dir", tmp], check=True)
        files = [Path(tmp) / "mobile/M6Remote.ipa", Path(tmp) / "mobile-nitro/M6RemoteNitro.ipa"]
        for ipa, name in zip(files, ("M6 Remote", "M6 Remote Nitro")):
            verify(ipa, apps[name], version)
        if args.publish:
            notes = (
                "Unofficial builds of the standard and Nitro clients for T3 Code. "
                "Built by M6, independent of T3 Tools. Sign the IPA in Feather and pair directly. "
                "Widgets, share extensions and push notifications are unavailable.\n\n"
                f"Source https://github.com/pingdotgg/t3code/commit/{upstream[1]}\n"
                f"Build {run['url']}"
            )
            subprocess.run([
                "gh", "release", "create", f"v{version}", "--target", run["headSha"],
                "--title", f"M6 Remote and M6 Remote Nitro {version}", "--notes", notes, *files,
            ], check=True)


if __name__ == "__main__":
    main()
