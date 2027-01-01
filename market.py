"""Мониторинг котировок и сканер свечей."""

import logging
import threading
import time

import ccxt
import yfinance as yf

from config import (
    ALERT_THRESHOLD,
    CANDLE_DOMINANCE_RATIO,
    CHECK_INTERVAL,
    SCAN_INTERVAL,
    SIGNAL_COOLDOWN,
    YFINANCE_INTERVAL,
)
from data import CRYPTO_PAIRS, PAIRS_TO_SCAN, YAHOO_ASSETS, get_exchange_link
from utils import escape_markdown, format_age

logger = logging.getLogger(__name__)


class MarketMonitor:
    def __init__(self, bot, store):
        self.bot = bot
        self.store = store
        self.last_rates = {}
        self._binance = ccxt.binance({"enableRateLimit": True})
        self._lock = threading.Lock()
        self._cooldowns = {}

    def rates_snapshot(self):
        """Копия последних цен для отображения в «Курсах»."""
        with self._lock:
            return dict(self.last_rates)

    def _allow_signal(self, key):
        with self._lock:
            now = time.monotonic()
            if now - self._cooldowns.get(key, 0) < SIGNAL_COOLDOWN:
                return False
            self._cooldowns[key] = now
            return True

    @staticmethod
    def _send(bot, chat_id, msg):
        try:
            bot.send_message(chat_id, msg, parse_mode="Markdown", disable_web_page_preview=True)
        except Exception as e:
            logger.warning("Не удалось отправить сообщение в чат %s: %s", chat_id, e)

    def send_alert(self, asset_name, price, change, category, market_time, symbol):
        subs = [(cid, p) for cid, p in self.store.snapshot().items() if p.get(category)]
        if not subs or not self._allow_signal(("alert", category, symbol)):
            return

        direction = "📈 РОСТ" if change > 0 else "📉 ПАДЕНИЕ"
        if isinstance(market_time, (int, float)) and market_time > 0:
            source_time = time.strftime("%H:%M:%S", time.localtime(market_time))
        else:
            source_time = time.strftime("%H:%M:%S")
        age_text = "🟢 Свежие данные (Binance)" if market_time is None else format_age(market_time)
        name = escape_markdown(asset_name)

        for chat_id, prefs in subs:
            ex = prefs.get(f"{category}_ex", "tradingview")
            link = get_exchange_link(symbol, category, prefs)
            msg = (
                f"⚠️ *СИГНАЛ: СКАЧОК!*\n\nАктив: *{name}*\nЦена: `{price:.4f}`\n"
                f"Изм: `{change:+.2f}%` ({direction})\n\n"
                f"🕒 Источник: `{source_time}`\n{age_text}\n\n"
                f"[Открыть на {ex.upper()}]({link})"
            )
            self._send(self.bot, chat_id, msg)

    def send_candle_signal(self, pair, direction):
        category = "crypto"
        subs = [(cid, p) for cid, p in self.store.snapshot().items() if p.get(category)]
        if not subs or not self._allow_signal(("candle", pair)):
            return

        now = time.strftime("%d.%m.%Y %H:%M")
        for chat_id, prefs in subs:
            ex = prefs.get(f"{category}_ex", "tradingview")
            link = get_exchange_link(pair, category, prefs)
            msg = (
                f"🟢 *СИГНАЛ ПО СВЕЧАМ* 🟢\n\n"
                f"💱 Пара: {pair}. {direction}\n📡 Источник: Реальный рынок\n\n"
                f"🕒 Время: {now}\n\n[Открыть на {ex.upper()}]({link})"
            )
            self._send(self.bot, chat_id, msg)

    def check_crypto(self):
        for pair, name in CRYPTO_PAIRS.items():
            try:
                current = self._binance.fetch_ticker(pair).get("last")
                if current is None:
                    logger.warning("В тикере %s нет поля last", pair)
                    continue
                with self._lock:
                    previous = self.last_rates.get(pair)
                    self.last_rates[pair] = current
                if previous:
                    change = (current - previous) / previous * 100
                    if abs(change) >= ALERT_THRESHOLD:
                        self.send_alert(name, current, change, "crypto", None, pair)
            except (ccxt.NetworkError, ccxt.ExchangeError, KeyError, TypeError, ValueError) as e:
                logger.warning("Ошибка тикера %s: %s", pair, e)

    def check_yahoo(self):
        for symbol, (name, category) in YAHOO_ASSETS.items():
            try:
                info = yf.Ticker(symbol).info
                current = info.get("regularMarketPrice")
                market_time = info.get("regularMarketTime")
                if current is None:
                    continue
                with self._lock:
                    previous = self.last_rates.get(symbol)
                    self.last_rates[symbol] = current
                if previous:
                    change = (current - previous) / previous * 100
                    if abs(change) >= ALERT_THRESHOLD:
                        self.send_alert(name, current, change, category, market_time, symbol)
            except Exception as e:
                logger.warning("Ошибка Yahoo Finance (%s): %s", symbol, e)

    def check_market_loop(self):
        logger.info("Мониторинг рынка запущен")
        next_yahoo_at = 0.0
        while True:
            self.check_crypto()
            now = time.monotonic()
            if now >= next_yahoo_at:
                self.check_yahoo()
                next_yahoo_at = now + YFINANCE_INTERVAL
            time.sleep(CHECK_INTERVAL)

    def get_candles_data(self, pair):
        try:
            ohlcv = self._binance.fetch_ohlcv(pair, timeframe="1m", limit=100)
            return [[c[1], c[2], c[3], c[4]] for c in ohlcv]
        except (ccxt.NetworkError, ccxt.ExchangeError, ValueError, TypeError, IndexError) as e:
            logger.warning("Ошибка свечей %s: %s", pair, e)
            return []

    def scanner_loop(self):
        logger.info("Сканер свечей запущен (%s)", ", ".join(PAIRS_TO_SCAN))
        while True:
            for pair in PAIRS_TO_SCAN:
                candles = self.get_candles_data(pair)
                if len(candles) < 100:
                    continue
                lengths = [h - l for o, h, l, c in candles]
                if lengths[-1] >= max(lengths) * CANDLE_DOMINANCE_RATIO:
                    direction = "📈 Вверх" if candles[-1][3] > candles[-1][0] else "📉 Вниз"
                    self.send_candle_signal(pair, direction)
            time.sleep(SCAN_INTERVAL)

    @staticmethod
    def _run_forever(name, target):
        while True:
            try:
                target()
            except Exception:
                logger.exception("Неожиданный сбой в потоке %s; перезапуск через 10 сек", name)
                time.sleep(10)

    def start(self):
        for name, target in (("market", self.check_market_loop), ("scanner", self.scanner_loop)):
            threading.Thread(
                target=self._run_forever,
                args=(name, target),
                name=f"halid-{name}",
                daemon=True,
            ).start()
