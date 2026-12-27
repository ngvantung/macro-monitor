#!/usr/bin/env python3
"""Lấy dữ liệu thị trường Việt Nam có cấu trúc (bước S2.0) qua proxy của môi trường.

Nguồn:
  1. Vietcombank API tỷ giá theo ngày (Tier A):
     https://www.vietcombank.com.vn/api/exchangerates?date=YYYY-MM-DD
  2. CafeF API lịch sử VN-Index và giao dịch khối ngoại (Tier B, số liệu sàn):
     /du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx
     /du-lieu/Ajax/PageNew/DataHistory/GDKhoiNgoai.ashx
  3. Bản tin tuần NHNN (OMO, tín phiếu, liên NH, tỷ giá trung tâm) – bài trên trang tag
  4. Nguồn thứ hai: thoibaonganhang.vn/ngan-hang/thi-truong-tien-te (đối chiếu OMO tuần → đủ 2 nguồn cho ✅)
     CafeF "thi-truong-mo" và "ty-gia-trung-tam" (nguồn gốc: Thời báo Ngân hàng).
     Ngày đăng lấy từ MÃ BÀI CafeF (188YYMMDD...) → không bị bẫy năm.

Dùng:
  python3 -I scripts/fetch_vn.py <out_dir> <từ YYYY-MM-DD> <đến YYYY-MM-DD>
Ghi: <out_dir>/vn_structured.md (+ vn_*.json). Sàn trang NHNN (sbv.gov.vn) chặn truy cập tự động.
"""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import time

UA = "Mozilla/5.0"


def get(url, timeout=40):
    """curl qua proxy, thử lại 3 lần (lỗi mạng tạm thời)."""
    err = ""
    for attempt in range(3):
        r = subprocess.run(["curl", "-sS", "-L", "-m", "40", "-A", "Mozilla/5.0", url],
                           capture_output=True, timeout=60)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", errors="ignore")
        err = r.stderr.decode(errors="ignore").strip()[:200]
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(err)


