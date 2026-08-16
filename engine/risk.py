# engine/risk.py
class RiskEngine:
    def calculate_targets(self, current_price: float, signal: str, recent_high: float, recent_low: float) -> dict:
        # Calculate recent volatility (the spread)
        volatility_spread = recent_high - recent_low
        
        # If the market is completely flat, fallback to standard 1.5%
        if volatility_spread <= 0:
            volatility_spread = current_price * 0.015 
            
        # Stop Loss = 1x the recent volatility spread. Take Profit = 2x the spread.
        sl_distance = volatility_spread * 1.0
        tp_distance = volatility_spread * 2.0

        if "LONG" in signal or "BUY" in signal:
            return {
                "stop_loss": round(current_price - sl_distance, 2),
                "take_profit": round(current_price + tp_distance, 2)
            }
        elif "SHORT" in signal or "SELL" in signal:
            return {
                "stop_loss": round(current_price + sl_distance, 2),
                "take_profit": round(current_price - tp_distance, 2)
            }
            
        return {"stop_loss": 0, "take_profit": 0}