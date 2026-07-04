import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config.settings import (
    EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER,
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
)
from utils.logger import get_logger

log = get_logger(__name__)


def send_email_alert(subject: str, body: str) -> bool:
    if not all([EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER]):
        log.warning("Email not configured")
        return False
    try:
        msg            = MIMEMultipart("alternative")
        msg["Subject"] = f"Trading Agent | {subject}"
        msg["From"]    = EMAIL_SENDER
        msg["To"]      = EMAIL_RECEIVER
        msg.attach(MIMEText(body, "html"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(EMAIL_SENDER, EMAIL_PASSWORD)
            s.sendmail(EMAIL_SENDER, EMAIL_RECEIVER, msg.as_string())
        log.info("Email alert sent")
        return True
    except Exception as e:
        log.error(f"Email error: {e}")
        return False


def send_telegram_alert(message: str) -> bool:
    if not all([TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID]):
        log.warning("Telegram not configured")
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID,
                    "text": message, "parse_mode": "HTML"},
            timeout=10
        )
        return r.status_code == 200
    except Exception as e:
        log.error(f"Telegram error: {e}")
        return False


def send_trade_alert(symbol: str, signal: str, price: float,
                        entry: float, stop_loss: float,
                        take_profit: float, reasoning: str,
                        provider: str = "") -> dict:
    emoji   = "🟢" if signal == "BUY" else "🔴" if signal == "SELL" else "🟡"
    subject = f"{emoji} {signal} — {symbol} @ ${price} [{provider}]"

    html = f"""
    <html><body style="font-family:Arial;background:#0e1117;color:#fff;padding:20px;">
        <h2>{emoji} {signal} Signal — {symbol}</h2>
        <p><b>Provider:</b> {provider}</p>
        <table style="border-collapse:collapse;width:100%;color:#fff;">
            <tr><td style="padding:8px;color:#aaa;">Current Price</td>
                <td style="padding:8px;"><b>${price}</b></td></tr>
            <tr><td style="padding:8px;color:#aaa;">Entry</td>
                <td style="padding:8px;">${entry}</td></tr>
            <tr><td style="padding:8px;color:#aaa;">Stop Loss</td>
                <td style="padding:8px;color:#ff4444;">${stop_loss}</td></tr>
            <tr><td style="padding:8px;color:#aaa;">Take Profit</td>
                <td style="padding:8px;color:#00cc66;">${take_profit}</td></tr>
        </table>
        <h3>Reasoning</h3>
        <p style="color:#ccc;">{reasoning}</p>
    </body></html>"""

    tg = (f"{emoji} <b>{signal} — {symbol}</b> [{provider}]\n"
            f"Price: <b>${price}</b>\n"
            f"Entry: ${entry} | SL: ${stop_loss} | TP: ${take_profit}\n"
            f"{reasoning[:200]}")

    return {
        "email_sent":    send_email_alert(subject, html),
        "telegram_sent": send_telegram_alert(tg),
    }