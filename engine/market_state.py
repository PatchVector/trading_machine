class MarketState:
    def __init__(self):
        self.signal = "WAIT"
        self.confidence = 0
        self.trend = "NEUTRAL"
        self.rsi = 50.0