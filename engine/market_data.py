from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests


COINBASE_BASE_URL = "https://api.exchange.coinbase.com"

REQUEST_TIMEOUT_SECONDS = 3.0
STALE_AFTER_SECONDS = 10.0


@dataclass
class MarketSnapshot:
    product_id: str
    price: float | None
    trade_size: float | None
    trade_id: int | None
    trade_side: str | None
    high_24h: float | None
    low_24h: float | None
    volume_24h: float | None
    status: str
    updated_at: float | None
    error: str | None = None

    @property
    def stale(self) -> bool:
        if self.updated_at is None:
            return True

        return (
            time.time() - self.updated_at
            > STALE_AFTER_SECONDS
        )


class CoinbaseMarketData:
    """
    Read-only Coinbase public market data.

    RULE:
    Never manufacture price, size, candles,
    highs, lows, or volume.

    If Coinbase data is unavailable,
    return None and mark the feed OFFLINE/STALE.
    """

    def __init__(
        self,
        product_id: str = "BTC-USD",
    ):
        self.product_id = product_id

        self._last_good_snapshot: MarketSnapshot | None = None


    def _get_json(
        self,
        endpoint: str,
    ) -> dict[str, Any]:

        response = requests.get(
            f"{COINBASE_BASE_URL}{endpoint}",
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError(
                "Coinbase returned invalid JSON."
            )

        return data


    @staticmethod
    def _float_or_none(
        value: Any,
    ) -> float | None:

        try:
            number = float(value)
        except (TypeError, ValueError):
            return None

        if number <= 0:
            return None

        return number


    def fetch_ticker(
        self,
    ) -> tuple[
        float | None,
        float | None,
    ]:

        data = self._get_json(
            f"/products/{self.product_id}/ticker"
        )

        price = self._float_or_none(
            data.get("price")
        )

        size = self._float_or_none(
            data.get("size")
        )

        if price is None:
            raise ValueError(
                "Coinbase ticker has no valid price."
            )

        return price, size

    def fetch_latest_trade(
        self,
    ) -> tuple[
        int | None,
        str | None,
        float | None,
        float | None,
    ]:

        response = requests.get(
            f"{COINBASE_BASE_URL}/products/{self.product_id}/trades",
            params={"limit": 1},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        response.raise_for_status()
        data = response.json()

        if not isinstance(data, list) or not data:
            return None, None, None, None

        trade = data[0]

        try:
            trade_id = int(trade.get("trade_id"))
        except (TypeError, ValueError):
            trade_id = None

        side = trade.get("side")

        if side not in {"buy", "sell"}:
            side = None

        trade_price = self._float_or_none(
            trade.get("price")
        )

        trade_size = self._float_or_none(
            trade.get("size")
        )

        return (
            trade_id,
            side,
            trade_price,
            trade_size,
        )

    def fetch_24h_stats(
        self,
    ) -> tuple[
        float | None,
        float | None,
        float | None,
    ]:

        data = self._get_json(
            f"/products/{self.product_id}/stats"
        )

        high = self._float_or_none(
            data.get("high")
        )

        low = self._float_or_none(
            data.get("low")
        )

        volume = self._float_or_none(
            data.get("volume")
        )

        return high, low, volume


    def snapshot(
        self,
    ) -> MarketSnapshot:

        try:
            ticker_price, _ = (
                self.fetch_ticker()
            )

            trade_id, trade_side, trade_price, trade_size = (
                self.fetch_latest_trade()
            )

            price = trade_price or ticker_price

            high, low, volume = (
                self.fetch_24h_stats()
            )

            snapshot = MarketSnapshot(
                product_id=self.product_id,
                price=price,
                trade_size=trade_size,
                trade_id=trade_id,
                trade_side=trade_side,
                high_24h=high,
                low_24h=low,
                volume_24h=volume,
                status="LIVE",
                updated_at=time.time(),
                error=None,
            )   

            self._last_good_snapshot = snapshot

            return snapshot

        except Exception as exc:

            if self._last_good_snapshot is not None:

                previous = self._last_good_snapshot

                return MarketSnapshot(
                    product_id=previous.product_id,
                    price=previous.price,
                    trade_size=previous.trade_size,
                    trade_id=previous.trade_id,
                    trade_side=previous.trade_side,
                    high_24h=previous.high_24h,
                    low_24h=previous.low_24h,
                    volume_24h=previous.volume_24h,
                    status="STALE",
                    updated_at=previous.updated_at,
                    error=str(exc),
                )

            return MarketSnapshot(
                product_id=self.product_id,
                price=None,
                trade_size=None,
                trade_id=None,
                trade_side=None,
                high_24h=None,
                low_24h=None,
                volume_24h=None,
                status="OFFLINE",
                updated_at=None,
                error=str(exc),
            )           