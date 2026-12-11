import os
import time
from datetime import datetime, time as dt_time, timedelta, timezone
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

FUTURES = [
    ("道指", "YM=F"),
    ("那指", "NQ=F"),
]

# (顯示簡稱, 證交所/櫃買代號, 市場別: "tse" 上市 / "otc" 上櫃)
TW_STOCKS = [
    ("台積", "2330", "tse"),
    ("台泥", "1101", "tse"),
    ("台橡", "2103", "tse"),
    ("中纖", "1718", "tse"),
    ("中橡", "2104", "tse"),
    ("華紙", "1905", "tse"),
    ("力麗", "1447", "tse"),
    ("建大", "2106", "tse"),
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


def get_future_quote(label, symbol):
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
        price_str = fmt_num(price, is_tw=False)
        change_str = ""
        if prev_close:
            diff = price - prev_close
            pct = (diff / prev_close) * 100
            sign = "+" if pct >= 0 else ""
            change_str = f" {fmt_diff(diff, is_tw=False)}/{sign}{pct:.2f}%"
        return f"{label} {price_str}{change_str}"
    except Exception:
        return f"{label} 失敗"


def get_twse_quotes(stock_list):
    """透過台灣證交所 MIS 官方接口批次取得即時成交價"""
    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://mis.twse.com.tw/stock/fibest.jsp",
    }
    price_map = {}
    try:
        session.get("https://mis.twse.com.tw/stock/fibest.jsp", headers=headers, timeout=10)
        ex_ch = "|".join(f"{mkt}_{code}.tw" for _, code, mkt in stock_list)
        url = (
            f"https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
            f"?ex_ch={ex_ch}&json=1&delay=0&_={int(time.time() * 1000)}"
        )
        res = session.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        payload = res.json()

        for item in payload.get("msgArray", []):
            code = item.get("c", "")
            last_price = item.get("z")
            prev_close = item.get("y")

            # 開盤試撮或尚無最新成交價(z 為 "-" 或空)時，依序改抓最高買價(b)、最低賣價(a)或昨收(y)
            if not last_price or last_price == "-":
                best_bid = (item.get("b") or "").split("_")[0]
                best_ask = (item.get("a") or "").split("_")[0]
                if best_bid and best_bid != "-":
                    last_price = best_bid
                elif best_ask and best_ask != "-":
                    last_price = best_ask
                else:
                    last_price = prev_close

            if last_price and last_price != "-":
                curr = float(last_price)
                prev = float(prev_close) if prev_close and prev_close != "-" else curr
                diff = curr - prev
                pct = (diff / prev * 100) if prev else 0.0
                price_map[code] = (curr, diff, pct)
    except Exception:
        pass

    lines = []
    for label, code, _ in stock_list:
        if code in price_map:
            curr, diff, pct = price_map[code]
            sign = "+" if pct >= 0 else ""
            lines.append(f"{label} {fmt_num(curr, is_tw=True)} {fmt_diff(diff, is_tw=True)}/{sign}{pct:.2f}%")
        else:
            lines.append(f"{label} 失敗")
    return lines


def is_tw_market_time(now_dt):
    # 週一(0)至週五(4) 且 台灣時間 08:30 ~ 13:35 之間顯示台股
    if now_dt.weekday() > 4:
        return False
    current_t = now_dt.time()
    return dt_time(8, 30) <= current_t <= dt_time(13, 35)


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
        lines.append(get_future_quote(label, sym))

    if is_tw_market_time(now_dt):
        lines.extend(get_twse_quotes(TW_STOCKS))

    send_telegram("\n".join(lines))
