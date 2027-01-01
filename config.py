import os
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

ALERT_THRESHOLD = 0.05
CHECK_INTERVAL = 30
NEWS_INTERVAL = 300
SCAN_INTERVAL = 60

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env!")