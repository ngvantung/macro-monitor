# Chuẩn Workflow – Theo dõi & Phân tích Kinh tế Vĩ mô

Phiên bản 2.0 · Cập nhật 13/12/2026 · Áp dụng cho: Việt Nam, Mỹ, quốc tế (TQ, Eurozone, Nhật, OPEC+, IMF). Hướng dẫn sử dụng: `docs/HUONG-DAN.md`

## 1. Mục tiêu đầu ra
1. **Theo dõi:** cập nhật số liệu và động thái chính sách đúng, đủ, kịp thời, có nguồn.
2. **Giải thích xu hướng:** vì sao số liệu như vậy, liên kết giữa các chỉ số.
3. **Đánh giá triển vọng:** kịch bản cơ sở / tích cực / tiêu cực, có điều kiện kích hoạt.
4. **Đo tác động lan truyền** tới Việt Nam và thị trường tài chính (tỷ giá, lãi suất, chứng khoán, ngành).

## 2. Kiến trúc: 1 điều phối + 6 agent chuyên trách

```
                         ┌──────────────────────┐
     Lịch / Sự kiện ───▶ │  ORCHESTRATOR (skill) │  ← phiên Claude chính, chạy workflow W1–W5
                         └──────────┬───────────┘
          ┌───────────────┬─────────┼──────────────┬────────────────┐   (chạy SONG SONG)
          ▼               ▼         ▼              ▼                │
   vn-data-collector  global-data-  policy-tracker  market-monitor  │
   (7 nhóm chỉ số VN) collector     (NHNN, BTC, Fed, (UST, DXY, VND, │
                      (Mỹ + QT)     ECB, PBoC, OPEC) liên NH, VNI…)  │
          └───────────────┴─────────┬──────────────┘                │
                                    ▼                               │
                              fact-checker   ── Gate G2: kiểm chứng │
                                    ▼                               │
                              macro-analyst  ── Gate G3: tương quan, lan truyền, kịch bản
                                    ▼
                         ORCHESTRATOR viết báo cáo ── Gate G4 → reports/ + data/history.csv
```

**Vì sao thiết kế như vậy**
- *Thu thập tách theo vùng/chủ đề*: mỗi agent có context riêng, chạy song song → nhanh, không lẫn số liệu.
- *Kiểm chứng tách riêng*: agent kiểm chứng không phải là agent đã thu thập → khách quan, bắt lỗi "bịa số".
- *Phân tích tập trung 1 agent*: tương quan cần nhìn toàn bộ bức tranh cùng lúc, không nên chia nhỏ.
- *Workflow cố định, agent linh hoạt bên trong*: quy trình, đầu vào/đầu ra, cổng chất lượng là cố định; cách tìm kiếm trong mỗi bước để agent tự quyết.

| Agent | Phạm vi | Model khuyến nghị | Đầu ra |
|---|---|---|---|
| `vn-data-collector` | GDP, CPI, IIP, bán lẻ, PMI VN, tín dụng, M2, XNK, FDI | sonnet | `02_raw_vn.md` |
| `global-data-collector` | Lạm phát, việc làm, tăng trưởng, nhà ở Mỹ; PMI TQ/EU, Ifo, EIA, IMF | sonnet | `02_raw_global.md` |
| `policy-tracker` | Công cụ CSTT NHNN, CSTK (NSNN, đầu tư công, thuế, TPCP), FOMC/dot plot/phát biểu Fed, ECB, PBoC, OPEC+ | sonnet | `02_raw_policy.md` |
| `market-monitor` | UST 2Y/10Y, DXY (bối cảnh), FedWatch (bối cảnh; số chính lấy `fetch_mpt.py`), vàng, dầu, USD/VND, liên NH, TPCP VN, VN-Index, khối ngoại | sonnet | `02_raw_market.md` |
| `fact-checker` | Kiểm chứng mọi con số trong 02_raw_* | sonnet | `03_verification.md` |
| `macro-analyst` | Xu hướng, tương quan, lan truyền, kịch bản, hàm ý ngành | opus | `04_analysis.md` |

## 3. Năm workflow chuẩn

| Mã | Tên | Kích hoạt | Agent dùng | Lệnh | Thời hạn |
|---|---|---|---|---|---|
| **W1** | Flash – báo cáo nhanh theo sự kiện | Sau công bố chỉ số quan trọng (CPI, NFP, PCE, GDP, FOMC, CPI VN, NHNN điều chỉnh) | 1–2 collector liên quan + market-monitor + fact-checker + analyst (chế độ ngắn) | `/flash <sự kiện>` | ≤ 2 giờ sau công bố |
| **W2** | Week Ahead – lịch tuần tới | Thứ Hai 07:21 (GMT+7, lịch tự động) | global + vn collector (chế độ lịch), policy-tracker, analyst | `/week-ahead` | Trước phiên thứ Hai |
| **W3** | Week Review – tổng kết tuần | Thứ Bảy 14:08 (lịch tự động) | cả 6 agent | `/week-review` | Cuối tuần |
| **W4** | Monthly VN – vĩ mô VN tháng | Ngày 6, 15:11 (lịch tự động; tự dừng nếu Cục Thống kê chưa công bố) | vn-collector, policy-tracker, market-monitor, global (tóm tắt), fact-checker, analyst | `/monthly-vn` | ≤ 2 ngày sau công bố |
| **W5** | Outlook – triển vọng quý | Đầu quý / sau GDP quý VN, sau FOMC có SEP | cả 6 agent, chế độ sâu | `/outlook` | 1 lần/quý |

