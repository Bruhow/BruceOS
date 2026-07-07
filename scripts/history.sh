#!/usr/bin/env bash
set -euo pipefail

ROOT="${BRUCEOS_HOME:-$HOME/BruceOS}"
source "$ROOT/scripts/diagnostics.sh"

bruceos_check_root
bruceos_check_python3
bruceos_check_bitunix_dir
bruceos_check_venv
bruceos_check_env_file
bruceos_check_bitunix_credentials

cd "$ROOT/agents/bitunix"
source .venv/bin/activate
bruceos_check_requests_import
python3 account_history_diagnostics.py
