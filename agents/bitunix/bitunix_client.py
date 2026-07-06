import hashlib
import json
import time
import uuid
from typing import Any
from urllib.parse import urljoin

import requests

from config import BitunixConfig


SIGNING_MODE = "bitunix-rest-v1 double-sha256 sorted-key-value query compact-json body"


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

    def _signed_headers(
        self,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        body_string: str | None = None,
    ) -> dict[str, str]:
        nonce = uuid.uuid4().hex
        timestamp = str(int(time.time() * 1000))
        query_string = self._build_query_string_for_signature(params or {})
        body_for_signature = body_string if body_string is not None else self._build_body_string_for_signature(body)

        digest_input = nonce + timestamp + self.config.api_key + query_string + body_for_signature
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

    def _url(self, path: str, base_url: str | None = None) -> str:
        return urljoin((base_url or self.config.base_url).rstrip("/") + "/", path.lstrip("/"))

    def _get(self, path: str, params: dict[str, Any] | None = None, base_url: str | None = None) -> dict[str, Any]:
        response = self.session.get(
            self._url(path, base_url),
            params=params or {},
            headers=self._signed_headers(params=params or {}),
            timeout=20,
        )
        response.raise_for_status()
        return response.json()

    def probe_private_get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        base_url: str | None = None,
    ) -> dict[str, Any]:
        response = self.session.get(
            self._url(path, base_url),
            params=params or {},
            headers=self._signed_headers(params=params or {}),
            timeout=20,
        )

        try:
            payload: Any = response.json()
        except ValueError:
            payload = {"raw_text": response.text[:500]}

        return {
            "method": "GET",
            "base_url": base_url or self.config.base_url,
            "path": path,
            "http_status": response.status_code,
            "ok": response.ok,
            "signing_mode": SIGNING_MODE,
            "response": payload,
        }

    def probe_private_post(
        self,
        path: str,
        body: dict[str, Any],
        base_url: str | None = None,
    ) -> dict[str, Any]:
        body_string = self._build_body_string_for_signature(body)
        response = self.session.post(
            self._url(path, base_url),
            data=body_string,
            headers=self._signed_headers(body_string=body_string),
            timeout=20,
        )

        try:
            payload: Any = response.json()
        except ValueError:
            payload = {"raw_text": response.text[:500]}

        return {
            "method": "POST",
            "base_url": base_url or self.config.base_url,
            "path": path,
            "http_status": response.status_code,
            "ok": response.ok,
            "signing_mode": SIGNING_MODE,
            "body_serialization": "compact-json-string",
            "response": payload,
        }

    def get_single_account(self) -> dict[str, Any]:
        return self._get(
            "/api/v1/futures/account",
            {"marginCoin": self.config.margin_coin},
        )

    def get_history_trades(self, limit: int = 10) -> dict[str, Any]:
        return self._get(
            "/api/v1/futures/trade/get_history_trades",
            {"limit": limit},
        )

    def get_history_positions(
        self,
        start_time: int | None = None,
        end_time: int | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "limit": limit,
            "skip": skip,
        }
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time

        return self._get(
            "/api/v1/futures/position/get_history_positions",
            params,
        )


def extract_records(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract list-like API data from common Bitunix response shapes."""
    data = response.get("data")
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]

    if isinstance(data, dict):
        for key in (
            "tradeList",
            "positionList",
            "items",
            "list",
            "records",
            "data",
            "result",
        ):
            value = data.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]

    return []
