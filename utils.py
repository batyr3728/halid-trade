import re
import time

_MARKDOWN_V1 = re.compile(r"([_*`\[])")


def escape_markdown(text):
    """Экранирует символы, ломающие Telegram Markdown (legacy) в пользовательском тексте."""
    return _MARKDOWN_V1.sub(r"\\\1", str(text))


def format_age(market_time):
    """Возраст данных по метке времени источника или честное предупреждение."""
    now = time.time()
    if not isinstance(market_time, (int, float)) or market_time <= 0:
        return "⚠️ Время источника неизвестно (данные могут быть с задержкой)"
    age = int(now - market_time)
    if age < 0:
        return "🟢 Свежие данные"
    if age > 3600:
        return f"⚠️ Данные с задержкой: {age // 60} мин. (рынок может быть закрыт)"
    if age > 60:
        return f"⚠️ Возраст данных: {age} сек."
    return "🟢 Свежие данные"
