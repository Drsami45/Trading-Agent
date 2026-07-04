import concurrent.futures
from analysis.market_analyzer import get_technical_signal
from utils.logger import get_logger

log = get_logger(__name__)


def _scan_one(symbol: str) -> dict:
    try:
        sig = get_technical_signal(symbol)
        return {**sig, "symbol": symbol, "status": "ok"}
    except Exception as e:
        log.warning(f"Scanner skip {symbol}: {e}")
        return {"symbol": symbol, "status": "error", "error": str(e)}


def scan_watchlist(symbols: list, max_workers: int = 6) -> list:
    log.info(f"Scanning {len(symbols)} symbols...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(_scan_one, symbols))
    ok = [r for r in results if r["status"] == "ok"]
    ok.sort(key=lambda x: x["score"], reverse=True)
    return ok


def get_top_picks(symbols: list, top_n: int = 3) -> dict:
    all_res = scan_watchlist(symbols)
    return {
        "all":   all_res,
        "buys":  [r for r in all_res if r["trend"] == "BULLISH"][:top_n],
        "sells": [r for r in all_res if r["trend"] == "BEARISH"][:top_n],
    }