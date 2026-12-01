#!/usr/bin/env bash
# Lấy chuỗi FRED (nguồn Tier A, có cấu trúc) qua proxy của môi trường.
# Dùng: scripts/fetch_fred.sh <out_dir> <start YYYY-MM-DD> <end YYYY-MM-DD> SERIES1 [SERIES2 ...]
# Ghi mỗi chuỗi vào <out_dir>/fred_<SERIES>.csv và in 12 dòng cuối.
set -euo pipefail
out="$1"; start="$2"; end="$3"; shift 3
mkdir -p "$out"
for s in "$@"; do
  f="$out/fred_${s}.csv"
  if curl -sS -m 40 -o "$f" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=${s}&cosd=${start}&coed=${end}"; then
    echo "== $s"; tail -n 12 "$f"
  else
    echo "== $s: FAILED"
  fi
done
