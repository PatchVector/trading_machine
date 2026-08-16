from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass
class SignalResult:
    signal: str
    confidence: int
    trend: str
    rsi: float | None
    ema5: float | None
    ema13: float | None
    ema50: float | None


class SignalEngine:
    """
    Analysis-only signal engine.

    Uses:
    - standard EMA
    - Wilder-style RSI
    - symmetric bull/bear scoring
    - no fake fallback prices
    """

    MINIMUM_HISTORY = 50


    @staticmethod
    def calculate_ema(
        prices: Sequence[float],
        period: int,
    ) -> float | None:

        if period <= 0:
            raise ValueError(
                "EMA period must be positive."
            )

        if len(prices) < period:
            return None

        values = [
            float(price)
            for price in prices
        ]

        seed = (
            sum(values[:period])
            / period
        )

        multiplier = (
            2.0
            / (period + 1.0)
        )

        ema = seed

        for price in values[period:]:
            ema = (
                (price - ema)
                * multiplier
                + ema
            )

        return ema


    @staticmethod
    def calculate_rsi(
        prices: Sequence[float],
        period: int = 14,
    ) -> float | None:

        if period <= 0:
            raise ValueError(
                "RSI period must be positive."
            )

        if len(prices) < period + 1:
            return None

        values = [
            float(price)
            for price in prices
        ]

        changes = [
            values[index]
            - values[index - 1]
            for index
            in range(1, len(values))
        ]

        gains = [
            max(change, 0.0)
            for change in changes
        ]

        losses = [
            max(-change, 0.0)
            for change in changes
        ]

        avg_gain = (
            sum(gains[:period])
            / period
        )

        avg_loss = (
            sum(losses[:period])
            / period
        )

        for index in range(
            period,
            len(changes),
        ):
            avg_gain = (
                (
                    avg_gain
                    * (period - 1)
                )
                + gains[index]
            ) / period

            avg_loss = (
                (
                    avg_loss
                    * (period - 1)
                )
                + losses[index]
            ) / period

        if avg_loss == 0:
            if avg_gain == 0:
                return 50.0

            return 100.0

        if avg_gain == 0:
            return 0.0

        relative_strength = (
            avg_gain
            / avg_loss
        )

        rsi = (
            100.0
            - (
                100.0
                / (
                    1.0
                    + relative_strength
                )
            )
        )

        return round(
            float(rsi),
            2,
        )


    def analyze(
        self,
        prices: Sequence[float],
    ) -> SignalResult:

        clean_prices = [
            float(price)
            for price in prices
            if price is not None
        ]

        if (
            len(clean_prices)
            < self.MINIMUM_HISTORY
        ):
            return SignalResult(
                signal="WAIT",
                confidence=0,
                trend="WARMING_UP",
                rsi=None,
                ema5=None,
                ema13=None,
                ema50=None,
            )

        current_price = (
            clean_prices[-1]
        )

        ema5 = self.calculate_ema(
            clean_prices,
            5,
        )

        ema13 = self.calculate_ema(
            clean_prices,
            13,
        )

        ema50 = self.calculate_ema(
            clean_prices,
            50,
        )

        rsi = self.calculate_rsi(
            clean_prices,
            14,
        )

        if (
            ema5 is None
            or ema13 is None
            or ema50 is None
            or rsi is None
        ):
            return SignalResult(
                signal="WAIT",
                confidence=0,
                trend="WARMING_UP",
                rsi=rsi,
                ema5=ema5,
                ema13=ema13,
                ema50=ema50,
            )


        bull_score = 0
        bear_score = 0


        # EMA alignment: 30 points
        if (
            ema5
            > ema13
            > ema50
        ):
            bull_score += 30

        elif (
            ema5
            < ema13
            < ema50
        ):
            bear_score += 30


        # Price location: 20 points
        if current_price > ema5:
            bull_score += 10

        if current_price > ema13:
            bull_score += 10

        if current_price < ema5:
            bear_score += 10

        if current_price < ema13:
            bear_score += 10


        # RSI regime: 20 points
        if 55 <= rsi <= 70:
            bull_score += 20

        elif rsi > 70:
            bull_score += 10

        elif 30 <= rsi <= 45:
            bear_score += 20

        elif rsi < 30:
            bear_score += 10


        # EMA spread / separation: 15 points
        spread_5_13 = abs(
            ema5 - ema13
        )

        spread_13_50 = abs(
            ema13 - ema50
        )

        normalized_spread = (
            (
                spread_5_13
                + spread_13_50
            )
            / current_price
            * 100.0
        )

        if normalized_spread >= 0.25:

            if (
                ema5
                > ema13
                > ema50
            ):
                bull_score += 15

            elif (
                ema5
                < ema13
                < ema50
            ):
                bear_score += 15


        # Short momentum: 15 points
        recent_start = (
            clean_prices[-6]
        )

        momentum_pct = (
            (
                current_price
                - recent_start
            )
            / recent_start
            * 100.0
        )

        if momentum_pct >= 0.15:
            bull_score += 15

        elif momentum_pct <= -0.15:
            bear_score += 15


        dominant_score = max(
            bull_score,
            bear_score,
        )

        score_gap = abs(
            bull_score
            - bear_score
        )


        if (
            bull_score >= 60
            and score_gap >= 20
        ):
            trend = "BULLISH"
            signal = "LONG_BIAS"

        elif (
            bear_score >= 60
            and score_gap >= 20
        ):
            trend = "BEARISH"
            signal = "SHORT_BIAS"

        elif (
            dominant_score < 40
        ):
            trend = "RANGE"
            signal = "WAIT"

        else:
            trend = "MIXED"
            signal = "WAIT"


        confidence = min(
            100,
            int(
                round(
                    dominant_score
                )
            ),
        )


        return SignalResult(
            signal=signal,
            confidence=confidence,
            trend=trend,
            rsi=rsi,
            ema5=round(ema5, 2),
            ema13=round(ema13, 2),
            ema50=round(ema50, 2),
        )