#!/usr/bin/env bash
set -euo pipefail

ROOT="${BRUCEOS_HOME:-$HOME/BruceOS}"
BITUNIX_DIR="$ROOT/agents/bitunix"
VENV_DIR="$BITUNIX_DIR/.venv"
ENV_FILE="$BITUNIX_DIR/.env"
ENV_EXAMPLE="$BITUNIX_DIR/.env.example"

fail() {
  echo "BruceOS setup issue: $*" >&2
  exit 1
}

echo "BruceOS setup"
echo "-------------"

[ -d "$ROOT" ] || fail "repository directory not found at $ROOT"
[ -d "$BITUNIX_DIR" ] || fail "Bitunix agent directory not found at $BITUNIX_DIR"
command -v python3 >/dev/null 2>&1 || fail "python3 was not found. Install Python 3 first."

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment: $VENV_DIR"
  python3 -m venv "$VENV_DIR" || fail "could not create virtual environment. Install python3-venv and rerun setup."
else
  echo "Virtual environment already exists: $VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "Upgrading pip"
python3 -m pip install --upgrade pip

echo "Installing live-runtime dependencies"
python3 -m pip install requests

if [ -f "$ENV_FILE" ]; then
  echo "Existing .env preserved: $ENV_FILE"
else
  if [ ! -f "$ENV_EXAMPLE" ]; then
    cat > "$ENV_EXAMPLE" <<'EOF'
# Copy this file to .env and fill in real values.
# Do not commit .env.

BITUNIX_API_KEY=
BITUNIX_SECRET_KEY=
BITUNIX_MARGIN_COIN=USDT

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
EOF
  fi
  echo "No .env found. Created safe template: $ENV_EXAMPLE"
  echo "Copy it to $ENV_FILE and add real credentials when ready."
fi

echo
echo "Setup complete. Recommended next commands:"
echo "  source $ROOT/scripts/commands.sh"
echo "  bostatus"
echo "  botest"
