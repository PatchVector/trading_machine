from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class HeatmapResult:
    status: str
    hot_low: float | None
    hot_high: float | None
    hot_price: float | None
    intensity: float
    total_volume: float


class HeatmapEngine:
    def __init__(self, bins: int = 30):
        self.bins = max(10, int(bins))

    def analyze(
        self,
        candles: list[dict[str, Any]],
    ) -> HeatmapResult:

        if len(candles) < 10:
            return HeatmapResult(
                status="NOT_READY",
                hot_low=None,
                hot_high=None,
                hot_price=None,
                intensity=0.0,
                total_volume=0.0,
            )

        lows = [float(c["low"]) for c in candles]
        highs = [float(c["high"]) for c in candles]

        low_price = min(lows)
        high_price = max(highs)

        price_range = high_price - low_price

        if price_range <= 0:
            return HeatmapResult(
                status="NOT_READY",
                hot_low=None,
                hot_high=None,
                hot_price=None,
                intensity=0.0,
                total_volume=0.0,
            )

        bin_size = price_range / self.bins
        volume_bins = [0.0] * self.bins

        for candle in candles:
            typical_price = (
                float(candle["high"])
                + float(candle["low"])
                + float(candle["close"])
            ) / 3.0

            volume = max(
                0.0,
                float(candle["volume"]),
            )

            index = int(
                (typical_price - low_price)
                / bin_size
            )

            index = min(
                self.bins - 1,
                max(0, index),
            )

            volume_bins[index] += volume

        total_volume = sum(volume_bins)

        if total_volume <= 0:
            return HeatmapResult(
                status="NOT_READY",
                hot_low=None,
                hot_high=None,
                hot_price=None,
                intensity=0.0,
                total_volume=0.0,
            )

        hot_index = max(
            range(self.bins),
            key=lambda i: volume_bins[i],
        )

        hot_low = (
            low_price
            + hot_index * bin_size
        )

        hot_high = hot_low + bin_size
        hot_price = (hot_low + hot_high) / 2.0

        intensity = (
            volume_bins[hot_index]
            / total_volume
        ) * 100.0

        return HeatmapResult(
            status="LIVE",
            hot_low=round(hot_low, 2),
            hot_high=round(hot_high, 2),
            hot_price=round(hot_price, 2),
            intensity=round(intensity, 2),
            total_volume=round(total_volume, 8),
        )