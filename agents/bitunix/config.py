from dataclasses import dataclass
from pathlib import Path
import os


AGENT_DIR = Path(__file__).resolve().parent
ENV_PATH = AGENT_DIR / ".env"


def load_env_file(path: Path = ENV_PATH) -> None:
    """Load simple KEY=VALUE pairs from a local .env file without overwriting existing env vars."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def first_env(*names: str) -> str:
    value, _ = first_env_with_name(*names)
    return value


def first_env_with_name(*names: str) -> tuple[str, str]:
    for name in names:
        value = os.getenv(name)
        if value:
            return value, name
    return "", ""


@dataclass(frozen=True)
class BitunixConfig:
    api_key: str
    secret_key: str
    base_url: str = "https://fapi.bitunix.com"
    margin_coin: str = "USDT"
    api_key_source: str = ""
    secret_key_source: str = ""

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    @property
    def masked_api_key(self) -> str:
        if not self.api_key:
            return "missing"
        if len(self.api_key) <= 8:
            return "****"
        return f"{self.api_key[:4]}...{self.api_key[-4:]}"

    @property
    def credential_family(self) -> str:
        source = self.api_key_source.upper()
        if "SPOT" in source:
            return "spot-specific"
        if "TAX" in source:
            return "tax-specific"
        if source in ("BITUNIX_API_KEY", "API_KEY"):
            return "shared/default"
        return "unknown"


def load_config() -> BitunixConfig:
    load_env_file()
    api_key, api_key_source = first_env_with_name("BITUNIX_API_KEY", "API_KEY")
    secret_key, secret_key_source = first_env_with_name(
        "BITUNIX_SECRET_KEY",
        "BITUNIX_API_SECRET",
        "API_SECRET",
        "SECRET_KEY",
    )
    return BitunixConfig(
        api_key=api_key,
        secret_key=secret_key,
        base_url=first_env("BITUNIX_BASE_URL") or "https://fapi.bitunix.com",
        margin_coin=first_env("BITUNIX_MARGIN_COIN") or "USDT",
        api_key_source=api_key_source,
        secret_key_source=secret_key_source,
    )


def load_tax_config(fallback: BitunixConfig) -> BitunixConfig:
    api_key, api_key_source = first_env_with_name(
        "BITUNIX_TAX_API_KEY",
        "BITUNIX_SPOT_API_KEY",
        "BITUNIX_API_KEY",
        "API_KEY",
    )
    secret_key, secret_key_source = first_env_with_name(
        "BITUNIX_TAX_SECRET_KEY",
        "BITUNIX_TAX_API_SECRET",
        "BITUNIX_SPOT_SECRET_KEY",
        "BITUNIX_SPOT_API_SECRET",
        "BITUNIX_SECRET_KEY",
        "BITUNIX_API_SECRET",
        "API_SECRET",
        "SECRET_KEY",
    )
    return BitunixConfig(
        api_key=api_key or fallback.api_key,
        secret_key=secret_key or fallback.secret_key,
        base_url=first_env("BITUNIX_TAX_BASE_URL", "BITUNIX_SPOT_BASE_URL") or "https://openapi.bitunix.com",
        margin_coin=fallback.margin_coin,
        api_key_source=api_key_source or fallback.api_key_source,
        secret_key_source=secret_key_source or fallback.secret_key_source,
    )
