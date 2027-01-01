import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

VERSION = "1.1"

# Порог изменения цены между двумя последовательными проверками, %
ALERT_THRESHOLD = 0.05
# Интервалы опроса источников, сек
CHECK_INTERVAL = 30          # Binance (крипта)
YFINANCE_INTERVAL = 120      # Yahoo Finance (валюты, акции, сырьё, индексы)
NEWS_INTERVAL = 300          # Google News RSS
SCAN_INTERVAL = 60           # Сканер 1-минутных свечей Binance
# Минимальный интервал между повторными сигналами по одному активу, сек
SIGNAL_COOLDOWN = 300
# Свеча считается аномальной, если её диапазон >= 99.9% от максимума за 100 свечей
CANDLE_DOMINANCE_RATIO = 0.999
# Файл с настройками подписчиков
STATE_FILE = "subscribers.json"
# Наличие BOT_TOKEN проверяется при запуске в main.py,
# чтобы модули можно было импортировать в тестах без .env.
