import telebot
from telebot import types
import threading
import time
import ccxt
import yfinance as yf
import feedparser
import random
from config import BOT_TOKEN, ALERT_THRESHOLD, CHECK_INTERVAL, NEWS_INTERVAL, SCAN_INTERVAL

# apihelper.proxy = {'https': 'http://127.0.0.1:7890', 'http': 'http://127.0.0.1:7890'}

bot = telebot.TeleBot(BOT_TOKEN)
last_rates = {}
sent_news = set()
cached_news = []
subscribers = {}

# --- СПИСОК ПАР ДЛЯ СКАНЕРА ---
PAIRS_TO_SCAN = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "EUR/GBP", "BTC/USDT", "ETH/USDT", "SOL/USDT"]

# --- БАЗЫ АКТИВОВ ---
FOREX_ASSETS = {
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY", "USDCHF=X": "USD/CHF",
    "USDCAD=X": "USD/CAD", "AUDUSD=X": "AUD/USD", "NZDUSD=X": "NZD/USD", "EURGBP=X": "EUR/GBP",
    "EURJPY=X": "EUR/JPY", "GBPJPY=X": "GBP/JPY", "AUDJPY=X": "AUD/JPY", "USDRUB=X": "USD/RUB",
    "USDTRY=X": "USD/TRY", "USDCNY=X": "USD/CNY", "USDINR=X": "USD/INR"
}
STOCK_ASSETS = {"AAPL": "Apple", "MSFT": "Microsoft", "TSLA": "Tesla", "AMZN": "Amazon", "GOOGL": "Google", "NVDA": "Nvidia"}
CRYPTO_PAIRS = {'BTC/USDT': 'BTC/USDT', 'ETH/USDT': 'ETH/USDT', 'SOL/USDT': 'SOL/USDT', 'TON/USDT': 'TON/USDT'}
COMMODITY_ASSETS = {"GC=F": "Золото (Gold)", "SI=F": "Серебро (Silver)", "CL=F": "Нефть (Crude Oil)", "NG=F": "Газ (Natural Gas)", "^GSPC": "S&P 500", "^IXIC": "Nasdaq"}

NEWS_KEYWORDS = ["рынок", "акции", "биткоин", "тесла", "маск", "доллар", "евро", "нефть", "золото", "фрс"]

# --- ГЕНЕРАЦИЯ ССЫЛОК ---
def get_exchange_link(symbol, category, prefs):
    ex = prefs.get(f"{category}_ex", "tradingview")
    
    if category == "crypto":
        if ex == "binance": return f"https://www.binance.com/ru/trade/{symbol.replace('/', '_')}"
        elif ex == "bybit": return f"https://www.bybit.com/ru-RU/trade/spot/{symbol.replace('/', '')}"
        elif ex == "okx": return f"https://www.okx.com/trade-spot/{symbol.replace('/', '-').lower()}"
        elif ex == "kraken": return f"https://pro.kraken.com/app/trade/{symbol.replace('/', '-').lower()}"
        else: return f"https://ru.tradingview.com/chart/?symbol={symbol}"
    
    elif category in ["stocks", "forex", "commodities"]:
        if ex == "investing": return f"https://ru.investing.com/search/?q={symbol.replace('=X', '')}"
        else: return f"https://ru.tradingview.com/chart/?symbol={symbol}"
        
    return f"https://www.google.com/search?q={symbol}"

# --- МЕНЮ ---
def get_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings"),
        types.InlineKeyboardButton("📊 Курсы", callback_data="menu_rates")
    )
    markup.add(types.InlineKeyboardButton("📰 Новости", callback_data="menu_news"))
    return markup

