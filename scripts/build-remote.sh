#!/usr/bin/env bash
# Run in a clean upstream checkout on an Apple silicon Mac with Xcode 27.
set -euo pipefail
scripts=$(cd "$(dirname "$0")" && pwd)
app=$1
version=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export NODE_BINARY=$(command -v node)
export CI=1

case "$app" in
  mobile)
    name=M6Remote
    bundle=rs.m6.remote
    export APP_VARIANT=production T3CODE_IOS_PERSONAL_TEAM=1
    export T3CODE_IOS_PERSONAL_TEAM_BUNDLE_ID="$bundle" T3CODE_MOBILE_VERSION="$version"
    export T3CODE_MOBILE_UPDATES_ENABLED=0 EXPO_NO_GIT_STATUS=1 EXPO_NO_TELEMETRY=1
    python3 "$scripts/brand-remote.py" "$app"
    (cd apps/mobile && vp exec expo prebuild --clean --platform ios --no-install && cd ios && pod install)
    project=(-workspace apps/mobile/ios/M6Remote.xcworkspace -scheme M6Remote)
    ;;
  mobile-nitro)
    name=M6RemoteNitro
    bundle=rs.m6.remote.nitro
    vp run --filter @t3tools/mobile-nitro prepare:native
    python3 "$scripts/brand-remote.py" "$app"
    project=(-project apps/mobile-nitro/ios/ReactNitro.xcodeproj -scheme ReactNitro)
    ;;
  *) exit 2 ;;
esac

xcodebuild -version
xcodebuild build "${project[@]}" -configuration Release -destination 'generic/platform=iOS' \
  -derivedDataPath "$work/build" -quiet CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY='' DEVELOPMENT_TEAM='' MARKETING_VERSION="$version" \
  CURRENT_PROJECT_VERSION="$GITHUB_RUN_NUMBER.$GITHUB_RUN_ATTEMPT"

mkdir -p "$work/Payload" "$RUNNER_TEMP/packages"
products=("$work"/build/Build/Products/Release-iphoneos/*.app)
[[ ${#products[@]} == 1 && -d "${products[0]}" ]]
target="$work/Payload/$(basename "${products[0]}")"
ditto --norsrc --noextattr --noqtn "${products[0]}" "$target"
# Widget and share extensions require the upstream team's shared App Group.
rm -rf "$target/PlugIns"
cp LICENSE "$target/T3Code-LICENSE.txt"
plist="$target/Info.plist"
[[ $(plutil -extract CFBundleIdentifier raw "$plist") == "$bundle" ]]
[[ $(plutil -extract CFBundleShortVersionString raw "$plist") == "$version" ]]
[[ $(plutil -extract CFBundleSupportedPlatforms.0 raw "$plist") == iPhoneOS ]]
exe="$target/$(plutil -extract CFBundleExecutable raw "$plist")"
xcrun lipo "$exe" -verify_arch arm64
if codesign -d "$exe" 2>/dev/null; then
  echo "Expected an unsigned binary" >&2
  exit 1
fi
(cd "$work" && ditto -c -k --norsrc --keepParent Payload "$RUNNER_TEMP/packages/$name.ipa")
