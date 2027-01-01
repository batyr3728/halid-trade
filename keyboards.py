from telebot import types

from data import EXCHANGES_BY_CATEGORY


def get_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings"),
        types.InlineKeyboardButton("📊 Курсы", callback_data="menu_rates"),
    )
    markup.add(types.InlineKeyboardButton("📰 Новости", callback_data="menu_news"))
    return markup


def get_settings_menu(prefs):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(f"{'✅' if prefs['forex'] else '❌'} Валюты (Forex)", callback_data="toggle_forex"),
        types.InlineKeyboardButton(f"{'✅' if prefs['stocks'] else '❌'} Акции (Компании)", callback_data="toggle_stocks"),
        types.InlineKeyboardButton(f"{'✅' if prefs['crypto'] else '❌'} Криптовалюта", callback_data="toggle_crypto"),
        types.InlineKeyboardButton(f"{'✅' if prefs['commodities'] else '❌'} Золото, Нефть, Индексы", callback_data="toggle_commodities"),
    )
    for category, label in (
        ("forex", "💱 Биржа Forex"),
        ("stocks", "🏢 Биржа Акций"),
        ("crypto", "🪙 Биржа Крипты"),
        ("commodities", "🛢 Биржа Сырья"),
    ):
        current = prefs.get(f"{category}_ex", EXCHANGES_BY_CATEGORY[category][0])
        markup.add(types.InlineKeyboardButton(
            f"{label}: {current.upper()}",
            callback_data=f"cycle_{category}_ex",
        ))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return markup


def get_news_menu(is_news_enabled):
    markup = types.InlineKeyboardMarkup(row_width=1)
    toggle_text = f"{'🔕 Выключить' if is_news_enabled else '🔔 Включить'} рассылку"
    markup.add(types.InlineKeyboardButton(toggle_text, callback_data="toggle_news"))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))
    return markup


def get_rates_menu():
    return types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("🔙 Назад в главное меню", callback_data="back_to_main")
    )


def get_disabled_categories_menu():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("⚙️ Открыть настройки", callback_data="menu_settings"),
        types.InlineKeyboardButton("🏠 Выйти в главное меню", callback_data="back_to_main"),
    )
    return markup
