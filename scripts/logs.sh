#!/usr/bin/env bash
set -euo pipefail

LOG_DIR="$HOME/BruceOS/runtime/logs"
mkdir -p "$LOG_DIR"

if ! compgen -G "$LOG_DIR/*.log" > /dev/null; then
  echo "No BruceOS log files found yet."
  exit 0
fi

latest_log=$(ls -t "$LOG_DIR"/*.log | head -n 1)
echo "Showing latest log: $latest_log"
echo "----------------------------------------"
tail -n 80 "$latest_log"
