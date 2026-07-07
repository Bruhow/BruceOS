#!/usr/bin/env bash

# Shared shell diagnostics for BruceOS command wrappers.
# This file is sourced by scripts, so avoid set -euo pipefail here.

bruceos_root() {
  printf '%s\n' "${BRUCEOS_HOME:-$HOME/BruceOS}"
}

bruceos_error() {
  printf 'BruceOS setup issue: %s\n' "$*" >&2
}

bruceos_check_root() {
  local root
  root="$(bruceos_root)"
  if [ ! -d "$root" ]; then
    bruceos_error "repository directory not found at $root"
    bruceos_error "Set BRUCEOS_HOME to the repository path or clone BruceOS into $HOME/BruceOS."
    return 1
  fi
}

bruceos_check_python3() {
  if ! command -v python3 >/dev/null 2>&1; then
    bruceos_error "python3 was not found."
    bruceos_error "Install Python 3, then rerun the command."
    return 1
  fi
}

bruceos_check_bitunix_dir() {
  local root
  root="$(bruceos_root)"
  if [ ! -d "$root/agents/bitunix" ]; then
    bruceos_error "Bitunix agent directory not found at $root/agents/bitunix"
    return 1
  fi
}

bruceos_check_venv() {
  local root
  root="$(bruceos_root)"
  if [ ! -f "$root/agents/bitunix/.venv/bin/activate" ]; then
    bruceos_error "Python virtual environment not found at agents/bitunix/.venv"
    bruceos_error "Create or restore the virtual environment before running live commands."
    return 1
  fi
}

bruceos_check_env_file() {
  local root
  root="$(bruceos_root)"
  if [ ! -f "$root/agents/bitunix/.env" ]; then
    bruceos_error "agents/bitunix/.env was not found."
    bruceos_error "Live Bitunix and Telegram commands need credentials in .env or exported environment variables."
    return 1
  fi
}

bruceos_env_file_has() {
  local env_file="$1"
  local name="$2"
  [ -f "$env_file" ] && grep -Eq "^[[:space:]]*${name}[[:space:]]*=" "$env_file"
}

bruceos_check_bitunix_credentials() {
  local root env_file
  root="$(bruceos_root)"
  env_file="$root/agents/bitunix/.env"

  if [ -z "${BITUNIX_API_KEY:-}" ] && [ -z "${API_KEY:-}" ] && ! bruceos_env_file_has "$env_file" "BITUNIX_API_KEY" && ! bruceos_env_file_has "$env_file" "API_KEY"; then
    bruceos_error "Bitunix API key is missing. Expected BITUNIX_API_KEY or API_KEY."
    return 1
  fi

  if [ -z "${BITUNIX_SECRET_KEY:-}" ] && [ -z "${BITUNIX_API_SECRET:-}" ] && [ -z "${API_SECRET:-}" ] && [ -z "${SECRET_KEY:-}" ] && ! bruceos_env_file_has "$env_file" "BITUNIX_SECRET_KEY" && ! bruceos_env_file_has "$env_file" "BITUNIX_API_SECRET" && ! bruceos_env_file_has "$env_file" "API_SECRET" && ! bruceos_env_file_has "$env_file" "SECRET_KEY"; then
    bruceos_error "Bitunix API secret is missing. Expected BITUNIX_SECRET_KEY, BITUNIX_API_SECRET, API_SECRET, or SECRET_KEY."
    return 1
  fi
}

bruceos_check_telegram_credentials() {
  local root env_file
  root="$(bruceos_root)"
  env_file="$root/agents/bitunix/.env"

  if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] && ! bruceos_env_file_has "$env_file" "TELEGRAM_BOT_TOKEN"; then
    bruceos_error "Telegram bot token is missing. Expected TELEGRAM_BOT_TOKEN."
    return 1
  fi

  if [ -z "${TELEGRAM_CHAT_ID:-}" ] && ! bruceos_env_file_has "$env_file" "TELEGRAM_CHAT_ID"; then
    bruceos_error "Telegram chat ID is missing. Expected TELEGRAM_CHAT_ID."
    return 1
  fi
}

bruceos_check_requests_import() {
  if ! python3 -c 'import requests' >/dev/null 2>&1; then
    bruceos_error "Python dependency 'requests' is not available to python3."
    bruceos_error "Activate the project virtual environment or install dependencies before running live commands."
    return 1
  fi
}
