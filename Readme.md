# 🤖 AI Trading Agent

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3.0-1C3C3C?style=for-the-badge&logo=chainlink&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLaMA_3.3-F55036?style=for-the-badge&logo=groq&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google-Gemini_2.0-4285F4?style=for-the-badge&logo=google&logoColor=white)

**An intelligent AI-powered trading agent that analyzes markets and executes trades using LangChain ReAct agents, Google Gemini, and Groq LLMs.**

[Features](#-features) • [Tech Stack](#-tech-stack) • [Project Structure](#-project-structure) • [Setup](#-setup) • [Usage](#-usage) • [Screenshots](#-screenshots)

</div>

---

## ✨ Features

| Feature | Description |
|---|---|
| 📈 **Market Analysis** | Real-time OHLCV data with RSI, MACD, EMA, and Bollinger Bands |
| 🧠 **AI Agent** | ReAct agent autonomously calls tools to gather data and generate signals |
| 🔀 **Dual LLM Support** | Switch between Google Gemini and Groq (LLaMA 3.3) in the UI |
| 💼 **Portfolio Tracker** | SQLite-backed trade logging with P&L tracking and win rate |
| 🔁 **Backtesting Engine** | Replay strategies on historical data with equity curve visualization |
| 🔍 **Multi-Stock Scanner** | Parallel scan of entire watchlists ranked by signal strength |
| ⚡ **Live Paper Trading** | Real order execution via Alpaca Markets paper trading API |
| 🔔 **Alerts** | Trade signals delivered via Email (Gmail) and Telegram |
| 💬 **Follow-up Chat** | Conversational memory — ask follow-up questions about any analysis |

---

## 🛠️ Tech Stack

| Category | Technology |
|---|---|
| **Language** | Python 3.11+ |
| **Package Manager** | [uv](https://astral.sh/uv) |
| **AI Framework** | LangChain 0.3, LangGraph 0.2 |
| **LLMs** | Google Gemini 2.0 Flash, Groq LLaMA 3.3-70B |
| **UI** | Streamlit |
| **Market Data** | yFinance |
| **Technical Analysis** | TA-Lib (ta) |
| **Charting** | Plotly |
| **Database** | SQLite (via SQLAlchemy) |
| **Broker API** | Alpaca Markets (paper trading) |
| **Notifications** | Gmail SMTP, Telegram Bot API |

---

## 📁 Project Structure

```
trading_agent/
├── app.py                        # Main Streamlit UI (5 tabs)
├── agent/
│   ├── __init__.py
│   ├── trading_agent.py          # LangChain ReAct agent + LLM setup
│   ├── tools.py                  # 5 @tool decorated LangChain tools
│   └── memory.py                 # Conversation memory management
├── analysis/
│   ├── __init__.py
│   ├── market_analyzer.py        # yFinance + technical indicators
│   └── risk_manager.py           # Position sizing calculations
├── features/
│   ├── __init__.py
│   ├── live_trading.py           # Alpaca paper trading API
│   ├── backtest.py               # Historical strategy backtesting
│   ├── portfolio.py              # SQLite trade tracker + P&L
│   ├── alerts.py                 # Email + Telegram notifications
│   └── scanner.py                # Parallel multi-stock screener
├── config/
│   ├── __init__.py
│   ├── settings.py               # Environment variables + model lists
│   └── prompts.py                # LLM system prompts
├── utils/
│   ├── __init__.py
│   └── logger.py                 # Logging utility
├── data/                         # Auto-created — SQLite database
├── pyproject.toml                # uv project config + dependencies
├── .env                          # Your API keys (never commit this)
├── .env.example                  # Safe template for sharing
└── .gitignore
```

---

## ⚙️ Setup

### Prerequisites
- Python 3.11+
- [uv](https://astral.sh/uv) package manager

### 1. Install uv

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-trading-agent.git
cd ai-trading-agent
```

### 3. Install Dependencies

```bash
uv sync
```

### 4. Configure API Keys

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
# Required — get from https://aistudio.google.com/app/apikey
GOOGLE_API_KEY=your-google-api-key-here

# Required — get from https://console.groq.com/keys
GROQ_API_KEY=your-groq-api-key-here

# Optional — get from https://alpaca.markets (free paper trading)
ALPACA_API_KEY=your-alpaca-key
ALPACA_SECRET_KEY=your-alpaca-secret
ALPACA_BASE_URL=https://paper-api.alpaca.markets

# Optional — Gmail App Password (enable 2FA first, then create App Password)
EMAIL_SENDER=youremail@gmail.com
EMAIL_PASSWORD=your-gmail-app-password
EMAIL_RECEIVER=youremail@gmail.com

# Optional — create bot via @BotFather on Telegram
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id
```

### 5. Run the App

```bash
uv run streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## 🔑 API Keys Guide

| Key | Where to Get | Free? | Required? |
|---|---|---|---|
| `GOOGLE_API_KEY` | [aistudio.google.com](https://aistudio.google.com/app/apikey) | ✅ Yes | ✅ Yes (or Groq) |
| `GROQ_API_KEY` | [console.groq.com/keys](https://console.groq.com/keys) | ✅ Yes | ✅ Yes (or Google) |
| `ALPACA_API_KEY` | [alpaca.markets](https://alpaca.markets) | ✅ Paper is free | ❌ Optional |
| `EMAIL_PASSWORD` | Gmail App Password | ✅ Free | ❌ Optional |
| `TELEGRAM_BOT_TOKEN` | [@BotFather](https://t.me/botfather) on Telegram | ✅ Free | ❌ Optional |

> **Note:** You only need **one** of Google or Groq to run the agent. Both are free tier.

---

## 🚀 Usage

### Tab 1 — 📈 Analyze

1. Select your **LLM Provider** (Groq or Google Gemini) and model in the sidebar
2. Enter a **stock symbol** (e.g. `AAPL`, `TSLA`, `NVDA`)
3. Set your **capital** and **risk %**
4. Click **Analyze & Get Signal**
5. The agent will autonomously call 5 tools, then deliver a BUY/SELL/HOLD recommendation
6. Click **💾 Log Trade to Portfolio** to save the trade

### Tab 2 — 💼 Portfolio

- View all open and closed positions
- Track cumulative P&L with a chart
- Close trades by entering exit price

### Tab 3 — 🔁 Backtest

- Enter a symbol and period (6mo, 1y, 2y, 5y)
- Set stop loss % and take profit %
- View equity curve, win rate, max drawdown, and full trade log

### Tab 4 — 🔍 Scanner

- Enter a comma-separated watchlist of symbols
- Click **Scan Watchlist** — all symbols scanned in parallel
- Top BUY and SELL candidates ranked by signal strength

### Tab 5 — ⚡ Live Trading

- View your Alpaca paper account balance
- Place market orders (BUY/SELL) with custom share quantity
- View all open positions

---

## 🧠 How the AI Agent Works

The agent uses a **ReAct (Reasoning + Acting)** loop powered by LangChain:

```
User Query
    │
    ▼
LLM decides which tool to call
    │
    ├── fetch_market_data()      → price, RSI, MACD, EMA, BB
    ├── analyze_technicals()     → trend signal + score
    ├── get_company_info()       → P/E, market cap, sector
    ├── calculate_trade_position() → shares, cost, risk
    └── get_recent_news()        → sentiment headlines
    │
    ▼
LLM synthesizes all tool outputs
    │
    ▼
Final: BUY / SELL / HOLD + Entry + SL + TP + Reasoning
```

---

## 📊 Supported Models

### Groq Models
| Model | Best For |
|---|---|
| `llama-3.3-70b-versatile` | Best overall — recommended |
| `llama3-groq-70b-8192-tool-use-preview` | Optimized for tool calling |
| `meta-llama/llama-4-scout-17b-16e-instruct` | Latest LLaMA 4 |
| `llama-3.1-8b-instant` | Fastest / lowest latency |

### Google Gemini Models
| Model | Best For |
|---|---|
| `gemini-2.0-flash` | Fastest Gemini — recommended |
| `gemini-1.5-flash` | Balanced speed + quality |
| `gemini-1.5-pro` | Best quality, slower |

---

## 🧪 Testing

Run all module tests before starting the app:

```bash
uv run python -c "
print('[1] Market Analyzer...')
from analysis.market_analyzer import build_market_summary
s = build_market_summary('AAPL')
print(f'    Price: \${s[\"price\"]}  RSI: {s[\"rsi\"]}  ✅')

print('[2] Risk Manager...')
from analysis.risk_manager import calculate_position_size
r = calculate_position_size(10000, 0.02, 180.0, 174.6)
print(f'    Shares: {r[\"shares\"]}  Cost: \${r[\"total_cost\"]}  ✅')

print('[3] Database...')
from features.portfolio import init_db, get_portfolio_stats
init_db()
print(f'    Stats: {get_portfolio_stats()}  ✅')

print('[4] Backtest...')
from features.backtest import run_backtest
bt = run_backtest('AAPL', '6mo', 10000, 0.02, 0.03, 0.06)
print(f'    Return: {bt[\"total_return\"]}%  Trades: {bt[\"total_trades\"]}  ✅')

print('[5] Scanner...')
from features.scanner import scan_watchlist
res = scan_watchlist(['AAPL', 'MSFT'])
print(f'    Results: {[r[\"symbol\"]+\":\"+r[\"trend\"] for r in res]}  ✅')

print('All tests passed! Run: uv run streamlit run app.py')
"
```

---

## ⚠️ Disclaimer

> This project is for **educational purposes only**. It is not financial advice. Paper trading uses simulated money — no real funds are at risk. Always do your own research before making any real investment decisions. Past backtesting performance does not guarantee future results.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

Built with ❤️ using LangChain, Streamlit, and Python

⭐ **Star this repo if you found it useful!** ⭐

</div>