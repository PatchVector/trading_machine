from dataclasses import dataclass

@dataclass
class SignalResult:
    signal: str
    confidence: int
    trend: str
    rsi: float
    ema20: float
    ema50: float