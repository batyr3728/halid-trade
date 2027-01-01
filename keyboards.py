from telebot import types

def get_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings"),
        types.InlineKeyboardButton("📊 Курсы", callback_data="menu_rates")
    )
    markup.add(types.InlineKeyboardButton("📰 Новости", callback_data="menu_news"))
    return markup

def get_settings_menu(prefs):
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    # Категории
    markup.add(types.InlineKeyboardButton(f"{'✅' if prefs['forex'] else '❌'} Валюты (Forex)", callback_data="toggle_forex"))
    markup.add(types.InlineKeyboardButton(f"{'✅' if prefs['stocks'] else '❌'} Акции (Компании)", callback_data="toggle_stocks"))
    markup.add(types.InlineKeyboardButton(f"{'✅' if prefs['crypto'] else '❌'} Криптовалюта", callback_data="toggle_crypto"))
    markup.add(types.InlineKeyboardButton(f"{'✅' if prefs['commodities'] else '❌'} Золото, Нефть, Индексы", callback_data="toggle_commodities"))
    
    # Выбор бирж
    markup.add(types.InlineKeyboardButton(f"💱 Биржа Forex: {prefs.get('forex_ex', 'tradingview').upper()}", callback_data="cycle_forex_ex"))
    markup.add(types.InlineKeyboardButton(f"🏢 Биржа Акций: {prefs.get('stocks_ex', 'tradingview').upper()}", callback_data="cycle_stocks_ex"))
    markup.add(types.InlineKeyboardButton(f"🪙 Биржа Крипты: {prefs.get('crypto_ex', 'binance').upper()}", callback_data="cycle_crypto_ex"))
    
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return markup

def get_news_menu(is_news_enabled):
    markup = types.InlineKeyboardMarkup(row_width=1)
    toggle_text = f"{'🔕 Выключить' if is_news_enabled else '🔔 Включить'} рассылку"
    markup.add(types.InlineKeyboardButton(toggle_text, callback_data="toggle_news"))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return markup