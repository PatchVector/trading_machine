from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class OrderBlockResult:
    bullish_low: float | None
    bullish_high: float | None
    bearish_low: float | None
    bearish_high: float | None
    status: str


class OrderBlockEngine:
    def analyze(
        self,
        candles: list[dict[str, Any]],
        lookback: int = 80,
    ) -> OrderBlockResult:

        if len(candles) < 10:
            return OrderBlockResult(
                bullish_low=None,
                bullish_high=None,
                bearish_low=None,
                bearish_high=None,
                status="NOT_READY",
            )

        candles = candles[-lookback:]

        bullish_block = None
        bearish_block = None

        for i in range(1, len(candles) - 1):
            prev_candle = candles[i - 1]
            current = candles[i]
            next_candle = candles[i + 1]

            current_open = float(current["open"])
            current_close = float(current["close"])
            current_high = float(current["high"])
            current_low = float(current["low"])

            next_close = float(next_candle["close"])
            next_high = float(next_candle["high"])
            next_low = float(next_candle["low"])

            # Bullish OB:
            # bearish candle immediately before strong upward displacement.
            if (
                current_close < current_open
                and next_close > current_high
            ):
                bullish_block = (
                    current_low,
                    current_high,
                )

            # Bearish OB:
            # bullish candle immediately before strong downward displacement.
            if (
                current_close > current_open
                and next_close < current_low
            ):
                bearish_block = (
                    current_low,
                    current_high,
                )

        return OrderBlockResult(
            bullish_low=(
                bullish_block[0]
                if bullish_block
                else None
            ),
            bullish_high=(
                bullish_block[1]
                if bullish_block
                else None
            ),
            bearish_low=(
                bearish_block[0]
                if bearish_block
                else None
            ),
            bearish_high=(
                bearish_block[1]
                if bearish_block
                else None
            ),
            status="LIVE",
        )