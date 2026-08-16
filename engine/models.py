from dataclasses import dataclass


@dataclass
class TrendResult:
    trend: str
    ema20: float
    ema50: float
    score: int


@dataclass
class MomentumResult:
    state: str
    rsi: float
    momentum: float
    score: int


@dataclass
class SignalResult:
    signal: str
    confidence: int
    trend: str
    rsi: float
    ema20: float
    ema50: float