def weekdays(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def vcb(start, end):
    rows = []
    for d in weekdays(start, end):
        try:
            j = json.loads(get(f"https://www.vietcombank.com.vn/api/exchangerates?date={d.isoformat()}"))
            usd = next((x for x in j.get("Data", []) if x.get("currencyCode") == "USD"), None)
            if usd:
                rows.append({"date": d.isoformat(), "updated": j.get("UpdatedDate"),
                             "cash": usd["cash"], "transfer": usd["transfer"], "sell": usd["sell"]})
        except Exception as e:  # noqa: BLE001
            rows.append({"date": d.isoformat(), "error": str(e)})
        time.sleep(1)
    return rows


def ddmmyyyy(s):
    return dt.datetime.strptime(s, "%d/%m/%Y").date()


def cafef_hist(start, end, size=60):
    base = "https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/"
    px = json.loads(get(f"{base}PriceHistory.ashx?Symbol=VNINDEX&StartDate=&EndDate=&PageIndex=1&PageSize={size}"))
    fx = json.loads(get(f"{base}GDKhoiNgoai.ashx?Symbol=VNINDEX&StartDate=&EndDate=&PageIndex=1&PageSize={size}"))
    flows = {r["Ngay"]: r for r in fx["Data"]["Data"]}
    rows = px["Data"]["Data"]  # mới nhất trước
    out = []
    for i, r in enumerate(rows):
        d = ddmmyyyy(r["Ngay"])
        if not (start <= d <= end):
            continue
        f = flows.get(r["Ngay"], {})
        # Kiểm tra nhất quán: thay đổi của phiên SAU = close(sau) − close(phiên này)
        check = ""
        if i > 0 and rows[i - 1].get("GiaThamChieu"):
            ref_next = rows[i - 1]["GiaThamChieu"]  # tham chiếu phiên sau = đóng cửa phiên này
            if abs(ref_next - r["GiaDongCua"]) > 0.05:
                check = f"LỆCH: phiên sau lấy tham chiếu {ref_next} ≠ đóng cửa {r['GiaDongCua']}"
        out.append({
            "check": check,
            "date": d.isoformat(),
            "close": r["GiaDongCua"],
            "change": r["ThayDoi"],
            "intraday": r.get("GiaThamChieu", 0) == 0,  # phiên chưa chốt
            "match_value_bn": r.get("GiaTriKhopLenh"),
            "foreign_net_bn": round(f["GTDGRong"] / 1e9, 1) if "GTDGRong" in f else None,
        })
    return out


ID_RE = re.compile(r'href="(/[a-z0-9\-]+-188(\d{2})(\d{2})(\d{2})\d+\.chn)"')


def cafef_tag_articles(tag, start, end, keep=6):
    page = get(f"https://cafef.vn/{tag}.html")
    seen, arts = set(), []
    for href, yy, mm, dd in ID_RE.findall(page):
        if href in seen:
            continue
        seen.add(href)
        try:
            d = dt.date(2000 + int(yy), int(mm), int(dd))
        except ValueError:
            continue
        if start <= d <= end:
            arts.append((d, "https://cafef.vn" + href))
    arts.sort(reverse=True)
    out = []
    for d, url in arts[:keep]:
        t = get(url)
        title = re.search(r"<title>(.*?)</title>", t, re.S)
        body = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
        paras = []
        for p in re.findall(r"<p[^>]*>(.*?)</p>", body, re.S):
            p = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
            if len(p) > 60 and re.search(r"\d", p) and "Giấy phép" not in p and "Copy link" not in p:
                paras.append(p)
        out.append({"date": d.isoformat(), "url": url,
                    "title": html.unescape(title.group(1).strip()) if title else "",
                    "paragraphs": paras[:12]})
    return out


TBNH_KEY = re.compile(r"ty-gia-trung-tam|thi-truong-mo|omo|bom-rong|hut-rong|tin-phieu|lien-ngan-hang|ty-gia-ha-nhiet|ty-gia-tang|ty-gia-giam|thi-truong-tien-te-tuan")
TBNH_PARA = re.compile(r"niêm yết|thị trường mở|OMO|tín phiếu|bơm ròng|hút ròng|qua đêm|tỷ giá trung tâm|hoán đổi")


def tbnh_articles(start, end, keep=14):
    """Nguồn thứ hai cho OMO/liên NH/tỷ giá TT: chuyên mục Thị trường tiền tệ của Thời báo Ngân hàng."""
    page = get("https://thoibaonganhang.vn/ngan-hang/thi-truong-tien-te")
    links = sorted({u for u in re.findall(r'href="(https://thoibaonganhang\.vn/[a-z0-9-]+-\d{5,}\.html)"', page) if TBNH_KEY.search(u)},
                   key=lambda u: -int(re.search(r"-(\d+)\.html$", u).group(1)))
    out = []
    for url in links[:keep * 2]:
        t = get(url)
        m = re.search(r'article:published_time" content="(\d{4}-\d{2}-\d{2})', t)
        if not m:
            continue
        d = dt.date.fromisoformat(m.group(1))
        if not (start <= d <= end):
            continue
        title = re.search(r"<title>(.*?)</title>", t, re.S)
        body = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
        paras = []
        for p in re.findall(r"<(?:p|h2)[^>]*>(.*?)</(?:p|h2)>", body, re.S):
            p = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
            if 40 < len(p) < 800 and re.search(r"\d", p) and TBNH_PARA.search(p):
                paras.append(p)
        desc = re.search(r'<meta name="description" content="([^"]+)', t)
        if desc:
            dtext = html.unescape(desc.group(1)).strip()
            if dtext.rstrip(".") not in " ".join(paras):
                paras.insert(0, dtext)
        rate = re.search(r"tỷ giá trung tâm (?:ở mức|là|được NHNN công bố ở mức) (\d{2}\.\d{3})", " ".join(paras))
        out.append({"date": d.isoformat(), "url": url, "central_rate": rate.group(1) if rate else "",
                     "title": html.unescape(title.group(1).strip()) if title else "", "paragraphs": paras[:8]})
        if len(out) >= keep:
            break
    return sorted(out, key=lambda a: a["date"], reverse=True)


def main():
    out_dir, a, b = sys.argv[1], dt.date.fromisoformat(sys.argv[2]), dt.date.fromisoformat(sys.argv[3])
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for name, fn in [("vcb", lambda: vcb(a, b)), ("vnindex", lambda: cafef_hist(a, b)),
                     ("omo", lambda: cafef_tag_articles("thi-truong-mo", a, b + dt.timedelta(days=4))),
                     ("ty_gia_tt", lambda: cafef_tag_articles("ty-gia-trung-tam", a, b + dt.timedelta(days=4))),
                     ("tbnh", lambda: tbnh_articles(a, b + dt.timedelta(days=4)))]:
        try:
            res[name] = fn()
        except Exception as e:  # noqa: BLE001
            res[name] = {"error": str(e)}
        with open(os.path.join(out_dir, f"vn_{name}.json"), "w", encoding="utf-8") as f:
            json.dump(res[name], f, ensure_ascii=False, indent=1)

    L = [f"# Dữ liệu Việt Nam có cấu trúc – {a} → {b} (scripts/fetch_vn.py, lấy {dt.datetime.now():%Y-%m-%d %H:%M})", ""]
    L += ["## Vietcombank – USD (Tier A, API vietcombank.com.vn)", "| Ngày | Mua TM | Mua CK | Bán | Cập nhật |", "|---|---|---|---|---|"]
    for r in res["vcb"] if isinstance(res["vcb"], list) else []:
        L.append(f"| {r['date']} | {r.get('cash','')} | {r.get('transfer','')} | {r.get('sell', r.get('error',''))} | {r.get('updated','')} |")
    L += ["", "## VN-Index & khối ngoại (Tier B, API CafeF)", "| Ngày | Đóng cửa | Thay đổi | GT khớp lệnh (tỷ) | Khối ngoại ròng (tỷ) | Ghi chú |", "|---|---|---|---|---|---|"]
    for r in res["vnindex"] if isinstance(res["vnindex"], list) else []:
        note = "TRONG PHIÊN – chưa chốt" if r["intraday"] else ""
        if r.get("check"):
            note = (note + " · " if note else "") + "⚠️ " + r["check"]
        L.append(f"| {r['date']} | {r['close']} | {r['change']} | {r['match_value_bn']} | {r['foreign_net_bn']} | {note} |")
    for key, head in [("omo", "Bản tin thị trường mở / liên NH (CafeF, nguồn Thời báo Ngân hàng)"),
                      ("ty_gia_tt", "Tỷ giá trung tâm (CafeF)"),
                      ("tbnh", "Nguồn thứ hai: Thời báo Ngân hàng – Thị trường tiền tệ (OMO tuần, liên NH, tỷ giá TT)")]:
        L += ["", f"## {head} – ngày theo mã bài", ""]
        if isinstance(res[key], dict):
            L.append(f"Lỗi: {res[key]['error']}")
            continue
        if not res[key]:
            L.append("Không có bài trong kỳ.")
        for art in res[key]:
            L += [f"### {art['date']} – {art['title']}", art["url"], ""]
            L += [f"- {p}" for p in art["paragraphs"]] + [""]
    tb = res.get("tbnh") if isinstance(res.get("tbnh"), list) else []
    rows = [a for a in tb if a.get("central_rate") and a["title"].lower().startswith("sáng")]
    if rows:
        L += ["", "## Tỷ giá trung tâm từng ngày – nguồn thứ hai (Thời báo Ngân hàng, đối chiếu với CafeF)",
              "| Ngày | Tỷ giá TT | URL |", "|---|---|---|"]
        L += [f"| {a['date']} | {a['central_rate']} | {a['url']} |" for a in sorted(rows, key=lambda a: a["date"])]
    with open(os.path.join(out_dir, "vn_structured.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
