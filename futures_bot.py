import os
from datetime import datetime, time, timedelta, timezone
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

FUTURES = [
    ("道指", "YM=F"),
    ("那指", "NQ=F"),
]

# 台股清單（上市加 .TW、上櫃加 .TWO）
TW_STOCKS = [
    ("台積", "2330.TW"),
    ("台泥", "1101.TW"),
    ("台橡", "2103.TW"),
    ("中纖", "1718.TW"),
    ("中橡", "2104.TW"),
    ("華紙", "1905.TW"),
    ("力麗", "1447.TW"),
    ("建大", "2106.TW"),
]


def fmt_num(val, is_tw):
    if is_tw:
        return f"{val:g}" if abs(val) >= 100 else f"{val:.2f}".rstrip("0").rstrip(".")
    return f"{val:,.0f}"


def fmt_diff(diff, is_tw):
    sign = "+" if diff >= 0 else ""
    if is_tw:
        num = f"{diff:g}" if abs(diff) >= 100 else f"{diff:.2f}".rstrip("0").rstrip(".")
    else:
        num = f"{diff:.0f}"
    return f"{sign}{num}"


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

        price_str = fmt_num(price, is_tw)
        change_str = ""
        if prev_close:
            diff = price - prev_close
            pct = (diff / prev_close) * 100
            sign = "+" if pct >= 0 else ""
            change_str = f" {fmt_diff(diff, is_tw)}/{sign}{pct:.2f}%"

        return f"{label} {price_str}{change_str}"
    except Exception:
        return f"{label} 失敗"


def is_tw_market_time(now_dt):
    # 週一(0)至週五(4) 且 台灣時間 09:00 ~ 13:35 之間顯示台股
    if now_dt.weekday() > 4:
        return False
    current_t = now_dt.time()
    return time(8, 30) <= current_t <= time(13, 35)


def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text}
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()


if __name__ == "__main__":
    tw_tz = timezone(timedelta(hours=8))
    now_dt = datetime.now(tw_tz)
    now_str = now_dt.strftime("%H:%M")

    lines = [f"📊 {now_str} 報價"]
    for label, sym in FUTURES:
        lines.append(get_quote(label, sym, is_tw=False))

    if is_tw_market_time(now_dt):
        for label, sym in TW_STOCKS:
            lines.append(get_quote(label, sym, is_tw=True))

    send_telegram("\n".join(lines))
