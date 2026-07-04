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
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return ""


@dataclass(frozen=True)
class BitunixConfig:
    api_key: str
    secret_key: str
    base_url: str = "https://fapi.bitunix.com"
    margin_coin: str = "USDT"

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


def load_config() -> BitunixConfig:
    load_env_file()
    return BitunixConfig(
        api_key=first_env("BITUNIX_API_KEY", "API_KEY"),
        secret_key=first_env("BITUNIX_SECRET_KEY", "BITUNIX_API_SECRET", "API_SECRET", "SECRET_KEY"),
        base_url=first_env("BITUNIX_BASE_URL") or "https://fapi.bitunix.com",
        margin_coin=first_env("BITUNIX_MARGIN_COIN") or "USDT",
    )
