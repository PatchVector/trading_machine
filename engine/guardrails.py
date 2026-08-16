class GuardrailsEngine:
    def __init__(self, max_daily_drawdown_pct: float = 5.0, max_consecutive_losses: int = 3):
        self.max_daily_drawdown_pct = max_daily_drawdown_pct
        self.max_consecutive_losses = max_consecutive_losses
        self.consecutive_losses = 0
        self.kill_switch_active = False

    def is_safe_to_trade(self, current_balance: float, starting_balance: float) -> bool:
        """Returns False if any circuit breaker has been tripped."""
        if self.kill_switch_active:
            return False

        # Calculate total daily drawdown
        drawdown_pct = ((starting_balance - current_balance) / starting_balance) * 100
        if drawdown_pct >= self.max_daily_drawdown_pct:
            self.kill_switch_active = True
            print(f"🚨 [GUARDRAILS] MAX DRAWDOWN HIT ({drawdown_pct:.2f}%). Kill switch ACTIVATED.")
            return False

        if self.consecutive_losses >= self.max_consecutive_losses:
            self.kill_switch_active = True
            print(f"🚨 [GUARDRAILS] MAX CONSECUTIVE LOSSES ({self.consecutive_losses}). Kill switch ACTIVATED.")
            return False

        return True

    def record_trade_result(self, pnl_pct: float):
        """Updates consecutive loss tracker after a trade closes."""
        if pnl_pct < 0:
            self.consecutive_losses += 1
            print(f"⚠️ [GUARDRAILS] Loss recorded. Consecutive losses: {self.consecutive_losses}")
        else:
            self.consecutive_losses = 0
            print("✅ [GUARDRAILS] Winning trade. Consecutive loss counter reset.")