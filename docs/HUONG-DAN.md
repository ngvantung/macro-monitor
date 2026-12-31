# Macro Monitor – Tài liệu hệ thống & Hướng dẫn sử dụng

*Phiên bản 2.0 · Cập nhật 13/12/2026 · Áp dụng cho repo `ngvantung/macro-monitor`*

**Mục lục**
1. Macro Monitor là gì
2. Các khái niệm Claude dùng trong hệ thống
3. Kiến trúc chức năng
4. Thành phần chi tiết
5. Một lần chạy diễn ra như thế nào
6. Đầu ra và nơi xem báo cáo
7. Hướng dẫn sử dụng & thư viện prompt
8. Lộ trình & KPI
9. Xử lý sự cố
10. Phụ lục: thuật ngữ, cấu trúc thư mục, lịch vận hành

---

## 1. Macro Monitor là gì

Macro Monitor là một **hệ thống nghiên cứu vĩ mô chạy bằng Claude Code**. Hệ thống làm thay một nhóm chuyên viên nhỏ, gồm người thu thập số liệu, người theo dõi chính sách, người theo dõi thị trường, người kiểm chứng và chuyên gia phân tích.

### Bốn câu hỏi hệ thống trả lời
| # | Câu hỏi | Đầu ra |
|---|---|---|
| 1 | **Chuyện gì đã xảy ra?** | Số liệu thực tế, dự báo, kỳ trước, số điều chỉnh, mức bất ngờ. Kèm nguồn và nhãn tin cậy |
| 2 | **Vì sao?** | Xu hướng 3–6 kỳ và tương quan: chỉ số nào xác nhận, chỉ số nào mâu thuẫn |
| 3 | **Ảnh hưởng gì tới Việt Nam?** | Chuỗi lan truyền theo các kênh: lãi suất – tỷ giá, dòng vốn, thương mại, thuế quan, dầu, Trung Quốc, Nhật/Eurozone, tâm lý. Mỗi kênh ghi mức độ và độ trễ |
| 4 | **Sắp tới thế nào?** | 3 kịch bản có xác suất, điều kiện kích hoạt và lịch các ngưỡng cần theo dõi |

### Phạm vi theo dõi
- **Việt Nam:** 7 nhóm chỉ số: tăng trưởng, lạm phát, tín dụng, lãi suất, tỷ giá, thương mại, đầu tư.
  - Chính sách tiền tệ NHNN: OMO, tín phiếu, hoán đổi, tỷ giá trung tâm, lãi suất điều hành, dự trữ bắt buộc, room tín dụng.
  - Chính sách tài khóa: thu chi NSNN, đầu tư công, thuế, TPCP.
- **Mỹ:** CPI, PCE, PPI; NFP, Jobless Claims; GDP, ISM, Retail Sales, IP; nhà ở; Fed (FOMC, dot plot); lợi suất UST; USD; ngân sách liên bang.
- **Quốc tế:** Trung Quốc (CPI, PPI, PMI, XNK), Eurozone/ECB, Nhật/BoJ, OPEC+, IMF.

### Ba nguyên tắc nền tảng
1. **Không bịa số.** Mỗi con số có nguồn và ngày công bố. Không tìm được thì ghi `N/A`.
2. **Kiểm chứng độc lập.** Agent kiểm chứng không phải agent đã thu thập số liệu.
3. **Có bộ nhớ.** Mỗi lần chạy ghi lại số liệu, thay đổi chính sách và ngưỡng theo dõi. Lần sau so với kỳ trước và chấm lại dự báo cũ.

---

## 2. Các khái niệm Claude dùng trong hệ thống

| Khái niệm | Là gì | Trong Macro Monitor |
|---|---|---|
| **Claude Code** | Môi trường để Claude đọc/ghi file, chạy lệnh, gọi tool, tạo subagent (terminal, app desktop, claude.ai/code) | Nơi hệ thống chạy, chủ yếu trên claude.ai/code (cloud) |
| **CLAUDE.md** | Hướng dẫn dự án, tự nạp vào mọi phiên | 11 quy tắc cứng: không bịa số, chạy song song, bắt buộc kiểm chứng, GMT+7, thông báo, dashboard, Notion… |
| **Workflow** | Quy trình cố định có đầu vào/đầu ra và cổng chất lượng | W1–W5, mô tả trong `WORKFLOW.md` |
| **Skill** | Gói hướng dẫn `SKILL.md`, gọi bằng `/tên` | `/flash`, `/week-ahead`, `/week-review`, `/monthly-vn`, `/outlook` |
| **Orchestrator** | Phiên Claude chính: chạy skill, giao việc, gộp kết quả, viết báo cáo | Phiên bạn đang trò chuyện hoặc phiên chạy theo lịch |
| **Subagent** | Claude phụ có vai trò, tool, model riêng (`.claude/agents/*.md`) | 6 agent chuyên trách |
| **Script** | Lệnh Python/Bash lấy dữ liệu có cấu trúc | 5 script trong `scripts/` |
| **Scheduled task** | Lịch tự gửi prompt vào phiên | W2, W3, W4 định kỳ; W1 và T+1 đặt một lần |
| **Connector (MCP)** | Kết nối dịch vụ ngoài | Notion (lưu báo cáo) |
| **Artifact** | Trang web riêng tư trên claude.ai | Dashboard Macro Monitor |
| **Môi trường cloud** | Container chạy phiên, có chính sách mạng | Môi trường Default, mạng không giới hạn |

> **Workflow, skill, agent khác nhau ở đâu?**
> - **Workflow:** làm gì, theo thứ tự nào, đạt chuẩn gì.
> - **Skill:** bản hướng dẫn để orchestrator thực hiện workflow.
> - **Subagent:** người làm một bước cụ thể.
>
> Subagent không gọi được subagent khác, nên việc điều phối luôn ở phiên chính.

### Sơ đồ
```
NGƯỜI DÙNG ── /lệnh, hỏi tự do ──┐        LỊCH TỰ ĐỘNG ── W2/W3/W4, W1, T+1 ──┐
                                 ▼                                             ▼
        ┌──────────────── ORCHESTRATOR (skill W1–W5) + CLAUDE.md ─────────────────┐
        │ S2.0 scripts: fetch_vn · fetch_ust · fetch_alt · fetch_fred (Tier A)           │
        │ S2  vn-data │ global-data │ policy-tracker │ market-monitor  (song song) │
        │ S3  fact-checker ── G2      S4 macro-analyst ── G3      S5 báo cáo ── G4  │
        │ knowledge/ (tri thức) · data/ (bộ nhớ) · runs/ (nháp, không commit)       │
        └──────┬──────────────┬──────────────┬───────────────┬─────────────────────┘
               ▼              ▼              ▼               ▼
         GitHub reports/   Notion DB    Dashboard       Thông báo đẩy + file
         + data/           (toàn văn)   (Artifact)      báo cáo trong app
```

---

## 3. Kiến trúc chức năng

