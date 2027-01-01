import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from state import SubscriberStore  # noqa: E402


class FakeBot:
    def __init__(self):
        self.messages = []
        self.edits = []
        self.answers = []
        self.lock = threading.Lock()

    def send_message(self, chat_id, text, **kwargs):
        with self.lock:
            self.messages.append((str(chat_id), text, kwargs))

    def edit_message_text(self, text, chat_id, message_id, **kwargs):
        with self.lock:
            self.edits.append((str(chat_id), text, kwargs))

    def edit_message_reply_markup(self, chat_id, message_id, **kwargs):
        with self.lock:
            self.edits.append((str(chat_id), None, kwargs))

    def answer_callback_query(self, call_id, text=None, show_alert=False):
        with self.lock:
            self.answers.append((call_id, text, show_alert))


class StubExchange:
    def __init__(self, tick=100.0):
        self.tick = tick
        self.candle_calls = 0

    def fetch_ticker(self, pair):
        return {"last": self.tick}

    def fetch_ohlcv(self, pair, timeframe="1m", limit=100):
        self.candle_calls += 1
        return [[0, 1, 2, 1, 1, 0] for _ in range(limit)]


class StubYfinance:
    price = 10.0

    @classmethod
    def Ticker(cls, symbol):
        class _Ticker:
            @property
            def info(self):
                return {"regularMarketPrice": cls.price, "regularMarketTime": 1_700_000_000}
        return _Ticker()


@pytest.fixture
def fake_bot():
    return FakeBot()


@pytest.fixture
def store(tmp_path):
    return SubscriberStore(tmp_path / "subscribers.json")
