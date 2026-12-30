#!/bin/bash
# Verify the actual Apple Silicon preview, independently of the PyInstaller build.
set -euo pipefail
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo 'Requires an Apple Silicon Mac.' >&2; exit 1; }
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/PeakLab-2.7.2.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
file="${1:-}"
if [[ -z "$file" ]]; then
  file="$tmp/PeakLab-2.7.2-AppleSilicon.zip"
  curl --proto '=https' --proto-redir '=https' --fail --location --retry 3 --max-time 240 \
    --output "$file" 'https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip'
fi
digest="$(shasum -a 256 "$file" | awk '{print $1}')"
[[ "$digest" == '730954223de45a4ba87197496978bc22e932b273dd8bd723a87b8441d361c87c' ]] || { echo 'SHA-256 mismatch' >&2; exit 1; }
echo "Verified SHA-256 $digest"
ditto -x -k "$file" "$tmp/Plot Preview"
app="$tmp/Plot Preview/PeakLab.app"
exe="$app/Contents/MacOS/PeakLab"
test -f "$tmp/Plot Preview/Start.html"
test -x "$exe"
test -x "$app/Contents/Resources/python/bin/python3.12"
plutil -lint "$app/Contents/Info.plist"
lipo "$exe" -verify_arch arm64
codesign --verify --deep --strict --verbose=2 "$app"
python3 "$here/check.py" "$exe"
codesign --verify --deep --strict "$app"
