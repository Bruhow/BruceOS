from datetime import datetime
from typing import Any

from bitunix_client import BitunixClient
from config import load_config


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


def summarize_account(response: dict[str, Any]) -> None:
    code = response.get("code")
    msg = response.get("msg", "")
    log(f"Bitunix response code: {code} {msg}".strip())

    data = response.get("data")
    if not data:
        log("No account data returned.")
        return

    account = data[0] if isinstance(data, list) else data
    margin_coin = account.get("marginCoin", "unknown")
    available = account.get("available", "unknown")
    frozen = account.get("frozen", "unknown")
    margin = account.get("margin", "unknown")
    transfer = account.get("transfer", "unknown")
    position_mode = account.get("positionMode", "unknown")
    cross_pnl = account.get("crossUnrealizedPNL", "unknown")
    isolated_pnl = account.get("isolationUnrealizedPNL", "unknown")

    log(f"Margin coin: {margin_coin}")
    log(f"Available: {available}")
    log(f"Frozen: {frozen}")
    log(f"Position margin: {margin}")
    log(f"Transferable: {transfer}")
    log(f"Position mode: {position_mode}")
    log(f"Cross unrealized P&L: {cross_pnl}")
    log(f"Isolated unrealized P&L: {isolated_pnl}")


def main() -> None:
    log("BruceOS - Bitunix Agent starting")

    config = load_config()
    log(f"API key: {config.masked_api_key}")
    log(f"Base URL: {config.base_url}")
    log(f"Margin coin: {config.margin_coin}")

    if not config.is_configured:
        log("ERROR: Bitunix API credentials are missing from agents/bitunix/.env")
        log("Expected BITUNIX_API_KEY and BITUNIX_SECRET_KEY")
        return

    client = BitunixClient(config)
    log("Connecting to Bitunix futures account endpoint...")

    try:
        account_response = client.get_single_account()
    except Exception as exc:
        log(f"ERROR: Bitunix connection failed: {exc}")
        return

    log("Connected to Bitunix successfully.")
    summarize_account(account_response)
    log("Status: ready")


if __name__ == "__main__":
    main()
