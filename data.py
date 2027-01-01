# Единый источник списков активов и ссылок на биржи.

# Пары, по которым Binance отдаёт 1-минутные свечи (только крипта).
PAIRS_TO_SCAN = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]

FOREX_ASSETS = {
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY", "USDCHF=X": "USD/CHF",
    "USDCAD=X": "USD/CAD", "AUDUSD=X": "AUD/USD", "NZDUSD=X": "NZD/USD", "EURGBP=X": "EUR/GBP",
    "EURJPY=X": "EUR/JPY", "GBPJPY=X": "GBP/JPY", "AUDJPY=X": "AUD/JPY", "USDRUB=X": "USD/RUB",
    "USDTRY=X": "USD/TRY", "USDCNY=X": "USD/CNY", "USDINR=X": "USD/INR",
}
STOCK_ASSETS = {
    "AAPL": "Apple", "MSFT": "Microsoft", "TSLA": "Tesla",
    "AMZN": "Amazon", "GOOGL": "Google", "NVDA": "Nvidia",
}
CRYPTO_PAIRS = {
    "BTC/USDT": "BTC/USDT", "ETH/USDT": "ETH/USDT",
    "SOL/USDT": "SOL/USDT", "TON/USDT": "TON/USDT",
}
COMMODITY_ASSETS = {
    "GC=F": "Золото (Gold)", "SI=F": "Серебро (Silver)",
    "CL=F": "Нефть (Crude Oil)", "NG=F": "Газ (Natural Gas)",
    "^GSPC": "S&P 500", "^IXIC": "Nasdaq",
}

# Все инструменты Yahoo Finance с их категорией для мониторинга и «Курсов».
YAHOO_ASSETS = {
    **{s: (name, "forex") for s, name in FOREX_ASSETS.items()},
    **{s: (name, "stocks") for s, name in STOCK_ASSETS.items()},
    **{s: (name, "commodities") for s, name in COMMODITY_ASSETS.items()},
}

NEWS_KEYWORDS = [
    "рынок", "акции", "биткоин", "тесла", "маск",
    "доллар", "евро", "нефть", "золото", "фрс",
]

BOOLEAN_PREFS = ("forex", "stocks", "crypto", "commodities", "news")
EXCHANGE_CATEGORIES = ("forex", "stocks", "crypto", "commodities")
EXCHANGES_BY_CATEGORY = {
    "crypto": ["binance", "bybit", "okx", "kraken", "tradingview"],
    "forex": ["tradingview", "investing"],
    "stocks": ["tradingview", "investing"],
    "commodities": ["tradingview", "investing"],
}


def default_prefs():
    """Новые настройки для чата; все ключи всегда присутствуют."""
    return {
        "forex": False,
        "stocks": False,
        "crypto": False,
        "commodities": False,
        "news": False,
        "forex_ex": "tradingview",
        "stocks_ex": "tradingview",
        "crypto_ex": "binance",
        "commodities_ex": "tradingview",
    }


def get_exchange_link(symbol, category, prefs):
    ex = prefs.get(f"{category}_ex", "tradingview")

    if category == "crypto":
        if ex == "binance":
            return f"https://www.binance.com/ru/trade/{symbol.replace('/', '_')}"
        elif ex == "bybit":
            return f"https://www.bybit.com/ru-RU/trade/spot/{symbol.replace('/', '')}"
        elif ex == "okx":
            return f"https://www.okx.com/trade-spot/{symbol.replace('/', '-').lower()}"
        elif ex == "kraken":
            return f"https://pro.kraken.com/app/trade/{symbol.replace('/', '-').lower()}"
        return f"https://ru.tradingview.com/chart/?symbol={symbol}"

    if category in ("stocks", "forex", "commodities"):
        if ex == "investing":
            return f"https://ru.investing.com/search/?q={symbol.replace('=X', '')}"
        return f"https://ru.tradingview.com/chart/?symbol={symbol}"

    return f"https://www.google.com/search?q={symbol}"
