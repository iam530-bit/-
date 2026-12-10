import os
from datetime import datetime, timedelta, timezone
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

FUTURES = [
    ("道瓊期貨", "YM=F"),
    ("那斯達克100期貨", "NQ=F"),
]

# 台股清單（上市加 .TW、上櫃加 .TWO，可依需求自行增減）
TW_STOCKS = [
    ("台積電", "2330.TW"),
    ("台泥", "1101.TW"),
    ("建大", "2106.TW"),
    ("台橡", "2103.TW"),
    ("國際中橡", "2108.TW"),
    ("華紙", "1905.TW"),
    ("力麗", "1447.TW"),
    ("中纖", "1718.TW"),
]


def get_quote(label, symbol, show_code=False):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=5m"
    headers = {"User-Agent": "Mozilla/5.0"}
    display_code = symbol.replace(".TW", "").replace(".TWO", "") if show_code else symbol
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        meta = data["chart"]["result"][0]["meta"]
        price = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose")
        if price is None:
            return f"• {label} ({display_code}): 查無最新報價"
        diff_str = ""
        if prev_close:
            diff = price - prev_close
            pct = (diff / prev_close) * 100
            sign = "+" if diff >= 0 else ""
            diff_str = f" ({sign}{diff:.2f}, {sign}{pct:.2f}%)"
        return f"• {label} ({display_code}): {price:,.2f}{diff_str}"
    except Exception as e:
        return f"• {label} ({display_code}): 查價失敗 ({e})"


def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text}
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()


if __name__ == "__main__":
    tw_tz = timezone(timedelta(hours=8))
    now_tw = datetime.now(tw_tz).strftime("%Y-%m-%d %H:%M")

    lines = [f"📊 盤勢報價通知 ({now_tw} 台灣時間)", "", "【美股期指】"]
    for label, sym in FUTURES:
        lines.append(get_quote(label, sym))

    lines.extend(["", "【台股現股】"])
    for label, sym in TW_STOCKS:
        lines.append(get_quote(label, sym, show_code=True))

    send_telegram("\n".join(lines))
