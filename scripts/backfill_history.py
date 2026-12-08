#!/usr/bin/env python3
"""Bổ sung data/history.csv bằng chuỗi lịch sử từ nguồn có cấu trúc (không tìm kiếm, không suy đoán).

Nguồn: FRED CSV (Tier A), API Vietcombank (Tier A), API CafeF VN-Index/khối ngoại (Tier B, chỉ nhận
dòng qua kiểm tra tham chiếu = đóng cửa phiên trước). Bỏ qua dòng đã có (khóa: quốc gia + chỉ số + kỳ + đơn vị).

Dùng: python3 -I scripts/backfill_history.py <từ YYYY-MM-DD> <đến YYYY-MM-DD> [--dry-run]
"""
import csv
import datetime as dt
import io
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "history.csv")
RUN_ID = f"backfill_{dt.date.today().isoformat()}"

# (series, country, indicator, unit, transform) – transform: level | mom | yoy | diff
MONTHLY = [
    ("CPIAUCSL", "US", "CPI headline", "%MoM SA", "mom"),
    ("CPILFESL", "US", "Core CPI", "%MoM SA", "mom"),
    ("PCEPILFE", "US", "Core PCE price index", "%YoY", "yoy"),
    ("PAYEMS", "US", "Nonfarm payrolls", "thousand", "diff"),
    ("UNRATE", "US", "Unemployment rate", "%", "level"),
    ("RSAFS", "US", "Retail sales", "%MoM SA", "mom"),
    ("INDPRO", "US", "Industrial production", "%MoM SA", "mom"),
]
WEEKLY_FRIDAY = [  # lấy giá đóng cửa thứ Sáu (hoặc phiên gần nhất trước đó)
    ("DGS10", "US", "UST 10Y yield", "%"),
    ("DGS2", "US", "UST 2Y yield", "%"),
    ("DCOILBRENTEU", "GLB", "Brent spot", "USD/bbl"),
    ("SP500", "US", "S&P 500 close", "points"),
]


def curl(url):
    """curl qua proxy, thử lại 3 lần (lỗi mạng tạm thời)."""
    err = ""
    for attempt in range(3):
        ua = [] if "fred.stlouisfed.org" in url else ["-A", "Mozilla/5.0"]  # FRED từ chối UA trình duyệt
        r = subprocess.run(["curl", "-sS", "-L", "-m", "40", *ua, url],
                           capture_output=True, timeout=60)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", errors="ignore")
        err = r.stderr.decode(errors="ignore").strip()[:200]
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(err)


def fred(series, start, end):
    txt = curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={start}&coed={end}")
    out = {}
    for row in list(csv.reader(io.StringIO(txt)))[1:]:
        if len(row) > 1 and row[1] not in ("", "."):
            out[row[0]] = float(row[1])
    return out


def fridays(a, b):
    d = a + dt.timedelta(days=(4 - a.weekday()) % 7)
    while d <= b:
        yield d
        d += dt.timedelta(days=7)


def last_on_or_before(series_map, d, max_back=4):
    for k in range(max_back + 1):
        key = (d - dt.timedelta(days=k)).isoformat()
        if key in series_map:
            return key, series_map[key]
    return None, None