| Lớp | Chức năng | Thành phần |
|---|---|---|
| **1. Điều phối** | Phạm vi, giao việc, gộp kết quả, viết báo cáo, lưu trữ, phát hành | Phiên chính + 5 skill |
| **2. Dữ liệu có cấu trúc** | Lấy số Tier A trực tiếp bằng script trước khi tìm web | `scripts/` |
| **3. Thu thập** | Tìm phần còn lại theo Data Card, mỗi agent một vùng | 4 collector |
| **4. Kiểm chứng** | Đối chiếu nguồn; bắt sai năm, sai kỳ, sai đơn vị, mâu thuẫn; gắn ✅ ⚠️ ❌ | `fact-checker` |
| **5. Phân tích** | Xu hướng, tương quan, chính sách, lan truyền, kịch bản, quan điểm ngược, chấm watchlist | `macro-analyst` |
| **6. Tri thức & bộ nhớ** | Nguồn, chỉ số, lan truyền, mẫu báo cáo; lịch sử số liệu, nhật ký chính sách, watchlist | `knowledge/`, `data/` |
| **7. Phát hành & vận hành** | GitHub, Notion, dashboard, thông báo; lịch tự động; quyền | CLAUDE.md quy tắc 9–11, `.claude/settings.json` |

### Phân công dữ liệu: mỗi số liệu một agent phụ trách
| Loại dữ liệu | Phụ trách |
|---|---|
| UST, USD/VND (VCB), VN-Index, khối ngoại, OMO/tín phiếu/liên NH/tỷ giá trung tâm (bản tin tuần), FRED | **Orchestrator ở S2.0** (script) |
| Giá thị trường còn lại: DXY, FedWatch, dầu futures, vàng, chứng khoán Mỹ, TPCP VN | `market-monitor` |
| Quyết định và công cụ chính sách: NHNN, Fed, ECB, BoJ, PBoC, OPEC+; NSNN, đầu tư công, thuế; ngân sách Mỹ | `policy-tracker` |
| Kinh tế thực Việt Nam: GDP, CPI, IIP, bán lẻ, PMI, XNK, FDI, tín dụng | `vn-data-collector` |
| Kinh tế thực Mỹ và quốc tế; lịch kinh tế | `global-data-collector` |

Collector không tìm lại các số đã có trong `vn_structured.md` và `02_raw_fred.md`.

---

## 4. Thành phần chi tiết

### 4.1 Sáu agent
| Agent | Vai trò | Đầu ra | Model | Ngân sách |
|---|---|---|---|---|
| `vn-data-collector` | Kinh tế thực Việt Nam | `02_raw_vn.md` | Sonnet | 25 lượt tool |
| `global-data-collector` | Mỹ và quốc tế; chế độ lịch kinh tế | `02_raw_global.md` | Sonnet | 25 lượt |
| `policy-tracker` | Công cụ và thông điệp chính sách | `02_raw_policy.md` | Sonnet | 25 lượt |
| `market-monitor` | Giá thị trường ngoài phần script | `02_raw_market.md` | Sonnet | 25 lượt |
| `fact-checker` | Kiểm chứng, chấm 3 nhóm | `03_verification.md` | Sonnet | ~60 lượt |
| `macro-analyst` | Phân tích 11 mục, checklist G3, mục "Bài học" | `04_analysis.md` | Opus | Chủ yếu đọc file |

Lưu ý môi trường: **WebFetch của subagent không hoạt động** (lỗi `ENOTFOUND`). Collector dùng WebSearch. Trang gốc do orchestrator lấy bằng `curl` ở S2.0.

### 4.2 Năm script (`scripts/`)
| Script | Lấy gì | Tier | Dùng ở |
|---|---|---|---|
| `fetch_vn.py <run> <từ> <đến>` | Vietcombank API (USD), CafeF API (VN-Index, khối ngoại), bản tin tuần NHNN (OMO, tín phiếu, liên NH, tỷ giá trung tâm) qua CafeF; **nguồn thứ hai từ 27/12:** Thời báo Ngân hàng (chuyên mục Thị trường tiền tệ): bản tin OMO tuần và bảng tỷ giá trung tâm từng ngày. OMO tuần và tỷ giá TT có đủ 2 nguồn khớp → ✅ | A/B | S2.0, T+1 |
| `fetch_mpt.py <out> [số ngày]` | Xác suất Fed tăng/giảm/giữ (thay CME FedWatch) từ Atlanta Fed Market Probability Tracker, tính từ quyền chọn SOFR. Là xác suất cho trung bình SOFR cả cửa sổ 3 tháng, không phải từng cuộc họp | A | S2.0 |
| `calc.py tz/pct/bp/series` | Đổi giờ ET/CET/JST → GMT+7 (tự xử lý giờ mùa hè); % thay đổi; chênh lệch bp; % từng phiên. Dùng thay tính tay | – | S4–S5 |
| `fetch_alt.py <out> [số phiên]` | Nguồn dự phòng khi FRED/BLS trả 403: Brent/WTI (EIA, trễ 2–4 ngày), claims (DOL), starts/permits (Census; nếu permits = starts, script thêm dòng ⚠️ → dùng FRED PERMIT), IP/CU (Fed G.17), tỷ giá EUR/JPY/CNY và DXY tính lại theo công thức ICE (Fed H.10, trễ ~1 tuần, DXY ghi ⚠️). Có cột % thay đổi. Cần `pip install xlrd` | A | S2.0, T+1 |
| `fetch_ust.py <out> <từ> <đến>` | Lợi suất UST 3M/2Y/10Y/30Y từ Bộ Tài chính Mỹ, sớm hơn FRED 1 ngày | A | S2.0, T+1 |
| `fetch_fred.sh` | FRED CSV: UST, USD, dầu, S&P 500, breakeven, claims, CPI, PPI, Retail Sales, IP, UMich… | A | S2.0, T+1 |
| `backfill_history.py` | Bổ sung chuỗi lịch sử vào `history.csv` (FRED, VCB, CafeF) | A/B | Khi cần |
| `export_dashboard.py <run>/dash` | Xuất `keypoints.csv`, `latest.csv`, `series.csv` cho dashboard | – | S7 |

Các script này đã được cho phép trong `.claude/settings.json`, nên chạy tự động không bị hỏi quyền.

### 4.3 Năm skill (workflow)
| Lệnh | Workflow | Đầu ra chính | Thời hạn |
|---|---|---|---|
| `/flash <sự kiện>` | W1 – Báo cáo nhanh | 1 trang + mục "Cập nhật T+1" sáng hôm sau | ≤ 2 giờ sau công bố (thực tế 10–15 phút) |
| `/week-ahead` | W2 – Lịch tuần tới | Lịch sự kiện kèm consensus, 3 sự kiện chính và kịch bản phản ứng | Sáng thứ Hai |
| `/week-review` | W3 – Tổng kết tuần | Báo cáo 9 phần theo mẫu C + "Bài học" + chấm watchlist | Chiều thứ Bảy |
| `/monthly-vn` | W4 – Vĩ mô VN tháng | Bảng 7 nhóm chỉ số, bảng công cụ NHNN, tài khóa | Sau họp báo Cục Thống kê (~ngày 6) |
| `/outlook` | W5 – Triển vọng quý | Đồng thuận dự báo, ma trận Fed × NHNN, 3 kịch bản, ngưỡng cho cả quý | Mỗi quý |

