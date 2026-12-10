---
name: flash
description: W1 – Báo cáo nhanh sau một sự kiện kinh tế quan trọng (CPI/PCE/NFP/GDP/FOMC Mỹ, CPI/GDP VN, NHNN điều chỉnh công cụ, PMI, OPEC+...). Dùng khi người dùng gõ /flash <sự kiện> hoặc hỏi về một kỳ công bố số liệu cụ thể.
---

# W1 – Flash

Tuân theo `WORKFLOW.md` (S1→S7, G1→G4). Bạn là orchestrator.

## S1 Scope
- Xác định: sự kiện, quốc gia, kỳ số liệu, ngày giờ công bố (GMT+7), ngày hôm nay.
- Đọc `data/watchlist.md`, báo cáo W1 gần nhất cùng sự kiện trong `reports/`, mục "Tìm thêm" của chỉ số trong `knowledge/indicators.md`.
- Tạo `runs/<YYYY-MM-DD>_W1_<slug>/01_scope.md`.

## S2.0 Structured fetch (orchestrator)
- `python3 -I scripts/fetch_vn.py runs/<run> <ngày trước sự kiện> <hôm nay>` `python3 -I scripts/fetch_ust.py runs/<run>/ust <ngày trước sự kiện> <hôm nay>` (lợi suất UST Tier A) và `scripts/fetch_fred.sh` cho chuỗi liên quan. Số chính lấy từ ≥ 2 nguồn có ghi năm hiện tại (mẹo: đưa số kỳ trước của năm nay vào truy vấn).
- Nếu chạy giữa phiên VN, ghi rõ phản ứng thị trường VN là "trong phiên"; muốn có số chốt thì chạy sau 16:00.

## S2 Collect – gọi SONG SONG trong một lượt
- Collector chính theo sự kiện: `global-data-collector` (Mỹ/QT) **hoặc** `vn-data-collector` (VN) – số liệu chính + các mục "Tìm thêm".
- `market-monitor` – phản ứng thị trường trước/sau sự kiện.
- `policy-tracker` – chỉ khi sự kiện là quyết định chính sách hoặc cần bối cảnh Fed/NHNN.

## S3 Verify
`fact-checker`. Nếu G2 không đạt: gửi lại collector đúng các mục cần tìm (tối đa 1 vòng), rồi kiểm chứng lại phần đó.

## S4 Analyze
`macro-analyst`, chế độ ngắn: mục 1, 2, 4, 5, 6, 7, 9, 10 của khung phân tích.

## S5 Write
Theo `knowledge/report-template.md` mục A. Tối đa ~1 trang. Ghi vào `runs/.../report.md`.

## S6–S7 Archive
- Thêm dòng ✅ vào `data/history.csv`; thay đổi chính sách vào `data/policy_log.csv`.
- Copy báo cáo sang `reports/<YYYY-MM-DD>_W1_<slug>.md`.
- Cập nhật `data/watchlist.md`.
- Dòng độ tin cậy ở đầu báo cáo: `✅ số chính x/y · thị trường T+0 a/b · tổng m/n`.
- **Đặt lịch T+1** bằng `send_later` (khoảng 07:05 GMT+7 sáng hôm sau, `initiation: own_followup`): "W1 T+1 cho reports/<file>: chạy fetch_ust/fetch_fred/fetch_vn, điền phần phản ứng thị trường, thêm mục Cập nhật T+1, chấm lại ✅, cập nhật Notion, commit + push" (WORKFLOW S8).
- Trả lời người dùng: kết luận 1 câu + 5 ý chính + đường dẫn báo cáo.
