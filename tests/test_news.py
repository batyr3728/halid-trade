import io

import news
from news import NewsMonitor


class StubFeed:
    bozo = 0
    entries = [
        {"title": "Биткоин _растёт_ *быстро* [новости]", "link": "https://example.com/1"},
        {"title": "Новость про погоду", "link": "https://example.com/2"},
    ]


def test_news_dedup_and_escaping(monkeypatch, fake_bot, store):
    monkeypatch.setattr(news.feedparser, "parse", lambda data: StubFeed())
    monkeypatch.setattr(news.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(b""))
    store.ensure(7)
    store.toggle(7, "news")

    monitor = NewsMonitor(fake_bot, store)
    monitor.check_news_once()
    monitor.check_news_once()  # повторная отправка не должна дублироваться

    assert len(fake_bot.messages) == 1
    assert r"\_растёт\_" in fake_bot.messages[0][1]
    assert len(monitor.news_snapshot()) == 2


def test_sent_news_bounded():
    monitor = NewsMonitor(None, None)
    for i in range(600):
        monitor._mark_sent(f"https://example.com/{i}")
    assert len(monitor._sent_order) == 500
    assert len(monitor._sent_set) == 500