### 4.4 Tri thức (`knowledge/`)
| File | Nội dung |
|---|---|
| `sources.md` | Nguồn theo mức tin cậy A (chính thức), B (tổng hợp uy tín), C (báo chí) |
| `indicators.md` | Danh mục chỉ số, cột **"Tìm thêm"** (chỉ số liên quan phải tìm cùng) |
| `collection-rules.md` | Phân công, nguồn có cấu trúc trước, kiểm tra năm/thứ/biên hợp lý, Data Card, ngân sách lượt, bản đồ nguồn (gồm Treasury) |
| `transmission.md` | Bản đồ tương quan, kênh lan truyền, tác động theo ngành, ma trận Fed × NHNN |
| `report-template.md` | Mẫu A (W1, gồm dòng độ tin cậy và mục T+1), B (W2), C (W3/W4) |

### 4.5 Bộ nhớ (`data/`)
| File | Nội dung | Ghi khi nào |
|---|---|---|
| `history.csv` | Số liệu đã ✅ (~305 dòng) | S6 |
| `policy_log.csv` | Mỗi thay đổi công cụ chính sách | S6 |
| `watchlist.md` | Sự kiện sắp tới, ngưỡng đổi nhận định, giả thuyết cần chấm, ngưỡng kịch bản Q1/2027 | S7; đầu mỗi workflow phải đọc |
| `keypoints.csv` | Mỗi báo cáo: 1 kết luận (rank 0) và 3–4 ý chính (rank 1–4) | S7, cho dashboard |

### 4.6 Cổng chất lượng & nhãn tin cậy
| Cổng | Đạt khi |
|---|---|
| **G1 Phạm vi** | Có kỳ, danh sách chỉ số P1/P2/P3, mốc tham chiếu |
| **G2 Kiểm chứng** | *Chặn:* không còn ❌ trong số chính. *Cảnh báo:* tỉ lệ ✅ số chính < 80% thì vẫn viết, nhưng giữ nhãn ⚠️ và ghi rõ ở đầu báo cáo. Không đạt thì thu thập lại **1 vòng** |
| **G3 Phân tích** | Mỗi kênh lan truyền có cơ chế, bằng chứng, mức độ, độ trễ; có quan điểm ngược; tách số liệu / nhận định tổ chức / đánh giá riêng |
| **G4 Báo cáo** | Đúng mẫu, kết luận 1 câu, dòng độ tin cậy, nguồn, mục "Chưa xác minh được", giờ GMT+7 |

**Nhãn:** ✅ = nguồn chính thức hoặc ≥ 2 nguồn độc lập khớp; ⚠️ = 1 nguồn hoặc lệch nhẹ; ❌ = sai/không tìm thấy, không dùng; `(tự tính)` = phép tính của hệ thống.

**Chấm theo 3 nhóm** (dòng độ tin cậy ở đầu mỗi báo cáo):
| Nhóm | Gồm | Ghi chú |
|---|---|---|
| **Số chính** | Số liệu công bố, quyết định và công cụ chính sách, chuỗi Tier A đã chốt phiên | Tiêu chí giai đoạn 1 (≥ 80%) tính trên nhóm này |
| **Thị trường T+0** | Phản ứng trong phiên lấy từ tin tức | W1 chấm lại ở bước T+1 bằng số Tier A |
| **Bối cảnh** | Consensus, dự báo của tổ chức, nhận định | Không tính vào tiêu chí |

Định dạng: `số chính ✅ x/y · thị trường T+0 ✅ a/b · tổng ✅ m/n`.

---

## 5. Một lần chạy diễn ra như thế nào

Ví dụ `/week-review`. File trung gian nằm trong `runs/<ngày>_W3_<tên>/`.

| Bước | Ai làm | Việc | File |
|---|---|---|---|
| **S1 Phạm vi** | Orchestrator | `git pull`; đọc watchlist, W2 cùng tuần, các W1 trong tuần; liệt kê sự kiện, gán P1/P2/P3 | `01_scope.md` |
| **S2.0 Dữ liệu có cấu trúc** | Orchestrator | `fetch_vn.py`, `fetch_ust.py`, `fetch_alt.py`, `fetch_fred.sh`; `curl` bài gốc | `vn_structured.md`, `ust/ust.md`, `02_raw_fred.md` |
| **S2 Thu thập** | 4 collector **song song** | Phần còn lại theo Data Card | `02_raw_*.md` |
| **S2.5 Đối chiếu** | Orchestrator | Ghi số mâu thuẫn giữa các file | `01_scope.md` |
| **S3 Kiểm chứng** | fact-checker | Gắn nhãn, chấm 3 nhóm, liệt kê "không được viết". Dưới ngưỡng thì thu thập lại 1 vòng và chấm lại | `03_verification.md` |
| **S4 Phân tích** | macro-analyst | 11 mục, checklist G3, "Bài học" | `04_analysis.md` |
| **S5 Báo cáo** | Orchestrator | Viết theo mẫu | `reports/YYYY-MM-DD_W#_<slug>.md` |
| **S6 Lưu trữ** | Orchestrator | Số ✅ vào `history.csv`; thay đổi chính sách vào `policy_log.csv` | |
| **S7 Phát hành** | Orchestrator | Cập nhật `watchlist.md`, `keypoints.csv`; chạy `export_dashboard.py` → tải CSV lên dashboard; tạo trang Notion; commit + push (không kèm `runs/`); gửi file báo cáo; thông báo đẩy | |
| **S8 T+1** (chỉ W1) | Orchestrator, theo lịch ~07:05 sáng hôm sau | Chạy lại 3 script; thay các ô N/A/⚠️ phần thị trường bằng số Tier A; thêm "Cập nhật T+1"; chấm lại; cập nhật Notion; commit | |

**Thời gian thực tế:** W1 khoảng 10–15 phút (chưa tính T+1). W3 khoảng 30 phút, chưa tính vòng thu thập lại.

---

## 6. Đầu ra và nơi xem báo cáo

| Nơi | Nội dung | Link |
|---|---|---|
| GitHub `reports/` | Toàn văn báo cáo (Markdown) | https://github.com/ngvantung/macro-monitor/tree/main/reports |
| Notion | Database "Macro Monitor – Báo cáo vĩ mô": Tên, Loại, Ngày lập, Kỳ, Kết luận, Tỉ lệ số xác nhận, GitHub + toàn văn | https://app.notion.com/p/430f1506799f818295cdc133593f7e14 |
| Dashboard | Key points các báo cáo gần nhất, 14 chỉ số mới nhất, chuỗi theo tuần (USD, VN-Index, UST, Brent) | https://claude.ai/artifact/RypDdDRp2FGVgY5NKVUTnh |
| App Claude | File báo cáo gửi trong phiên + thông báo đẩy `<Loại> xong: <kết luận> · ✅ x%` | – |