def get_settings_menu(chat_id):
    prefs = subscribers.get(chat_id, {"forex": False, "stocks": False, "crypto": False, "commodities": False, "forex_ex": "tradingview", "stocks_ex": "tradingview", "crypto_ex": "binance"})
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(f"{'✅' if prefs['forex'] else '❌'} Валюты (Forex)", callback_data="toggle_forex"),
        types.InlineKeyboardButton(f"{'✅' if prefs['stocks'] else '❌'} Акции (Компании)", callback_data="toggle_stocks"),
        types.InlineKeyboardButton(f"{'✅' if prefs['crypto'] else '❌'} Криптовалюта", callback_data="toggle_crypto"),
        types.InlineKeyboardButton(f"{'✅' if prefs['commodities'] else '❌'} Золото, Нефть, Индексы", callback_data="toggle_commodities"),
        types.InlineKeyboardButton(f"💱 Биржа Forex: {prefs['forex_ex'].upper()}", callback_data="cycle_forex_ex"),
        types.InlineKeyboardButton(f"🏢 Биржа Акций: {prefs['stocks_ex'].upper()}", callback_data="cycle_stocks_ex"),
        types.InlineKeyboardButton(f"🪙 Биржа Крипты: {prefs['crypto_ex'].upper()}", callback_data="cycle_crypto_ex"),
        types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")
    )
    return markup

def build_news_text_and_markup(chat_id):
    prefs = subscribers.get(chat_id, {"news": False})
    if cached_news:
        lines = ["📰 *Последние новости:*\n"]
        for i, news in enumerate(cached_news[:5], 1):
            title = news['title'].replace('"', '').replace("'", "")
            lines.append(f"{i}. [{title}]({news['link']})")
        text = "\n\n".join(lines)
    else:
        text = "⏳ Новостей пока нет, подождите пару минут."

    markup = types.InlineKeyboardMarkup(row_width=1)
    toggle_text = f"{'🔕 Выключить' if prefs.get('news') else '🔔 Включить'} рассылку"
    markup.add(types.InlineKeyboardButton(toggle_text, callback_data="toggle_news"))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return text, markup

# --- СИГНАЛЫ ---
def send_alert(asset_name, price, change, category, market_time, symbol):
    direction = "📈 РОСТ" if change > 0 else "📉 ПАДЕНИЕ"
    source_time = time.strftime('%H:%M:%S', time.localtime(market_time)) if isinstance(market_time, int) and market_time > 0 else time.strftime('%H:%M:%S')
    age_text = f"⚠️ Возраст данных: {int(time.time() - market_time)} сек." if isinstance(market_time, int) and market_time > 0 and (time.time() - market_time) > 60 else "🟢 Свежие данные"

    for chat_id, prefs in subscribers.items():
        if prefs.get(category):
            ex = prefs.get(f"{category}_ex", "tradingview")
            link = get_exchange_link(symbol, category, prefs)
            msg = (
                f"⚠️ *СИГНАЛ: СКАЧОК!*\n\nАктив: *{asset_name}*\nЦена: `{price:.4f}`\nИзм: `{change:+.2f}%` ({direction})\n\n"
                f"🕒 Источник: `{source_time}`\n{age_text}\n\n[Открыть на {ex.upper()}]({link})"
            )
            try: bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
            except: pass

# --- НОВОСТИ ---
def check_news():
    global cached_news
    print("📰 Мониторинг новостей запущен...")
    rss_url = "https://news.google.com/rss/search?q=акции+криптовалюта+тесла+биткоин+форекс+when:1d&hl=ru&gl=RU&ceid=RU:ru"
    while True:
        try:
            feed = feedparser.parse(rss_url)
            for entry in feed.entries:
                title, link = entry.title, entry.link
                if not any(n['link'] == link for n in cached_news):
                    cached_news.insert(0, {"title": title, "link": link})
                    if len(cached_news) > 20: cached_news.pop()

                title_lower = title.lower()
                if link not in sent_news and any(kw in title_lower for kw in NEWS_KEYWORDS):
                    sent_news.add(link)
                    clean_title = title.replace('"', '').replace("'", "")
                    msg = f"📰 *НОВОСТИ:*\n\n[{clean_title}]({link})"
                    for chat_id, prefs in subscribers.items():
                        if prefs.get("news"):
                            try: bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
                            except: pass
        except Exception as e: print(f"⚠️ Ошибка новостей: {e}")
        time.sleep(NEWS_INTERVAL)

