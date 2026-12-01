#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -f .python-path.macos ]; then
    python3 setup_macos.py
fi
ROSENSE_PYTHON="$(cat .python-path.macos)"
exec "$ROSENSE_PYTHON" app.py
