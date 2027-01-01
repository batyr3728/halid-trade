"""Потокобезопасное хранилище настроек подписчиков с сохранением в JSON."""

import copy
import json
import logging
import os
import tempfile
import threading

from config import STATE_FILE
from data import BOOLEAN_PREFS, EXCHANGE_CATEGORIES, EXCHANGES_BY_CATEGORY, default_prefs

logger = logging.getLogger(__name__)


class SubscriberStore:
    def __init__(self, path=STATE_FILE):
        self._path = path
        self._lock = threading.RLock()
        self._subscribers = self._load()

    def _load(self):
        result = {}
        if not os.path.exists(self._path):
            return result
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                for chat_id, prefs in raw.items():
                    if isinstance(prefs, dict):
                        merged = default_prefs()
                        merged.update({k: v for k, v in prefs.items() if k in merged})
                        result[str(chat_id)] = merged
        except (OSError, ValueError) as e:
            logger.warning("Не удалось загрузить %s: %s", self._path, e)
        return result

    def _save(self):
        directory = os.path.dirname(os.path.abspath(self._path))
        try:
            fd, tmp = tempfile.mkstemp(prefix=".subscribers-", suffix=".json", dir=directory)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(self._subscribers, f, ensure_ascii=False, indent=2)
                os.replace(tmp, self._path)
            except Exception:
                if os.path.exists(tmp):
                    os.remove(tmp)
                raise
        except OSError as e:
            logger.warning("Не удалось сохранить %s: %s", self._path, e)

    def get(self, chat_id):
        """Копия настроек одного чата (с значениями по умолчанию)."""
        key = str(chat_id)
        with self._lock:
            return copy.deepcopy(self._subscribers.get(key, default_prefs()))

    def snapshot(self):
        """Снимок всех подписчиков для безопасного обхода из фоновых потоков."""
        with self._lock:
            return copy.deepcopy(self._subscribers)

    def ensure(self, chat_id):
        """Гарантирует наличие записи о чате и возвращает копию настроек."""
        key = str(chat_id)
        with self._lock:
            if key not in self._subscribers:
                self._subscribers[key] = default_prefs()
                self._save()
            return copy.deepcopy(self._subscribers[key])

    def toggle(self, chat_id, key):
        """Переключает булеву настройку, возвращает новое значение."""
        if key not in BOOLEAN_PREFS:
            raise ValueError(f"Неизвестная настройка: {key}")
        key_chat = str(chat_id)
        with self._lock:
            prefs = self._subscribers.setdefault(key_chat, default_prefs())
            prefs[key] = not bool(prefs[key])
            self._save()
            return prefs[key]

    def cycle_exchange(self, chat_id, category):
        """Переключает биржу для категории, возвращает новое значение."""
        if category not in EXCHANGE_CATEGORIES:
            raise ValueError(f"Неизвестная категория биржи: {category}")
        key_chat = str(chat_id)
        pref_key = f"{category}_ex"
        with self._lock:
            prefs = self._subscribers.setdefault(key_chat, default_prefs())
            exchanges = EXCHANGES_BY_CATEGORY[category]
            current = prefs.get(pref_key, exchanges[0])
            next_idx = (exchanges.index(current) + 1) % len(exchanges) if current in exchanges else 0
            prefs[pref_key] = exchanges[next_idx]
            self._save()
            return exchanges[next_idx]
