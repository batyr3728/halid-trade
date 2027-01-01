import time

from data import (
    COMMODITY_ASSETS,
    CRYPTO_PAIRS,
    EXCHANGE_CATEGORIES,
    FOREX_ASSETS,
    PAIRS_TO_SCAN,
    STOCK_ASSETS,
    YAHOO_ASSETS,
    default_prefs,
    get_exchange_link,
)
from keyboards import (
    get_disabled_categories_menu,
    get_main_menu,
    get_news_menu,
    get_rates_menu,
    get_settings_menu,
)
from utils import escape_markdown, format_age


def test_scanner_pairs_are_crypto_only():
    assert PAIRS_TO_SCAN
    assert all("/USDT" in pair for pair in PAIRS_TO_SCAN)
    assert set(PAIRS_TO_SCAN) <= set(CRYPTO_PAIRS)


def test_yahoo_assets_include_commodities_and_forex():
    assert set(FOREX_ASSETS) <= set(YAHOO_ASSETS)
    assert set(STOCK_ASSETS) <= set(YAHOO_ASSETS)
    assert set(COMMODITY_ASSETS) <= set(YAHOO_ASSETS)
    assert all(cat in ("forex", "stocks", "commodities") for _, cat in YAHOO_ASSETS.values())


def test_exchange_links_for_all_categories():
    prefs = default_prefs()
    for category in EXCHANGE_CATEGORIES:
        assert get_exchange_link("BTC/USDT", category, prefs).startswith("https://")
    prefs["crypto_ex"] = "bybit"
    assert "bybit.com" in get_exchange_link("BTC/USDT", "crypto", prefs)
    prefs["commodities_ex"] = "investing"
    assert "investing.com" in get_exchange_link("GC=F", "commodities", prefs)


def test_settings_menu_contains_all_toggles_and_exchanges():
    callbacks = [b.callback_data for row in get_settings_menu(default_prefs()).keyboard for b in row]
    assert "toggle_commodities" in callbacks
    for category in EXCHANGE_CATEGORIES:
        assert f"cycle_{category}_ex" in callbacks


def test_other_menus_build():
    assert get_main_menu()
    assert get_news_menu(True) and get_news_menu(False)
    assert get_rates_menu() and get_disabled_categories_menu()


def test_escape_markdown_and_age():
    assert escape_markdown("A_B *C* [D]") == r"A\_B \*C\* \[D]"
    assert "задержкой" in format_age(None)
    assert "задержкой" in format_age(time.time() - 7200)
    assert "Возраст данных" in format_age(time.time() - 120)
    assert "Свежие" in format_age(time.time() - 5)
