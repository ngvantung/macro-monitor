#!/usr/bin/env python3
"""Tiện ích tính toán cho báo cáo – thay cho tính tay.

  python3 -I scripts/calc.py tz 2026-12-23 08:30 [ET|CET|JST|UK]   → giờ GMT+7 (tự xử lý giờ mùa hè)
  python3 -I scripts/calc.py pct 26250 26180                         → % thay đổi (mới so với cũ)
  python3 -I scripts/calc.py bp 4.81 4.74                            → chênh lệch điểm cơ bản
  python3 -I scripts/calc.py series 1662.02 1659.18 1643.33          → % từng phiên và cả kỳ
"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

ZONES = {"ET": "America/New_York", "CET": "Europe/Berlin", "JST": "Asia/Tokyo",
         "UK": "Europe/London", "CN": "Asia/Shanghai"}
VN = ZoneInfo("Asia/Ho_Chi_Minh")
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]


def num(x):
    return float(x.replace(",", ""))


def tz(d, t, zone="ET"):
    src = datetime.fromisoformat(f"{d}T{t}").replace(tzinfo=ZoneInfo(ZONES.get(zone, zone)))
    v = src.astimezone(VN)
    return f"{d} {t} {zone} → {THU[v.weekday()]} {v:%d/%m/%Y %H:%M} GMT+7"


def pct(new, old):
    return f"{(new / old - 1) * 100:+.2f}%"


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "tz":
        print(tz(a[1], a[2], a[3] if len(a) > 3 else "ET"))
    elif cmd == "pct":
        print(pct(num(a[1]), num(a[2])))
    elif cmd == "bp":
        print(f"{(num(a[1]) - num(a[2])) * 100:+.0f} bp")
    elif cmd == "series":
        v = [num(x) for x in a[1:]]
        for i in range(1, len(v)):
            print(f"{v[i - 1]:g} → {v[i]:g}: {pct(v[i], v[i - 1])}")
        print(f"Cả kỳ: {pct(v[-1], v[0])}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
