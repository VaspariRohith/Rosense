#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ -n "$(git status --porcelain)" ]; then
    echo "Commit or stash your local changes before updating."
    exit 1
fi
git pull --ff-only
echo "Source updated. Restart RoSense to load it."