# --- СКАНЕР СВЕЧЕЙ ---
def get_candles_data(pair):
    try:
        ohlcv = ccxt.binance().fetch_ohlcv(pair, timeframe='1m', limit=100)
        return [[c[1], c[2], c[3], c[4]] for c in ohlcv]
    except: return []

def run_scanner():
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
                        if prefs.get("forex") or prefs.get("crypto"):
                            cat = "crypto" if "USDT" in pair else "forex"
                            ex = prefs.get(f"{cat}_ex", "tradingview")
                            link = get_exchange_link(pair, cat, prefs)
                            msg = f"🟢 *СИГНАЛ ПО СВЕЧАМ* 🟢\n\n💱 Пара: {pair}. {direction}\n📡 Источник: Реальный рынок\n\n🕒 Время: {now}\n\n[Открыть на {ex.upper()}]({link})"
                            try: bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
                            except: pass
            except: pass
        time.sleep(SCAN_INTERVAL)

# --- МОНИТОРИНГ КУРСОВ ---
def check_market():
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

# Запуск потоков
threading.Thread(target=check_market, daemon=True).start()
threading.Thread(target=check_news, daemon=True).start()
threading.Thread(target=run_scanner, daemon=True).start()

# --- ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ ДЛЯ БЕЗОПАСНОГО РЕДАКТИРОВАНИЯ ---
def safe_edit(call, text, markup):
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup, disable_web_page_preview=True)
    except telebot.apihelper.ApiTelegramException as e:
        if "message is not modified" in str(e): pass
        else: pass

# --- ОБРАБОТЧИКИ ---
@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    if chat_id not in subscribers:
        subscribers[chat_id] = {
            "forex": False, "stocks": False, "crypto": False, "commodities": False, "news": False,
            "forex_ex": "tradingview", "stocks_ex": "tradingview", "crypto_ex": "binance"
        }
        
    text = f"Ассаляму алейкум, {message.from_user.first_name}!\n\nВы зашли в бот *Halid-Trade*.\nРаботаем только с реальным рынком.\n\nВыберите раздел ниже:"
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=get_main_menu())

@bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
def back_to_main(call):
    safe_edit(call, "🏠 *Главное меню*\n\nВыберите нужный раздел:", get_main_menu())
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data == "menu_settings")
def menu_settings(call):
    safe_edit(call, "⚙️ *Настройки сигналов*\n\nВключите нужные категории:", get_settings_menu(call.message.chat.id))
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data == "toggle_news")
def toggle_news_sub(call):
    chat_id = call.message.chat.id
    if chat_id not in subscribers:
        subscribers[chat_id] = {"forex": False, "stocks": False, "crypto": False, "commodities": False, "news": False, "forex_ex": "tradingview", "stocks_ex": "tradingview", "crypto_ex": "binance"}
    
    subscribers[chat_id]["news"] = not subscribers[chat_id]["news"]
    text, markup = build_news_text_and_markup(chat_id)
    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id, "Новости обновлены")

@bot.callback_query_handler(func=lambda call: call.data.startswith('toggle_') and call.data != "toggle_news")
def toggle_setting(call):
    chat_id = call.message.chat.id
    if chat_id not in subscribers:
        subscribers[chat_id] = {"forex": False, "stocks": False, "crypto": False, "commodities": False, "news": False, "forex_ex": "tradingview", "stocks_ex": "tradingview", "crypto_ex": "binance"}
    
    cat = call.data.replace("toggle_", "")
    if cat in subscribers[chat_id]:
        subscribers[chat_id][cat] = not subscribers[chat_id][cat]
        
    try:
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_settings_menu(chat_id))
    except: pass
    bot.answer_callback_query(call.id, "Настройка изменена")