---

## 7. Hướng dẫn sử dụng & thư viện prompt

### 7.1 Chuẩn bị (đã xong, chỉ cần khi dựng lại)
1. Trên claude.ai/code, tạo phiên và chọn repo `ngvantung/macro-monitor`. Trên máy: `git clone` rồi chạy `claude` trong thư mục repo.
2. Môi trường Default đang để mạng không giới hạn.
3. `.claude/settings.json` đã cho phép 5 script, `pdftotext`, `git pull/add/commit/push origin main`.
4. Connector Notion phải được bật cho phiên để quy tắc 11 chạy được.

### 7.2 Lệnh workflow và prompt mẫu
```
/flash CPI Mỹ tháng 12/2026
```
```
/flash NHNN phát hành tín phiếu trở lại – đo phản ứng tỷ giá và liên ngân hàng
```
```
/week-ahead – ưu tiên sự kiện ảnh hưởng tỷ giá VND và nhóm ngân hàng
```
```
/week-review tuần 14–18/12/2026 – so với kỳ vọng W2 cùng tuần, chấm watchlist
```
```
/monthly-vn tháng 12/2026
```
```
/outlook Q2/2027 – chấm điểm dự báo Q1 và nhấn mạnh rủi ro tỷ giá
```

### 7.3 Hỏi tự do
```
Lợi suất UST 2Y vượt 4,95% thì USD/VND và VN-Index thường phản ứng thế nào? Dùng data/history.csv.
```
```
Tóm tắt các công cụ NHNN đã dùng 3 tháng qua từ data/policy_log.csv và đánh giá NHNN ưu tiên mục tiêu nào.
```
```
Ngưỡng nào trong data/watchlist.md đang gần kích hoạt nhất?
```

### 7.4 Khi bạn đã có số liệu
```
CPI VN tháng 12/2026 (Cục Thống kê, 06/01): … Không tìm lại các số này. Tìm thêm các mục "Tìm thêm" trong knowledge/indicators.md, kiểm chứng phần tìm thêm, rồi phân tích theo /flash.
```

### 7.5 Gọi trực tiếp một agent hoặc script
```
Chạy scripts/fetch_ust.py và fetch_vn.py cho tuần này rồi tóm tắt UST, VCB, VN-Index, khối ngoại.
```
```
Dùng agent fact-checker kiểm lại các số ⚠️ trong reports/2026-12-12_W3_tuan-07-11-12.md.
```
```
Dùng agent macro-analyst: nếu BoJ tăng lên 1,50% kèm định hướng tăng tiếp, dựng lại kịch bản cho VND và khối ngoại.
```

### 7.6 Bảo trì
```
Đọc mục "Bài học" của 4 báo cáo gần nhất, đề xuất sửa .claude/agents và knowledge/collection-rules.md, rồi áp dụng.
```
```
Đặt lịch flash cho CPI Mỹ T12 (giờ công bố + 45 phút, giờ Việt Nam).
```
```
Liệt kê các scheduled task đang chạy và lần chạy gần nhất.
```

### 7.7 Viết prompt hiệu quả
| Nên | Không nên |
|---|---|
| Nêu kỳ cụ thể: "CPI Mỹ tháng 12/2026" | "CPI mới nhất" (dễ lẫn năm) |
| Nêu góc quan tâm: "tác động lên USD/VND và ngân hàng" | "Phân tích CPI" chung chung |
| Dán số đã có và dặn "không tìm lại" | Bắt hệ thống tìm lại |
| Dùng lệnh `/` cho báo cáo định kỳ | Tự mô tả lại cả quy trình |
| Yêu cầu "chỉ dùng số ✅" khi gửi người khác | Bỏ nhãn ⚠️ |

### 7.8 Mẹo đọc báo cáo
Đọc theo thứ tự: kết luận 1 câu → dòng độ tin cậy → "Chưa xác minh được" → chi tiết. Số ⚠️ dùng được để định hướng, không dùng làm căn cứ duy nhất.

---

## 8. Lộ trình & KPI

| Giai đoạn | Tiêu chí | Trạng thái 21/12/2026 |
|---|---|---|
| **0. Thiết kế & chạy thử** | Báo cáo W3 đầu tiên, G3 đạt | ✅ 16/11 |
| **1. Ổn định dữ liệu** | ✅ số chính ≥ 80%; không còn ❌ sai năm lọt vào báo cáo; W1 ≤ 30 phút | W1 đạt (FOMC 97%, CPI 100%, 10–15 phút). W5 đạt (86%). **W3 12/12 72%, W3 19/12 72%, W2 21/12 79%: chưa đạt**. Sai năm: 1 mẩu bị chặn ở G2, không lọt vào báo cáo |
| **2. Vận hành định kỳ** | 4 tuần liên tiếp đủ W2 và W3; `history.csv` ≥ 150 dòng; ghi tỉ lệ dự báo đúng hướng | `history.csv` ~305 dòng ✅. W3 đã có 5 tuần; W2 có 3 tuần. Đã chấm dự báo ở W3 12/12 |
| **3. Tự động hóa** | Báo cáo tự xuất hiện đúng lịch 4 tuần liên tục | Đã có lịch, quyền, tự commit, thông báo. Đang đếm từ 05/12; **chấm ở W3 26/12** |
| **4. Mở rộng** | Dashboard tự cập nhật; báo cáo quý có chấm dự báo | Dashboard ✅, Notion ✅, W5 Q1/2027 ✅. Chấm dự báo quý: ở W5 Q2/2027 |

### KPI
| KPI | Mục tiêu | Hiện tại |
|---|---|---|
| Tỉ lệ ✅ số chính | ≥ 80% | W1 97–100% · W5 86% · W3 72% · W2 79% |
| Số ❌ lọt vào báo cáo | 0 | 0 (❌ đều bị chặn ở G2) |
| Thời gian W1 | ≤ 30 phút | 10–15 phút |
| Thời gian W3 | ≤ 45 phút | ~30 phút + 1 vòng thu thập lại |
| Dự báo kịch bản cơ sở đúng hướng | ≥ 60% | W3 12/12: 9/13 nhận định đúng, 1 đúng một phần, 1 sai một phần, 2 chưa đến hạn hoặc chưa chấm được |

### Việc tiếp theo để W3 đạt 80%
1. Lấy OMO theo phiên (bản tin tuần NHNN ra thứ Hai, nên W3 thứ Bảy luôn thiếu).
2. Tìm nguồn Tier A cho DXY đóng cửa, FedWatch có ngày, giá settle dầu ICE/CME.
3. Tính mọi % thay đổi bằng script từ mức giá; quy đổi giờ ET → GMT+7 bằng script.

---

