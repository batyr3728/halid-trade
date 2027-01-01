"""Мониторинг новостей через Google News RSS."""

import collections
import logging
import threading
import time
import urllib.request

import feedparser

from config import NEWS_INTERVAL
from data import NEWS_KEYWORDS
from utils import escape_markdown

logger = logging.getLogger(__name__)

RSS_URL = (
    "https://news.google.com/rss/search?"
    "q=акции+криптовалюта+тесла+биткоин+форекс+when:1d&hl=ru&gl=RU&ceid=RU:ru"
)
MAX_CACHED_NEWS = 20
MAX_SENT_NEWS = 500


class NewsMonitor:
    def __init__(self, bot, store):
        self.bot = bot
        self.store = store
        self.cached_news = []
        self._sent_order = collections.deque(maxlen=MAX_SENT_NEWS)
        self._sent_set = set()
        self._lock = threading.Lock()

    def news_snapshot(self):
        with self._lock:
            return list(self.cached_news)

    def _mark_sent(self, link):
        with self._lock:
            if link in self._sent_set:
                return False
            if len(self._sent_order) == MAX_SENT_NEWS:
                self._sent_set.discard(self._sent_order.popleft())
            self._sent_order.append(link)
            self._sent_set.add(link)
            return True

    def check_news_once(self):
        req = urllib.request.Request(RSS_URL, headers={"User-Agent": "Halid-Trade/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            feed = feedparser.parse(resp.read())
        if feed.bozo and not feed.entries:
            logger.warning("Ошибка разбора RSS: %s", feed.bozo_exception)

        for entry in feed.entries:
            title = entry.get("title", "")
            link = entry.get("link", "")
            if not title or not link:
                continue
            clean_title = title.replace('"', "").replace("'", "")

            with self._lock:
                if not any(n["link"] == link for n in self.cached_news):
                    self.cached_news.insert(0, {"title": clean_title, "link": link})
                    del self.cached_news[MAX_CACHED_NEWS:]

            if not any(kw in title.lower() for kw in NEWS_KEYWORDS):
                continue
            if not self._mark_sent(link):
                continue

            msg = f"📰 *НОВОСТИ:*\n\n[{escape_markdown(clean_title)}]({link})"
            for chat_id, prefs in self.store.snapshot().items():
                if prefs.get("news"):
                    try:
                        self.bot.send_message(
                            chat_id, msg,
                            parse_mode="Markdown",
                            disable_web_page_preview=True,
                        )
                    except Exception as e:
                        logger.warning("Не удалось отправить новость в чат %s: %s", chat_id, e)

    def check_news_loop(self):
        logger.info("Мониторинг новостей запущен")
        while True:
            try:
                self.check_news_once()
            except Exception as e:
                logger.warning("Ошибка новостей: %s", e)
            time.sleep(NEWS_INTERVAL)

    def start(self):
        threading.Thread(
            target=self._run_forever,
            name="halid-news",
            daemon=True,
        ).start()

    def _run_forever(self):
        while True:
            try:
                self.check_news_loop()
            except Exception:
                logger.exception("Неожиданный сбой в потоке новостей; перезапуск через 10 сек")
                time.sleep(10)
