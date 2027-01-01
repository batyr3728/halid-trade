import time
import threading
import feedparser
from config import NEWS_INTERVAL
from data import NEWS_KEYWORDS

cached_news = []
sent_news = set()

def set_bot_and_subs(bot_instance, subs_dict):
    global bot, subscribers
    bot = bot_instance
    subscribers = subs_dict

def check_news_loop():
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

def start_news_thread(bot_instance, subs_dict):
    set_bot_and_subs(bot_instance, subs_dict)
    threading.Thread(target=check_news_loop, daemon=True).start()