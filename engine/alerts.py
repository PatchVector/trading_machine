import requests

class AlertEngine:
    def __init__(self, telegram_token: str = "", chat_id: str = ""):
        self.telegram_token = telegram_token
        self.chat_id = chat_id

    def send_alert(self, message: str):
        """Prints alert to terminal and forwards to Telegram if credentials exist."""
        print(f"🔔 [ALERT] {message}")

        if self.telegram_token and self.chat_id:
            try:
                url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
                requests.post(url, data={"chat_id": self.chat_id, "text": message}, timeout=5)
            except Exception as e:
                print(f"❌ [ALERT ERROR] Failed to send Telegram push: {e}")
                