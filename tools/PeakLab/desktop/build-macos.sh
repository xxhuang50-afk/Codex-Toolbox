#!/bin/bash
# Build from a native ARM64 CPython venv with desktop/requirements.txt installed.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1 MPLBACKEND=Agg
python desktop/check_versions.py
[ "$(uname -s)" = Darwin ]
[ "$(uname -m)" = arm64 ]
mkdir -p release
python desktop/freeze.py
app=dist/PeakLab.app
info="$app/Contents/Info.plist"
plutil -replace NSHighResolutionCapable -bool YES "$info"
plutil -replace CFBundleDisplayName -string "PeakLab · Codex Toolbox" "$info"
plutil -lint "$info"
plutil -replace CFBundleShortVersionString -string 2.7.2 "$info"
plutil -replace CFBundleVersion -string 2.7.2 "$info"
codesign --force --deep --sign - "$app"
codesign --verify --deep --strict --verbose=2 "$app"
lipo "$app/Contents/MacOS/PeakLab" -verify_arch arm64
work="$(mktemp -d)"
mkdir -p "$work/disk" "$work/volume"
ditto "$app" "$work/disk/PeakLab.app"
cp peaklab/static/plot-guide.html "$work/disk/Start.html"
cp desktop/Start.txt LICENSE build/notices/THIRD_PARTY_NOTICES.txt "$work/disk/"
archive=release/PeakLab_macOS_arm64_Portable.zip
ditto -c -k --sequesterRsrc --keepParent "$app" "$archive"
ditto -x -k "$archive" "$work/ZIP Test"
codesign --verify --deep --strict "$work/ZIP Test/PeakLab.app"
python desktop/check.py "$work/ZIP Test/PeakLab.app/Contents/MacOS/PeakLab"
cp desktop/Start.txt release/
cp peaklab/static/plot-guide.html release/Start.html
ln -s /Applications "$work/disk/Applications"
dmg=release/PeakLab_macOS_arm64.dmg
hdiutil create -ov -volname "PeakLab" -srcfolder "$work/disk" -format UDZO -fs HFS+ "$dmg"
hdiutil verify "$dmg"
hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$work/volume" "$dmg"
trap 'hdiutil detach "$work/volume"' EXIT
codesign --verify --deep --strict "$work/volume/PeakLab.app"
python desktop/check.py "$work/volume/PeakLab.app/Contents/MacOS/PeakLab"
cd release
shasum -a 256 PeakLab_macOS_arm64.dmg PeakLab_macOS_arm64_Portable.zip | tee PeakLab_SHA256_macOS_arm64.txt
