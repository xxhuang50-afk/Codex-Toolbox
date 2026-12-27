#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source ./mac_env.sh
require_apple_silicon
ensure_env .buildvenv requirements-build.txt
PY="$PWD/.buildvenv/bin/python"
VERSION=$("$PY" ../verify_release.py)
"$PY" -m unittest discover -v
"$PY" -m unittest discover -s ../tests -v
"$PY" collect_notices.py
"$PY" freeze.py
APP="$PWD/dist/VideoNotes.app"
test "$(lipo -archs "$APP/Contents/MacOS/VideoNotes")" = arm64
# PyInstaller sets 0.0.0 by default. Reseal the outer bundle after changing Info.plist.
plutil -replace CFBundleShortVersionString -string "$VERSION" "$APP/Contents/Info.plist"
plutil -replace CFBundleVersion -string "$VERSION" "$APP/Contents/Info.plist"
codesign --force --sign - --timestamp=none "$APP"
codesign --verify --deep --strict "$APP"
STAGE=$(mktemp -d)
MOUNTED=0
cleanup() {
    if [[ "$MOUNTED" == 1 ]]; then
        hdiutil detach "$STAGE/mount" || return 1
    fi
    rm -rf "$STAGE"
}
trap cleanup EXIT
OUT="$STAGE/VideoNotes Local"
mkdir -p "$OUT" release "$STAGE/mount"
ditto "$APP" "$OUT/VideoNotes.app"
cp README.md LICENSE THIRD_PARTY_NOTICES.txt THIRD_PARTY.md demo.srt "$OUT/"
if find "$OUT" -type f | grep -Ei '\.(onnx|bin|mp4|wav|flac|whl|gguf)$|libavcodec'; then exit 1; fi
ditto -c -k --sequesterRsrc --keepParent "$OUT" "$STAGE/portable.zip"
ln -s /Applications "$OUT/Applications"
hdiutil create -volname "VideoNotes Local" -srcfolder "$OUT" -format UDZO "$STAGE/app.dmg"
hdiutil verify "$STAGE/app.dmg"
ditto -x -k "$STAGE/portable.zip" "$STAGE/extracted"
verify_copy() {
    local app="$1" report="$STAGE/$2.json"
    shift 2
    codesign --verify --deep --strict "$app"
    test "$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")" = "$VERSION"
    "$app/Contents/MacOS/VideoNotes" --self-test "$report" "$@" || { cat "$report"; exit 1; }
    cat "$report"
    "$PY" -c 'import sys,json; sys.exit(0 if json.load(open(sys.argv[1]))["success"] else 1)' "$report"
}
hdiutil attach -readonly -nobrowse -mountpoint "$STAGE/mount" "$STAGE/app.dmg"
MOUNTED=1
verify_copy "$STAGE/mount/VideoNotes.app" dmg
hdiutil detach "$STAGE/mount"
MOUNTED=0
PORTABLE="$STAGE/extracted/VideoNotes Local/VideoNotes.app"
if [[ "${VIDEONOTES_TEST_SPEECH:-0}" == 1 ]]; then
    "$PY" ../prepare_smoke.py macOS "$STAGE/speech"
    verify_copy "$PORTABLE" portable --speech-model "$STAGE/speech/model" --speech-fixture "$STAGE/speech/jfk.flac"
else
    verify_copy "$PORTABLE" portable
fi
mv "$STAGE/app.dmg" release/VideoNotes_macOS_arm64.dmg
mv "$STAGE/portable.zip" release/VideoNotes_macOS_arm64_Portable.zip
(cd release && shasum -a 256 VideoNotes_macOS_arm64.dmg VideoNotes_macOS_arm64_Portable.zip > SHA256SUMS_macOS_arm64.txt)
"$PY" ../verify_release.py --assets release --target macOS
