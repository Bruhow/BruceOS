#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/BruceOS"

echo "BruceOS status"
echo "-------------"
echo "Host: $(hostname)"
echo "User: $(whoami)"
echo "Directory: $(pwd)"
echo

echo "Git:"
git status --short

echo

echo "Disk:"
df -h / | tail -n 1

echo

echo "Memory:"
free -h | awk '/Mem:/ {print $0}'

echo

echo "Docker:"
docker --version
