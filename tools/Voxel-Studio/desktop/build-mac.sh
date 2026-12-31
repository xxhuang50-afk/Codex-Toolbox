#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -m)" == arm64 && "$(uname)" == Darwin ]]
mkdir -p release
work="$(mktemp -d)"
disk="$work/disk"
volume="$work/mounted"
app="$disk/Voxel Studio.app"
bin="$app/Contents/MacOS"
res="$app/Contents/Resources"
mkdir -p "$volume" "$bin" "$res/app/desktop" "$work/VoxelStudio.iconset"
archive=node-v24.22.1-darwin-arm64.tar.gz
curl --fail --silent --show-error --location --retry 3 --proto '=https' --proto-redir '=https' "https://nodejs.org/dist/v24.22.1/$archive" -o "$work/$archive"
(cd "$work"; echo "89c682593d76cd44233fa53b1563264e7de9cbb189cad169135c5b4fadfbc0a7  $archive" | shasum -a 256 -c -; tar -xzf "$archive")
dist="$work/node-v24.22.1-darwin-arm64"
"$dist/bin/node" --test tests/*.test.mjs
cp "$dist/bin/node" "$bin/node"
cp "$dist/LICENSE" "$res/Node-LICENSE"
cp ../../LICENSE "$res/LICENSE"
cp -R index.html server.mjs lib static vendor "$res/app/"
cp desktop/session.mjs "$res/app/desktop/"
cp desktop/Info.plist "$app/Contents/"
plutil -lint "$app/Contents/Info.plist"
swift desktop/Icon.swift "$work/VoxelStudio.iconset"
iconutil -c icns "$work/VoxelStudio.iconset" -o "$res/VoxelStudio.icns"
swiftc -swift-version 5 -O -target arm64-apple-macosx14.0 -framework AppKit desktop/main.swift -o "$bin/VoxelStudio"
for name in VoxelStudio node; do
  lipo "$bin/$name" -verify_arch arm64
  codesign --force --sign - "$bin/$name"
done
codesign --force --sign - "$app"
verify() {
  codesign --verify --deep --strict --verbose=2 "$1"
  "$1/Contents/MacOS/VoxelStudio" --self-test
  "$1/Contents/MacOS/VoxelStudio" --check-session
  "$1/Contents/MacOS/VoxelStudio" --check-window
  codesign --verify --deep --strict "$1"
}
verify "$app"
cp desktop/Start.txt "$disk/"
ln -s /Applications "$disk/Applications"
dmg="release/Voxel-Studio-AppleSilicon.dmg"
hdiutil create -volname 'Voxel Studio' -srcfolder "$disk" -format UDZO -fs HFS+ "$dmg"
hdiutil verify "$dmg"
hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$volume" "$dmg"
trap 'hdiutil detach "$volume"' EXIT
verify "$volume/Voxel Studio.app"
(cd release; shasum -a 256 Voxel-Studio-AppleSilicon.dmg | tee SHA256SUMS.txt)
