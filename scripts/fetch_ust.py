#!/usr/bin/env python3
"""Lợi suất UST theo ngày từ Bộ Tài chính Mỹ (Tier A, cập nhật cuối ngày ~18:00 ET, sớm hơn FRED 1 ngày).

Dùng: python3 -I scripts/fetch_ust.py <out_dir> <from YYYY-MM-DD> <to YYYY-MM-DD>
Ghi:  <out_dir>/ust_curve.csv (toàn bộ kỳ hạn) và <out_dir>/ust.md (2Y, 10Y, 30Y, 3M, 2s10s, thay đổi bp).
"""
import csv
import datetime as dt
import io
import os
import subprocess
import sys

URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
       "daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve"
       "&field_tdr_date_value={y}&page&_format=csv")
SRC = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve"


def fetch_year(y, required=True):
    for _ in range(3):
        r = subprocess.run(["curl", "-sS", "-m", "40", "--retry", "2", URL.format(y=y)],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.startswith("Date"):
            return list(csv.DictReader(io.StringIO(r.stdout)))
    if not required:  # năm mới chưa có phiên nào (đầu tháng 1) → bỏ qua
        print(f"Lưu ý: năm {y} chưa có dữ liệu UST, bỏ qua.", file=sys.stderr)
        return []
    raise SystemExit(f"LỖI: không tải được lợi suất UST năm {y}: {r.stderr.strip()[:200]}")


def main():
    out_dir, a, b = sys.argv[1], dt.date.fromisoformat(sys.argv[2]), dt.date.fromisoformat(sys.argv[3])
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for y in range(a.year - (1 if a.month == 1 else 0), b.year + 1):
        for r in fetch_year(y, required=not (y == b.year and b.month == 1 and b.day <= 7 and y > a.year)):
            d = dt.datetime.strptime(r["Date"], "%m/%d/%Y").date()
            r["Date"] = d.isoformat()
            rows.append(r)
    rows.sort(key=lambda r: r["Date"])
    # giữ thêm 1 phiên trước <from> để tính thay đổi
    idx = [i for i, r in enumerate(rows) if a.isoformat() <= r["Date"] <= b.isoformat()]
    if not idx:
        raise SystemExit("LỖI: không có phiên nào trong khoảng ngày")
    sel = rows[max(0, idx[0] - 1): idx[-1] + 1]

    cols = list(sel[0].keys())
    with open(os.path.join(out_dir, "ust_curve.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sel)

    def v(r, k):
        try:
            return float(r[k])
        except (KeyError, ValueError):
            return None

    def bp(x, y):
        return "N/A" if x is None or y is None else f"{(x - y) * 100:+.0f}"

    def num(x):
        return "N/A" if x is None else f"{x:.2f}".replace(".", ",")

    lines = [f"# Lợi suất UST – {a} → {b} (scripts/fetch_ust.py, lấy {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC)", "",
             f"Nguồn Tier A: U.S. Treasury Daily Par Yield Curve – {SRC}", "",
             "| Ngày (ET) | 3M | 2Y | Δ2Y bp | 10Y | Δ10Y bp | 30Y | 2s10s bp |",
             "|---|---|---|---|---|---|---|---|"]
    for i in range(1, len(sel)):
        r, p = sel[i], sel[i - 1]
        y2, y10 = v(r, "2 Yr"), v(r, "10 Yr")
        lines.append(f"| {r['Date']} | {num(v(r, '3 Mo'))} | {num(y2)} | {bp(y2, v(p, '2 Yr'))} | {num(y10)} | "
                     f"{bp(y10, v(p, '10 Yr'))} | {num(v(r, '30 Yr'))} | {bp(y10, y2)} |")
    lines += ["", f"Phiên gốc để tính thay đổi: {sel[0]['Date']}. Phiên mới nhất: {sel[-1]['Date']} "
              "(Treasury công bố sau đóng cửa ~18:00 ET = 06:00 GMT+7 hôm sau)."]
    with open(os.path.join(out_dir, "ust.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
