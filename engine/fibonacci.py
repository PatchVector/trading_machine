class FibonacciEngine:
    def calculate_levels(self, prices: list, lookback: int = 50) -> dict:
        """Calculates Fibonacci retracements from recent intraday Swing High/Low."""
        if len(prices) < lookback:
            lookback = len(prices)
            
        if lookback == 0:
            return {"0.382": 0, "0.500": 0, "0.618": 0}
            
        recent_prices = prices[-lookback:]
        high = max(recent_prices)
        low = min(recent_prices)
        diff = high - low
        
        if diff == 0:
            return {"0.382": high, "0.500": high, "0.618": high}
            
        return {
            "0.236": round(high - (diff * 0.236), 2),
            "0.382": round(high - (diff * 0.382), 2),
            "0.500": round(high - (diff * 0.500), 2),
            "0.618": round(high - (diff * 0.618), 2),
            "0.786": round(high - (diff * 0.786), 2)
        }
    