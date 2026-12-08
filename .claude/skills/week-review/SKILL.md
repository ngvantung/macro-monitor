---
name: week-review
description: W3 – Tổng kết vĩ mô tuần: toàn bộ số liệu và động thái chính sách đã công bố trong tuần ở Mỹ, Việt Nam, Trung Quốc, Eurozone; diễn biến thị trường; tương quan, lan truyền tới Việt Nam và triển vọng ngắn hạn. Dùng khi người dùng gõ /week-review hoặc hỏi "tổng kết tuần".
---

# W3 – Week Review

Tuân theo `WORKFLOW.md`. Bạn là orchestrator.

1. **S1:** xác định tuần; đọc báo cáo W2 của tuần (để so kỳ vọng vs thực tế), các W1 trong tuần, `data/watchlist.md`. Tạo `01_scope.md` liệt kê sự kiện đã diễn ra.
1b. **S2.0:** `python3 -I scripts/fetch_vn.py runs/<run> <thứ Hai → thứ Sáu của kỳ>` + `scripts/fetch_fred.sh` → `vn_structured.md`, `02_raw_fred.md` (collector không tìm lại các số này).
2. **S2 song song (cả 4 collector):** `vn-data-collector`, `global-data-collector`, `policy-tracker`, `market-monitor` (cửa sổ: đóng cửa thứ Sáu tuần trước → đóng cửa thứ Sáu tuần này). Số liệu đã có trong W1 của tuần thì tái sử dụng, không tìm lại.
3. **S3:** `fact-checker`.
4. **S4:** `macro-analyst` – đầy đủ 11 mục; kịch bản cho 1–4 tuần tới.
5. **S5:** viết theo `knowledge/report-template.md` mục C (các phần 1–9).
6. **S6–S7:** lưu, cập nhật history/policy_log/watchlist; thêm mục "Bài học".
