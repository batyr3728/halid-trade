PAIRS_TO_SCAN = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "EUR/GBP", "BTC/USDT", "ETH/USDT", "SOL/USDT"]

FOREX_ASSETS = {
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY", "USDCHF=X": "USD/CHF",
    "USDCAD=X": "USD/CAD", "AUDUSD=X": "AUD/USD", "NZDUSD=X": "NZD/USD", "EURGBP=X": "EUR/GBP",
    "EURJPY=X": "EUR/JPY", "GBPJPY=X": "GBP/JPY", "AUDJPY=X": "AUD/JPY", "USDRUB=X": "USD/RUB",
    "USDTRY=X": "USD/TRY", "USDCNY=X": "USD/CNY", "USDINR=X": "USD/INR"
}
STOCK_ASSETS = {"AAPL": "Apple", "MSFT": "Microsoft", "TSLA": "Tesla", "AMZN": "Amazon", "GOOGL": "Google", "NVDA": "Nvidia"}
CRYPTO_PAIRS = {'BTC/USDT': 'BTC/USDT', 'ETH/USDT': 'ETH/USDT', 'SOL/USDT': 'SOL/USDT', 'TON/USDT': 'TON/USDT'}
COMMODITY_ASSETS = {"GC=F": "Золото (Gold)", "SI=F": "Серебро (Silver)", "CL=F": "Нефть (Crude Oil)", "NG=F": "Газ (Natural Gas)", "^GSPC": "S&P 500", "^IXIC": "Nasdaq"}

NEWS_KEYWORDS = ["рынок", "акции", "биткоин", "тесла", "маск", "доллар", "евро", "нефть", "золото", "фрс"]

def get_exchange_link(symbol, category, prefs):
    ex = prefs.get(f"{category}_ex", "tradingview")
    
    # Крипта
    if category == "crypto":
        if ex == "binance": return f"https://www.binance.com/ru/trade/{symbol.replace('/', '_')}"
        elif ex == "bybit": return f"https://www.bybit.com/ru-RU/trade/spot/{symbol.replace('/', '')}"
        elif ex == "okx": return f"https://www.okx.com/trade-spot/{symbol.replace('/', '-').lower()}"
        elif ex == "kraken": return f"https://pro.kraken.com/app/trade/{symbol.replace('/', '-').lower()}"
        else: return f"https://ru.tradingview.com/chart/?symbol={symbol}"
    
    # Акции и Валюты (крипто-биржи тут не подходят)
    elif category in ["stocks", "forex", "commodities"]:
        if ex == "investing": return f"https://ru.investing.com/search/?q={symbol.replace('=X', '')}"
        else: return f"https://ru.tradingview.com/chart/?symbol={symbol}"
        
    return f"https://www.google.com/search?q={symbol}"