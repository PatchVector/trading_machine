import requests
import pandas as pd
from engine.signal_engine import SignalEngine

def run_backtest(product_id="BTC-USD", granularity=3600):
    print("⏳ Fetching historical candle data from Coinbase...")
    url = f"https://api.exchange.coinbase.com/products/{product_id}/candles?granularity={granularity}"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        print("❌ Error fetching data.")
        return

    data = response.json()
    # Coinbase returns candles ordered newest to oldest; reverse it for chronological order
    df = pd.DataFrame(data, columns=['time', 'low', 'high', 'open', 'close', 'volume'])
    df = df.iloc[::-1].reset_index(drop=True)

    engine = SignalEngine()
    prices = []
    trades = []
    in_position = False
    entry_price = 0.0

    print("📊 Running strategy backtest...")

    for idx, row in df.iterrows():
        prices.append(row['close'])
        if len(prices) < 50:
            continue

        result = engine.analyze(prices)

        # Entry logic
        if not in_position and result.confidence >= 40:
            if "BUY" in result.signal or "LONG" in result.signal:
                in_position = True
                entry_price = row['close']

        # Exit logic
        elif in_position and ("SELL" in result.signal or "SHORT" in result.signal or result.signal == "WAIT"):
            exit_price = row['close']
            pnl = ((exit_price - entry_price) / entry_price) * 100
            trades.append(pnl)
            in_position = False

    # Calculate statistics
    if not trades:
        print("ℹ️ No trades triggered during this backtest window.")
        return

    winning_trades = [t for t in trades if t > 0]
    win_rate = (len(winning_trades) / len(trades)) * 100
    total_return = sum(trades)

    print("\n================ BACKTEST RESULTS ================")
    print(f"Total Trades Evaluated: {len(trades)}")
    print(f"Win Rate:              {win_rate:.2f}%")
    print(f"Total Cumulative PnL:   {total_return:.2f}%")
    print("==================================================")

if __name__ == "__main__":
    run_backtest()