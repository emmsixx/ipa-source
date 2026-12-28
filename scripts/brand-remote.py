"""Configure the sideloaded clients and identify both builds as unofficial."""

import argparse
import json
from pathlib import Path
import subprocess


# M6 artwork for the welcome animation and year-end recap.
MARK = ("M16 93V37H30L41 59L52 37H66V93H53V60L41 83L29 60V93Z"
        "M103 37L88 56C101 53 110 61 110 74C110 86 101 94 90 94C78 94 70 86 70 74"
        "C70 66 74 59 80 51L90 37ZM90 66A8.5 8.5 0 1 0 90 83A8.5 8.5 0 1 0 90 66")
SOURCE = "https://github.com/emmsixx/ipa-source"
MOBILE = Path("apps/mobile")
NITRO = Path("apps/mobile-nitro")


def replace(path, before, after):
    content = path.read_text()
    if before not in content:
        raise ValueError(f"Upstream changed, review {path} before packaging")
    path.write_text(content.replace(before, after))


def mobile():
    config = MOBILE / "app.config.ts"
    replace(config, 'scheme: "t3code"', 'scheme: "m6remote"')
    replace(config, 'appleTeamId: "ARK85ZXQ4Z",', '')

    about = MOBILE / "src/features/settings/SettingsAboutRouteScreen.tsx"
    replace(about, "Rate T3 Code", "T3 Code (unofficial)")
    replace(about, "storeReviewUrl(storePlatform)", json.dumps(SOURCE))


def nitro():
    project = NITRO / "ios/ReactNitro.xcodeproj/project.pbxproj"
    replace(project, "APP_DISPLAY_NAME = T3Nitro;", 'APP_DISPLAY_NAME = "T3 Code Nitro";')
    replace(project, "APP_URL_SCHEME = t3nitro;", "APP_URL_SCHEME = m6nitro;")
    replace(project, "com.t3tools.nitrotrial", "rs.m6.remote.nitro")
    app = NITRO / "ios/ReactNitro"
    replace(app / "Info.plist", "Allow T3 Code to", "Allow T3 Code Nitro to")
    replace(NITRO / "Modules/T3UIKit/ios/HybridNavigationBarItems.swift", 'string: "Code",', 'string: "Code Nitro",')
    features = NITRO / "src/features"
    for screen in ("home/HomeScreen.tsx", "settings/SettingsScreen.tsx"):
        replace(features / screen, 'text: "T3 Code"', 'text: "T3 Code Nitro"')
    about = features / "settings/AboutScreens.tsx"
    replace(about, "Rate T3 Code", "T3 Code Nitro (unofficial)")
    replace(about, "storeReviewUrl(storePlatform)", json.dumps(SOURCE))
    replace(about, 'product: "T3 Code" }} for iOS', 'product: "T3 Code Nitro" }} for iOS')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", choices=["mobile", "mobile-nitro"])
    args = parser.parse_args()
    # Keep both upstream WelcomeIntro implementations and their shared motion.
    subprocess.run(["node", Path(__file__).with_name("welcome-art.mjs"), MARK], check=True)
    # Both clients reuse the same path in the year-end recap.
    wrapped = Path("packages/client-runtime/src/state/wrapped.ts")
    original = wrapped.read_text().split("export const T3_WORDMARK_PATH =")[1].split('"')[1]
    for source in (wrapped, MOBILE / "src/features/wrapped/wrappedWebBundle.generated.json"):
        replace(source, original, MARK)
    if args.app == "mobile":
        mobile()
        welcome = MOBILE / "src/features/connection/WelcomeRouteScreen.tsx"
    else:
        nitro()
        welcome = NITRO / "src/features/connection/WelcomeScreen.tsx"
        replace(welcome, 'product: "T3 Code"', 'product: "T3 Code Nitro"')
    replace(welcome, "Sign in once to connect to all your computers.",
            "Unofficial client for T3 Code. Not affiliated with T3 Tools.")
