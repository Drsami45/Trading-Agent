import yfinance as yf
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
from ta.volatility import BollingerBands
from utils.logger import get_logger

log = get_logger(__name__)


def build_market_summary(symbol: str, period: str = "3mo") -> dict:
    df = yf.Ticker(symbol).history(period=period, interval="1d").dropna()
    if df.empty:
        raise ValueError(f"No data returned for symbol: {symbol}")

    close          = df["Close"]
    df["RSI"]      = RSIIndicator(close).rsi()
    macd_obj       = MACD(close)
    df["MACD"]     = macd_obj.macd()
    df["MACD_sig"] = macd_obj.macd_signal()
    df["EMA_20"]   = EMAIndicator(close, window=20).ema_indicator()
    df["EMA_50"]   = EMAIndicator(close, window=50).ema_indicator()
    bb             = BollingerBands(close)
    df["BB_upper"] = bb.bollinger_hband()
    df["BB_lower"] = bb.bollinger_lband()
    df.dropna(inplace=True)

    r = df.iloc[-1]
    return {
        "symbol":      symbol,
        "price":       round(float(r["Close"]), 2),
        "rsi":         round(float(r["RSI"]), 2),
        "macd":        round(float(r["MACD"]), 4),
        "macd_signal": round(float(r["MACD_sig"]), 4),
        "ema_20":      round(float(r["EMA_20"]), 2),
        "ema_50":      round(float(r["EMA_50"]), 2),
        "bb_upper":    round(float(r["BB_upper"]), 2),
        "bb_lower":    round(float(r["BB_lower"]), 2),
        "volume":      int(r["Volume"]),
        "df":          df,
    }


def get_technical_signal(symbol: str) -> dict:
    s      = build_market_summary(symbol)
    bull   = 0
    signals = []

    if s["rsi"] < 30:
        signals.append("RSI oversold → bullish"); bull += 1
    elif s["rsi"] > 70:
        signals.append("RSI overbought → bearish")
    else:
        signals.append("RSI neutral")

    if s["macd"] > s["macd_signal"]:
        signals.append("MACD bullish crossover"); bull += 1
    else:
        signals.append("MACD bearish crossover")

    if s["ema_20"] > s["ema_50"]:
        signals.append("EMA 20 > EMA 50 → uptrend"); bull += 1
    else:
        signals.append("EMA 20 < EMA 50 → downtrend")

    bear  = len(signals) - bull
    trend = "BULLISH" if bull > bear else "BEARISH" if bear > bull else "NEUTRAL"
    score = round((bull / len(signals)) * 100)

    return {
        "trend":                 trend,
        "score":                 score,
        "signals":               signals,
        "price":                 s["price"],
        "suggested_stop_loss":   round(s["price"] * 0.97, 2),
        "suggested_take_profit": round(s["price"] * 1.06, 2),
    }