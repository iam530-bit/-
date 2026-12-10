import os
from datetime import datetime, timedelta, timezone
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

FUTURES = [
    ("道指", "YM=F"),
    ("那指", "NQ=F"),
]

# 台股清單（上市加 .TW、上櫃加 .TWO，簡稱建議 2 個字最利手環顯示）
TW_STOCKS = [
    ("台積", "2330.TW"),
    ("台泥", "1101.TW"),
    ("建大", "2106.TW"),
    ("台橡", "2103.TW"),
    ("中橡", "2108.TW"),
    ("華紙", "1905.TW"),
    ("力麗", "1447.TW"),
    ("中纖", "1718.TW"),
]


def get_quote(label, symbol, is_tw=False):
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
            return f"{label} 無報價"

        if is_tw:
            price_str = f"{price:g}" if price >= 100 else f"{price:.2f}".rstrip("0").rstrip(".")
        else:
            price_str = f"{price:,.0f}"

        pct_str = ""
        if prev_close:
            pct = ((price - prev_close) / prev_close) * 100
            sign = "+" if pct >= 0 else ""
            pct_str = f" {sign}{pct:.2f}%"

        return f"{label} {price_str}{pct_str}"
    except Exception:
        return f"{label} 失敗"


def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text}
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()


if __name__ == "__main__":
    tw_tz = timezone(timedelta(hours=8))
    now_tw = datetime.now(tw_tz).strftime("%H:%M")

    lines = [f"📊 {now_tw} 報價"]
    for label, sym in FUTURES:
        lines.append(get_quote(label, sym, is_tw=False))
    for label, sym in TW_STOCKS:
        lines.append(get_quote(label, sym, is_tw=True))

    send_telegram("\n".join(lines))
