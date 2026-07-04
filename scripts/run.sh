#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/BruceOS/agents/bitunix"
source .venv/bin/activate
python main.py
