#!/bin/bash
set -u
cd "$(dirname "$0")" || exit 1
# Source-only developer launch. For normal users, use the built .app.
(
    set -e
    source ./mac_env.sh
    require_apple_silicon
    ensure_env .runvenv requirements.txt
    exec .runvenv/bin/python app.py
)
status=$?
if [ "$status" -ne 0 ]; then
    echo "Launch failed (exit $status). Copy the error shown above."
    if [ -t 0 ]; then read -r -p "Press Enter to close... " _; fi
fi
exit "$status"