### Quy tắc phân nhóm số chính (đề xuất 22/12/2026, **ĐÃ ÁP DỤNG** từ 22/12): chuỗi chưa có nguồn Tier A tự động
Kết quả thử nguồn 22/12 từ container cloud:

| Chuỗi | Nguồn đã thử | Kết quả |
|---|---|---|
| Xác suất lãi suất Fed | CME FedWatch, Barchart, Investing, MarketWatch | Chặn (000/202/401/403) |
| | **Atlanta Fed MPT (xlsx)** | ✅ chạy được → `fetch_mpt.py` (dữ liệu tới 18/12, trễ ~2 ngày) |
| Brent/WTI chốt phiên futures | ICE, stooq, Yahoo, EIA RCLC1 | Chặn hoặc dữ liệu cũ (RCLC1 dừng ở 04/2024) |
| | EIA giá giao ngay RBRTE/RWTC | ✅ đã có trong `fetch_alt.py` (trễ 2–4 ngày) |
| OMO/tín phiếu từng phiên | sbv.gov.vn, thitruongtaichinhtiente.vn | 403 |
| | thoibaonganhang.vn, vietstock.vn | Truy cập được nhưng chưa tìm được trang tin OMO theo phiên ổn định |
| DXY (ICE) | ICE, Yahoo, stooq | Chặn → dùng DXY tính lại từ Fed H.10 (⚠️, trễ ~1 tuần) |

Đề xuất:
1. **Xác suất Fed:** thay "FedWatch (CME)" bằng "Atlanta Fed MPT" trong nhóm số chính; ghi rõ là xác suất cho cửa sổ 3 tháng. Ảnh hưởng: +1 số chính ✅ mỗi báo cáo W2/W3.
2. **Brent/WTI:** dùng giá giao ngay EIA làm số chính (✅, có ngày); giá futures chốt phiên chuyển sang nhóm "bối cảnh" (⚠️ được phép). Ảnh hưởng: +1–2 ✅, giảm mẫu số 1–2.
3. **DXY:** chuyển DXY khỏi nhóm số chính sang "bối cảnh"; số chính về USD dùng EUR/USD, USD/JPY, USD/CNY của Fed H.10 (✅). Ảnh hưởng: giảm mẫu số 1, +2–3 ✅.
4. **OMO từng phiên:** giữ trong số chính nhưng chỉ yêu cầu **tổng tuần** (bản tin tuần, `fetch_vn.py` lấy từ CafeF và Thời báo Ngân hàng → 2 nguồn); số từng phiên chuyển sang "bối cảnh". Nếu bản tin tuần ra muộn (thứ Hai), W3 ghi N/A và không tính vào mẫu số; W2 kế tiếp bổ sung.

Ước tính tổng hợp nếu áp dụng cả 4: W3 từ ~72% lên ~82–88%, W2 từ ~79% lên ~85%. Đây là ước tính theo số lượng chỉ tiêu thay đổi, chưa đo trên báo cáo thật. Người dùng đã duyệt 22/12; quy tắc ghi ở `WORKFLOW.md` (G2) và `.claude/agents/fact-checker.md`. Đo lại ở W3 26/12.

### Danh sách số chính dự kiến – W3 26/12/2026 (tuần 22–26/12, viết trước 22/12)
Mục đích: chốt mẫu số trước khi chạy, để tỉ lệ ✅ đo đúng quy tắc mới. Số thực tế có thể ít hơn nếu sự kiện bị dời; khi đó ghi N/A và loại khỏi mẫu số, nêu lý do.

| # | Số chính | Nguồn Tier A | Script / cách lấy |
|---|---|---|---|
| 1–2 | GDP Q3/2026 lần 3 (% q/q SAAR); điều chỉnh so với lần 2 | BEA | FRED (`fetch_fred.sh` GDPC1/A191RL1Q225SBEA) hoặc curl bea.gov |
| 3–6 | PCE T11 headline & core (% m/m, % y/y) | BEA | FRED PCEPI, PCEPILFE; dự phòng curl bea.gov |
| 7–8 | Thu nhập cá nhân, chi tiêu cá nhân T11 (% m/m) | BEA | FRED PI, PCE |
| 9 | Durable goods T11 (% m/m) | Census | FRED DGORDER; dự phòng curl census.gov |
| 10–11 | Initial claims tuần đến 19/12; continuing claims | DOL | `fetch_alt.py` (DOL PDF) |
| 12 | New Home Sales T11 | Census | FRED HSN1F; dự phòng curl census.gov |
| 13 | Tokyo CPI T12 core (% y/y) | Cục Thống kê Nhật | curl stat.go.jp; không có → N/A |
| 14 | LPR Trung Quốc 1Y/5Y (21–22/12) | PBoC | WebSearch 2 nguồn; không có Tier A → bối cảnh |
| 15 | Fed funds (biên mục tiêu) | Fed | FRED DFEDTARU/DFEDTARL |
| 16 | Xác suất Fed tăng (cửa sổ gần nhất) | Atlanta Fed MPT | `fetch_mpt.py` |
| 17–18 | UST 2Y, 10Y đóng cửa 26/12 và thay đổi tuần (bp) | Bộ Tài chính Mỹ | `fetch_ust.py` + `calc.py bp` |
| 19–20 | Brent, WTI giao ngay (phiên mới nhất có) | EIA | `fetch_alt.py` |
| 21–23 | EUR/USD, USD/JPY, USD/CNY (tuần mới nhất có) | Fed H.10 | `fetch_alt.py` |
| 24–28 | Tỷ giá trung tâm 22–26/12 (5 phiên) | NHNN qua CafeF | `fetch_vn.py` + curl bài gốc |
| 29 | VCB bán USD cuối tuần và thay đổi tuần | Vietcombank API | `fetch_vn.py` + `calc.py pct` |
| 30 | VN-Index đóng cửa 26/12, % tuần | HoSE qua CafeF API | `fetch_vn.py` + `calc.py series` |
| 31 | Khối ngoại ròng HoSE cả tuần | CafeF API | `fetch_vn.py` |
| 32 | OMO NHNN ròng cả tuần 22–26/12 | Bản tin tuần NHNN | `fetch_vn.py`; chưa ra → N/A, không tính mẫu số |
| 33 | Giá xăng E5 RON92, RON95-III kỳ ~24/12 | Bộ Công Thương / Petrolimex | curl petrolimex.com.vn |

**Bối cảnh (không tính tỉ lệ):** DXY, CME FedWatch, Brent/WTI futures chốt phiên, Consumer Confidence (ngày chưa chắc), consensus, OMO từng phiên, liên ngân hàng (chưa có Tier A).

### Danh sách số chính dự kiến – W2 28/12/2026 (lịch tuần 28/12–03/01, viết 22/12)
W2 là báo cáo lịch, nên số chính gồm **mốc thị trường đầu tuần** và **số đã công bố tuần trước** dùng làm điểm xuất phát. Ngày giờ và consensus của sự kiện là bối cảnh, nhưng ngày giờ sự kiện mức "cao" phải có 1 nguồn chính thức (lịch BEA/BLS/Census/DOL/Fed).

