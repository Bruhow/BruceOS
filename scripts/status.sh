#!/usr/bin/env bash
set -euo pipefail

ROOT="${BRUCEOS_HOME:-$HOME/BruceOS}"
source "$ROOT/scripts/diagnostics.sh"

cd "$ROOT"

echo "BruceOS status"
echo "-------------"
echo "Host: $(hostname)"
echo "User: $(whoami)"
echo "Directory: $(pwd)"
echo

echo "Environment:"
if bruceos_check_root >/dev/null 2>&1; then echo "PASS repository directory"; else echo "WARN repository directory"; fi
if bruceos_check_python3 >/dev/null 2>&1; then echo "PASS python3 available"; else echo "WARN python3 available"; fi
if bruceos_check_bitunix_dir >/dev/null 2>&1; then echo "PASS Bitunix agent directory"; else echo "WARN Bitunix agent directory"; fi
if bruceos_check_venv >/dev/null 2>&1; then echo "PASS Bitunix virtual environment"; else echo "WARN Bitunix virtual environment"; fi
if bruceos_check_env_file >/dev/null 2>&1; then echo "PASS agents/bitunix/.env present"; else echo "WARN agents/bitunix/.env present"; fi
if bruceos_check_bitunix_credentials >/dev/null 2>&1; then echo "PASS Bitunix credentials configured"; else echo "WARN Bitunix credentials configured"; fi
if bruceos_check_telegram_credentials >/dev/null 2>&1; then echo "PASS Telegram credentials configured"; else echo "WARN Telegram credentials configured"; fi
if command -v python3 >/dev/null 2>&1 && bruceos_check_requests_import >/dev/null 2>&1; then echo "PASS Python requests dependency"; else echo "WARN Python requests dependency"; fi

echo

echo "Git:"
git status --short

echo

echo "Disk:"
df -h / | tail -n 1

echo

echo "Memory:"
if command -v free >/dev/null 2>&1; then
  free -h | grep '^Mem:'
else
  echo "Memory check unavailable on this system."
fi

echo

echo "Docker:"
if command -v docker >/dev/null 2>&1; then
  docker --version
else
  echo "Docker not found. This is OK unless a future workflow requires Docker."
fi
