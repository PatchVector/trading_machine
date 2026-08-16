class PositionEngine:
    def calculate_size(self, account_balance, risk_per_trade_pct, entry_price, stop_loss_price):
        if entry_price == stop_loss_price or stop_loss_price == 0:
            return 0
            
        # Example: Risking 1% of a $10,000 account = $100 risk
        risk_amount = account_balance * (risk_per_trade_pct / 100)
        
        # How much we lose per 1 unit of the asset if stop loss is hit
        price_risk_per_unit = abs(entry_price - stop_loss_price)
        
        # How many units we can buy without exceeding the risk amount
        position_size = risk_amount / price_risk_per_unit
        
        return round(position_size, 6)