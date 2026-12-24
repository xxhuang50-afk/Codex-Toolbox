#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source ./mac_env.sh
require_apple_silicon
ensure_env .buildvenv requirements-build.txt
PY="$PWD/.buildvenv/bin/python"
"$PY" -m unittest discover -v
"$PY" collect_notices.py
"$PY" freeze.py
APP="$PWD/dist/VideoNotes.app"
test "$(lipo -archs "$APP/Contents/MacOS/VideoNotes")" = arm64
codesign --verify --deep --strict "$APP"
codesign -dv "$APP"
STAGE=$(mktemp -d)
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
    codesign --verify --deep --strict "$1"
    "$1/Contents/MacOS/VideoNotes" --self-test "$STAGE/$2.json" "${@:3}" || { cat "$STAGE/$2.json"; exit 1; }
    cat "$STAGE/$2.json"
    "$PY" -c 'import sys,json; assert json.load(open(sys.argv[1]))["success"]' "$STAGE/$2.json"
}
hdiutil attach -readonly -nobrowse -mountpoint "$STAGE/mount" "$STAGE/app.dmg"
trap 'hdiutil detach "$STAGE/mount"' EXIT
verify_copy "$STAGE/mount/VideoNotes.app" dmg
hdiutil detach "$STAGE/mount"
trap - EXIT
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    curl --fail -LsS --retry 3 https://raw.githubusercontent.com/openai/whisper/main/tests/jfk.flac -o "$STAGE/jfk.flac"
    echo "63a4b1e4c1dc655ac70961ffbf518acd249df237e5a0152faae9a4a836949715  $STAGE/jfk.flac" | shasum -a 256 -c -
    "$PY" -c 'from speech_runtime import *; p=Path(sys.argv[1]); fetch_wheels(p,print); download_default_model(p,print)' "$STAGE/model"
    verify_copy "$STAGE/extracted/VideoNotes Local/VideoNotes.app" portable --speech-model "$STAGE/model" --speech-fixture "$STAGE/jfk.flac"
else
    verify_copy "$STAGE/extracted/VideoNotes Local/VideoNotes.app" portable
fi
mv "$STAGE/app.dmg" release/VideoNotes_macOS_arm64.dmg
mv "$STAGE/portable.zip" release/VideoNotes_macOS_arm64_Portable.zip
cd release
shasum -a 256 VideoNotes_macOS_arm64* > SHA256SUMS_macOS_arm64.txt
shasum -a 256 -c SHA256SUMS_macOS_arm64.txt
