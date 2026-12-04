import os
import requests
import yfinance as yf


def send_telegram_message(token: str, chat_id: str, message: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
    }
    response = requests.post(url, json=payload, timeout=20)
    response.raise_for_status()


def calculate_rsi(close_series, period: int = 14):
    delta = close_series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    return rsi


def run_gold_agent() -> None:
    token = os.getenv("TELEGRAM_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        raise ValueError("TELEGRAM_TOKEN અથવા TELEGRAM_CHAT_ID missing chhe.")

    data = yf.download("GC=F", period="5d", interval="15m", progress=False)
    if data is None or data.empty:
        raise RuntimeError("GC=F (Gold) no data malyo nathi.")

    close = data["Close"]
    if hasattr(close, "columns"):
        close = close.iloc[:, 0]

    close = close.dropna()
    if len(close) < 55:
        raise RuntimeError("Indicator calculation mate purto data nathi.")

    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    rsi14 = calculate_rsi(close, 14)

    last_price = float(close.iloc[-1])
    prev_price = float(close.iloc[-2])
    last_ema20 = float(ema20.iloc[-1])
    last_ema50 = float(ema50.iloc[-1])
    last_rsi = float(rsi14.iloc[-1]) if not rsi14.isna().iloc[-1] else 50.0
    change = last_price - prev_price
    change_pct = (change / prev_price) * 100 if prev_price else 0.0

    trend = "Bullish (EMA20 > EMA50)" if last_ema20 > last_ema50 else "Bearish (EMA20 < EMA50)"

    message = (
        "<b>Gold (GC=F) Agent Update</b>\n"
        f"• <b>Price:</b> {last_price:.2f} ({change:+.2f} / {change_pct:+.2f}%)\n"
        f"• <b>EMA 20:</b> {last_ema20:.2f} | <b>EMA 50:</b> {last_ema50:.2f}\n"
        f"• <b>RSI (14):</b> {last_rsi:.2f}\n"
        f"• <b>Trend:</b> {trend}"
    )

    send_telegram_message(token, chat_id, message)
    print("Telegram message successfully sent.")


if __name__ == "__main__":
    run_gold_agent()
      
