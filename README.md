<p align="center">
  <img src="assets/icon.png" width="84" height="84" alt="">
</p>

<h1 align="center">M6’s IPA Source</h1>

<p align="center"><a href="https://ipa.m6.rs/">Browse the source</a> · Refreshes every six hours</p>

<p align="center">
  <a href="https://altdirect.app/?url=https%3A%2F%2Fipa.m6.rs%2Fsource.json&amp;r=feather">
    <img src="https://img.shields.io/badge/Add%20to%20Feather-262626?style=for-the-badge" alt="Add to Feather">
  </a>
</p>

<p align="center">Or paste <code>https://ipa.m6.rs/source.json</code> into <strong>Sources → +</strong> in Feather.</p>

## Apps

| App | What it is |
| --- | --- |
| <img src="https://raw.githubusercontent.com/ra1ncord/rain/main/src/assets/rain.png" width="24" alt=""> **[Rain](https://github.com/ra1ncord/RainTweak/releases)** | Discord with the Rain tweak |
| <img src="https://raw.githubusercontent.com/C0C0B01/Kettu/main/src/assets/icons/kettu.png" width="24" alt=""> **[Kettu](https://github.com/C0C0B01/KettuTweak/releases)** | Discord with the Kettu tweak |
| <img src="https://www.stremio.com/website/stremio-purple-small.png" width="24" alt=""> **[Stremio](https://www.stremio.com/downloads)** | Media player for iPhone and iPad |
| <img src="https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/3c/40/e9/3c40e960-3fc8-beba-ad9a-b71ac5c9e59d/logo_youtube_2024_q4_color-0-0-1x_U007emarketing-0-0-0-7-0-0-0-85-220.png/512x512bb.jpg" width="24" alt=""> **[YTKACE](https://github.com/itzzace/ytkace)** | YouTube with SponsorBlock and background playback · iOS 17+ |
| <img src="https://osu.ppy.sh/images/favicon/apple-touch-icon.png" width="24" alt=""> **[osu!lazer](https://github.com/ppy/osu/releases)** | Open-source rhythm game for iPhone and iPad |
| <img src="assets/remote.png" width="24" alt=""> **[T3 Code (Unofficial)](https://github.com/emmsixx/ipa-source/releases)** | [Standard client](https://github.com/pingdotgg/t3code/tree/main/apps/mobile) · Installs as M6 Remote · iOS 18+ |
| <img src="assets/remote-nitro.png" width="24" alt=""> **[T3 Code Nitro (Unofficial)](https://github.com/emmsixx/ipa-source/releases)** | [Nitro UI client](https://github.com/pingdotgg/t3code/tree/main/apps/mobile-nitro) · Installs as M6 Remote Nitro · iOS 17+ |

Both clients are unofficial builds from [T3 Code](https://github.com/pingdotgg/t3code), independent of T3 Tools. The M6 names and icons follow [T3’s public distribution policy](https://github.com/pingdotgg/t3code/blob/main/TRADEMARK.md). The separate bundle IDs let you install both. Sign each IPA in Feather and pair directly with your computer by QR code or address.

These sideloaded builds omit widgets and share extensions. Push notifications and Apple sign-in require capabilities unavailable here. Updates come through Feather, with Expo over-the-air updates disabled.

Rain and Kettu share Discord’s bundle ID. Change one in Feather when signing to install both. AltStore Classic requires unique bundle IDs in a source.

<details>
<summary>Manage this source</summary>

Copy an entry in [apps.config.json](apps.config.json) and set the app’s original bundle ID. Match the IPA filename with `assetPattern` for GitHub or Codeberg releases, or use `sourceURL` to import versions from another AltStore-format feed.

Run [Update IPA source](https://github.com/emmsixx/ipa-source/actions/workflows/update.yml) to refresh Pages immediately. To generate and validate locally, run `python3 scripts/update.py` and `python3 scripts/update.py --check`.

### Automatic builds of the standard and Nitro clients

[Build both iOS remotes](https://github.com/emmsixx/ipa-source/actions/workflows/build-remotes.yml) checks `pingdotgg/t3code` on `main` every 30 minutes. The [change detector](scripts/check-remotes.py) compares both mobile apps, shared packages and build inputs with the last published pair. Pushes between checks are combined. Unrelated changes skip the Mac jobs.

Both apps build unsigned from the same upstream commit without Apple credentials. A separate job verifies both IPAs before publishing a single release and refreshing the feed. Each release links the exact upstream commit and workflow run. Versions use `1.0.<run number>`, so skipped checks can leave gaps.

To check immediately, run the workflow on `main`. Select **Rebuild both apps** to force a new release after changing the packaging scripts. To verify a completed build locally, use Python 3.11+ and the GitHub CLI to run `python3 scripts/release-remotes.py RUN_ID` with the numeric ID from the run URL while the artifacts are available.

</details>

## License

The source code is available under the [MIT License](LICENSE). Each M6 client includes the [upstream MIT license](https://github.com/pingdotgg/t3code/blob/main/LICENSE). The bundled Instrument Serif font uses the [SIL Open Font License](assets/instrument-serif-OFL.txt). The listed apps and their icons remain subject to their respective owners’ terms.