def main():
    a, b = dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2])
    dry = "--dry-run" in sys.argv
    with open(HIST, encoding="utf-8") as f:
        existing = list(csv.DictReader(f))
    keys = {(r["country"], r["indicator"], r["period"], r["unit"]) for r in existing}
    new = []

    def add(country, ind, period, unit, actual, prev, src, tier):
        k = (country, ind, period, unit)
        if k in keys:
            return
        keys.add(k)
        new.append({"release_date": "backfill", "country": country, "indicator": ind, "period": period,
                    "unit": unit, "actual": actual, "consensus": "", "previous": prev, "revised_previous": "",
                    "surprise": "", "source_url": src, "tier": tier, "verified": "✅", "run_id": RUN_ID})

    # 1) FRED tháng
    base_start = (a.replace(day=1) - dt.timedelta(days=400)).isoformat()
    for s, c, ind, unit, tf in MONTHLY:
        m = fred(s, base_start, b.isoformat())
        ks = sorted(m)
        for i, k in enumerate(ks):
            d = dt.date.fromisoformat(k)
            if not (a.replace(day=1) <= d <= b):
                continue
            prev_k = ks[i - 1] if i else None
            yoy_k = (d.replace(year=d.year - 1)).isoformat()
            if tf == "level":
                val, prev = m[k], (m[prev_k] if prev_k else "")
            elif tf == "mom":
                if not prev_k:
                    continue
                val = round((m[k] / m[prev_k] - 1) * 100, 2)
                prev = round((m[prev_k] / m[ks[i - 2]] - 1) * 100, 2) if i >= 2 else ""
            elif tf == "yoy":
                if yoy_k not in m:
                    continue
                val = round((m[k] / m[yoy_k] - 1) * 100, 2)
                prev = ""
            else:  # diff
                if not prev_k:
                    continue
                val = round(m[k] - m[prev_k], 0)
                prev = round(m[prev_k] - m[ks[i - 2]], 0) if i >= 2 else ""
            add(c, ind, k[:7], unit, val, prev, f"https://fred.stlouisfed.org/series/{s}", "A")
        time.sleep(0.5)

    # 2) FRED thứ Sáu hằng tuần
    for s, c, ind, unit in WEEKLY_FRIDAY:
        m = fred(s, (a - dt.timedelta(days=10)).isoformat(), b.isoformat())
        prev = ""
        for fr in fridays(a, b):
            k, v = last_on_or_before(m, fr)
            if k:
                add(c, ind, f"close {k}", unit, v, prev, f"https://fred.stlouisfed.org/series/{s}", "A")
                prev = v
        time.sleep(0.5)

    # 3) Vietcombank bán USD – thứ Sáu hằng tuần
    prev = ""
    for fr in fridays(a, b):
        try:
            j = json.loads(curl(f"https://www.vietcombank.com.vn/api/exchangerates?date={fr.isoformat()}"))
            usd = next((x for x in j.get("Data", []) if x.get("currencyCode") == "USD"), None)
            if usd and j.get("Date", "").startswith(fr.isoformat()):
                v = float(usd["sell"])
                add("VN", "Vietcombank USD sell", fr.isoformat(), "VND/USD", int(v), prev,
                    f"https://www.vietcombank.com.vn/api/exchangerates?date={fr.isoformat()}", "A")
                prev = int(v)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)

    # 4) CafeF VN-Index – thứ Sáu hằng tuần, chỉ nhận dòng qua kiểm tra nhất quán
    base = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/"
    px = json.loads(curl(f"{base}PriceHistory.ashx?Symbol=VNINDEX&StartDate=&EndDate=&PageIndex=1&PageSize=200"))
    rows = px["Data"]["Data"]
    good = {}
    for i, r in enumerate(rows):
        d = dt.datetime.strptime(r["Ngay"], "%d/%m/%Y").date()
        if i == 0 or not rows[i - 1].get("GiaThamChieu") or not r.get("GiaThamChieu"):
            continue  # cần phiên sau để kiểm tra; bỏ phiên đang chạy
        if abs(rows[i - 1]["GiaThamChieu"] - r["GiaDongCua"]) <= 0.05:
            good[d.isoformat()] = r["GiaDongCua"]
    prev = ""
    for fr in fridays(a, b):
        k, v = last_on_or_before(good, fr)
        if k:
            add("VN", "VN-Index close", k, "points", v, prev, "CafeF API PriceHistory (kiểm tra tham chiếu)", "B")
            prev = v

    print(f"Dòng mới: {len(new)} (hiện có {len(existing)})")
    for r in new[:8]:
        print("  ", r["country"], r["indicator"], r["period"], r["actual"])
    if not dry and new:
        with open(HIST, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(existing[0].keys()))
            for r in new:
                w.writerow(r)
        print("Đã ghi vào", HIST)


if __name__ == "__main__":
    main()
