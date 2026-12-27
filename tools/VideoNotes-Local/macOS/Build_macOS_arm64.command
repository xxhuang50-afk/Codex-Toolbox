#!/bin/bash
cd "$(dirname "$0")" || exit 1
/bin/bash ./Build_macOS_arm64.sh
status=$?
echo
if [ "$status" -eq 0 ]; then
    open ./release
else
    echo "Build failed (exit $status). Check the error above. Redact private paths before sharing."
fi
if [ -t 0 ]; then read -r -p "Press Enter to close... " _; fi
exit "$status"