| # | Số chính | Nguồn Tier A | Script / cách lấy | Rủi ro N/A |
|---|---|---|---|---|
| 1–2 | UST 2Y, 10Y đóng cửa 24/12 (Mỹ đóng sớm, nghỉ 25/12) | Bộ Tài chính Mỹ | `fetch_ust.py` | Thấp |
| 3 | Biên lãi suất Fed | Fed | FRED DFEDTARU/DFEDTARL | Thấp |
| 4 | Xác suất Fed tăng (cửa sổ gần nhất) | Atlanta Fed MPT | `fetch_mpt.py` | Trung bình: MPT có thể không cập nhật trong tuần lễ |
| 5–6 | Brent, WTI giao ngay | EIA | `fetch_alt.py` | Trung bình: EIA trễ 2–4 ngày, tuần lễ có thể trễ hơn |
| 7–9 | EUR/USD, USD/JPY, USD/CNY | Fed H.10 | `fetch_alt.py` | Trung bình: H.10 ra thứ Hai, có thể dời vì lễ |
| 10 | Tỷ giá trung tâm sáng 28/12 | NHNN qua CafeF | `fetch_vn.py` + curl bài gốc | Thấp |
| 11 | VCB bán USD 28/12 | Vietcombank API | `fetch_vn.py` | Thấp |
| 12–13 | VN-Index 25/12, khối ngoại tuần 22–26/12 | CafeF API | `fetch_vn.py` | Thấp |
| 14 | OMO ròng tuần 22–26/12 | Bản tin tuần NHNN | `fetch_vn.py` | Thấp nếu bản tin ra sáng thứ Hai |
| 15–18 | PCE core/headline T11 (y/y), GDP Q3 lần 3, claims 24/12 | BEA, DOL | FRED; `fetch_alt.py` (DOL) | Thấp |
| 19 | Ngày giờ: claims 31/12, biên bản FOMC 30/12 (02:00 GMT+7 ngày 31/12) | DOL, Fed | curl lịch dol.gov, federalreserve.gov; đổi giờ `calc.py tz` | Thấp |

**Bối cảnh:** consensus, Case-Shiller, Chicago PMI, Pending Home Sales, PMI Trung Quốc chính thức 31/12, DXY, FedWatch. ISM Manufacturing T12 rơi vào thứ Hai 04/01, ngoài tuần.

### Danh sách số chính dự kiến – W4 vĩ mô VN tháng 12/2026 (chạy ~06/01/2027, viết 22/12)
Lịch công bố: Cục Thống kê (nso.gov.vn) họp báo quý IV và cả năm 2026 thường ~ngày 6 tháng sau; W2 21/12 ghi CPI T12 ngày 03/01 và GDP ngày 06/01 (nguồn Stockbiz ⚠️, cần đối chiếu lịch của Cục Thống kê). Nếu họp báo dời, W4 chạy sau họp báo; số chưa ra ghi N/A và không tính mẫu số.

| # | Số chính | Nguồn Tier A | Script / cách lấy | Rủi ro N/A |
|---|---|---|---|---|
| 1–3 | GDP Q4 (% y/y), GDP cả năm 2026, đóng góp theo khu vực | Cục Thống kê | PDF họp báo (curl nso.gov.vn + pdftotext) | Thấp nếu họp báo ~06/01 |
| 4–7 | CPI T12 (% m/m, % y/y), CPI bình quân 2026, lạm phát cơ bản | Cục Thống kê | PDF họp báo | Thấp |
| 8 | IIP T12 (% y/y) | Cục Thống kê | PDF họp báo | Thấp |
| 9 | Bán lẻ hàng hóa & dịch vụ T12, cả năm | Cục Thống kê | PDF họp báo | Thấp |
| 10–12 | Xuất khẩu, nhập khẩu, cán cân thương mại T12 và cả năm | Cục Thống kê (sơ bộ); Hải quan | PDF họp báo; customs.gov.vn bị chặn (000) | Thấp (dùng số Cục Thống kê) |
| 13–14 | FDI đăng ký, FDI giải ngân cả năm | Cục Thống kê / Bộ Tài chính | PDF họp báo; mof.gov.vn (200) | Thấp |
| 15 | Giải ngân đầu tư công cả năm | Bộ Tài chính | mof.gov.vn | Trung bình: có thể chỉ có ước tính |
| 16–17 | Thu, chi NSNN cả năm (ước) | Bộ Tài chính | mof.gov.vn | Trung bình |
| 18 | Tăng trưởng tín dụng cả năm | NHNN | sbv.gov.vn 403 → WebSearch 2 nguồn | **Cao**: nếu chỉ có báo chí thì ⚠️, chuyển bối cảnh |
| 19 | Tăng trưởng huy động / M2 | NHNN | như trên | **Cao**: thường ra muộn → N/A |
| 20 | Lãi suất điều hành (tái cấp vốn, chiết khấu) | NHNN | WebSearch 2 nguồn | Thấp (ít thay đổi) |
| 21 | OMO ròng tháng 12 (cộng các tuần) | Bản tin tuần NHNN | `fetch_vn.py` cho 4–5 tuần | Thấp |
| 22–23 | Tỷ giá trung tâm cuối tháng 12, % thay đổi cả năm | NHNN qua CafeF | `fetch_vn.py` + `calc.py pct` | Thấp |
| 24 | VCB bán USD cuối tháng 12, % cả năm | Vietcombank API | `fetch_vn.py` | Thấp |
| 25 | VN-Index cuối năm, % cả năm | CafeF API | `fetch_vn.py` | Thấp |
| 26 | PMI sản xuất VN T12 (S&P Global, ~02/01) | S&P Global | pmi.spglobal.com bị chặn (403) | **Cao**: chỉ có báo chí → ⚠️, chuyển bối cảnh |
| 27–28 | Giá xăng E5 RON92, RON95-III cuối tháng | Bộ Công Thương / Petrolimex | curl petrolimex.com.vn | Trung bình: trang không luôn đăng giá dạng văn bản |
| 29 | VAT 8%: gia hạn hay hết hạn 31/12 | Công báo / Quốc hội | WebSearch 2 nguồn + tra văn bản | Trung bình |

**Bối cảnh:** dự báo của tổ chức (WB, ADB, IMF), consensus, lãi suất liên ngân hàng, lợi suất TPCP (hnx.vn bị chặn), PMI, nhận định.

### Danh sách số chính dự kiến – W1 NFP T12 (08/01/2027) và W1 CPI Mỹ T12 (13/01/2027) (viết 31/12/2026)
**Thử 31/12: bls.gov/news.release trả 403** (cùng download.bls.gov). Nguồn Tier A là **FRED** (cập nhật vài phút đến ~1 giờ sau 20:30): lịch W1 chạy 21:05, nếu FRED chưa có thì chạy lại `fetch_fred.sh` mỗi 15 phút tới 22:30; số chỉ có trong bản tin (điều chỉnh tháng trước, shelter/năng lượng) lấy từ 2 bài báo độc lập (⚠️ nếu 1). 