## 4. Các bước chuẩn của mọi workflow (S1 → S8)

| Bước | Ai làm | Việc | File đầu ra | Cổng |
|---|---|---|---|---|
| S1 Scope | Orchestrator | Xác định sự kiện, kỳ, phạm vi, danh sách "Tìm thêm" (knowledge/indicators.md); đọc báo cáo kỳ trước + data/history.csv; **gán ưu tiên P1/P2/P3 theo agent chủ sở hữu**; ghi mốc tham chiếu (tỷ giá, VN-Index, 10Y tuần trước) để kiểm tra biên hợp lý | `01_scope.md` | G1 |
| S2.0 Structured fetch | Orchestrator | Chạy `python3 -I scripts/fetch_vn.py <run> <từ> <đến>` (Vietcombank API, VN-Index & khối ngoại CafeF API, bản tin tuần NHNN về OMO/tín phiếu/liên NH/tỷ giá trung tâm qua CafeF, và nguồn thứ hai Thời báo Ngân hàng cho OMO tuần và tỷ giá TT từng ngày) → `vn_structured.md`; chạy `python3 -I scripts/fetch_ust.py <run>/ust <từ> <đến>` (lợi suất UST Tier A từ Bộ Tài chính Mỹ, sớm hơn FRED 1 ngày); chạy `python3 -I scripts/fetch_alt.py <run>/alt` (Tier A dự phòng khi FRED/BLS 403: Brent/WTI EIA, claims DOL, starts/permits Census (dòng ⚠️ permits = starts → dùng FRED PERMIT), IP/CU Fed G.17, tỷ giá + DXY tính lại Fed H.10; cần `pip install xlrd`). Chạy `python3 -I scripts/fetch_mpt.py <run>/mpt` (xác suất Fed tăng/giảm từ Atlanta Fed MPT, thay CME FedWatch bị chặn). Mọi % thay đổi, chênh lệch bp và đổi giờ ET→GMT+7 dùng `python3 -I scripts/calc.py` thay vì tính tay; chạy `scripts/fetch_fred.sh <out> <từ> <đến> SERIES...` (UST, USD, dầu, S&P 500, claims, Retail Sales, PCE, CPI, IP, nhà ở, GDP) và `curl` bài gốc từ host đã cho phép; ghi `02_raw_fred.md` (Tier A). **Bắt buộc curl bài gốc cho các số P1 Việt Nam** (tỷ giá TT/VCB, VN-Index, khối ngoại) để collector không phải đoán năm | `02_raw_fred.md` | |
| S2 Collect | 4 collector song song | Tìm số liệu theo **Data Card** (mục 5) | `02_raw_*.md` | |
| S2.5 Cross-check | Orchestrator | Đọc nhanh 4 file, ghi các số mâu thuẫn giữa file vào mục "Cần kiểm" của `01_scope.md` | | |
| S3 Verify | fact-checker | Đối chiếu nguồn A hoặc ≥ 2 nguồn; gắn nhãn ✅ / ⚠️ / ❌ | `03_verification.md` | G2 |
| S4 Analyze | macro-analyst | Xu hướng → tương quan → lan truyền → kịch bản → hàm ý | `04_analysis.md` | G3 |
| S5 Write | Orchestrator | Viết theo knowledge/report-template.md | `report.md` | G4 |
| S6 Archive | Orchestrator | Ghi số liệu ✅ vào data/history.csv, thay đổi chính sách vào data/policy_log.csv; báo cáo lưu ở reports/ | | |
| S7 Follow-up | Orchestrator | Cập nhật data/watchlist.md; thêm data/keypoints.csv, chạy `export_dashboard.py` và cập nhật dashboard (quy tắc 10); tạo trang Notion (quy tắc 11); commit + push không kèm `runs/`; gửi file báo cáo; **thông báo đẩy** (quy tắc 9); W1: đặt lịch T+1 | | |
| S8 T+1 (chỉ W1) | Orchestrator | Sáng hôm sau ~07:05 GMT+7 (lịch `send_later` tạo ở S7): chạy lại `fetch_ust.py`, `fetch_alt.py`, `fetch_fred.sh`, `fetch_vn.py`; điền các ô N/A/⚠️ của phần phản ứng thị trường bằng số Tier A; thêm mục "Cập nhật T+1" vào báo cáo; chấm lại tỉ lệ ✅; cập nhật `Tỉ lệ số xác nhận` trên Notion; commit + push | Báo cáo đã cập nhật | |

Thư mục mỗi lần chạy: `runs/YYYY-MM-DD_W#_<slug>/`

