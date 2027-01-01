import threading

import pytest

from data import BOOLEAN_PREFS, EXCHANGE_CATEGORIES, default_prefs
from state import SubscriberStore


def test_defaults_have_all_keys():
    prefs = default_prefs()
    assert set(BOOLEAN_PREFS).issubset(prefs)
    for category in EXCHANGE_CATEGORIES:
        assert f"{category}_ex" in prefs


def test_get_returns_copy_and_does_not_create_record(tmp_path):
    store = SubscriberStore(tmp_path / "subs.json")
    prefs = store.get(1)
    assert prefs == default_prefs()
    prefs["crypto"] = True
    assert store.get(1)["crypto"] is False
    assert store.snapshot() == {}


def test_toggle_and_cycle_persist(tmp_path):
    path = tmp_path / "subs.json"
    store = SubscriberStore(path)
    store.ensure(42)

    assert store.toggle(42, "crypto") is True
    assert store.toggle(42, "crypto") is False
    assert store.cycle_exchange(42, "crypto") == "bybit"
    assert store.cycle_exchange(42, "commodities") == "investing"

    reloaded = SubscriberStore(path)
    assert reloaded.get(42)["crypto"] is False
    assert reloaded.get(42)["crypto_ex"] == "bybit"
    assert reloaded.get(42)["commodities_ex"] == "investing"


def test_unknown_keys_rejected(store):
    with pytest.raises(ValueError):
        store.toggle(1, "unknown")
    with pytest.raises(ValueError):
        store.cycle_exchange(1, "unknown")


def test_concurrent_mutations_are_safe(store):
    errors = []

    def worker(n):
        try:
            store.ensure(100 + n)
            store.toggle(100 + n, "news")
            store.snapshot()
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert len(store.snapshot()) == 12
