"""Apply M6 names and artwork in the disposable, pinned upstream checkout."""

import argparse
import json
from pathlib import Path
import shutil


ASSETS = Path(__file__).resolve().parents[1] / "assets"
# The mobile wordmark and year-end views share the same SVG viewBox.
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
    replace(config, 'appName: "T3 Code"', 'appName: "M6 Remote"')
    replace(config, 'scheme: "t3code"', 'scheme: "m6remote"')
    replace(config, "variant.assets.iosIcon", "variant.assets.appIcon")
    replace(config, 'appleTeamId: "ARK85ZXQ4Z",', '')
    replace(config, "Allow T3 Code to", "Allow M6 Remote to")
    for image in ["assets/prod/black-ios-1024.png", "apps/mobile/assets/splash/welcome-dark.png",
                  "apps/mobile/assets/splash/welcome-light.png"]:
        shutil.copyfile(ASSETS / "remote.png", image)

    components = MOBILE / "src/components"
    replace(components / "CompactBrandTitle.tsx", 'WORDMARK_SUFFIX = "Code"', 'WORDMARK_SUFFIX = "Remote"')
    replace(components / "CompactBrandTitle.tsx", 'T3 Code, Threads', 'M6 Remote, Threads')
    replace(components / "T3Wordmark.tsx", 'accessibilityLabel="T3"', 'accessibilityLabel="M6"')
    (components / "ui/WelcomeIntro.tsx").write_text("""import { Image } from "react-native";
export async function preloadWelcomeArt(_scheme: string) {}
export function WelcomeIntro({ children }: { children: React.ReactNode }) {
  return <><Image source={require("../../../assets/splash/welcome-dark.png")}
    style={{width: 96, height: 96, borderRadius: 22, marginBottom: 24}} />{children}</>;
}
""")
    about = MOBILE / "src/features/settings/SettingsAboutRouteScreen.tsx"
    replace(about, "Rate T3 Code", "M6 Remote (unofficial)")
    replace(about, "storeReviewUrl(storePlatform)", json.dumps(SOURCE))


def nitro():
    project = NITRO / "ios/ReactNitro.xcodeproj/project.pbxproj"
    replace(project, "APP_DISPLAY_NAME = T3Nitro;", 'APP_DISPLAY_NAME = "M6 Remote Nitro";')
    replace(project, "APP_URL_SCHEME = t3nitro;", "APP_URL_SCHEME = m6nitro;")
    replace(project, "com.t3tools.nitrotrial", "rs.m6.remote.nitro")
    app = NITRO / "ios/ReactNitro"
    replace(app / "Info.plist", "Allow T3 Code to", "Allow M6 Remote Nitro to")
    # Xcode discovers this asset catalog through its synchronized project group.
    shutil.rmtree(app / "AppIcon.icon")
    icons = app / "Assets.xcassets/AppIcon.appiconset"
    icons.mkdir()
    shutil.copyfile(ASSETS / "remote-nitro.png", icons / "Icon.png")
    (icons / "Contents.json").write_text(json.dumps({
        "images": [{"idiom": "universal", "platform": "ios", "size": "1024x1024", "filename": "Icon.png"}],
        "info": {"author": "xcode", "version": 1},
    }))
    (app / "Assets.xcassets/T3Wordmark.imageset/wordmark.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="15.5 37 95 57" width="95" height="57">'
        f'<path d="{MARK}" fill-rule="evenodd"/></svg>'
    )
    replace(NITRO / "Modules/T3UIKit/ios/HybridNavigationBarItems.swift", 'string: "Code",', 'string: "Nitro",')
    features = NITRO / "src/features"
    for screen in ("home/HomeScreen.tsx", "settings/SettingsScreen.tsx"):
        replace(features / screen, 'text: "T3 Code"', 'text: "M6 Remote Nitro"')
    shutil.copyfile(ASSETS / "remote-nitro.png", features / "connection/m6.png")
    (features / "connection/WelcomeIntro.tsx").write_text("""import { Image } from "nitro-ui-renderer";
import icon from "./m6.png";
export function WelcomeIntro({ children }: { children: React.ReactNode; width: number; scheme: string }) {
  return <><Image image={icon} resizeMode="contain"
    layout={{width: 96, height: 96, marginBottom: 24}} />{children}</>;
}
""")
    about = features / "settings/AboutScreens.tsx"
    replace(about, "Rate T3 Code", "M6 Remote Nitro (unofficial)")
    replace(about, "storeReviewUrl(storePlatform)", json.dumps(SOURCE))
    replace(about, 'product: "T3 Code" }} for iOS', 'product: "M6 Remote Nitro" }} for iOS')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", choices=["mobile", "mobile-nitro"])
    args = parser.parse_args()
    # Both clients reuse the same path in the year-end recap.
    wrapped = Path("packages/client-runtime/src/state/wrapped.ts")
    original = wrapped.read_text().split("export const T3_WORDMARK_PATH =")[1].split('"')[1]
    for source in (wrapped, MOBILE / "src/components/T3Wordmark.tsx",
                   MOBILE / "src/features/wrapped/wrappedWebBundle.generated.json"):
        replace(source, original, MARK)
    if args.app == "mobile":
        mobile()
        welcome = MOBILE / "src/features/connection/WelcomeRouteScreen.tsx"
        name = "M6 Remote"
    else:
        nitro()
        welcome = NITRO / "src/features/connection/WelcomeScreen.tsx"
        name = "M6 Remote Nitro"
    replace(welcome, 'product: "T3 Code"', f'product: "{name}"')
    replace(welcome, "Sign in once to connect to all your computers.",
            "Unofficial client for T3 Code. Not affiliated with T3 Tools.")
