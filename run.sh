#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
REQ_FILE="$SCRIPT_DIR/requirements.txt"
REQ_HASH_FILE="$VENV_DIR/.requirements.hash"

cd "$SCRIPT_DIR"

if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found. Please install Python 3." >&2
    exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

CURRENT_HASH=$(shasum -a 256 "$REQ_FILE" 2>/dev/null | cut -d' ' -f1)
STORED_HASH=""
if [ -f "$REQ_HASH_FILE" ]; then
    STORED_HASH=$(cat "$REQ_HASH_FILE")
fi

if [ "$CURRENT_HASH" != "$STORED_HASH" ]; then
    echo "Installing dependencies..."
    "$VENV_DIR/bin/pip" install --quiet --upgrade pip
    "$VENV_DIR/bin/pip" install --quiet -r "$REQ_FILE"
    echo "$CURRENT_HASH" > "$REQ_HASH_FILE"
fi

exec "$VENV_DIR/bin/python" analyze.py "$@"
