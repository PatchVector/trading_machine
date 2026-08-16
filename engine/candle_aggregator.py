from __future__ import annotations

import time
from collections import deque
from datetime import datetime, timezone
from typing import Any

import requests


COINBASE_BASE_URL = "https://api.exchange.coinbase.com"
REQUEST_TIMEOUT_SECONDS = 5.0


class CandleAggregator:
    """
    Real Coinbase OHLCV candle aggregator.

    Rules:
    - Never generate synthetic/fake candles.
    - Historical candles come from Coinbase.
    - Live candles are built only from real ticker updates.
    - If history cannot load, status becomes OFFLINE.
    """

    def __init__(
        self,
        timeframe_seconds: int = 60,
        max_candles: int = 200,
        product_id: str = "BTC-USD",
    ):
        self.timeframe = int(timeframe_seconds)
        self.max_candles = int(max_candles)
        self.product_id = product_id

        self.completed_candles = deque(
            maxlen=self.max_candles
        )

        self.current_candle: dict[str, Any] | None = None

        self.status = "STARTING"
        self.last_error: str | None = None
        self.last_history_update: float | None = None

        self.seed_history()


    def seed_history(
        self,
        product_id: str | None = None,
    ) -> bool:

        if product_id:
            self.product_id = product_id

        print(
            f"[AGGREGATOR] Fetching real "
            f"{self.timeframe}s candles for "
            f"{self.product_id}..."
        )

        url = (
            f"{COINBASE_BASE_URL}/products/"
            f"{self.product_id}/candles"
        )

        params = {
            "granularity": self.timeframe,
        }

        headers = {
            "User-Agent": "HeartVault-TradingMachine/1.0",
        }

        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, list) or not data:
                raise ValueError(
                    "Coinbase returned no historical candles."
                )

            candles = []

            for raw in data:
                if (
                    not isinstance(raw, list)
                    or len(raw) < 6
                ):
                    continue

                candle = {
                    "timestamp": int(raw[0]),
                    "low": float(raw[1]),
                    "high": float(raw[2]),
                    "open": float(raw[3]),
                    "close": float(raw[4]),
                    "volume": float(raw[5]),
                }

                candles.append(candle)

            if not candles:
                raise ValueError(
                    "No valid Coinbase candles were parsed."
                )

            # Coinbase returns newest first.
            candles.sort(
                key=lambda candle: candle["timestamp"]
            )

            self.completed_candles.clear()

            for candle in candles[-self.max_candles:]:
                self.completed_candles.append(candle)

            self.status = "LIVE"
            self.last_error = None
            self.last_history_update = time.time()

            print(
                f"[AGGREGATOR] Loaded "
                f"{len(self.completed_candles)} "
                f"real Coinbase candles."
            )

            return True

        except Exception as exc:
            self.status = "OFFLINE"
            self.last_error = str(exc)

            print(
                f"[AGGREGATOR] Historical candle "
                f"load failed: {exc}"
            )

            return False


    def add_tick(
        self,
        price: float,
        size: float = 0.0,
        timestamp: float | None = None,
    ) -> None:

        price = float(price)
        size = max(0.0, float(size or 0.0))

        if price <= 0:
            raise ValueError(
                "Tick price must be positive."
            )

        if timestamp is None:
            timestamp = time.time()

        bucket_time = (
            int(timestamp // self.timeframe)
            * self.timeframe
        )

        if self.current_candle is None:
            self.current_candle = {
                "timestamp": bucket_time,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": size,
            }

            return

        current_bucket = int(
            self.current_candle["timestamp"]
        )

        if bucket_time == current_bucket:

            self.current_candle["high"] = max(
                float(self.current_candle["high"]),
                price,
            )

            self.current_candle["low"] = min(
                float(self.current_candle["low"]),
                price,
            )

            self.current_candle["close"] = price

            self.current_candle["volume"] = (
                float(self.current_candle["volume"])
                + size
            )

            return

        if bucket_time > current_bucket:

            self.completed_candles.append(
                dict(self.current_candle)
            )

            self.current_candle = {
                "timestamp": bucket_time,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": size,
            }

            return

        # Ignore out-of-order ticks from an older bucket.


    def get_candles(
        self,
        include_current: bool = True,
    ) -> list[dict[str, Any]]:

        candles = [
            dict(candle)
            for candle in self.completed_candles
        ]

        if (
            include_current
            and self.current_candle is not None
        ):
            candles.append(
                dict(self.current_candle)
            )

        return candles

    def get_4h_candles(self) -> list[dict[str, Any]]:
        candles = self.get_candles(include_current=False)

        if len(candles) < 240:
            return []

        grouped = []

        for i in range(0, len(candles), 240):
            chunk = candles[i:i + 240]

            if len(chunk) < 240:
                continue

            grouped.append({
                "timestamp": chunk[0]["timestamp"],
                "open": chunk[0]["open"],
                "high": max(c["high"] for c in chunk),
                "low": min(c["low"] for c in chunk),
                "close": chunk[-1]["close"],
                "volume": sum(c["volume"] for c in chunk),
            })

        return grouped    
    
    def fetch_1m_history(
        self,
        candle_count: int = 3450,
    ) -> list[dict[str, Any]]:

        url = (
            f"{COINBASE_BASE_URL}/products/"
            f"{self.product_id}/candles"
        )

        candles_by_time: dict[int, dict[str, Any]] = {}

        end_ts = int(time.time())

        while len(candles_by_time) < candle_count:
            # Stay safely below the per-request candle limit.
            start_ts = end_ts - (299 * 60)

            params = {
                "granularity": 60,
                "start": datetime.fromtimestamp(
                    start_ts,
                    tz=timezone.utc,
                ).isoformat(),
                "end": datetime.fromtimestamp(
                    end_ts,
                    tz=timezone.utc,
                ).isoformat(),
            }

            response = requests.get(
                url,
                params=params,
                headers={
                    "User-Agent":
                        "HeartVault-TradingMachine/1.0"
                },
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, list) or not data:
                break

            oldest_timestamp = None

            for raw in data:
                if (
                    not isinstance(raw, list)
                    or len(raw) < 6
                ):
                    continue

                timestamp = int(raw[0])

                candles_by_time[timestamp] = {
                    "timestamp": timestamp,
                    "low": float(raw[1]),
                    "high": float(raw[2]),
                    "open": float(raw[3]),
                    "close": float(raw[4]),
                    "volume": float(raw[5]),
                }

                if (
                    oldest_timestamp is None
                    or timestamp < oldest_timestamp
                ):
                    oldest_timestamp = timestamp

            if oldest_timestamp is None:
                break

            end_ts = oldest_timestamp - 60

            time.sleep(0.12)

        candles = sorted(
            candles_by_time.values(),
            key=lambda candle: candle["timestamp"],
        )

        return candles[-candle_count:]

    def build_4h_candles(
        self,
        candles_1m: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:

        interval_seconds = 4 * 60 * 60
        buckets: dict[int, list[dict[str, Any]]] = {}

        for candle in candles_1m:
            timestamp = int(candle["timestamp"])

            bucket_start = (
                timestamp
                - (timestamp % interval_seconds)
            )

            buckets.setdefault(
                bucket_start,
                [],
            ).append(candle)

        candles_4h = []

        for bucket_start in sorted(buckets):
            chunk = sorted(
                buckets[bucket_start],
                key=lambda c: c["timestamp"],
            )

            if len(chunk) != 240:
                continue

            candles_4h.append({
                "timestamp": bucket_start,
                "open": float(chunk[0]["open"]),
                "high": max(float(c["high"]) for c in chunk),
                "low": min(float(c["low"]) for c in chunk),
                "close": float(chunk[-1]["close"]),
                "volume": sum(float(c["volume"]) for c in chunk),
            })

        return candles_4h                                                                                                                                                                                              

    def get_close_prices(
        self,
        include_current: bool = True,
    ) -> list[float]:

        return [
            float(candle["close"])
            for candle in self.get_candles(
                include_current=include_current
            )
        ]


    def ready(
        self,
        minimum_candles: int = 50,
    ) -> bool:

        return (
            self.status == "LIVE"
            and len(self.completed_candles)
            >= minimum_candles
        )



class VolumeProfileEngine:
    """
    Candle-derived volume profile.

    Uses real Coinbase candle volume.

    POC:
        price bin with the greatest accumulated volume

    VAH / VAL:
        boundaries containing approximately 70%
        of the total profile volume

    This is more meaningful than using fixed percentages
    of the daily high/low, but it is still candle-derived,
    not tick-by-tick trade volume.
    """

    def __init__(
        self,
        bins: int = 40,
        value_area_percent: float = 0.70,
    ):
        self.bins = max(10, int(bins))
        self.value_area_percent = min(
            0.95,
            max(0.50, float(value_area_percent)),
        )


    def calculate(
        self,
        candles: list[dict[str, Any]],
    ) -> dict[str, Any]:

        if not candles:
            return {
                "status": "NOT_READY",
                "vah": None,
                "poc": None,
                "val": None,
                "total_volume": 0.0,
            }

        valid = []

        for candle in candles:

            try:
                high = float(candle["high"])
                low = float(candle["low"])
                close = float(candle["close"])
                volume = float(candle["volume"])
            except (
                KeyError,
                TypeError,
                ValueError,
            ):
                continue

            if (
                high <= 0
                or low <= 0
                or high < low
                or volume < 0
            ):
                continue

            typical_price = (
                high
                + low
                + close
            ) / 3.0

            valid.append(
                (
                    typical_price,
                    volume,
                )
            )

        if len(valid) < 10:
            return {
                "status": "NOT_READY",
                "vah": None,
                "poc": None,
                "val": None,
                "total_volume": 0.0,
            }

        prices = [
            item[0]
            for item in valid
        ]

        low_price = min(prices)
        high_price = max(prices)

        price_range = (
            high_price
            - low_price
        )

        if price_range <= 0:
            return {
                "status": "NOT_READY",
                "vah": None,
                "poc": None,
                "val": None,
                "total_volume": 0.0,
            }

        bin_size = (
            price_range
            / self.bins
        )

        profile = [
            0.0
            for _ in range(self.bins)
        ]

        for price, volume in valid:

            index = int(
                (price - low_price)
                / bin_size
            )

            index = min(
                self.bins - 1,
                max(0, index),
            )

            profile[index] += volume


        total_volume = sum(profile)

        if total_volume <= 0:
            return {
                "status": "NOT_READY",
                "vah": None,
                "poc": None,
                "val": None,
                "total_volume": 0.0,
            }


        poc_index = max(
            range(self.bins),
            key=lambda index:
                profile[index],
        )


        target_volume = (
            total_volume
            * self.value_area_percent
        )

        included = {
            poc_index
        }

        accumulated_volume = (
            profile[poc_index]
        )

        lower_index = poc_index
        upper_index = poc_index


        while (
            accumulated_volume
            < target_volume
        ):

            next_lower = (
                lower_index - 1
            )

            next_upper = (
                upper_index + 1
            )

            lower_volume = (
                profile[next_lower]
                if next_lower >= 0
                else -1.0
            )

            upper_volume = (
                profile[next_upper]
                if next_upper < self.bins
                else -1.0
            )


            if (
                lower_volume < 0
                and upper_volume < 0
            ):
                break


            if upper_volume >= lower_volume:

                if next_upper < self.bins:

                    upper_index = next_upper

                    included.add(
                        upper_index
                    )

                    accumulated_volume += (
                        profile[upper_index]
                    )

                else:
                    lower_index = next_lower

                    included.add(
                        lower_index
                    )

                    accumulated_volume += (
                        profile[lower_index]
                    )

            else:

                if next_lower >= 0:

                    lower_index = next_lower

                    included.add(
                        lower_index
                    )

                    accumulated_volume += (
                        profile[lower_index]
                    )

                else:
                    upper_index = next_upper

                    included.add(
                        upper_index
                    )

                    accumulated_volume += (
                        profile[upper_index]
                    )


        def bin_midpoint(
            index: int,
        ) -> float:

            return (
                low_price
                + (
                    index
                    + 0.5
                )
                * bin_size
            )


        poc = bin_midpoint(
            poc_index
        )

        val = (
            low_price
            + lower_index
            * bin_size
        )

        vah = (
            low_price
            + (
                upper_index
                + 1
            )
            * bin_size
        )


        return {
            "status": "LIVE",
            "vah": round(vah, 2),
            "poc": round(poc, 2),
            "val": round(val, 2),
            "total_volume": round(
                total_volume,
                8,
            ),
            "bins": self.bins,
            "value_area_percent":
                self.value_area_percent,
        }