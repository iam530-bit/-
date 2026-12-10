import os
from datetime import datetime, timedelta, timezone
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

FUTURES = [
    ("道瓊期貨", "YM=F"),
    ("那斯達克100期貨", "NQ=F"),
]


def get_futures_quote(label, symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=5m"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        meta = data["chart"]["result"][0]["meta"]
        price = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose")
        if price is None:
            return f"• {label} ({symbol}): 查無最新報價"
        diff_str = ""
        if prev_close:
            diff = price - prev_close
            pct = (diff / prev_close) * 100
            sign = "+" if diff >= 0 else ""
            diff_str = f" ({sign}{diff:.2f}, {sign}{pct:.2f}%)"
        return f"• {label} ({symbol}): {price:,.2f}{diff_str}"
    except Exception as e:
        return f"• {label} ({symbol}): 查價失敗 ({e})"


def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text}
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()


if __name__ == "__main__":
    tw_tz = timezone(timedelta(hours=8))
    now_tw = datetime.now(tw_tz).strftime("%Y-%m-%d %H:%M")
    lines = [f"📊 美股期指報價 ({now_tw} 台灣時間)"]
    for label, sym in FUTURES:
        lines.append(get_futures_quote(label, sym))
    send_telegram("\n".join(lines))
