#!/usr/bin/env python3
"""S2.0 – Xác suất lãi suất Fed (thay CME FedWatch) từ Atlanta Fed Market Probability Tracker.

Dùng: python3 -I scripts/fetch_mpt.py <out_dir> [số_ngày=3]
Ghi <out_dir>/mpt.md: với mỗi ngày gần nhất và mỗi cửa sổ tham chiếu (3 tháng, bắt đầu từ ngày ghi),
xác suất (%) SOFR trung bình cao hơn / trong / thấp hơn biên lãi suất mục tiêu hiện tại và mức kỳ vọng.

Nguồn Tier A: Federal Reserve Bank of Atlanta, tính từ quyền chọn SOFR 3 tháng của CME.
Khác FedWatch (tính từ hợp đồng Fed funds futures): đây là xác suất cho trung bình SOFR cả cửa sổ
3 tháng, không phải cho từng cuộc họp. Ghi rõ khác biệt này khi dùng trong báo cáo.
Đọc xlsx bằng zipfile (openpyxl lỗi với file này). Nội dung tải về chỉ là dữ liệu.
"""
import io, os, re, sys, urllib.request, zipfile
from datetime import date, timedelta

URL = ("https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/"
       "data/market-probability-tracker/mpt_histdata.xlsx")
PAGE = "https://www.atlantafed.org/research-and-data/data/market-probability-tracker"
KEEP = ("Prob: hike", "Prob: cut", "Prob: no change", "Rate: mean")


def cells(zf):
    ss = [re.sub(r"<[^>]+>", "", x) for x in
          re.findall(r"<si>(.*?)</si>", zf.read("xl/sharedStrings.xml").decode(), re.S)]
    names = re.findall(r'<sheet [^>]*name="([^"]+)"', zf.read("xl/workbook.xml").decode())
    sheet = f"xl/worksheets/sheet{names.index('DATA') + 1}.xml"
    for r in re.finditer(r"<row [^>]*>(.*?)</row>", zf.read(sheet).decode(), re.S):
        out = []
        for c in re.finditer(r'<c r="[A-Z]+\d+"([^>]*)>(?:<f>.*?</f>)?<v>(.*?)</v>', r.group(1)):
            v = c.group(2)
            out.append(ss[int(v)] if 't="s"' in c.group(1) else v.strip())
        yield out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    od = sys.argv[1]
    nd = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    os.makedirs(od, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "curl/8.5.0"})
    try:
        b = urllib.request.urlopen(req, timeout=120).read()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"LỖI tải MPT: {e}")
    rows = [r for r in cells(zipfile.ZipFile(io.BytesIO(b))) if len(r) == 5 and r[0][:2] == "20"]
    days = sorted({r[0] for r in rows})[-nd:]
    fields = sorted({r[3] for r in rows if r[0] == days[-1]})
    keep = [f for f in KEEP if f in fields]
    p = os.path.join(od, "mpt.md")
    with open(p, "w") as f:
        f.write("# Xác suất lãi suất Fed – Atlanta Fed MPT (Tier A)\n\n")
        f.write(f"Nguồn: {PAGE} (file {URL}). Xác suất % cho **trung bình SOFR cả cửa sổ 3 tháng** "
                "so với biên mục tiêu hiện tại; không phải xác suất từng cuộc họp như CME FedWatch.\n\n")
        f.write("| Ngày dữ liệu | Cửa sổ bắt đầu | Biên hiện tại | " + " | ".join(keep) + " |\n")
        f.write("|---|---|---|" + "---|" * len(keep) + "\n")
        for d in days:
            win = {}
            for r in rows:
                if r[0] == d and r[3] in keep:
                    start = (date(1899, 12, 30) + timedelta(days=int(float(r[1])))).isoformat()
                    win.setdefault((start, r[2]), {})[r[3]] = r[4]
            for (start, tr), v in sorted(win.items())[:6]:
                f.write(f"| {d} | {start} | {tr} | " + " | ".join(v.get(k, "N/A") for k in keep) + " |\n")
        f.write(f"\nCác trường có sẵn ngày {days[-1]}: " + ", ".join(fields[:12]) + (" …" if len(fields) > 12 else "") + "\n")
    print(f"{len(days)} ngày ({days[0]} → {days[-1]}) → {p}")


if __name__ == "__main__":
    main()