**W1 NFP (bản tin Employment Situation, 20:30 GMT+7 08/01):**

| # | Số chính | Nguồn Tier A | Cách lấy | Rủi ro N/A |
|---|---|---|---|---|
| 1–3 | NFP T12; điều chỉnh T11, T10 | BLS | FRED PAYEMS (hiệu 2 kỳ = NFP; so vintage để ra điều chỉnh) | Thấp |
| 4 | Tỷ lệ thất nghiệp | BLS | FRED UNRATE | Thấp |
| 5–6 | Lương giờ m/m, y/y | BLS | FRED CES0500000003 + `calc.py pct` | Thấp |
| 7–8 | Giờ làm bình quân; tham gia LĐ | BLS | FRED AWHAETP, CIVPART | Thấp |
| 9 | NFP tư nhân | BLS | FRED USPRIV | Thấp |
| 10–11 | UST 2Y, 10Y trước công bố (07/01) | Treasury | `fetch_ust.py` | Thấp |
| 12 | Xác suất Fed tăng 27/01 trước & sau | Atlanta Fed MPT | `fetch_mpt.py` (số sau: T+1) | Trung bình |
| 13 | Biên lãi suất Fed | Fed | FRED DFEDTARU/L | Thấp |
| 14–15 | VCB bán, tỷ giá TT 08/01 | VCB API; CafeF + Thời báo NH | `fetch_vn.py` | Thấp |
| 16–17 | VN-Index, khối ngoại 08/01 | CafeF API | `fetch_vn.py` | Thấp |

**Thị trường T+0 (chấm lại ở T+1):** UST 2Y/10Y đóng cửa 08/01, S&P 500, MPT sau công bố. **Bối cảnh:** consensus (✅ chỉ khi 2 nguồn tổng hợp độc lập), ADP, JOLTS, DXY, FedWatch.

**W1 CPI (20:30 GMT+7 13/01):**

| # | Số chính | Nguồn Tier A | Cách lấy | Rủi ro N/A |
|---|---|---|---|---|
| 1–4 | CPI headline, core: m/m, y/y | BLS | FRED CPIAUCSL, CPILFESL (+ CPIAUCNS, CPILFENS cho y/y; `calc.py pct`) | Thấp |
| 5–7 | Shelter, năng lượng, thực phẩm m/m | BLS qua FRED | CUSR0000SAH1, CPIENGSL, CPIUFDSL | Thấp |
| 8 | Dịch vụ trừ năng lượng (hoặc supercore nếu bản tin có) | BLS qua FRED | CUSR0000SASLE | Trung bình |
| 9 | Breakeven 10Y | FRED | T10YIE | Thấp |
| 10–11 | UST 2Y, 10Y trước công bố (12/01) | Treasury | `fetch_ust.py` | Thấp |
| 12 | Xác suất Fed tăng 27/01 | Atlanta Fed MPT | `fetch_mpt.py` | Trung bình |
| 13 | Brent giao ngay | EIA | `fetch_alt.py` | Trung bình (trễ 2–4 ngày) |
| 14–17 | VCB, tỷ giá TT, VN-Index, khối ngoại 13/01 | VCB/CafeF/Thời báo NH | `fetch_vn.py` | Thấp |

**Thị trường T+0:** như W1 NFP. **Bối cảnh:** consensus, Cleveland Fed nowcast, DXY, FedWatch, futures dầu.
**Ngưỡng (watchlist):** NFP < 50K hoặc thất nghiệp ≥ 4,5% → dịu; core CPI ≥ 0,3% m/m hoặc 2Y > 4,90 → căng thẳng (cần xác nhận lại ở W2 04/01 và 11/01).

### Phân tích nguyên nhân 6/8 báo cáo GĐ3 chưa đạt 80% số chính (viết 27/12/2026)
Cửa sổ GĐ3: 05/12–26/12, 8 báo cáo theo lịch. Đạt ≥ 80%: W1 PCE 23/12 (100%) và W3 26/12 (86%). Chưa đạt:

| Báo cáo | Số chính ✅ | Nhóm số hay rơi ⚠️/N/A | Nguyên nhân chính |
|---|---|---|---|
| W3 05/12 | 21/33 (64%) | OMO từng phiên, DXY, futures dầu, FedWatch | Quy tắc cũ tính chuỗi không có nguồn Tier A; OMO chỉ 1 nguồn |
| W2 07/12 | 12/25 (48%) | consensus, giờ họp NHTW, DXY | Consensus về bản chất chỉ có nguồn tổng hợp (1 nguồn) |
| W3 12/12 | 39/54 (72%) | OMO (11 lần), FedWatch, DXY | OMO từng phiên tính vào số chính; CME bị chặn |
| W2 14/12 | 9/17 (53%) | DXY (8 lần), consensus, giờ CB | DXY/ICE bị chặn; consensus 1 nguồn |
| W3 19/12 | 18/25 → 26/46 (≈ 57–72%) | DXY, OMO, Brent, claims, vàng | FRED 403 cả tuần; OMO bản tin tuần 1 nguồn; dữ liệu trễ |
| W2 21/12 | 11/14 (79%) | ECB, CPI VN T11, liên NH qua đêm | Thiếu nguồn thứ hai cho liên NH; nguồn ECB/CPI VN bị chặn |

**Nguyên nhân gộp (tần suất trong 6 báo cáo):**
1. **Chuỗi không có nguồn Tier A tự động** (DXY, FedWatch, futures dầu): xuất hiện ở 6/6 báo cáo. → **Đã xử lý** bằng quy tắc 22/12 (chuyển sang bối cảnh; thay bằng H.10, Atlanta Fed MPT, EIA giao ngay).
2. **OMO / liên NH / tỷ giá TT chỉ 1 nguồn** (CafeF dẫn Thời báo Ngân hàng; thitruongtaichinhtiente.vn và sbv.gov.vn bị chặn): 6/6. → **Đã xử lý 27/12**: `fetch_vn.py` thêm nguồn thứ hai (Thời báo Ngân hàng: OMO tuần, liên NH, tỷ giá TT từng ngày).
3. **FRED 403** (19–21/12): 2/6. → Đã có dự phòng `fetch_ust.py`, `fetch_alt.py`, `fetch_mpt.py`; FRED chạy lại từ 22/12.
4. **Consensus và giờ họp ngân hàng trung ương (W2)**: 3/3 báo cáo W2. Consensus chỉ có nguồn tổng hợp, ít khi có 2 nguồn độc lập. → **Chưa xử lý, là điểm nghẽn còn lại của W2.**
5. **Nguồn VN chính thức bị chặn** (gso.gov.vn, customs.gov.vn, sbv.gov.vn): CPI VN, ECB… phải lấy báo. → Ưu tiên nso.gov.vn, mof.gov.vn (đã chạy được).
6. **Dữ liệu trễ** (H.10 trễ ~1 tuần, EIA trễ 2–4 ngày): ít khi làm rơi tỉ lệ vì đã ghi "phiên mới nhất có".

