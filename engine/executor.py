import time

class OrderExecutor:
    def __init__(self, paper_trading: bool = True, api_key: str = "", api_secret: str = ""):
        self.paper_trading = paper_trading
        self.api_key = api_key
        self.api_secret = api_secret
        self.active_position = None  # Stores details of current open trade

    def process_tick(self, signal_result, current_price: float, risk_targets: dict) -> dict:
        """
        Main loop hook: manages existing trades (stop-loss/take-profit) 
        or evaluates signals to open new positions.
        """
        # 1. Manage active open position if one exists
        if self.active_position is not None:
            return self._manage_active_position(current_price)

        # 2. Evaluate entry triggers if no position is active
        signal = signal_result.signal
        confidence = signal_result.confidence

        # Only enter if confidence meets target threshold (>= 40)
        if confidence >= 40:
            stop_loss = risk_targets.get("stop_loss", 0)
            take_profit = risk_targets.get("take_profit", 0)

            if "LONG" in signal or "BUY" in signal:
                return self._open_position("BUY", current_price, stop_loss, take_profit)
            
            elif "SHORT" in signal or "SELL" in signal:
                return self._open_position("SELL", current_price, stop_loss, take_profit)

        return {"status": "IDLE", "reason": "No trade active / low confidence"}

    def _open_position(self, side: str, price: float, stop_loss: float, take_profit: float) -> dict:
        """Opens a position in paper mode or submits a live order."""
        if self.paper_trading:
            self.active_position = {
                "side": side,
                "entry_price": price,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
                "opened_at": time.time()
            }
            return {
                "status": "ORDER_EXECUTED",
                "mode": "PAPER",
                "message": f"Opened {side} @ ${price:.2f} | SL: ${stop_loss:.2f} | TP: ${take_profit:.2f}"
            }
        else:
            return self._submit_live_order(side, price, stop_loss, take_profit)

    def _manage_active_position(self, current_price: float) -> dict:
        """Checks if current price hits Stop Loss or Take Profit levels."""
        pos = self.active_position
        side = pos["side"]
        entry = pos["entry_price"]
        sl = pos["stop_loss"]
        tp = pos["take_profit"]

        closed = False
        reason = ""

        # Long position check
        if side == "BUY":
            if sl > 0 and current_price <= sl:
                closed = True
                reason = "STOP_LOSS_HIT"
            elif tp > 0 and current_price >= tp:
                closed = True
                reason = "TAKE_PROFIT_HIT"

        # Short position check
        elif side == "SELL":
            if sl > 0 and current_price >= sl:
                closed = True
                reason = "STOP_LOSS_HIT"
            elif tp > 0 and current_price <= tp:
                closed = True
                reason = "TAKE_PROFIT_HIT"

        if closed:
            # Calculate return percentage
            pnl_pct = ((current_price - entry) / entry * 100) if side == "BUY" else ((entry - current_price) / entry * 100)
            self.active_position = None  # Reset position
            return {
                "status": "POSITION_CLOSED",
                "reason": reason,
                "entry_price": entry,
                "exit_price": current_price,
                "pnl_pct": round(pnl_pct, 2)
            }

        return {
            "status": "IN_POSITION",
            "side": side,
            "entry_price": entry,
            "current_price": current_price
        }

    def _submit_live_order(self, side: str, price: float, stop_loss: float, take_profit: float) -> dict:
        """Placeholder for Coinbase Advanced API REST order submission."""
        # Endpoint implementation goes here when live keys are configured
        return {
            "status": "LIVE_NOT_CONFIGURED",
            "message": "API keys required for live market order submission."
        }