## 5. Data Card – định dạng chuẩn cho mọi số liệu
Định nghĩa đầy đủ và quy tắc kiểm tra năm/thứ/biên hợp lý: `knowledge/collection-rules.md`.

```
| Quốc gia | Chỉ số | Kỳ | Loại kỳ | Phạm vi | Đơn vị | Actual | Consensus | Previous | Revised prev. | Surprise | Nguồn 1 | Nguồn 2 | Số nguồn khớp | Tier | Ngày công bố |
```
- **Đơn vị** bắt buộc ghi: %YoY, %MoM, %QoQ SAAR, nghìn việc làm, tỷ USD, điểm…
- **Surprise** = Actual − Consensus; ghi kèm "cao hơn / đúng / thấp hơn dự báo".
- Thiếu trường nào ghi `N/A` + lý do. **Tuyệt đối không ước đoán.**
- Động thái chính sách ghi theo bảng: `Công cụ | Mức hiện tại | Mức kỳ trước | Thay đổi | Ngày | Nguồn`.

## 6. Cổng chất lượng (Quality Gates)

| Cổng | Tiêu chí đạt | Nếu không đạt |
|---|---|---|
| **G1 Scope** | Có kỳ số liệu, danh sách chỉ số chính + liên quan, ngày hôm nay | Hỏi lại người dùng hoặc tra lịch kinh tế |
| **G2 Verify** | *G2-chặn:* không còn ❌ trong số chính. *G2-cảnh báo:* số chính ⚠️ được dùng nhưng gắn ⚠️; báo cáo ghi tỉ lệ ✅ theo 3 nhóm (số chính / thị trường T+0 / tổng); tiêu chí giai đoạn 1 tính trên **số chính**. Từ 22/12/2026: xác suất Fed = Atlanta Fed MPT; dầu = giá giao ngay EIA; USD = EUR/JPY/CNY Fed H.10; OMO = tổng tuần (bản tin chưa ra → N/A, không tính mẫu số). FedWatch, futures dầu, DXY, OMO từng phiên → bối cảnh | Gửi lại collector tìm bổ sung 1 lần; vẫn không được → chuyển vào "Chưa xác minh được" |
| **G3 Analysis** | Mỗi chuỗi lan truyền có: cơ chế, bằng chứng số liệu, mức độ, độ trễ; có ít nhất 1 quan điểm ngược (bear case); phân biệt sự kiện/nhận định | Analyst bổ sung |
| **G4 Report** | Đúng template; kết luận 1 câu ở đầu; có nguồn & mục chưa xác minh; giờ GMT+7 | Orchestrator sửa |

## 7. Lưu trữ & bộ nhớ dài hạn
- `data/history.csv` – lịch sử số liệu đã kiểm chứng (dùng cho xu hướng, so sánh kỳ trước).
- `data/policy_log.csv` – nhật ký thay đổi công cụ chính sách NHNN/Fed/BTC.
- `data/watchlist.md` – các sự kiện/giả thuyết cần theo dõi; đầu mỗi workflow phải đọc file này.
- `reports/` – báo cáo cuối cùng, đặt tên `YYYY-MM-DD_W#_<slug>.md`.

## 8. Lịch vận hành (GMT+7)

| Thời điểm | Việc | Hình thức |
|---|---|---|
| Thứ Hai 07:21 | W2 Week Ahead | Lịch tự động |
| Thứ Bảy 14:08 | W3 Week Review (chạy chiều để có số đóng cửa thứ Sáu) | Lịch tự động |
| Ngày 6, 15:11 | W4 Monthly VN | Lịch tự động |
| Giờ công bố + 30–60 phút (CPI/NFP/PCE Mỹ ≈ 20:30; FOMC ≈ 02:00 → chạy sáng) | W1 Flash | Đặt lịch một lần cho từng sự kiện |
| Sáng hôm sau W1, ~07:05 | S8 T+1 | Tự đặt ở S7 |
| Đầu quý / sau FOMC có SEP | W5 Outlook | Đặt lịch một lần |

## 9. Điều kiện vận hành
- **Mạng:** môi trường Default không giới hạn mạng. WebFetch của subagent không hoạt động (`ENOTFOUND`), nên trang gốc do orchestrator lấy bằng `curl`/script ở S2.0; collector dùng WebSearch. Site chặn bot: sbv.gov.vn, bls.gov, opm.gov, cbo.gov, congress.gov.
- **Quyền:** `.claude/settings.json` cho phép 5 script, `pdftotext`, `git pull/add/commit/push origin main`.
- **Hạn mức:** ngân sách 25 lượt/collector, ~60 lượt cho fact-checker.
- **Model:** collector và fact-checker dùng Sonnet; analyst dùng Opus.

## 10. Cải tiến liên tục
Mỗi báo cáo cuối có mục "Bài học" (3–5 dòng): nguồn nào hỏng, consensus nào khó tìm, nhận định kỳ trước đúng/sai. Hằng tháng rà lại và cập nhật knowledge/sources.md, indicators.md.
