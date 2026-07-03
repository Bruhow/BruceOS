#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/BruceOS"

echo "Updating BruceOS from GitHub..."
git pull --ff-only

echo "BruceOS status:"
git status --short

echo "Done."