# --- ВЫБОР БИРЖИ ДЛЯ КАЖДОЙ КАТЕГОРИИ ---
@bot.callback_query_handler(func=lambda call: call.data.startswith('cycle_') and call.data.endswith('_ex'))
def cycle_exchange_per_category(call):
    chat_id = call.message.chat.id
    if chat_id not in subscribers:
        subscribers[chat_id] = {"forex": False, "stocks": False, "crypto": False, "commodities": False, "news": False, "forex_ex": "tradingview", "stocks_ex": "tradingview", "crypto_ex": "binance"}
    
    cat = call.data.replace("cycle_", "").replace("_ex", "")
    
    if cat == "crypto":
        exchanges = ["binance", "bybit", "okx", "kraken", "tradingview"]
    else:
        exchanges = ["tradingview", "investing"]
        
    current = subscribers[chat_id].get(f"{cat}_ex", exchanges[0])
    next_idx = (exchanges.index(current) + 1) % len(exchanges)
    subscribers[chat_id][f"{cat}_ex"] = exchanges[next_idx]
    
    try:
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_settings_menu(chat_id))
    except: pass
    bot.answer_callback_query(call.id, f"Биржа для {cat}: {exchanges[next_idx].upper()}")

@bot.callback_query_handler(func=lambda call: call.data == "menu_news")
def menu_news(call):
    text, markup = build_news_text_and_markup(call.message.chat.id)
    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data == "menu_rates")
def menu_rates(call):
    chat_id = call.message.chat.id
    if not last_rates:
        bot.answer_callback_query(call.id, "⏳ Собираю данные, подождите 30 секунд.", show_alert=True)
        return
        
    prefs = subscribers.get(chat_id, {"forex": False, "stocks": False, "crypto": False, "commodities": False})
    lines = ["📊 *Текущие цены (Реальный рынок):*"]
    
    if prefs["forex"]:
        lines.append("\n💱 *Валюты (Forex):*")
        for symbol, name in FOREX_ASSETS.items():
            if symbol in last_rates: lines.append(f"• {name}: `{last_rates[symbol]:.4f}`")
    if prefs["stocks"]:
        lines.append("\n🏢 *Акции:*")
        for symbol, name in STOCK_ASSETS.items():
            if symbol in last_rates: lines.append(f"• {name}: `{last_rates[symbol]:.2f}`")
    if prefs["crypto"]:
        lines.append("\n🪙 *Криптовалюта:*")
        for symbol, name in CRYPTO_PAIRS.items():
            if symbol in last_rates: lines.append(f"• {name}: `{last_rates[symbol]:.2f}`")
    if prefs["commodities"]:
        lines.append("\n🛢 *Сырьё и Индексы:*")
        if 'PAXG/USDT' in last_rates: lines.append(f"• Золото (Gold): `{last_rates['PAXG/USDT']:.2f}`")
        for symbol, name in COMMODITY_ASSETS.items():
            if symbol in last_rates and symbol in ["^GSPC", "^IXIC"]: lines.append(f"• {name}: `{last_rates[symbol]:.2f}`")
                
    if len(lines) == 1:
        text = "У вас отключены все категории.\nВключите нужные в настройках или вернитесь в меню."
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("⚙️ Открыть настройки", callback_data="menu_settings"),
            types.InlineKeyboardButton("🏠 Выйти в главное меню", callback_data="back_to_main")
        )
    else:
        text = "\n".join(lines)
        markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад в главное меню", callback_data="back_to_main"))
        
    safe_edit(call, text, markup)
    bot.answer_callback_query(call.id)

if __name__ == "__main__":
    print("🤖 Бот запущен. Нажмите Ctrl+C для остановки.")
    bot.infinity_polling(timeout=20, long_polling_timeout=15)