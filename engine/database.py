import sqlite3
import time

class DatabaseEngine:
    def __init__(self, db_path: str = "trading_bot.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Creates the trades table and configures the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Enable Write-Ahead Logging for better concurrency
                conn.execute("PRAGMA journal_mode=WAL;")
                
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS trades (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp REAL,
                        side TEXT,
                        entry_price REAL,
                        exit_price REAL,
                        pnl_pct REAL,
                        reason TEXT
                    )
                """)
                conn.commit()
        except sqlite3.Error as e:
            print(f"🚨 [DATABASE] Initialization error: {e}")

    def log_trade(self, side: str, entry_price: float, exit_price: float, pnl_pct: float, reason: str):
        """Logs a completed trade into the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO trades (timestamp, side, entry_price, exit_price, pnl_pct, reason)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (time.time(), side, entry_price, exit_price, pnl_pct, reason))
                conn.commit()
                print(f"💾 [DATABASE] Saved trade: {side} | PnL: {pnl_pct}% | Reason: {reason}")
        except sqlite3.Error as e:
            # Prevent a database failure from crashing the entire trading loop
            print(f"⚠️ [DATABASE] Failed to log trade: {e}")
            
    def get_recent_trades(self, limit: int = 50) -> list:
        """Fetches recent trades for analysis or reporting."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Return rows as dictionaries for easier usage in Python
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM trades 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                """, (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            print(f"⚠️ [DATABASE] Failed to fetch trades: {e}")
            return []