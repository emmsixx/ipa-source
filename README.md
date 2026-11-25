<p align="center">
  <img src="assets/icon.svg" width="84" height="84" alt="">
</p>

<h1 align="center">M6’s IPA Source</h1>

<p align="center">A personal Feather source that refreshes every six hours.</p>

<p align="center">
  <a href="https://altdirect.app/?url=https%3A%2F%2Femmsixx.github.io%2Fipa-source%2Fsource.json&amp;r=feather">
    <img src="https://img.shields.io/badge/Add%20to%20Feather-0C7C63?style=for-the-badge" alt="Add to Feather">
  </a>
</p>

<p align="center">Or paste <code>https://emmsixx.github.io/ipa-source/source.json</code> into <strong>Sources → +</strong> in Feather.</p>

## Apps

| App | What it is |
| --- | --- |
| <img src="https://raw.githubusercontent.com/ra1ncord/rain/main/src/assets/rain.png" width="24" alt=""> **[Rain](https://github.com/ra1ncord/RainTweak/releases)** | Discord with the Rain tweak |
| <img src="https://raw.githubusercontent.com/C0C0B01/Kettu/main/src/assets/icons/kettu.png" width="24" alt=""> **[Kettu](https://github.com/C0C0B01/KettuTweak/releases)** | Discord with the Kettu tweak |
| <img src="https://gorlev.github.io/stremio-altstore/stremio-icon-512.png" width="24" alt=""> **[Stremio](https://github.com/gorlev/stremio-altstore)** | Media player for iPhone and iPad |
| <img src="https://raw.githubusercontent.com/itzzace/ytkace/main/SafariExtension/Resources/images/icon-128.png" width="24" alt=""> **[YTKACE](https://github.com/itzzace/ytkace)** | YouTube with SponsorBlock and background playback · iOS 17+ |

Rain and Kettu share Discord’s bundle ID. Change one in Feather when signing to install both. AltStore Classic requires unique bundle IDs in a source.

<details>
<summary>Manage this source</summary>

Copy an entry in [apps.config.json](apps.config.json) and set the app’s original bundle ID. Match the IPA filename with `assetPattern` for GitHub or Codeberg releases, or use `sourceURL` to import versions from another AltStore-format feed.

Run [Update IPA source](https://github.com/emmsixx/ipa-source/actions/workflows/update.yml) to refresh Pages immediately. To generate and validate locally, run `python3 scripts/update.py` and `python3 scripts/update.py --check`.

</details>
