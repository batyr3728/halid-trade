import time
import threading
import ccxt
import yfinance as yf
from config import ALERT_THRESHOLD, CHECK_INTERVAL, SCAN_INTERVAL
from data import PAIRS_TO_SCAN, FOREX_ASSETS, STOCK_ASSETS, CRYPTO_PAIRS, COMMODITY_ASSETS, get_exchange_link

# Глобальные кэши (для доступа из main.py)
last_rates = {}
subscribers = {} 

def set_bot_and_subs(bot_instance, subs_dict):
    global bot, subscribers
    bot = bot_instance
    subscribers = subs_dict

def send_alert(asset_name, price, change, category, market_time, symbol):
    direction = "📈 РОСТ" if change > 0 else "📉 ПАДЕНИЕ"
    source_time = time.strftime('%H:%M:%S', time.localtime(market_time)) if isinstance(market_time, int) and market_time > 0 else time.strftime('%H:%M:%S')
    age_text = f"⚠️ Возраст данных: {int(time.time() - market_time)} сек." if isinstance(market_time, int) and market_time > 0 and (time.time() - market_time) > 60 else "🟢 Свежие данные"

    for chat_id, prefs in subscribers.items():
        if prefs.get(category):
            ex = prefs.get("exchange", "binance")
            link = get_exchange_link(symbol, ex)
            msg = (
                f"⚠️ *СИГНАЛ: СКАЧОК!*\n\nАктив: *{asset_name}*\nЦена: `{price:.4f}`\nИзм: `{change:+.2f}%` ({direction})\n\n"
                f"🕒 Источник: `{source_time}`\n{age_text}\n\n[Открыть на {ex.upper()}]({link})"
            )
            try: bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
            except: pass

def check_market_loop():
    global last_rates
    print("📡 Мониторинг рынка запущен...")
    exchange = ccxt.binance()
    while True:
        try:
            for pair, name in {**CRYPTO_PAIRS, 'PAXG/USDT': 'Золото (Gold)'}.items():
                ticker = exchange.fetch_ticker(pair)
                current = ticker['last']
                if pair in last_rates and abs(((current - last_rates[pair]) / last_rates[pair]) * 100) >= ALERT_THRESHOLD:
                    send_alert(name, current, ((current - last_rates[pair]) / last_rates[pair]) * 100, "crypto", None, pair)
                last_rates[pair] = current
        except Exception: pass

        try:
            for symbol, name in {**FOREX_ASSETS, **STOCK_ASSETS, "^GSPC": "S&P 500", "^IXIC": "Nasdaq"}.items():
                try:
                    info = yf.Ticker(symbol).info
                    current = info.get('regularMarketPrice')
                    market_time = info.get('regularMarketTime')
                    if current and symbol in last_rates and abs(((current - last_rates[symbol]) / last_rates[symbol]) * 100) >= ALERT_THRESHOLD:
                        cat = "forex" if symbol in FOREX_ASSETS else "stocks" if symbol in STOCK_ASSETS else "commodities"
                        send_alert(name, current, ((current - last_rates[symbol]) / last_rates[symbol]) * 100, cat, market_time, symbol)
                    if current: last_rates[symbol] = current
                except: pass
        except Exception: pass
        time.sleep(CHECK_INTERVAL)

def get_candles_data(pair):
    try:
        ohlcv = ccxt.binance().fetch_ohlcv(pair, timeframe='1m', limit=100)
        return [[c[1], c[2], c[3], c[4]] for c in ohlcv]
    except: return []

def scanner_loop():
    print("🔎 Сканер свечей запущен в фоне...")
    while True:
        for pair in PAIRS_TO_SCAN:
            try:
                candles = get_candles_data(pair)
                if not candles or len(candles) < 100: continue
                lengths = [h - l for o, h, l, c in candles]
                if lengths[-1] >= max(lengths) * 0.999:
                    direction = "📈 Вверх" if candles[-1][3] > candles[-1][0] else "📉 Вниз"
                    now = time.strftime('%d.%m.%Y %H:%M')
                    for chat_id, prefs in subscribers.items():
                        if prefs.get("forex"):
                            ex = prefs.get("exchange", "binance")
                            link = get_exchange_link(pair, ex)
                            msg = f"🟢 *СИГНАЛ ПО СВЕЧАМ* 🟢\n\n💱 Пара: {pair}. {direction}\n📡 Источник: Реальный рынок\n\n🕒 Время: {now}\n\n[Открыть на {ex.upper()}]({link})"
                            try: bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
                            except: pass
            except: pass
        time.sleep(SCAN_INTERVAL)

def start_threads(bot_instance, subs_dict):
    set_bot_and_subs(bot_instance, subs_dict)
    threading.Thread(target=check_market_loop, daemon=True).start()
    threading.Thread(target=scanner_loop, daemon=True).start()