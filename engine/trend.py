from engine.indicators import ema

class TrendEngine:

    def analyze(self, prices):

        ema20 = ema(prices, 20)[-1]
        ema50 = ema(prices, 50)[-1]
        ema200 = ema(prices, 200)[-1]

        if ema20 > ema50 > ema200:
            return {
                "trend": "STRONG_BULL",
                "score": 25
            }

        elif ema20 < ema50 < ema200:
            return {
                "trend": "STRONG_BEAR",
                "score": 25
            }

        return {
            "trend": "SIDEWAYS",
            "score": 0
        }