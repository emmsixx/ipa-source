#!/usr/bin/env python3
"""Verify both unsigned iOS archives from a single build before publishing them."""

import argparse
import hashlib
import json
import os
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
            "CFBundleDisplayName": app["bundleDisplayName"],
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
    parser.add_argument("--publish", metavar="UPSTREAM_SHA",
                        help="publish the verified pair from the active Actions run")
    args = parser.parse_args()
    run_id = str(args.run_id)
    run = json.loads(subprocess.check_output([
        "gh", "run", "view", run_id, "--json", "workflowName,headBranch,headSha,number,conclusion,url",
    ]))
    if run["workflowName"] != "Build both iOS remotes" or run["headBranch"] != "main":
        parser.error("expected a remotes build from main")
    if args.publish:
        # Only the workflow can publish. Its check job selects the commit before
        # either app runs, and the publish job depends on both builds succeeding.
        if (run_id != os.getenv("GITHUB_RUN_ID") or run["headSha"] != os.getenv("GITHUB_SHA")
                or not re.fullmatch("[0-9a-f]{40}", args.publish)):
            parser.error("expected the current run and its selected upstream revision")
    elif run["conclusion"] != "success":
        parser.error("expected a successful build")
    version = f"1.0.{run['number']}"
    apps = {
        entry["bundleIdentifier"]: entry
        for entry in read_json(CONFIG_PATH)["apps"] if "bundleDisplayName" in entry
    }
    with TemporaryDirectory() as tmp:
        files = []
        # Bundle IDs and release filenames stay stable across display name changes.
        for artifact, bundle in (("mobile", "rs.m6.remote"), ("mobile-nitro", "rs.m6.remote.nitro")):
            directory = Path(tmp) / artifact
            subprocess.run(["gh", "run", "download", run_id, "--name", artifact, "--dir", directory], check=True)
            app = apps[bundle]
            ipa, = directory.glob("*.ipa")
            if not re.fullmatch(app["assetPattern"], ipa.name):
                raise ValueError(f"{ipa.name}: unexpected filename for {bundle}")
            verify(ipa, app, version)
            files.append(ipa)
        if args.publish:
            notes = (
                "Unofficial builds of the standard and Nitro clients for T3 Code. "
                "Built by M6, independent of T3 Tools. Sign the IPA in Feather and pair directly. "
                "Widgets, share extensions and push notifications are unavailable.\n\n"
                f"Source https://github.com/pingdotgg/t3code/commit/{args.publish}\n"
                f"Build {run['url']}"
            )
            subprocess.run([
                "gh", "release", "create", f"v{version}", "--target", run["headSha"],
                "--title", f"T3 Code and T3 Code Nitro {version} (Unofficial)", "--notes", notes, *files,
            ], check=True)


if __name__ == "__main__":
    main()
