import pandas as pd
import numpy as np


def ema(data, period):
    series = pd.Series(data)
    return (
        series
        .ewm(
            span=period,
            adjust=False
        )
        .mean()
        .values
    )


def rsi(data, period=14):
    series = pd.Series(data)
    delta = series.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/period,
        min_periods=period,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/period,
        min_periods=period,
        adjust=False
    ).mean()

    rs = (
        avg_gain /
        avg_loss.replace(0, np.nan)
    )

    result = 100 - (100/(1+rs))
    return result.fillna(100).values


def vwap(high: list | pd.Series, low: list | pd.Series, close: list | pd.Series, volume: list | pd.Series) -> np.ndarray:
    h = pd.Series(high)
    l = pd.Series(low)
    c = pd.Series(close)
    v = pd.Series(volume)
    
    typical_price = (h + l + c) / 3
    cumulative_tpv = (typical_price * v).cumsum()
    cumulative_volume = v.cumsum()
    
    return (cumulative_tpv / cumulative_volume).bfill().values


def obv(close: list | pd.Series, volume: list | pd.Series) -> np.ndarray:
    c = pd.Series(close)
    v = pd.Series(volume)
    
    direction = np.where(c > c.shift(1), 1, np.where(c < c.shift(1), -1, 0))
    return (direction * v).cumsum().values