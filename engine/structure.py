from __future__ import annotations

from dataclasses import dataclass
from typing import Any



@dataclass
class StructureResult:
    trend: str
    structure: str
    bos: str
    choch: str
    swing_high: float | None
    swing_low: float | None
    previous_swing_high: float | None
    previous_swing_low: float | None
    range_position: float | None
    score: int


class StructureEngine:
    """
    Candle-based market structure.

    Detects:
    - HH / HL
    - LH / LL
    - BOS
    - CHOCH
    - current range position

    Uses real candle highs/lows.
    """

    def __init__(
        self,
        pivot_left: int = 2,
        pivot_right: int = 2,
    ):
        self.pivot_left = pivot_left
        self.pivot_right = pivot_right


    def _find_pivots(
        self,
        candles: list[dict[str, Any]],
    ) -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:

        highs = []
        lows = []

        for index in range(
            self.pivot_left,
            len(candles) - self.pivot_right,
        ):

            current_high = float(
                candles[index]["high"]
            )

            current_low = float(
                candles[index]["low"]
            )

            left = candles[
                index - self.pivot_left:
                index
            ]

            right = candles[
                index + 1:
                index + 1 + self.pivot_right
            ]

            left_highs = [
                float(candle["high"])
                for candle in left
            ]

            right_highs = [
                float(candle["high"])
                for candle in right
            ]

            left_lows = [
                float(candle["low"])
                for candle in left
            ]

            right_lows = [
                float(candle["low"])
                for candle in right
            ]

            if (
                current_high > max(left_highs)
                and current_high >= max(right_highs)
            ):
                highs.append(
                    (index, current_high)
                )

            if (
                current_low < min(left_lows)
                and current_low <= min(right_lows)
            ):
                lows.append(
                    (index, current_low)
                )

        return highs, lows


    def analyze(
        self,
        candles: list[dict[str, Any]],
    ) -> StructureResult:

        if len(candles) < 20:
            return StructureResult(
                trend="UNKNOWN",
                structure="WARMING_UP",
                bos="NONE",
                choch="NONE",
                swing_high=None,
                swing_low=None,
                previous_swing_high=None,
                previous_swing_low=None,
                range_position=None,
                score=0,
            )

        pivot_highs, pivot_lows = (
            self._find_pivots(candles)
        )

        if (
            len(pivot_highs) < 2
            or len(pivot_lows) < 2
        ):
            return StructureResult(
                trend="UNKNOWN",
                structure="INSUFFICIENT_PIVOTS",
                bos="NONE",
                choch="NONE",
                swing_high=None,
                swing_low=None,
                previous_swing_high=None,
                previous_swing_low=None,
                range_position=None,
                score=0,
            )

        previous_high = pivot_highs[-2][1]
        swing_high = pivot_highs[-1][1]

        previous_low = pivot_lows[-2][1]
        swing_low = pivot_lows[-1][1]

        current_price = float(
            candles[-1]["close"]
        )


        high_state = (
            "HH"
            if swing_high > previous_high
            else "LH"
        )

        low_state = (
            "HL"
            if swing_low > previous_low
            else "LL"
        )


        if (
            high_state == "HH"
            and low_state == "HL"
        ):
            trend = "BULLISH"
            structure = "HH / HL"
            score = 25

        elif (
            high_state == "LH"
            and low_state == "LL"
        ):
            trend = "BEARISH"
            structure = "LH / LL"
            score = -25

        else:
            trend = "MIXED"
            structure = (
                f"{high_state} / {low_state}"
            )
            score = 0


        bos = "NONE"
        choch = "NONE"


        # Break of previous major structure
        if current_price > swing_high:
            bos = "BULLISH_BOS"

        elif current_price < swing_low:
            bos = "BEARISH_BOS"


        # Change of character:
        # price violates the opposite side of
        # the established trend structure.
        if (
            trend == "BULLISH"
            and current_price < swing_low
        ):
            choch = "BEARISH_CHOCH"

        elif (
            trend == "BEARISH"
            and current_price > swing_high
        ):
            choch = "BULLISH_CHOCH"


        structure_range = (
            swing_high - swing_low
        )

        if structure_range > 0:
            range_position = (
                (
                    current_price
                    - swing_low
                )
                / structure_range
                * 100.0
            )

            range_position = max(
                0.0,
                min(
                    100.0,
                    range_position,
                ),
            )

            range_position = round(
                range_position,
                1,
            )

        else:
            range_position = None


        return StructureResult(
            trend=trend,
            structure=structure,
            bos=bos,
            choch=choch,
            swing_high=round(
                swing_high,
                2,
            ),
            swing_low=round(
                swing_low,
                2,
            ),
            previous_swing_high=round(
                previous_high,
                2,
            ),
            previous_swing_low=round(
                previous_low,
                2,
            ),
            range_position=range_position,
            score=score,
        )