**Đề xuất (không đổi quy tắc chấm):**
- W2: lấy **giờ công bố** từ lịch chính thức (BLS/BEA/Census schedule, ECB/BoJ/BoE calendar) bằng curl ở S2.0 → Tier A; consensus vẫn ⚠️ nhưng **2 nguồn tổng hợp khác nhau** (ví dụ báo VN + Reuters/Investing tóm tắt) thì ✅. Dự kiến W2 lên ≥ 85%.
- W3: kiểm tác dụng nguồn thứ hai OMO/tỷ giá TT ở W3 02/01; nếu OMO tuần ✅ ổn định, tỉ lệ W3 dự kiến 88–92%.
- Lãi suất liên NH qua đêm: dùng đoạn liên NH trong bài tuần của Thời báo Ngân hàng (đã có trong `vn_structured.md`) làm nguồn thứ hai.
- Không cần sửa thêm script lúc này: các thay đổi cần thiết đã có ở 33d9d73 và ba58d2c; phần lịch công bố chính thức cho W2 làm bằng curl ở S2.0, chưa cần script riêng.

### Kết quả thử host 22/12/2026 (cho W2/W4)
- Chạy được: nso.gov.vn (200), mof.gov.vn (200), bea.gov (200), stat.go.jp (200), FRED (200, đã hết 403).
- Bị chặn: gso.gov.vn (000), customs.gov.vn (000), hnx.vn (000), pmi.spglobal.com (403), sbv.gov.vn (403); vbma.org.vn chuyển hướng (302, chưa thử tiếp).

## 9. Xử lý sự cố

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Subagent báo WebFetch `ENOTFOUND` | WebFetch của subagent không đi qua proxy | Bình thường. Orchestrator lấy trang gốc bằng `curl` ở S2.0; collector dùng WebSearch |
| 403 / chặn bot | Site chặn: sbv.gov.vn (WAF), bls.gov, opm.gov, cbo.gov, congress.gov | Dùng FRED (thay BLS), bản tin NHNN qua CafeF (thay sbv), báo chí 2 nguồn. Không gửi UA trình duyệt tới FRED |
| Số liệu sai năm | Kết quả tìm kiếm trộn nhiều năm | Quy tắc kiểm tra năm và biên hợp lý; bài không ghi năm thì loại; ưu tiên script |
| Giá trong phiên khác giá chốt (VCB, khối ngoại) | Lấy số giữa ngày | Ghi giờ lấy; tổng tuần chỉ dùng số API lấy ở T+1 |
| Tỉ lệ ✅ thấp vì số thị trường trong phiên | Tin tức chỉ có số giữa phiên | Chấm theo 3 nhóm; W1 có bước T+1 |
| G2 dưới 80% | Thiếu nguồn thứ hai độc lập | Thu thập lại 1 vòng; vẫn thiếu thì viết với G2-cảnh báo |
| Lỗi 429 / hết hạn mức | Nhiều agent song song | Chờ reset; dán sẵn số liệu; bớt collector không cần |
| "Permission denied" khi chạy tự động | Lệnh chưa có trong `settings.json` | Thêm quy tắc cho lệnh đó; đặt lệnh đúng dạng đã cho phép (ví dụ `python3 -I scripts/...`) |
| Notion lỗi | Connector chưa bật hoặc mất kết nối | Vẫn hoàn tất GitHub và dashboard, ghi lỗi vào thông báo |
| Báo cáo thiếu so sánh kỳ trước | Phiên mới chưa có `data/`, `reports/` | Luôn push sau mỗi lần chạy; đầu phiên `git pull` |

---

## 10. Phụ lục

### 10.1 Thuật ngữ
| Thuật ngữ | Nghĩa |
|---|---|
| Actual / Consensus / Previous / Revision | Thực tế / dự báo đồng thuận / kỳ trước / số điều chỉnh |
| Surprise | Actual − Consensus |
| Data Card | Bảng chuẩn ghi một số liệu với đủ trường bắt buộc |
| Tier A/B/C | Mức tin cậy nguồn: chính thức / tổng hợp uy tín / báo chí |
| P1/P2/P3 | Mức ưu tiên thu thập |
| T+0 / T+1 | Trong ngày sự kiện / sáng hôm sau |
| Run | Một lần chạy, lưu trong `runs/<ngày>_<W#>_<tên>/` |

### 10.2 Cấu trúc thư mục
```
macro-monitor/
├── CLAUDE.md            11 quy tắc cứng, tự nạp vào mọi phiên
├── WORKFLOW.md          Quy chuẩn S1–S8, G1–G4, lịch vận hành
├── README.md            Tổng quan và tiến độ
├── docs/HUONG-DAN.md    Tài liệu này
├── .claude/
│   ├── agents/          6 subagent
│   ├── skills/          flash, week-ahead, week-review, monthly-vn, outlook
│   └── settings.json    Quyền chạy tự động
├── scripts/             fetch_vn.py, fetch_ust.py, fetch_alt.py, fetch_fred.sh, backfill_history.py, export_dashboard.py
├── knowledge/           sources, indicators, collection-rules, transmission, report-template
├── data/                history.csv, policy_log.csv, watchlist.md, keypoints.csv
├── reports/             Báo cáo cuối cùng
└── runs/                File trung gian (không đưa lên repo)
```

### 10.3 Lịch vận hành (GMT+7)
| Thời điểm | Việc | Hình thức |
|---|---|---|
| Thứ Hai 07:21 | `/week-ahead` (W2) | Lịch tự động |
| Thứ Bảy 14:08 | `/week-review` (W3) | Lịch tự động |
| Ngày 6 hằng tháng 15:11 | `/monthly-vn` (W4). Tự dừng nếu Cục Thống kê chưa công bố | Lịch tự động |
| Thứ Sáu 08/01/2027 21:05 | `/flash` NFP T12 (W1) + T+1 sáng 09/01 | Lịch một lần |
| Thứ Tư 13/01/2027 21:05 | `/flash` CPI Mỹ T12 (W1) + T+1 sáng 14/01 | Lịch một lần |
| Thứ Năm 31/12/2026 08:41 | Nhắc kiểm tra ngày họp báo quý IV Cục Thống kê (03/01/2027 là Chủ nhật) → dời W4 nếu cần | Lịch một lần |
| Giờ công bố + 30–60 phút (CPI, NFP, PCE Mỹ ~20:30; FOMC ~02:00 → chạy sáng) | `/flash <sự kiện>` (W1) | Đặt lịch một lần cho từng sự kiện |
| Sáng hôm sau W1, ~07:05 | Bước T+1 | Tự đặt ở S7 của W1 |
| Đầu quý / sau FOMC có SEP | `/outlook` (W5) | Đặt lịch một lần |

Repo công khai: không commit khóa API, token hay dữ liệu nhạy cảm; `runs/` luôn để ngoài repo.
