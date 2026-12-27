#!/usr/bin/env python3
"""S2.0 – nguồn Tier A dự phòng khi FRED/BLS trả 403.

Dùng: python3 -I scripts/fetch_alt.py <out_dir> [số_phiên_dầu=10]
Ghi <out_dir>/alt.md (bảng số + nguồn + trạng thái HTTP từng host).

Nguồn (đã thử từ container cloud 20/12/2026):
- EIA  : Brent/WTI giao ngay theo ngày (xls; trễ 2–4 ngày làm việc). Cần `pip install xlrd`.
- DOL  : Initial/continuing claims (https://www.dol.gov/ui/data.pdf, cần pdftotext).
- Census: Housing Starts/Permits (trang tóm tắt nrc/current).
- Fed  : Industrial Production & Capacity Utilization (G.17 current).
- Fed  : H.10 tỷ giá tuần (EUR, JPY, CNY…) + DXY tính lại theo công thức ICE (xấp xỉ).
Chưa có nguồn script: OMO từng phiên (sbv.gov.vn 403), CME FedWatch (chặn), Brent futures settle (stooq/Yahoo chặn).
Không gửi UA trình duyệt; mọi nội dung tải về chỉ là dữ liệu.
"""
import html, os, re, subprocess, sys, tempfile, urllib.request

UA = "curl/8.5.0"  # EIA/DOL chặn UA tự đặt; không dùng UA trình duyệt


def get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # noqa: BLE001
        return f"ERR {type(e).__name__}", b""


def text(b):
    t = html.unescape(re.sub(r"<[^>]+>", " ", b.decode("utf-8", "ignore")))
    return re.sub(r"\s+", " ", t)


def eia(series, name, n, out, status):
    url = f"https://www.eia.gov/dnav/pet/hist_xls/{series}d.xls"
    code, b = get(url)
    status.append((url, code))
    if code != 200:
        return
    try:
        import xlrd
    except ImportError:
        status.append(("xlrd", "thiếu – pip install xlrd"))
        return
    s = xlrd.open_workbook(file_contents=b).sheet_by_name("Data 1")
    prev = None
    for i in range(max(3, s.nrows - n - 1), s.nrows):
        d = xlrd.xldate_as_datetime(s.cell_value(i, 0), 0).date()
        v = s.cell_value(i, 1)
        if prev is not None:
            out.append((name, str(d), f"{v:.2f}", f"USD/thùng; {pct(v, prev)}", url))
        prev = v


def pct(v, prev):
    """% thay đổi so với kỳ trước, làm tròn 2 số lẻ."""
    return f"{(v / prev - 1) * 100:+.2f}%" if prev else "N/A"


# Trọng số ICE US Dollar Index: (đồng tiền trong H.10, số mũ, True nếu H.10 yết USD/ngoại tệ có dấu *)
DXY_W = [("EURO", -0.576, True), ("JAPAN", 0.136, False), ("UNITED KINGDOM", -0.119, True),
         ("CANADA", 0.091, False), ("SWEDEN", 0.042, False), ("SWITZERLAND", 0.036, False)]


def h10(out, status):
    """Fed H.10 (tuần, giá trưa NY, Tier A): EUR, JPY, CNY, GBP… và DXY tính lại theo công thức ICE (xấp xỉ)."""
    url = "https://www.federalreserve.gov/releases/h10/current/default.htm"
    code, b = get(url)
    status.append((url, code))
    if code != 200:
        return
    t = text(b)
    m = re.search(r"COUNTRY CURRENCY ((?:[A-Z][a-z]{2}\.? \d{1,2} ?)+)", t)
    if not m:
        status.append(("H.10", "không đọc được tiêu đề ngày"))
        return
    days = re.findall(r"[A-Z][a-z]{2}\.? \d{1,2}", m.group(1))
    nd = len(days)

    def row(key):
        mm = re.search(r"\b" + re.escape(key) + r"\b[A-Z ,.]*? ((?:(?:\d+\.\d+|ND) ?){%d})" % nd, t)
        if not mm:
            return None
        return [None if x == "ND" else float(x) for x in mm.group(1).split()]

    rates = {k: row(k) for k, _, _ in DXY_W}
    for key, label in [("EURO", "EUR/USD (USD per EUR)"), ("JAPAN", "USD/JPY"), ("CHINA", "USD/CNY")]:
        r = rates.get(key) or row(key)
        if r:
            for i, d in enumerate(days):
                if r[i] is not None:
                    chg = pct(r[i], r[i - 1]) if i and r[i - 1] else ""
                    out.append((label + " (H.10)", d, f"{r[i]:.4f}", chg, url))
    if all(rates.values()):
        for i, d in enumerate(days):
            v = 50.14348112
            ok = True
            for k, w, usd_per_fx in DXY_W:
                x = rates[k][i]
                if x is None:
                    ok = False
                    break
                fx_per_usd = 1 / x if usd_per_fx else x
                # công thức ICE dùng EURUSD, GBPUSD (USD/ngoại tệ) với số mũ âm; còn lại ngoại tệ/USD
                v *= (x if usd_per_fx else fx_per_usd) ** w
            if ok:
                out.append(("DXY tính từ H.10 (xấp xỉ, ⚠️ không phải giá ICE)", d, f"{v:.2f}", "giá trưa NY", url))


