#!/usr/bin/env python3
"""Refresh the Feather source with release metadata from the configured hosts."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from http.client import HTTPException, HTTPSConnection
import json
import logging
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "apps.config.json"
SOURCE_PATH = ROOT / "source.json"
PAGE_SIZE = 50
VERSION_LIMIT = 5
NOTES_LIMIT = 2000
APP_FIELDS = ("name", "bundleIdentifier", "developerName", "iconURL", "localizedDescription")
APP_PERMISSIONS = {"entitlements": [], "privacy": {}}
OPTIONAL_VERSION_FIELDS = ("buildVersion", "marketingVersion", "minOSVersion", "maxOSVersion")


@dataclass(frozen=True)
class ReleaseHost:
    endpoint: str
    page_size_parameter: str
    accept: str = "application/json"
    token_env: str | None = None


HOSTS = {
    "github": ReleaseHost(
        "https://api.github.com/repos/{repo}/releases",
        "per_page",
        "application/vnd.github+json",
        "GITHUB_TOKEN",
    ),
    "codeberg": ReleaseHost("https://codeberg.org/api/v1/repos/{repo}/releases", "limit"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_text(obj, key, *, optional=False, allow_empty=False):
    value = obj.get(key, "") if optional else obj.get(key)
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{key} must be {'a' if allow_empty else 'a nonempty'} string")
    return value


def require_url(value, key):
    parsed = urlsplit(value)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise ValueError(f"{key} must be an absolute HTTP(S) URL")


def source_metadata(obj):
    if not isinstance(obj, dict):
        raise ValueError("source metadata must be an object")
    metadata = {key: require_text(obj, key) for key in ("name", "identifier")}
    for key in ("iconURL", "website"):
        value = require_text(obj, key, optional=True, allow_empty=True)
        if value:
            require_url(value, key)
            metadata[key] = value
    return metadata


def app_metadata(obj):
    if not isinstance(obj, dict):
        raise ValueError("app metadata must be an object")
    metadata = {
        key: require_text(obj, key, allow_empty=key not in ("name", "bundleIdentifier"))
        for key in APP_FIELDS
    }
    if metadata["iconURL"]:
        require_url(metadata["iconURL"], "iconURL")
    return metadata


def release_date(value):
    published = datetime.fromisoformat(value)
    if published.tzinfo is None:
        raise ValueError("release date must include a timezone")
    return published


def validate_version(version):
    if not isinstance(version, dict):
        raise ValueError("version must be an object")
    require_text(version, "version")
    published = release_date(require_text(version, "date"))
    require_url(require_text(version, "downloadURL"), "downloadURL")
    if type(version.get("size")) is not int or version["size"] < 0:
        raise ValueError("size must be a nonnegative integer")
    require_text(version, "localizedDescription", optional=True, allow_empty=True)
    for key in OPTIONAL_VERSION_FIELDS:
        if key in version:
            require_text(version, key)
    return published


def validate_source(source):
    source_metadata(source)
    apps = source.get("apps")
    if not isinstance(apps, list) or not apps:
        raise ValueError("source must contain at least one app")
    for app in apps:
        app_metadata(app)
        if app.get("appPermissions") != APP_PERMISSIONS:
            raise ValueError(f"{app['name']}: invalid appPermissions")
        versions = app.get("versions")
        if not isinstance(versions, list) or not 1 <= len(versions) <= VERSION_LIMIT:
            raise ValueError(f"{app['name']}: expected one to {VERSION_LIMIT} versions")
        dates = [validate_version(version) for version in versions]
        if dates != sorted(dates, reverse=True):
            raise ValueError(f"{app['name']}: versions must be ordered newest first")
        if len({version["version"] for version in versions}) != len(versions):
            raise ValueError(f"{app['name']}: duplicate versions")


def fetch_releases(host, repo):
    headers = {"Accept": host.accept, "User-Agent": "ipa-source-release-updater"}
    if host.token_env and (token := os.getenv(host.token_env)):
        headers["Authorization"] = f"Bearer {token}"

    page = 1
    while True:
        query = urlencode({host.page_size_parameter: PAGE_SIZE, "page": page})
        request = Request(f"{host.endpoint.format(repo=repo)}?{query}", headers=headers)
        with urlopen(request, timeout=30) as response:
            releases = json.load(response)
        if not isinstance(releases, list):
            raise ValueError("release API did not return a list")
        yield from releases
        if len(releases) < PAGE_SIZE:
            return
        page += 1


def release_notes(body):
    if body is None:
        return ""
    if not isinstance(body, str):
        raise ValueError("release notes must be a string")
    notes = body.strip()
    if len(notes) > NOTES_LIMIT:
        return notes[: NOTES_LIMIT - 1].rstrip() + "…"
    return notes


def latest_versions(candidates):
    versions = {}
    for _, entry in sorted(candidates, key=lambda candidate: candidate[0], reverse=True):
        versions.setdefault(entry["version"], entry)
        if len(versions) == VERSION_LIMIT:
            break
    return list(versions.values())


def get_source_versions(app):
    url = require_text(app, "sourceURL")
    require_url(url, "sourceURL")
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "ipa-source-release-updater"})
    with urlopen(request, timeout=30) as response:
        source = json.load(response)
    if not isinstance(source, dict) or not isinstance(source.get("apps"), list):
        raise ValueError("upstream source must contain an apps array")
    listing = next(
        (item for item in source["apps"]
         if isinstance(item, dict) and item.get("bundleIdentifier") == app["bundleIdentifier"]),
        None,
    )
    if listing is None or not isinstance(listing.get("versions"), list):
        raise ValueError("upstream source has no versions for this bundle identifier")

    candidates = []
    for version in listing["versions"]:
        try:
            if not isinstance(version, dict):
                raise ValueError("version must be an object")
            date = require_text(version, "date")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                date += "T00:00:00Z"
            entry = {
                "version": version.get("version"),
                "date": date,
                "downloadURL": version.get("downloadURL"),
                "size": version.get("size"),
                "localizedDescription": release_notes(version.get("localizedDescription")),
            }
            for key in OPTIONAL_VERSION_FIELDS:
                if key in version:
                    entry[key] = version[key]
            candidates.append((validate_version(entry), entry))
        except ValueError as error:
            logging.warning("%s: skipping upstream source version: %s", app["name"], error)
    return latest_versions(candidates)


def get_stremio_versions(app):
    versions = get_source_versions(app)
    if not versions:
        return []

    latest = versions[0]
    version = latest["version"]
    build = require_text(latest, "buildVersion")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version) or not re.fullmatch(r"[0-9]+", build):
        raise ValueError("unexpected Stremio version or build number")

    # The official listing links to PAL manifests. Stremio hosts the plain iOS IPA alongside them.
    host = "dl.strem.io"
    path = f"/apple/{version}b{build}/ios/stremio_iOS.ipa"
    with closing(HTTPSConnection(host, timeout=30)) as connection:
        connection.request("HEAD", path)
        with connection.getresponse() as response:
            if response.status != 200:
                raise ValueError(f"Stremio iOS IPA returned HTTP {response.status}")
            if response.headers.get_content_type() not in {
                "application/octet-stream", "binary/octet-stream", "application/zip", "application/x-itunes-ipa"
            }:
                raise ValueError("Stremio iOS download did not return an IPA content type")
            size = int(response.getheader("Content-Length", "0"))
            if size <= 0:
                raise ValueError("Stremio iOS IPA size is unavailable")

    return [{**latest, "downloadURL": f"https://{host}{path}", "size": size}]


def get_versions(app):
    if app.get("host") == "stremio":
        return get_stremio_versions(app)
    if "sourceURL" in app:
        return get_source_versions(app)
    host_name = require_text(app, "host")
    host = HOSTS.get(host_name)
    if host is None:
        raise ValueError(f"unsupported release host {host_name!r}")
    repo = require_text(app, "repo")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII) or {".", ".."}.intersection(repo.split("/")):
        raise ValueError("repo must be in owner/repo format")
    pattern = re.compile(require_text(app, "assetPattern"), re.IGNORECASE)
    prerelease = app.get("prerelease")
    if prerelease is not None and not isinstance(prerelease, bool):
        raise ValueError("prerelease must be a boolean")
    candidates = []
    for release in fetch_releases(host, repo):
        if not isinstance(release, dict):
            logging.warning("%s: skipping malformed release", app["name"])
            continue
        if release.get("draft"):
            continue
        if prerelease is not None and release.get("prerelease") is not prerelease:
            continue
        tag = release.get("tag_name")
        try:
            tag_version = require_text(release, "tag_name").removeprefix("v")
            assets = release.get("assets", [])
            if not isinstance(assets, list):
                raise ValueError("assets must be a list")
            for asset in assets:
                if not isinstance(asset, dict) or not isinstance(asset.get("name"), str):
                    continue
                match = pattern.search(asset["name"])
                if match:
                    break
            else:
                raise ValueError("no asset matched assetPattern")
            fields = match.groupdict()
            entry = {
                "version": fields.get("version") or tag_version,
                "date": release.get("published_at"),
                "downloadURL": asset.get("browser_download_url"),
                "size": asset.get("size"),
                "localizedDescription": release_notes(release.get("body")),
            }
            if fields.get("buildVersion"):
                entry["buildVersion"] = fields["buildVersion"]
            if entry["version"] != tag_version:
                entry["marketingVersion"] = tag_version
            if "minOSVersion" in app:
                entry["minOSVersion"] = app["minOSVersion"]
            candidates.append((validate_version(entry), entry))
        except ValueError as error:
            logging.warning("%s release %r: %s", app["name"], tag, error)

    return latest_versions(candidates)


def previous_versions():
    try:
        source = read_json(SOURCE_PATH)
        validate_source(source)
    except FileNotFoundError:
        return {}
    except (ValueError, OSError) as error:
        logging.warning("Cannot use previous source.json: %s", error)
        return {}
    return {(app["name"], app["bundleIdentifier"]): app["versions"] for app in source["apps"]}


def update():
    config = read_json(CONFIG_PATH)
    if not isinstance(config, dict) or not isinstance(config.get("apps"), list):
        raise ValueError("apps.config.json must contain a source object and an apps array")
    source = source_metadata(config.get("source"))
    apps = []
    cached = previous_versions()

    for index, app in enumerate(config["apps"], start=1):
        try:
            metadata = app_metadata(app)
            version_limit = app.get("versionLimit", VERSION_LIMIT)
            if type(version_limit) is not int or not 1 <= version_limit <= VERSION_LIMIT:
                raise ValueError(f"versionLimit must be an integer from 1 to {VERSION_LIMIT}")
        except ValueError as error:
            logging.warning("Skipping app config entry %d: %s", index, error)
            continue

        name = metadata["name"]
        try:
            versions = get_versions(app)
        except (OSError, HTTPException, ValueError, re.error) as error:
            logging.warning("%s: could not read releases: %s", name, error)
            versions = []
        if not versions:
            versions = cached.get((name, metadata["bundleIdentifier"]))
            if not versions:
                logging.warning("%s: skipping app because it has no usable releases or cached versions", name)
                continue
            logging.warning("%s: keeping previously published versions", name)

        versions = versions[:version_limit]
        logging.info("%s: %d version(s), latest %s", name, len(versions), versions[0]["version"])
        apps.append({**metadata, "versions": versions, "appPermissions": APP_PERMISSIONS})

    source["apps"] = apps
    validate_source(source)
    output = (json.dumps(source, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if SOURCE_PATH.exists() and SOURCE_PATH.read_bytes() == output:
        logging.info("source.json is up to date")
        return
    with TemporaryDirectory(dir=SOURCE_PATH.parent) as directory:
        staged = Path(directory) / SOURCE_PATH.name
        staged.write_bytes(output)
        staged.replace(SOURCE_PATH)
    logging.info("Updated source.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate source.json without fetching releases")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.check:
            validate_source(read_json(SOURCE_PATH))
            logging.info("source.json is valid")
        else:
            update()
    except (ValueError, OSError) as error:
        logging.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
