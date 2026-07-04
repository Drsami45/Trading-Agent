import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

from agent.trading_agent import (
    create_trading_agent, run_analysis,
    ask_followup, reset_agent_memory
)
from analysis.market_analyzer import build_market_summary
from features.portfolio import (
    init_db, log_trade, get_all_trades,
    get_portfolio_stats, close_trade
)
from features.backtest import run_backtest
from features.scanner import get_top_picks
from features.alerts import send_trade_alert
from features.live_trading import (
    get_account_info, place_market_order, get_positions
)
from config.settings import DEFAULT_WATCHLIST, GOOGLE_MODELS, GROQ_MODELS

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="AI Trading Agent",
    layout="wide",
    page_icon="📈",
    initial_sidebar_state="expanded"
)
init_db()

# ── CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stSidebar"]  { background:#111827; }
.signal-buy  { color:#10b981; font-size:2rem; font-weight:800; }
.signal-sell { color:#ef4444; font-size:2rem; font-weight:800; }
.signal-hold { color:#f59e0b; font-size:2rem; font-weight:800; }
.step-card {
    background:#1f2937; border-left:4px solid #6366f1;
    padding:.75rem 1rem; border-radius:6px; margin:.4rem 0;
    font-size:.85rem;
}
div[data-testid="stButton"] > button {
    background:linear-gradient(135deg,#6366f1,#8b5cf6);
    color:white; border:none; border-radius:8px; font-weight:700;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────
# All keys stored here survive button clicks and reruns
DEFAULTS = {
    "agent":            None,
    "chat_history":     [],
    "provider":         "Groq",
    "model":            "llama-3.3-70b-versatile",
    "last_result":      None,   # stores agent output after analysis
    "last_summary":     None,   # stores market data after analysis
    "last_symbol":      "AAPL", # stores symbol used in last analysis
    "trade_logged_msg": None,   # stores success/info message for log trade
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 AI Trading Agent")
    st.divider()

    st.markdown("### 🧠 LLM Provider")
    provider = st.selectbox("Provider", ["Groq", "Google Gemini"])

    if provider == "Groq":
        model = st.selectbox("Model", GROQ_MODELS)
    else:
        model = st.selectbox("Model", GOOGLE_MODELS)

    if st.button("✅ Apply Model", use_container_width=True):
        st.session_state.agent            = None
        st.session_state.chat_history     = []
        st.session_state.provider         = provider
        st.session_state.model            = model
        st.session_state.last_result      = None
        st.session_state.last_summary     = None
        st.session_state.trade_logged_msg = None
        reset_agent_memory()
        st.success(f"Switched to {provider} / {model}")

    st.divider()
    st.markdown("### ⚙️ Trade Settings")
    symbol     = st.text_input("📌 Symbol", "AAPL").upper()
    capital    = st.number_input("💰 Capital ($)", value=10000, step=500, min_value=100)
    risk_pct   = st.slider("⚠️ Risk %", 1, 10, 2) / 100
    period     = st.selectbox("📅 Chart Period", ["1mo","3mo","6mo","1y"], index=1)
    auto_alert = st.toggle("🔔 Auto Alerts on Signal", value=False)
    auto_trade = st.toggle("⚡ Auto Paper Execute",    value=False)

    st.divider()
    if st.button("🔄 Reset Memory", use_container_width=True):
        st.session_state.agent            = None
        st.session_state.chat_history     = []
        st.session_state.last_result      = None
        st.session_state.last_summary     = None
        st.session_state.trade_logged_msg = None
        reset_agent_memory()
        st.success("Memory cleared!")

    st.divider()
    st.markdown("### 🔑 Get API Keys")
    st.markdown("- [Google AI Studio](https://aistudio.google.com/app/apikey)")
    st.markdown("- [Groq Console](https://console.groq.com/keys)")
    st.markdown("- [Alpaca Markets](https://alpaca.markets)")

# ── Init agent ────────────────────────────────────────────────
if st.session_state.agent is None:
    with st.spinner(f"Loading {st.session_state.provider} / {st.session_state.model}..."):
        try:
            st.session_state.agent = create_trading_agent(
                st.session_state.provider,
                st.session_state.model
            )
        except Exception as e:
            st.error(f"Agent init failed: {e}")
            st.stop()

# ── Tabs ──────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Analyze", "💼 Portfolio",
    "🔁 Backtest", "🔍 Scanner", "⚡ Live Trading"
])

# ════════════════════════════════════════════════════════════════
# TAB 1 — ANALYZE
# ════════════════════════════════════════════════════════════════
with tab1:
    st.title("📈 Market Analysis")
    st.caption(f"Active model: **{st.session_state.provider} / {st.session_state.model}**")

    # ── Analyze button ────────────────────────────────────────
    if st.button("🔍 Analyze & Get Signal", use_container_width=True, type="primary"):

        # Clear previous trade message when running a new analysis
        st.session_state.trade_logged_msg = None

        # Fetch market data
        with st.spinner("Fetching market data..."):
            try:
                summary = build_market_summary(symbol, period)
                # ✅ Save to session state immediately
                st.session_state.last_summary = summary
                st.session_state.last_symbol  = symbol
            except Exception as e:
                st.error(f"Data error: {e}")
                st.stop()

        # Run agent analysis
        with st.spinner(f"🧠 {st.session_state.provider} agent analyzing..."):
            try:
                result = run_analysis(
                    st.session_state.agent, symbol, capital, risk_pct
                )
                # ✅ Save result to session state
                st.session_state.last_result = result
            except Exception as e:
                st.error(f"Agent error: {e}")
                st.stop()

        # Update chat history
        st.session_state.chat_history += [
            {"role": "user",      "content": f"Analyze {symbol}"},
            {"role": "assistant", "content": result["output"]},
        ]

    # ── Show results (reads from session state — persists across all reruns) ──
    if st.session_state.last_result is not None and st.session_state.last_summary is not None:

        summary     = st.session_state.last_summary
        result      = st.session_state.last_result
        output      = result["output"]
        symbol_used = st.session_state.last_symbol

        # ── Chart ─────────────────────────────────────────────
        df  = summary["df"]
        fig = make_subplots(
            rows=2, cols=1, shared_xaxes=True,
            row_heights=[0.72, 0.28], vertical_spacing=0.04
        )
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"],
            low=df["Low"], close=df["Close"], name="OHLC"
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["EMA_20"], name="EMA 20",
            line=dict(color="#3b82f6", width=1.5)
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["EMA_50"], name="EMA 50",
            line=dict(color="#f97316", width=1.5)
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_upper"], name="BB Upper",
            line=dict(color="#6b7280", width=1, dash="dot")
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_lower"], name="BB Lower",
            line=dict(color="#6b7280", width=1, dash="dot"),
            fill="tonexty", fillcolor="rgba(107,114,128,0.08)"
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=df.index, y=df["Volume"], name="Volume",
            marker_color="rgba(99,102,241,0.4)"
        ), row=2, col=1)
        fig.update_layout(
            paper_bgcolor="#111827", plot_bgcolor="#111827",
            font_color="white", height=500,
            xaxis_rangeslider_visible=False,
            legend=dict(orientation="h", y=1.02),
            margin=dict(t=10, b=10)
        )
        fig.update_xaxes(gridcolor="#1f2937")
        fig.update_yaxes(gridcolor="#1f2937")
        st.plotly_chart(fig, use_container_width=True)

        # ── Metrics ───────────────────────────────────────────
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Price",    f"${summary['price']}")
        c2.metric("RSI",      summary['rsi'],
                    delta="Oversold"   if summary['rsi'] < 30 else
                        "Overbought" if summary['rsi'] > 70 else None)
        c3.metric("EMA 20",   f"${summary['ema_20']}")
        c4.metric("EMA 50",   f"${summary['ema_50']}")
        c5.metric("BB Upper", f"${summary['bb_upper']}")
        c6.metric("Volume",   f"{summary['volume']:,}")
        st.divider()

        # ── Tool steps ────────────────────────────────────────
        with st.expander("🔧 Agent Tool Calls (ReAct Steps)", expanded=False):
            step_num = 1
            for msg in result["steps"]:
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        st.markdown(
                            f'<div class="step-card">'
                            f'<b>Step {step_num} → <code>{tool_call["name"]}</code></b><br>'
                            f'Input: <code>{str(tool_call["args"])[:150]}</code>'
                            f'</div>',
                            unsafe_allow_html=True
                        )
                        step_num += 1
                elif hasattr(msg, "type") and msg.type == "tool":
                    st.markdown(
                        f'<div class="step-card" style="border-left-color:#10b981;">'
                        f'<b>🔧 Tool Output</b><br>'
                        f'Result: {str(msg.content)[:250]}...'
                        f'</div>',
                        unsafe_allow_html=True
                    )

        # ── Signal display ────────────────────────────────────
        st.subheader("📋 Agent Decision")
        is_buy  = "BUY"  in output.upper()
        is_sell = "SELL" in output.upper()
        sig_cls = "signal-buy"  if is_buy  else "signal-sell" if is_sell else "signal-hold"
        sig_lbl = "🟢 BUY"     if is_buy  else "🔴 SELL"     if is_sell else "🟡 HOLD"
        st.markdown(f'<div class="{sig_cls}">{sig_lbl}</div>', unsafe_allow_html=True)
        st.markdown(output)

        st.divider()

        # ── Log Trade button ──────────────────────────────────
        col_log, col_exec = st.columns(2)
        with col_log:
            if st.button("💾 Log Trade to Portfolio", key="log_trade_btn"):
                action_str = ("BUY"  if is_buy  else
                                "SELL" if is_sell else "HOLD")
                if action_str != "HOLD":
                    tid = log_trade(
                        symbol=symbol_used,
                        action=action_str,
                        shares=1,
                        entry_price=summary["price"],
                        stop_loss=round(summary["price"] * 0.97, 2),
                        take_profit=round(summary["price"] * 1.06, 2),
                        reasoning=output[:300],
                        provider=st.session_state.provider
                    )
                    # ✅ Save message to session state so it persists after rerun
                    st.session_state.trade_logged_msg = (
                        f"✅ Trade #{tid} logged! "
                        f"{action_str} {symbol_used} @ ${summary['price']} — "
                        f"now click the 💼 Portfolio tab to see it."
                    )
                else:
                    st.session_state.trade_logged_msg = (
                        "ℹ️ Signal is HOLD — no trade logged."
                    )

        with col_exec:
            if auto_trade and is_buy:
                res = place_market_order(symbol_used, 1, "buy")
                st.info(f"Paper order: {res}")

        # ✅ Show persistent success/info message after logging
        if st.session_state.trade_logged_msg:
            msg = st.session_state.trade_logged_msg
            if "✅" in msg:
                st.success(msg)
            else:
                st.info(msg)

        # Auto alert
        if auto_alert:
            send_trade_alert(
                symbol=symbol_used,
                signal=sig_lbl.split()[-1],
                price=summary["price"],
                entry=summary["price"],
                stop_loss=round(summary["price"] * 0.97, 2),
                take_profit=round(summary["price"] * 1.06, 2),
                reasoning=output[:300],
                provider=st.session_state.provider
            )
            st.success("🔔 Alert sent!")

    # ── Follow-up chat ────────────────────────────────────────
    st.divider()
    st.subheader("💬 Ask Follow-up Questions")
    for msg in st.session_state.chat_history[-6:]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_input := st.chat_input("e.g. What's the stop loss? | Compare with MSFT | Explain RSI"):
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.spinner("Thinking..."):
            try:
                reply = ask_followup(st.session_state.agent, user_input)
            except Exception as e:
                reply = f"Error: {e}"
        with st.chat_message("assistant"):
            st.markdown(reply)
        st.session_state.chat_history += [
            {"role": "user",      "content": user_input},
            {"role": "assistant", "content": reply},
        ]

# ════════════════════════════════════════════════════════════════
# TAB 2 — PORTFOLIO
# ════════════════════════════════════════════════════════════════
with tab2:
    st.title("💼 Portfolio Tracker")

    # ✅ Refresh button so user can reload latest trades
    if st.button("🔄 Refresh Portfolio", key="refresh_portfolio"):
        st.rerun()

    stats = get_portfolio_stats()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Trades", stats["total_trades"])
    c2.metric("Open",         stats["open_trades"])
    c3.metric("Closed",       stats["closed_trades"])
    c4.metric("Total P&L",    f"${stats['total_pnl']:+.2f}",
                delta="profit" if stats["total_pnl"] >= 0 else "loss")
    c5.metric("Win Rate",     f"{stats['win_rate']}%")

    st.divider()
    trades = get_all_trades()

    if trades:
        df_trades = pd.DataFrame(trades)
        open_mask = df_trades["status"] == "OPEN"

        # ── Open Positions ────────────────────────────────────
        st.subheader("📂 Open Positions")
        open_df = df_trades[open_mask]
        if not open_df.empty:
            st.dataframe(
                open_df[[
                    "id", "symbol", "action", "shares",
                    "entry_price", "stop_loss", "take_profit",
                    "provider", "created_at"
                ]],
                use_container_width=True
            )
            with st.expander("✏️ Close a Trade"):
                tid = st.number_input("Trade ID to close", min_value=1, step=1)
                epx = st.number_input("Exit Price ($)", min_value=0.01, step=0.01, value=100.0)
                if st.button("✅ Close Trade", key="close_trade_btn"):
                    r = close_trade(int(tid), float(epx))
                    if "error" in r:
                        st.error(r["error"])
                    else:
                        st.success(f"Trade #{tid} closed! P&L = ${r.get('pnl', 'N/A')}")
                        st.rerun()
        else:
            st.info("No open positions.")

        # ── All Trades ────────────────────────────────────────
        st.subheader("📋 All Trades")
        st.dataframe(df_trades, use_container_width=True)

        # ── Cumulative P&L chart ──────────────────────────────
        closed_df = df_trades[~open_mask].copy()
        if not closed_df.empty and "pnl" in closed_df.columns:
            closed_df["cum_pnl"] = closed_df["pnl"].cumsum()
            color = "#10b981" if closed_df["cum_pnl"].iloc[-1] >= 0 else "#ef4444"
            fig = go.Figure(go.Scatter(
                x=list(range(len(closed_df))),
                y=closed_df["cum_pnl"],
                fill="tozeroy",
                line=dict(color=color, width=2),
                name="Cumulative P&L"
            ))
            fig.update_layout(
                title="Cumulative P&L",
                paper_bgcolor="#111827", plot_bgcolor="#111827",
                font_color="white", height=300
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No trades yet. Go to 📈 Analyze tab, run analysis, then click 💾 Log Trade to Portfolio.")

# ════════════════════════════════════════════════════════════════
# TAB 3 — BACKTEST
# ════════════════════════════════════════════════════════════════
with tab3:
    st.title("🔁 Backtesting Engine")

    bc1, bc2, bc3, bc4 = st.columns(4)
    bt_sym = bc1.text_input("Symbol", "AAPL").upper()
    bt_per = bc2.selectbox("Period", ["6mo","1y","2y","5y"], index=1)
    bt_sl  = bc3.slider("Stop Loss %",   1, 10, 3)
    bt_tp  = bc4.slider("Take Profit %", 1, 20, 6)

    if st.button("▶️ Run Backtest", use_container_width=True, type="primary"):
        with st.spinner(f"Backtesting {bt_sym} over {bt_per}..."):
            try:
                bt = run_backtest(
                    bt_sym, bt_per, capital, risk_pct,
                    bt_sl / 100, bt_tp / 100
                )
                st.session_state["last_backtest"] = bt
            except Exception as e:
                st.error(f"Backtest error: {e}")
                st.stop()

    if st.session_state.get("last_backtest"):
        bt = st.session_state["last_backtest"]

        r1, r2, r3, r4, r5, r6 = st.columns(6)
        r1.metric("Return",       f"{bt['total_return']}%",
                    delta="profit" if bt["total_return"] >= 0 else "loss")
        r2.metric("Final Equity", f"${bt['final_equity']:,.2f}")
        r3.metric("Trades",       bt["total_trades"])
        r4.metric("Win Rate",     f"{bt['win_rate']}%")
        r5.metric("Avg Win",      f"${bt['avg_win']}")
        r6.metric("Max Drawdown", f"{bt['max_drawdown']}%")

        eq_df = pd.DataFrame(bt["equity_curve"])
        if not eq_df.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=eq_df["date"], y=eq_df["equity"],
                fill="tozeroy",
                line=dict(color="#6366f1", width=2),
                name="Equity"
            ))
            fig.add_hline(
                y=capital, line_dash="dash",
                line_color="gray",
                annotation_text="Initial Capital"
            )
            fig.update_layout(
                title="Equity Curve",
                paper_bgcolor="#111827", plot_bgcolor="#111827",
                font_color="white", height=350
            )
            st.plotly_chart(fig, use_container_width=True)

        if bt["trades"]:
            st.subheader("Trade Log")
            st.dataframe(pd.DataFrame(bt["trades"]), use_container_width=True)

# ════════════════════════════════════════════════════════════════
# TAB 4 — SCANNER
# ════════════════════════════════════════════════════════════════
with tab4:
    st.title("🔍 Multi-Stock Scanner")

    watchlist_input = st.text_area(
        "Watchlist (comma-separated)",
        ", ".join(DEFAULT_WATCHLIST)
    )
    top_n = st.slider("Top picks per side", 1, 5, 3)

    if st.button("🚀 Scan Watchlist", use_container_width=True, type="primary"):
        symbols = [s.strip().upper() for s in watchlist_input.split(",") if s.strip()]
        with st.spinner(f"Scanning {len(symbols)} symbols in parallel..."):
            picks = get_top_picks(symbols, top_n)
            st.session_state["last_scan"] = picks

    if st.session_state.get("last_scan"):
        picks = st.session_state["last_scan"]

        col_b, col_s = st.columns(2)
        with col_b:
            st.markdown("### 🟢 Top BUY Candidates")
            for r in picks["buys"]:
                st.markdown(
                    f'<div class="step-card">'
                    f'<b>{r["symbol"]}</b> — ${r["price"]} | Score: {r["score"]}%<br>'
                    f'SL: ${r["suggested_stop_loss"]} | TP: ${r["suggested_take_profit"]}<br>'
                    f'<small>{" · ".join(r["signals"])}</small>'
                    f'</div>',
                    unsafe_allow_html=True
                )

        with col_s:
            st.markdown("### 🔴 Top SELL Candidates")
            for r in picks["sells"]:
                st.markdown(
                    f'<div class="step-card">'
                    f'<b>{r["symbol"]}</b> — ${r["price"]} | Score: {r["score"]}%<br>'
                    f'SL: ${r["suggested_stop_loss"]} | TP: ${r["suggested_take_profit"]}<br>'
                    f'<small>{" · ".join(r["signals"])}</small>'
                    f'</div>',
                    unsafe_allow_html=True
                )

        st.subheader("📊 All Results")
        all_df = pd.DataFrame([{
            "Symbol":      r["symbol"],
            "Price":       r["price"],
            "Trend":       r["trend"],
            "Score %":     r["score"],
            "Stop Loss":   r.get("suggested_stop_loss"),
            "Take Profit": r.get("suggested_take_profit"),
        } for r in picks["all"]])
        st.dataframe(all_df, use_container_width=True)

# ════════════════════════════════════════════════════════════════
# TAB 5 — LIVE TRADING
# ════════════════════════════════════════════════════════════════
with tab5:
    st.title("⚡ Live Trading — Alpaca Paper")
    st.info("Paper trading only. No real money. Add Alpaca keys to .env to activate.")

    account = get_account_info()
    if "error" not in account:
        a1, a2, a3, a4 = st.columns(4)
        a1.metric("Buying Power",    f"${float(account['buying_power']):,.2f}")
        a2.metric("Cash",            f"${float(account['cash']):,.2f}")
        a3.metric("Portfolio Value", f"${float(account['portfolio_value']):,.2f}")
        a4.metric("Status", str(account["status"]).replace("AccountStatus.", ""))
    else:
        st.warning(f"Alpaca: {account['error']}")

    st.divider()
    st.subheader("📤 Place Paper Order")
    oc1, oc2, oc3 = st.columns(3)
    o_sym  = oc1.text_input("Symbol", "AAPL", key="live_trading_symbol").upper()
    o_qty  = oc2.number_input("Shares", min_value=1, value=1, step=1)
    o_side = oc3.selectbox("Side", ["buy", "sell"])

    if st.button("Place Market Order", type="primary"):
        res = place_market_order(o_sym, o_qty, o_side)
        if "error" in res:
            st.error(res["error"])
        else:
            st.success(
                f"Order placed! ID: {res['order_id']} | Status: {res['status']}"
            )

    st.divider()
    st.subheader("📊 Current Positions")
    positions = get_positions()
    if positions and "error" not in str(positions[0]):
        st.dataframe(pd.DataFrame(positions), use_container_width=True)
    else:
        st.info("No open positions or Alpaca not configured.")