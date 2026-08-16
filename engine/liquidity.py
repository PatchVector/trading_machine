class LiquidityEngine:
    def analyze(self, buy_volume, sell_volume):
        total_volume = buy_volume + sell_volume
        if total_volume == 0:
            return {"state": "NEUTRAL", "buy_pct": 50, "sell_pct": 50}
        
        buy_pct = (buy_volume / total_volume) * 100
        sell_pct = (sell_volume / total_volume) * 100
        
        if buy_pct > 60:
            state = "STRONG_BUY_PRESSURE"
        elif sell_pct > 60:
            state = "STRONG_SELL_PRESSURE"
        else:
            state = "BALANCED"
            
        return {
            "state": state,
            "buy_pct": round(buy_pct, 2),
            "sell_pct": round(sell_pct, 2)
        }