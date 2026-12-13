# Macro Monitor

Hệ thống agent (Claude Code) theo dõi và phân tích kinh tế vĩ mô **Việt Nam – Mỹ – quốc tế**. Hệ thống giải thích xu hướng, đánh giá triển vọng và đo tác động lan truyền tới Việt Nam và thị trường tài chính (tỷ giá, lãi suất, chứng khoán, ngành).

📘 **Tài liệu đầy đủ** (khái niệm, thành phần, script, thư viện prompt, lộ trình, xử lý sự cố): **[`docs/HUONG-DAN.md`](docs/HUONG-DAN.md)** · Quy trình chuẩn S1→S8, cổng G1→G4: **[`WORKFLOW.md`](WORKFLOW.md)**

## Kiến trúc
Một orchestrator chạy 5 skill workflow, 5 script lấy dữ liệu Tier A và 6 agent:

| Agent | Vai trò | Model |
|---|---|---|
| `vn-data-collector` | Kinh tế thực Việt Nam | Sonnet |
| `global-data-collector` | Mỹ & quốc tế; lịch kinh tế | Sonnet |
| `policy-tracker` | NHNN, Bộ Tài chính, Fed, ECB, BoJ, PBoC, OPEC+, ngân sách Mỹ | Sonnet |
| `market-monitor` | Giá thị trường ngoài phần script (DXY, FedWatch, dầu, vàng, chứng khoán Mỹ…) | Sonnet |
| `fact-checker` | Kiểm chứng độc lập, chấm ✅ theo 3 nhóm (cổng G2) | Sonnet |
| `macro-analyst` | Tương quan, lan truyền, kịch bản (cổng G3) | Opus |

Script (`scripts/`): `fetch_vn.py` (Vietcombank, CafeF, bản tin NHNN) · `fetch_ust.py` (Treasury) · `fetch_fred.sh` (FRED) · `backfill_history.py` · `export_dashboard.py`.

## Cách chạy
Mở repo bằng Claude Code (claude.ai/code, app desktop hoặc terminal), rồi gõ:

| Lệnh | Workflow | Lịch tự động (GMT+7) |
|---|---|---|
| `/flash <sự kiện>` | W1 – báo cáo nhanh, kèm cập nhật T+1 sáng hôm sau | Đặt lịch riêng cho từng sự kiện |
| `/week-ahead` | W2 – lịch tuần tới | Thứ Hai 07:21 |
| `/week-review` | W3 – tổng kết tuần | Thứ Bảy 14:08 |
| `/monthly-vn` | W4 – vĩ mô VN tháng | Ngày 6, 15:11 |
| `/outlook` | W5 – triển vọng quý | Đặt lịch riêng mỗi quý |

## Đầu ra
- **GitHub:** `reports/` (toàn văn) và `data/` (bộ nhớ).
- **Notion:** [Macro Monitor – Báo cáo vĩ mô](https://app.notion.com/p/430f1506799f818295cdc133593f7e14).
- **Dashboard:** [Macro Monitor Dashboard](https://claude.ai/artifact/RypDdDRp2FGVgY5NKVUTnh), gồm key points, chỉ số mới nhất và chuỗi theo tuần.
- **App Claude:** file báo cáo và thông báo đẩy sau mỗi lần chạy tự động.

## Cấu trúc thư mục
```
.claude/agents/     6 agent          .claude/skills/   5 workflow       .claude/settings.json  quyền
scripts/            5 script lấy dữ liệu và xuất dashboard
knowledge/          sources, indicators ("Tìm thêm"), collection-rules, transmission, report-template
data/               history.csv (~305 dòng ✅), policy_log.csv, watchlist.md, keypoints.csv
reports/            báo cáo cuối cùng (10 báo cáo đến 12/12/2026)
runs/               file trung gian (không đưa lên repo)
```

## Tiến độ (13/12/2026)
| Giai đoạn | Trạng thái |
|---|---|
| 1. Ổn định dữ liệu: ✅ số chính ≥ 80%, không ❌ sai năm, W1 ≤ 30 phút | W1 đạt (FOMC 97%, CPI 100%; 10–15 phút) · W5 86% · **W3 12/12: 72%, chưa đạt** · 0 số ❌ lọt vào báo cáo |
| 2. Vận hành định kỳ: 4 tuần đủ W2 + W3, `history.csv` ≥ 150 dòng | ✅ ~305 dòng · W3 đã có 4 tuần, W2 mới có 1 tuần (chờ 14/12) |
| 3. Tự động hóa | ✅ Lịch W2/W3/W4, quyền, tự commit, thông báo đẩy · đang đếm 4 tuần liên tục |
| 4. Mở rộng | ✅ Dashboard, Notion, W5 Q1/2027 · chấm dự báo quý ở W5 Q2/2027 |

## Việc tiếp theo
1. **Đưa W3 lên ≥ 80%:** lấy OMO theo phiên (bản tin tuần NHNN ra thứ Hai); tìm nguồn Tier A cho DXY đóng cửa, FedWatch có ngày, giá settle dầu.
2. **Chuẩn hóa tính toán bằng script:** % thay đổi từ mức giá; quy đổi giờ ET → GMT+7.
3. **Đặt lịch W1** cho các sự kiện lớn sắp tới (PPI Mỹ 15/12, BoJ 18/12, CPI Mỹ T12).

## Lưu ý
Repo công khai. Không commit khóa API, token hay dữ liệu nhạy cảm. `runs/` chứa bản nháp có lẫn số đã bị loại, nên để ngoài repo.
