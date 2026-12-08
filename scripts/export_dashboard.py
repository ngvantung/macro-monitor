#!/usr/bin/env python3
"""Xuất dữ liệu cho dashboard từ data/history.csv (không lấy thêm gì từ mạng).

Ghi vào <out_dir>:
  latest.csv – giá trị mới nhất của các chỉ số theo dõi: key, group, label, period, value, previous, unit, tier, source
  series.csv – chuỗi theo tuần/kỳ: series, label, date, value, unit, tier, source

Dùng: python3 -I scripts/export_dashboard.py <out_dir>
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# key: (group, label, country, indicator, unit-regex)
LATEST = [
    ("vn_cpi", "Lạm phát", "CPI Việt Nam (YoY)", "VN", "CPI", r"^%YoY$"),
    ("vn_core", "Lạm phát", "Lạm phát cơ bản VN (YoY)", "VN", "Core inflation", r"^%YoY$"),
    ("vn_iip", "Tăng trưởng", "IIP Việt Nam tháng (YoY)", "VN", "IIP", r"%YoY"),
    ("vn_credit", "Tín dụng", "Tăng trưởng tín dụng (YTD)", "VN", "Credit growth", r"YTD"),
    ("vn_tt", "Tỷ giá", "Tỷ giá trung tâm", "VN", "SBV central rate", r"VND/USD"),
    ("vn_vcb", "Tỷ giá", "Vietcombank bán USD", "VN", "Vietcombank USD sell", r"VND/USD"),
    ("vn_on", "Lãi suất", "Liên NH qua đêm VND", "VN", "Interbank VND overnight", r"%"),
    ("vn_trade", "Thương mại", "Cán cân thương mại tháng", "VN", "Trade balance", r"bn USD"),
    ("vn_pi", "Đầu tư", "Giải ngân đầu tư công", "VN", "Public investment disbursement", r"% of plan"),
    ("vn_index", "Thị trường", "VN-Index", "VN", "VN-Index close", r"points"),
    ("us_10y", "Mỹ", "Lợi suất UST 10 năm", "US", "UST 10Y yield", r"%"),
    ("us_corepce", "Mỹ", "Core PCE Mỹ (YoY)", "US", "Core PCE price index", r"%YoY"),
    ("us_nfp", "Mỹ", "Việc làm phi nông nghiệp", "US", "Nonfarm payrolls", r"thousand"),
    ("glb_brent", "Hàng hóa", "Dầu Brent", "GLB", "Brent spot", r"USD"),
]
SERIES = [
    ("vcb", "Vietcombank bán USD (VND)", "VN", "Vietcombank USD sell"),
    ("vnindex", "VN-Index (điểm)", "VN", "VN-Index close"),
    ("ust10y", "UST 10 năm (%)", "US", "UST 10Y yield"),
    ("brent", "Brent (USD/thùng)", "GLB", "Brent spot"),
]


def period_date(p):
    m = re.search(r"(\d{4}-\d{2}(?:-\d{2})?)", p)
    return m.group(1) if m else ""


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "data", "history.csv"), encoding="utf-8"))
            if r["verified"].startswith("✅")]
    with open(os.path.join(out, "latest.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["key", "group", "label", "period", "value", "previous", "unit", "tier", "source"])
        for key, group, label, c, ind, unit_re in LATEST:
            cand = [r for r in rows if r["country"] == c and r["indicator"] == ind and re.search(unit_re, r["unit"])]
            if not cand:
                continue
            r = max(cand, key=lambda r: (period_date(r["period"]), r["release_date"]))
            w.writerow([key, group, label, r["period"], r["actual"], r["previous"], r["unit"], r["tier"], r["source_url"]])
    with open(os.path.join(out, "series.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series", "label", "date", "value", "unit", "tier", "source"])
        for key, label, c, ind in SERIES:
            pts = {}
            for r in rows:
                if r["country"] == c and r["indicator"] == ind:
                    d = period_date(r["period"])
                    if len(d) == 10:
                        pts[d] = r
            for d in sorted(pts):
                r = pts[d]
                w.writerow([key, label, d, r["actual"], r["unit"], r["tier"], r["source_url"]])
    # key points: 4 báo cáo mới nhất, kết luận (rank 0) + tối đa 4 ý
    kp_path = os.path.join(ROOT, "data", "keypoints.csv")
    if os.path.exists(kp_path):
        kp = list(csv.DictReader(open(kp_path, encoding="utf-8")))
        reports = sorted({(r["report_date"], r["report"]) for r in kp}, reverse=True)[:4]
        keep = {k for k in reports}
        with open(os.path.join(out, "keypoints.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "report_date", "type", "report", "rank", "point", "github"])
            for r in sorted(kp, key=lambda r: (r["report_date"], -int(r["rank"])), reverse=True):
                if (r["report_date"], r["report"]) in keep and int(r["rank"]) <= 4:
                    w.writerow([f"{r['report_date']}_{r['type']}_{r['rank']}", r["report_date"], r["type"],
                                r["report"], r["rank"], r["point"], r["github"]])
    print(open(os.path.join(out, "latest.csv"), encoding="utf-8").read())
    print(sum(1 for _ in open(os.path.join(out, "series.csv"), encoding="utf-8")) - 1, "series rows")


if __name__ == "__main__":
    main()
