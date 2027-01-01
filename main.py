import logging

import telebot
from telebot import types

from config import BOT_TOKEN, VERSION
from data import (
    BOOLEAN_PREFS,
    COMMODITY_ASSETS,
    CRYPTO_PAIRS,
    EXCHANGE_CATEGORIES,
    FOREX_ASSETS,
    STOCK_ASSETS,
)
from keyboards import (
    get_disabled_categories_menu,
    get_main_menu,
    get_news_menu,
    get_rates_menu,
    get_settings_menu,
)
from market import MarketMonitor
from news import NewsMonitor
from state import SubscriberStore
from utils import escape_markdown

logger = logging.getLogger(__name__)

# Заглушка нужна только для импорта модуля в тестах без .env;
# перед реальным запуском наличие токена проверяется в __main__.
bot = telebot.TeleBot(BOT_TOKEN or "0:TEST_TOKEN_ONLY")
store = SubscriberStore()
monitor = MarketMonitor(bot, store)
news_monitor = NewsMonitor(bot, store)


def answer(call, text=None, show_alert=False):
    try:
        bot.answer_callback_query(call.id, text=text, show_alert=show_alert)
    except Exception as e:
        logger.warning("Не удалось ответить на callback %s: %s", call.id, e)


def safe_edit(call, text, markup):
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup,
            disable_web_page_preview=True,
        )
    except telebot.apihelper.ApiTelegramException as e:
        if "message is not modified" not in str(e):
            logger.warning("Не удалось изменить сообщение в чате %s: %s", call.message.chat.id, e)


def edit_markup(call, markup):
    try:
        bot.edit_message_reply_markup(
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
        )
    except telebot.apihelper.ApiTelegramException as e:
        if "message is not modified" not in str(e):
            logger.warning("Не удалось обновить клавиатуру в чате %s: %s", call.message.chat.id, e)


def build_news_text_and_markup(chat_id):
    prefs = store.get(chat_id)
    cached = news_monitor.news_snapshot()
    if cached:
        lines = ["📰 *Последние новости:*\n"]
        for i, item in enumerate(cached[:5], 1):
            lines.append(f"{i}. [{escape_markdown(item['title'])}]({item['link']})")
        text = "\n\n".join(lines)
    else:
        text = "⏳ Новостей пока нет, подождите пару минут."
    return text, get_news_menu(prefs.get("news", False))


# --- ОБРАБОТЧИКИ ---
@bot.message_handler(commands=["start"])
def start(message):
    chat_id = message.chat.id
    prefs = store.ensure(chat_id)
    text = (
        f"Ассаляму алейкум, {escape_markdown(message.from_user.first_name)}!\n\n"
        "Вы зашли в бот *Halid-Trade* (v" + VERSION + ").\nРаботаем только с реальным рынком.\n\n"
        "Выберите раздел ниже:"
    )
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=get_main_menu())


@bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
def back_to_main(call):
    safe_edit(call, "🏠 *Главное меню*\n\nВыберите нужный раздел:", get_main_menu())
    answer(call)


@bot.callback_query_handler(func=lambda call: call.data == "menu_settings")
def menu_settings(call):
    safe_edit(
        call,
        "⚙️ *Настройки сигналов*\n\nВключите нужные категории:",
        get_settings_menu(store.get(call.message.chat.id)),
    )
    answer(call)


@bot.callback_query_handler(func=lambda call: call.data == "menu_news")
def menu_news(call):
    text, markup = build_news_text_and_markup(call.message.chat.id)
    safe_edit(call, text, markup)
    answer(call)


@bot.callback_query_handler(func=lambda call: call.data == "toggle_news")
def toggle_news_sub(call):
    store.toggle(call.message.chat.id, "news")
    text, markup = build_news_text_and_markup(call.message.chat.id)
    safe_edit(call, text, markup)
    answer(call, "Новости обновлены")


@bot.callback_query_handler(func=lambda call: call.data.startswith("toggle_") and call.data != "toggle_news")
def toggle_setting(call):
    cat = call.data[len("toggle_"):]
    if cat not in BOOLEAN_PREFS or cat == "news":
        answer(call, "Неизвестная настройка", show_alert=True)
        return
    chat_id = call.message.chat.id
    store.toggle(chat_id, cat)
    edit_markup(call, get_settings_menu(store.get(chat_id)))
    answer(call, "Настройка изменена")


@bot.callback_query_handler(func=lambda call: call.data.startswith("cycle_") and call.data.endswith("_ex"))
def cycle_exchange_per_category(call):
    cat = call.data[len("cycle_"):-len("_ex")]
    if cat not in EXCHANGE_CATEGORIES:
        answer(call, "Неизвестная категория", show_alert=True)
        return
    chat_id = call.message.chat.id
    new_ex = store.cycle_exchange(chat_id, cat)
    edit_markup(call, get_settings_menu(store.get(chat_id)))
    answer(call, f"Биржа для {cat}: {new_ex.upper()}")


@bot.callback_query_handler(func=lambda call: call.data == "menu_rates")
def menu_rates(call):
    rates = monitor.rates_snapshot()
    if not rates:
        answer(call, "⏳ Собираю данные, подождите 30 секунд.", show_alert=True)
        return

    prefs = store.get(call.message.chat.id)
    lines = ["📊 *Текущие цены (Реальный рынок):*"]

    if prefs["forex"]:
        lines.append("\n💱 *Валюты (Forex):*")
        for symbol, name in FOREX_ASSETS.items():
            if symbol in rates:
                lines.append(f"• {name}: `{rates[symbol]:.4f}`")
    if prefs["stocks"]:
        lines.append("\n🏢 *Акции:*")
        for symbol, name in STOCK_ASSETS.items():
            if symbol in rates:
                lines.append(f"• {name}: `{rates[symbol]:.2f}`")
    if prefs["crypto"]:
        lines.append("\n🪙 *Криптовалюта:*")
        for symbol, name in CRYPTO_PAIRS.items():
            if symbol in rates:
                lines.append(f"• {name}: `{rates[symbol]:.2f}`")
    if prefs["commodities"]:
        lines.append("\n🛢 *Сырьё и Индексы:*")
        for symbol, name in COMMODITY_ASSETS.items():
            if symbol in rates:
                lines.append(f"• {name}: `{rates[symbol]:.2f}`")

    if len(lines) == 1:
        text = "У вас отключены все категории.\nВключите нужные в настройках или вернитесь в меню."
        markup = get_disabled_categories_menu()
    else:
        text = "\n".join(lines)
        markup = get_rates_menu()

    safe_edit(call, text, markup)
    answer(call)


if __name__ == "__main__":
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в .env!")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    monitor.start()
    news_monitor.start()
    print("🤖 Бот запущен. Нажмите Ctrl+C для остановки.")
    bot.infinity_polling(timeout=20, long_polling_timeout=15)
