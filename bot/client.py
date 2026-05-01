import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx

from .logging_config import setup_logging

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logging()


class BinanceAPIError(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._client = httpx.Client(
            base_url=BASE_URL,
            headers={"X-MBX-APIKEY": api_key},
            timeout=timeout,
        )

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode(), query.encode(), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _post(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        signed = self._sign(params)
        logger.debug("POST %s | params: %s", path, {k: v for k, v in signed.items() if k != "signature"})
        try:
            resp = self._client.post(path, params=signed)
        except httpx.NetworkError as exc:
            logger.error("Network error on POST %s: %s", path, exc)
            raise ConnectionError(f"Network error: {exc}") from exc
        except httpx.TimeoutException as exc:
            logger.error("Timeout on POST %s: %s", path, exc)
            raise TimeoutError(f"Request timed out: {exc}") from exc

        logger.debug("Response %s | body: %s", resp.status_code, resp.text)

        data = resp.json()
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        return data

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        return self._post("/fapi/v1/order", params)

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
