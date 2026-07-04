import hashlib
import json
import time
import uuid
from typing import Any

import requests

from config import BitunixConfig


class BitunixClient:
    def __init__(self, config: BitunixConfig) -> None:
        self.config = config
        self.session = requests.Session()

    def _sha256_hex(self, value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _build_query_string_for_signature(self, params: dict[str, Any]) -> str:
        if not params:
            return ""
        parts: list[str] = []
        for key in sorted(params.keys()):
            value = params[key]
            if value is None:
                continue
            parts.append(f"{key}{value}")
        return "".join(parts)

    def _build_body_string_for_signature(self, body: dict[str, Any] | None) -> str:
        if not body:
            return ""
        return json.dumps(body, separators=(",", ":"), ensure_ascii=False)

    def _signed_headers(self, params: dict[str, Any] | None = None, body: dict[str, Any] | None = None) -> dict[str, str]:
        nonce = uuid.uuid4().hex
        timestamp = str(int(time.time() * 1000))
        query_string = self._build_query_string_for_signature(params or {})
        body_string = self._build_body_string_for_signature(body)

        digest_input = nonce + timestamp + self.config.api_key + query_string + body_string
        digest = self._sha256_hex(digest_input)
        sign = self._sha256_hex(digest + self.config.secret_key)

        return {
            "api-key": self.config.api_key,
            "nonce": nonce,
            "timestamp": timestamp,
            "sign": sign,
            "language": "en-US",
            "Content-Type": "application/json",
        }

    def get_single_account(self) -> dict[str, Any]:
        params = {"marginCoin": self.config.margin_coin}
        url = f"{self.config.base_url}/api/v1/futures/account"
        response = self.session.get(
            url,
            params=params,
            headers=self._signed_headers(params=params),
            timeout=20,
        )
        response.raise_for_status()
        return response.json()

    def get_history_trades(self, limit: int = 10) -> dict[str, Any]:
        params = {"limit": limit}
        url = f"{self.config.base_url}/api/v1/futures/trade/get_history_trades"
        response = self.session.get(
            url,
            params=params,
            headers=self._signed_headers(params=params),
            timeout=20,
        )
        response.raise_for_status()
        return response.json()
