import time
import requests
from collections import deque

class CandleAggregator:
    def __init__(self, timeframe_seconds: int = 60, max_candles: int = 200):
        # Note: If fetching from Coinbase, timeframe_seconds must be one of:
        # 60, 300, 900, 3600, 21600, 86400
        self.timeframe = timeframe_seconds
        self.max_candles = max_candles
        self.completed_candles = deque(maxlen=max_candles)
        self.current_candle = None
        self.seed_history()

    def seed_history(self, product_id="BTC-USD"):
        print(f"⏳ [AGGREGATOR] Fetching historical {self.timeframe}s candles from Coinbase...")
        # Use dynamic timeframe instead of hardcoded 60
        url = f"https://api.exchange.coinbase.com/products/{product_id}/candles?granularity={self.timeframe}"
        headers = {"User-Agent": "Mozilla/5.0"}
        
        try:
            response = requests.get(url, headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    data.reverse()
                    for c in data:
                        self.completed_candles.append({
                            "timestamp": c[0],
                            "low": float(c[1]),
                            "high": float(c[2]),
                            "open": float(c[3]),
                            "close": float(c[4]),
                            "volume": float(c[5])
                        })
                    print(f"✅ [AGGREGATOR] Loaded {len(self.completed_candles)} candles from Coinbase.")
                    return
            else:
                print(f"⚠️ [AGGREGATOR] API returned {response.status_code}: {response.text}")
        except Exception as e:
            print(f"⚠️ [AGGREGATOR] Fetch failed: {e}")

        self._generate_fallback_candles()

    def _generate_fallback_candles(self, base_price: float = 64000.0):
        now = int(time.time())
        # Align 'now' to the current timeframe bucket
        current_bucket = (now // self.timeframe) * self.timeframe
        
        for i in range(self.max_candles, 0, -1):
            ts = current_bucket - (i * self.timeframe)
            self.completed_candles.append({
                "timestamp": ts,
                "open": base_price,
                "high": base_price + 10.0,
                "low": base_price - 10.0,
                "close": base_price,
                "volume": 1.0
            })
        print(f"✅ [AGGREGATOR] Fallback ready with {len(self.completed_candles)} candles.")

    def add_tick(self, price: float, size: float = 0.0, timestamp: float = None):
        if timestamp is None:
            timestamp = time.time()
            
        # 🛡️ GUARDRAIL 1: Fix millisecond timestamps to seconds
        if timestamp > 20000000000: 
            timestamp = timestamp / 1000.0
            
        bucket_time = int(timestamp // self.timeframe) * self.timeframe

        if self.current_candle is None:
            self.current_candle = self._create_new_candle(bucket_time, price, size)
            return

        if bucket_time == self.current_candle["timestamp"]:
            # Update existing candle
            self.current_candle["high"] = max(self.current_candle["high"], price)
            self.current_candle["low"] = min(self.current_candle["low"], price)
            self.current_candle["close"] = price
            self.current_candle["volume"] += size
        else:
            # 🛡️ GUARDRAIL 2: Prevent infinite catch-up loops
            catch_up_count = 0
            while self.current_candle["timestamp"] + self.timeframe < bucket_time:
                self.completed_candles.append(dict(self.current_candle))
                next_bucket_time = self.current_candle["timestamp"] + self.timeframe
                last_close = self.current_candle["close"]
                self.current_candle = self._create_new_candle(next_bucket_time, last_close, 0.0)
                
                catch_up_count += 1
                if catch_up_count > self.max_candles:
                    break # Force break before the server freezes

            # Archive the last candle and start the actual new one
            self.completed_candles.append(dict(self.current_candle))
            self.current_candle = self._create_new_candle(bucket_time, price, size)

    def _create_new_candle(self, timestamp: int, price: float, volume: float) -> dict:
        """Helper to standardize candle creation."""
        return {
            "timestamp": timestamp,
            "open": price,
            "high": price,
            "low": price,
            "close": price,
            "volume": volume
        }

    def get_close_prices(self) -> list:
        closes = [c["close"] for c in self.completed_candles]
        if self.current_candle:
            closes.append(self.current_candle["close"])
        return closes