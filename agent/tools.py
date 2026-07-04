import json
import yfinance as yf
from langchain_core.tools import tool
from analysis.market_analyzer import build_market_summary, get_technical_signal
from analysis.risk_manager import calculate_position_size


@tool
def fetch_market_data(symbol: str) -> str:
    """Fetch current price, volume, and technical indicators for a stock symbol."""
    try:
        s = build_market_summary(symbol)
        return json.dumps({k: v for k, v in s.items() if k != "df"})
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
def analyze_technicals(symbol: str) -> str:
    """Analyze RSI, MACD, EMA crossovers, and Bollinger Bands to generate a trading signal."""
    try:
        return json.dumps(get_technical_signal(symbol))
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
def get_company_info(symbol: str) -> str:
    """Get fundamental data: sector, P/E ratio, market cap, 52-week high/low."""
    try:
        info = yf.Ticker(symbol).info
        return json.dumps({
            "name":        info.get("longName"),
            "sector":      info.get("sector"),
            "pe_ratio":    info.get("trailingPE"),
            "market_cap":  info.get("marketCap"),
            "52w_high":    info.get("fiftyTwoWeekHigh"),
            "52w_low":     info.get("fiftyTwoWeekLow"),
            "description": info.get("longBusinessSummary", "")[:300],
        })
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
def calculate_trade_position(entry_price: float, stop_loss: float,
                                capital: float = 10000.0,
                                risk_pct: float = 0.02) -> str:
    """Calculate number of shares, total cost and risk based on entry, stop-loss and capital."""
    try:
        return json.dumps(
            calculate_position_size(capital, risk_pct, entry_price, stop_loss)
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
def get_recent_news(symbol: str) -> str:
    """Fetch recent news headlines for a stock to assess market sentiment."""
    try:
        news = yf.Ticker(symbol).news[:5] or []
        return json.dumps([
            {"title": n.get("title"), "publisher": n.get("publisher")}
            for n in news
        ])
    except Exception as e:
        return json.dumps({"error": str(e)})


# All tools exported as a list
TOOLS = [
    fetch_market_data,
    analyze_technicals,
    get_company_info,
    calculate_trade_position,
    get_recent_news,
]