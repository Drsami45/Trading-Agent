import os
import sqlite3
from config.settings import DB_PATH
from utils.logger import get_logger

log = get_logger(__name__)


def _conn() -> sqlite3.Connection:
    os.makedirs("data", exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with _conn() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol      TEXT    NOT NULL,
                action      TEXT    NOT NULL,
                shares      INTEGER NOT NULL,
                entry_price REAL    NOT NULL,
                stop_loss   REAL,
                take_profit REAL,
                exit_price  REAL,
                status      TEXT    DEFAULT 'OPEN',
                pnl         REAL,
                confidence  TEXT,
                reasoning   TEXT,
                provider    TEXT,
                created_at  TEXT    DEFAULT (datetime('now')),
                closed_at   TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS alerts_log (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol   TEXT,
                message  TEXT,
                channel  TEXT,
                sent_at  TEXT DEFAULT (datetime('now'))
            )
        """)
    log.info("Database initialized")


def log_trade(symbol: str, action: str, shares: int,
                entry_price: float, stop_loss: float = None,
                take_profit: float = None, confidence: str = None,
                reasoning: str = None, provider: str = None) -> int:
    with _conn() as con:
        cur = con.execute("""
            INSERT INTO trades
                (symbol, action, shares, entry_price,
                    stop_loss, take_profit, confidence, reasoning, provider)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (symbol, action, shares, entry_price,
                stop_loss, take_profit, confidence, reasoning, provider))
        tid = cur.lastrowid
    log.info(f"Trade #{tid}: {action} {shares}x{symbol} @ {entry_price}")
    return tid


def close_trade(trade_id: int, exit_price: float) -> dict:
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM trades WHERE id=?", (trade_id,)
        ).fetchone()
        if not row:
            return {"error": "Trade not found"}
        pnl = (exit_price - row["entry_price"]) * row["shares"]
        if row["action"] == "SELL":
            pnl = -pnl
        con.execute("""
            UPDATE trades
            SET exit_price=?, status='CLOSED', pnl=?, closed_at=datetime('now')
            WHERE id=?
        """, (exit_price, round(pnl, 2), trade_id))
    return {"trade_id": trade_id, "pnl": round(pnl, 2)}


def get_open_trades() -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM trades WHERE status='OPEN' ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_trades() -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM trades ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_portfolio_stats() -> dict:
    trades = get_all_trades()
    closed = [t for t in trades if t["status"] == "CLOSED"]
    open_  = [t for t in trades if t["status"] == "OPEN"]
    wins   = [t for t in closed  if (t["pnl"] or 0) > 0]
    return {
        "total_trades":  len(trades),
        "open_trades":   len(open_),
        "closed_trades": len(closed),
        "total_pnl":     round(sum(t["pnl"] or 0 for t in closed), 2),
        "win_rate":      round(len(wins) / len(closed) * 100, 1) if closed else 0,
        "wins":          len(wins),
        "losses":        len(closed) - len(wins),
    }