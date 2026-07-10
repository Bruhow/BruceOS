#!/usr/bin/env bash
set -euo pipefail

ROOT="${BRUCEOS_HOME:-$HOME/BruceOS}"
source "$ROOT/scripts/diagnostics.sh"

bruceos_check_root
bruceos_check_python3
bruceos_check_bitunix_dir

cd "$ROOT/agents/bitunix"
python3 account_history_report.py