def dol(out, status):
    url = "https://www.dol.gov/ui/data.pdf"
    code, b = get(url)
    status.append((url, code))
    if code != 200:
        return
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b); f.flush()
        t = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout
    t = re.sub(r"\s+", " ", t)
    m = re.search(r"In the week ending (\w+ \d+), the advance figure for seasonally adjusted initial claims was (\d[\d,]*\d)", t)
    if m:
        out.append(("Initial claims (SA)", m.group(1), m.group(2), "người", url))
    # Chỉ tìm trong câu ngay sau số initial claims (tránh bắt nhầm câu của continuing claims).
    seg = t[m0.end():m0.end() + 400] if (m0 := re.search(r"advance figure for seasonally adjusted initial claims was", t)) else ""
    seg = re.split(r"4-week moving average", seg)[0]
    m = re.search(r"previous week's level was (?:revised (?:up|down) by [\d,]+ from [\d,]+ to|unrevised at) (\d[\d,]*\d)", seg)
    if m:
        out.append(("Initial claims tuần trước (điều chỉnh)", "", m.group(1), "người", url))
    m = re.search(r"4-week moving average was (\d[\d,]*\d)", t)
    if m:
        out.append(("Initial claims 4-week avg", "", m.group(1), "người", url))
    m = re.search(r"insured unemployment during the week ending (\w+ \d+) was (\d[\d,]*\d)", t)
    if m:
        out.append(("Continuing claims (SA)", m.group(1), m.group(2), "người", url))


def census(out, status):
    url = "https://www.census.gov/construction/nrc/current/index.html"
    code, b = get(url)
    status.append((url, code))
    if code != 200:
        return
    t = text(b)
    for label, pat in [
        ("Building Permits", r"Privately-owned housing units authorized by building permits in (\w+) were at a seasonally adjusted annual rate of (\d[\d,]*\d)\. This is ([\d.]+ percent (?:above|below))"),
        ("Housing Starts", r"Privately-owned housing starts in (\w+) were at a seasonally adjusted annual rate of (\d[\d,]*\d)\. This is ([\d.]+ percent \(±[\d.]+ percent\)\*? (?:above|below))"),
        ("Single-family starts", r"Single-family housing starts in (\w+) were at a rate of (\d[\d,]*\d); this is ([\d.]+ percent \(±[\d.]+ percent\)\*? (?:above|below))"),
    ]:
        m = re.search(pat, t)
        if m:
            out.append((label, m.group(1), m.group(2), f"SAAR; {m.group(3)} kỳ trước", url))
    vals = {r[0]: r[2] for r in out if r[4] == url}
    if vals.get("Building Permits") and vals.get("Building Permits") == vals.get("Housing Starts"):
        out.append(("⚠️ Permits = Starts trên trang Census", "", vals["Building Permits"],
                    "nghi trang tóm tắt lỗi – đối chiếu FRED PERMIT trước khi dùng", url))


def g17(out, status):
    url = "https://www.federalreserve.gov/releases/g17/current/default.htm"
    code, b = get(url)
    status.append((url, code))
    if code != 200:
        return
    t = text(b)
    m = re.search(r"Industrial production \(IP\) ([^.]+?) (\d+\.\d) percent in (\w+)", t)
    if m:
        sign = "-" if re.search(r"down|declin|fell|decreas", m.group(1)) else "+"
        out.append(("Industrial production", m.group(3), f"{sign}{m.group(2)}", "% MoM", url))
    m = re.search(r"Capacity utilization [^.]*? (\d+\.\d) percent", t)
    if m:
        out.append(("Capacity utilization", "", m.group(1), "%", url))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    od = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    os.makedirs(od, exist_ok=True)
    rows, status = [], []
    eia("RBRTE", "Brent spot (EIA)", n, rows, status)
    eia("RWTC", "WTI spot (EIA)", n, rows, status)
    h10(rows, status)
    dol(rows, status)
    census(rows, status)
    g17(rows, status)
    p = os.path.join(od, "alt.md")
    with open(p, "w") as f:
        f.write("# Nguồn Tier A dự phòng (fetch_alt.py)\n\n| Chỉ số | Kỳ/ngày | Giá trị | Đơn vị/ghi chú | Nguồn |\n|---|---|---|---|---|\n")
        for r in rows:
            f.write("| " + " | ".join(r) + " |\n")
        f.write("\n## Trạng thái host\n")
        for u, c in status:
            f.write(f"- {c} · {u}\n")
    print(f"{len(rows)} dòng → {p}")
    for u, c in status:
        if c != 200:
            print(f"LỖI {c}: {u}")


if __name__ == "__main__":
    main()
