import numpy as np
import pandas as pd
import yfinance as yf
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
from ta.volatility import BollingerBands
from utils.logger import get_logger

log = get_logger(__name__)


def _add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    c              = df["Close"]
    df["RSI"]      = RSIIndicator(c).rsi()
    m              = MACD(c)
    df["MACD"]     = m.macd()
    df["MACD_sig"] = m.macd_signal()
    df["EMA_20"]   = EMAIndicator(c, window=20).ema_indicator()
    df["EMA_50"]   = EMAIndicator(c, window=50).ema_indicator()
    return df.dropna()


def _get_signal(row) -> str:
    bull = sum([
        row["RSI"] < 35,
        row["MACD"] > row["MACD_sig"],
        row["EMA_20"] > row["EMA_50"],
    ])
    bear = sum([
        row["RSI"] > 65,
        row["MACD"] < row["MACD_sig"],
        row["EMA_20"] < row["EMA_50"],
    ])
    if bull >= 2: return "BUY"
    if bear >= 2: return "SELL"
    return "HOLD"


def run_backtest(symbol: str, period: str = "1y",
                    capital: float = 10000, risk_pct: float = 0.02,
                    sl_pct: float = 0.03, tp_pct: float = 0.06) -> dict:
    log.info(f"Backtest: {symbol} | {period} | ${capital}")

    raw = yf.Ticker(symbol).history(period=period, interval="1d").dropna()
    df  = _add_indicators(raw)

    equity   = capital
    position = None
    trades   = []
    curve    = []

    for date, row in df.iterrows():
        price = float(row["Close"])

        # Check exit
        if position:
            hit_sl = price <= position["sl"]
            hit_tp = price >= position["tp"]
            if hit_sl or hit_tp:
                pnl    = (price - position["entry"]) * position["shares"]
                equity += pnl
                trades.append({
                    "entry_date":  position["date"],
                    "exit_date":   date,
                    "entry_price": position["entry"],
                    "exit_price":  price,
                    "shares":      position["shares"],
                    "pnl":         round(pnl, 2),
                    "result":      "TP" if hit_tp else "SL",
                    "equity":      round(equity, 2),
                })
                position = None

        # New entry
        if _get_signal(row) == "BUY" and not position:
            sl     = round(price * (1 - sl_pct), 2)
            tp     = round(price * (1 + tp_pct), 2)
            rps    = price - sl
            shares = int((equity * risk_pct) / rps) if rps > 0 else 0
            if shares > 0:
                position = {
                    "entry": price, "shares": shares,
                    "sl": sl, "tp": tp, "date": date
                }

        curve.append({"date": date, "equity": round(equity, 2)})

    # Close any open position at end of period
    if position:
        price  = float(df.iloc[-1]["Close"])
        pnl    = (price - position["entry"]) * position["shares"]
        equity += pnl
        trades.append({
            "entry_date":  position["date"],
            "exit_date":   df.index[-1],
            "entry_price": position["entry"],
            "exit_price":  price,
            "shares":      position["shares"],
            "pnl":         round(pnl, 2),
            "result":      "CLOSE",
            "equity":      round(equity, 2),
        })

    wins  = [t for t in trades if t["pnl"] > 0]
    losses= [t for t in trades if t["pnl"] <= 0]
    eq    = pd.Series([e["equity"] for e in curve])
    maxdd = round(((eq - eq.cummax()) / eq.cummax() * 100).min(), 2)

    return {
        "symbol":       symbol,
        "period":       period,
        "initial":      capital,
        "final_equity": round(equity, 2),
        "total_return": round((equity - capital) / capital * 100, 2),
        "total_trades": len(trades),
        "wins":         len(wins),
        "losses":       len(losses),
        "win_rate":     round(len(wins) / len(trades) * 100, 1) if trades else 0,
        "avg_win":      round(np.mean([t["pnl"] for t in wins]), 2)   if wins   else 0,
        "avg_loss":     round(np.mean([t["pnl"] for t in losses]), 2) if losses else 0,
        "max_drawdown": maxdd,
        "trades":       trades,
        "equity_curve": curve,
    }