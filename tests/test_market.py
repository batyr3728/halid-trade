import time

import pytest

import market
from conftest import StubExchange, StubYfinance
from data import CRYPTO_PAIRS, YAHOO_ASSETS


@pytest.fixture
def monitor(monkeypatch, fake_bot, store):
    exchange = StubExchange()
    monkeypatch.setattr(market.ccxt, "binance", lambda *a, **kw: exchange)
    monkeypatch.setattr(market, "yf", StubYfinance)
    monkeypatch.setattr(StubYfinance, "price", 10.0)
    mon = market.MarketMonitor(fake_bot, store)
    store.ensure(42)
    store.toggle(42, "crypto")
    store.toggle(42, "commodities")
    return mon, exchange, fake_bot


def test_crypto_alert_and_cooldown(monitor):
    mon, exchange, bot = monitor
    mon.check_crypto()
    assert not bot.messages

    exchange.tick = 101.0  # +1% > 0.05%
    mon.check_crypto()
    assert len(bot.messages) == len(CRYPTO_PAIRS)
    assert "СИГНАЛ" in bot.messages[0][1]
    assert "Свежие данные (Binance)" in bot.messages[0][1]

    exchange.tick = 102.0
    mon.check_crypto()
    assert len(bot.messages) == len(CRYPTO_PAIRS)  # кулдаун сработал


def test_yahoo_populates_all_assets(monitor):
    mon, _, _ = monitor
    mon.check_yahoo()
    assert set(YAHOO_ASSETS) <= set(mon.rates_snapshot())


def test_candle_signal_goes_to_crypto_subscribers_only(monitor):
    mon, _, bot = monitor
    mon.send_candle_signal("BTC/USDT", "📈 Вверх")
    assert len(bot.messages) == 1
    assert "СИГНАЛ ПО СВЕЧАМ" in bot.messages[0][1]


def test_get_candles_data_calls_binance(monitor):
    mon, exchange, _ = monitor
    assert len(mon.get_candles_data("BTC/USDT")) == 100
    assert exchange.candle_calls == 1


def test_age_warning_for_stale_yahoo_data(monitor, monkeypatch):
    mon, _, bot = monitor
    # Заглушка yfinance отдаёт регулярное время 2023 года — данные устаревшие.
    mon.check_yahoo()
    monkeypatch.setattr(StubYfinance, "price", 10.1)
    mon.check_yahoo()
    assert any("задержкой" in m[1] for m in bot.messages)
