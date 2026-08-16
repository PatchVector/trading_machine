class DecisionEngine:
    def decide(self, trend, momentum, confidence):
        # Extract trend safely whether dict or object
        t_trend = trend.get("trend") if isinstance(trend, dict) else getattr(trend, "trend", "NEUTRAL")
        
        if confidence >= 40:
            if t_trend == "STRONG_BULL":
                return "STRONG LONG"
            if t_trend == "STRONG_BEAR":
                return "STRONG SHORT"
        return "WAIT"

def decide(trend, momentum, confidence=40):
    """Standalone wrapper function to fix engine imports."""
    # Safely extract scores and trend values
    t_score = trend.get("score", 0) if isinstance(trend, dict) else getattr(trend, "score", 0)
    m_score = momentum.get("score", 0) if isinstance(momentum, dict) else getattr(momentum, "score", 0)
    t_trend = trend.get("trend", "NEUTRAL") if isinstance(trend, dict) else getattr(trend, "trend", "NEUTRAL")

    # Calculate simple score-based confidence if not passed directly
    if isinstance(confidence, (int, float)) == False:
        confidence = t_score + m_score
        
    if confidence >= 40:
        if t_trend == "STRONG_BULL":
            return "STRONG LONG", confidence
        if t_trend == "STRONG_BEAR":
            return "STRONG SHORT", confidence
            
    return "WAIT", confidence