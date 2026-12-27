#!/bin/bash
# Shared native architecture and environment setup. Source from the project folder.
set -euo pipefail

require_apple_silicon() {
    if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
        echo "This Mac edition must be built/run natively on Apple Silicon (arm64)."
        echo "Open a native Terminal, not an Intel/Rosetta shell."
        return 1
    fi
}

choose_python() {
    local candidate
    if [[ -n "${VIDEONOTES_PYTHON:-}" ]]; then
        candidate="$VIDEONOTES_PYTHON"
    else
        candidate="$(command -v python3.13 || true)"
    fi
    if [[ -z "$candidate" ]]; then
        echo "Install native macOS Python 3.13 from https://www.python.org/downloads/macos/." >&2
        echo "You can set VIDEONOTES_PYTHON to its full executable path." >&2
        return 1
    fi
    "$candidate" -c 'import platform,sys; assert platform.machine()=="arm64", "Not native arm64"; assert sys.version_info[:2] in [(3,13)], "Use Python 3.13"; import tkinter; print("Python:", sys.version, "Architecture:", platform.machine(), file=sys.stderr)' >&2 || return 1
    printf '%s\n' "$candidate"
}

ensure_env() {
    local venv="$1" requirements="$2" python fingerprint
    if [[ ! -x "$venv/bin/python" ]]; then
        python="$(choose_python)"
        "$python" -m venv "$venv"
    fi
    "$venv/bin/python" -c 'import platform,sys,tkinter; assert platform.machine()=="arm64"; assert sys.version_info[:2] in [(3,13)]'
    fingerprint="$(shasum -a 256 "$requirements" requirements*.txt)"
    if [[ "${VIDEONOTES_REFRESH_DEPS:-0}" == 1 || ! -f "$venv/.videonotes-deps" || "$(cat "$venv/.videonotes-deps")" != "$fingerprint" ]]; then
        echo "Installing dependencies (internet required for the first setup)..."
        "$venv/bin/python" -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: -r "$requirements"
        "$venv/bin/python" -m pip check
        printf '%s' "$fingerprint" > "$venv/.videonotes-deps"
    else
        echo "Reusing installed dependencies (no package downloads)."
        "$venv/bin/python" -m pip check
    fi
}
