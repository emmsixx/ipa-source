<img src="assets/icon.svg" width="64" height="64" alt="">

# ipa-source

In Feather, open **Sources**, tap **+**, and paste this URL.

```text
https://emmsixx.github.io/ipa-source/source.json
```

## Add an app

Add an object to the `apps` array in [`apps.config.json`](apps.config.json). Set `host` to `github` or `codeberg` and `repo` to `owner/repository`. Use the repository that publishes the prepatched IPA as a release asset.

```json
{
  "name": "Example",
  "host": "github",
  "repo": "owner/repository",
  "assetPattern": "\\.ipa$",
  "bundleIdentifier": "com.example.app",
  "developerName": "Example Developer",
  "iconURL": "https://example.com/icon.png",
  "localizedDescription": "Example app for iOS."
}
```

`assetPattern` is a case-insensitive regular expression matched against asset filenames. If a release contains multiple IPAs, use an anchored pattern to select the right one, such as `^Example-iOS\\.ipa$` in JSON. The updater uses the first matching asset per release. Keep the app's original bundle ID.

Commit the config to the default branch. In GitHub, open **Actions → Update IPA source → Run workflow**, or wait for the next six-hour refresh. Drafts are skipped, prereleases are included, and the five newest matching versions are kept by publication date. If a fetch fails or returns zero usable releases, the updater keeps that app's previously published versions when available.

Run these commands locally with Python 3.11 or newer to regenerate and validate the feed.

```sh
python3 scripts/update.py
python3 scripts/update.py --check
```

## Upstream releases

- **Rain** uses [ra1ncord/RainTweak on GitHub](https://github.com/ra1ncord/RainTweak/releases). The [Rain project on Codeberg](https://codeberg.org/raincord/rain) names RainTweak as its iOS release channel. The latest Codeberg release entries lacked IPA assets when checked, while the maintainers' GitHub releases include `RainTweak.ipa`.
- **Kettu** uses [C0C0B01/KettuTweak on GitHub](https://github.com/C0C0B01/KettuTweak/releases). The [Kettu project](https://codeberg.org/cocobo1/Kettu) links directly to KettuTweak for iOS, and its releases include `KettuTweak.ipa`.

Both apps retain Discord's `com.hammerandchisel.discord` bundle ID. To install both, give one a different bundle ID in Feather's signing options. The feed uses AltStore's JSON format, including `appPermissions`. AltStore Classic enforces unique bundle IDs and rejects this combined feed. [AltStore source specification](https://faq.altstore.io/developers/make-a-source).

## GitHub Pages

The workflow publishes the repository-root `source.json` through **Settings → Pages → GitHub Actions**. It commits only changes to the generated JSON and deploys directly in the same workflow, using the default `GITHUB_TOKEN`. All IPA links point to upstream release assets. On a fork, enable GitHub Actions as the Pages source and use the fork's URL.
