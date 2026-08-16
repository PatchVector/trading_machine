from engine.indicators import rsi

class MomentumEngine:

    def analyze(self, prices):

        current_rsi = rsi(prices)[-1]

        momentum = prices[-1] - prices[-5]

        if current_rsi > 60 and momentum > 0:
            return {
                "momentum": "BULLISH",
                "score": 20,
                "rsi": current_rsi
            }

        elif current_rsi < 40 and momentum < 0:
            return {
                "momentum": "BEARISH",
                "score": 20,
                "rsi": current_rsi
            }

        return {
            "momentum": "NEUTRAL",
            "score": 0,
            "rsi": current_rsi
        }