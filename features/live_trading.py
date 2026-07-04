from config.settings import ALPACA_API_KEY, ALPACA_SECRET_KEY
from utils.logger import get_logger

log = get_logger(__name__)


def _client():
    try:
        from alpaca.trading.client import TradingClient
        return TradingClient(ALPACA_API_KEY, ALPACA_SECRET_KEY, paper=True)
    except Exception as e:
        log.error(f"Alpaca init error: {e}")
        return None


def get_account_info() -> dict:
    c = _client()
    if not c:
        return {"error": "Alpaca not configured — add keys to .env"}
    try:
        a = c.get_account()
        return {
            "buying_power":    float(a.buying_power),
            "cash":            float(a.cash),
            "portfolio_value": float(a.portfolio_value),
            "equity":          float(a.equity),
            "status":          str(a.status),
        }
    except Exception as e:
        return {"error": str(e)}


def place_market_order(symbol: str, qty: int, side: str) -> dict:
    from alpaca.trading.requests import MarketOrderRequest
    from alpaca.trading.enums import OrderSide, TimeInForce
    c = _client()
    if not c:
        return {"error": "Alpaca not configured"}
    try:
        req   = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL,
            time_in_force=TimeInForce.DAY
        )
        order = c.submit_order(req)
        return {
            "order_id": str(order.id),
            "symbol":   symbol,
            "qty":      qty,
            "side":     side,
            "status":   str(order.status),
        }
    except Exception as e:
        return {"error": str(e)}


def get_positions() -> list:
    c = _client()
    if not c:
        return []
    try:
        return [{
            "symbol":    p.symbol,
            "qty":       p.qty,
            "avg_entry": float(p.avg_entry_price),
            "current":   float(p.current_price),
            "pnl":       float(p.unrealized_pl),
            "pnl_pct":   round(float(p.unrealized_plpc) * 100, 2),
        } for p in c.get_all_positions()]
    except Exception as e:
        return [{"error": str(e)}]