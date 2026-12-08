---
name: monthly-vn
description: W4 – Báo cáo vĩ mô Việt Nam hằng tháng sau họp báo Cục Thống kê: 7 nhóm chỉ số (tăng trưởng, lạm phát, tín dụng, lãi suất, tỷ giá, thương mại, đầu tư), bảng công cụ điều hành NHNN, chính sách tài khóa, phối hợp chính sách, bối cảnh quốc tế và lan truyền. Dùng khi người dùng gõ /monthly-vn.
---

# W4 – Monthly VN

Tuân theo `WORKFLOW.md`. Bạn là orchestrator.

1. **S1:** xác định tháng; đọc báo cáo W4 tháng trước, `data/history.csv`, `data/policy_log.csv`, `data/watchlist.md`.
2. **S2.0 (orchestrator):** curl PDF gốc "Tình hình KT-XH tháng" từ www.nso.gov.vn (đường dẫn dạng `/wp-content/uploads/<YYYY>/<MM>/Thang-<M>.<YYYY>_VN-final*.pdf`, tìm qua WebSearch), chuyển bằng `pdftotext` (đọc infographic theo tọa độ `-bbox`), ghi Tier A vào `02_raw_fred.md`; chạy `python3 -I scripts/fetch_vn.py runs/<run> <ngày đầu tháng> <ngày cuối tháng>` cho tỷ giá VCB, VN-Index/khối ngoại và các bản tin tuần NHNN trong tháng. Ước CPI tháng kế tiếp **từ dưới lên** (tỷ trọng nhóm × giá xăng bình quân tháng, thuế/giá điều hành) – bài học CPI T11/2026.
3. **S2 song song:**
   - `vn-data-collector`: đủ 7 nhóm, cả số tháng và lũy kế, so cùng kỳ; mục tiêu năm.
   - `policy-tracker`: bảng công cụ NHNN (so tháng trước & 3 tháng trước); tài khóa (thu chi NSNN, giải ngân đầu tư công, thuế, TPCP).
   - `market-monitor`: tỷ giá, liên NH, TPCP, VN-Index, khối ngoại trong tháng.
   - `global-data-collector`: tóm tắt bối cảnh (Fed, CPI/NFP Mỹ, China PMI, Brent) của tháng.
4. **S3:** `fact-checker` – đặc biệt kiểm tra lũy kế vs riêng tháng.
5. **S4:** `macro-analyst` – nhấn mạnh: tiến độ so mục tiêu năm, NHNN ưu tiên mục tiêu nào, đánh đổi tỷ giá–lãi suất, phối hợp CSTT–CSTK, triển vọng quý.
6. **S5:** báo cáo theo mục C của template, thêm "Bảng điều khiển 7 nhóm chỉ số" (giá trị, so tháng trước, so cùng kỳ, so mục tiêu, tín hiệu ↑↓→).
7. **S6–S7:** lưu và cập nhật dữ liệu.
