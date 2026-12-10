# Quy tắc thu thập dùng chung (bắt buộc cho mọi collector)

Rút ra từ lần chạy thử W3 ngày 16/11/2026. Mọi collector đọc file này trước khi tìm kiếm.

## 1. Phân công – mỗi số liệu chỉ một chủ sở hữu
| Nhóm | Chủ sở hữu duy nhất |
|---|---|
| Mọi **giá thị trường**: UST, DXY, FX (USD/VND trung tâm, NHTM, tự do), lãi suất liên NH, lợi suất TPCP VN, chứng khoán, vàng, dầu, FedWatch | `market-monitor` |
| **Công cụ & quyết định chính sách**: lãi suất điều hành, DTBB, OMO/tín phiếu (khối lượng, lãi suất trúng), room tín dụng, văn bản; Fed/ECB/PBoC/BoJ/OPEC+; thu chi NSNN, đầu tư công, thuế, đấu thầu TPCP | `policy-tracker` |
| **Kinh tế thực VN**: GDP, CPI, lạm phát cơ bản, IIP, bán lẻ, PMI, XNK, FDI, tăng trưởng tín dụng & huy động (số liệu thống kê) | `vn-data-collector` |
| **Kinh tế thực Mỹ & quốc tế**: lạm phát, việc làm, tăng trưởng, nhà ở, PMI/Ifo/TQ, EIA | `global-data-collector` |
Không thu thập số thuộc agent khác. Nếu cần làm bối cảnh, ghi "xem file của <agent>".

## 2. Thứ tự nguồn & công cụ
> **Giới hạn môi trường (xác nhận 29/11/2026):** công cụ WebFetch của subagent KHÔNG đi qua proxy → mọi host báo `ENOTFOUND`, kể cả host đã cho phép. `curl` qua proxy thì truy cập được. Vì vậy dữ liệu có cấu trúc (FRED, Fed, bài gốc CafeF/VnEconomy) do **orchestrator lấy ở bước S2.0** bằng `scripts/fetch_fred.sh` và `curl`, ghi vào `02_raw_fred.md`. Collector: **không tốn lượt cho WebFetch**; đọc `02_raw_fred.md` trước, không tìm lại các số đã có ở đó, dùng WebSearch cho phần còn lại.

**Bản đồ nguồn có cấu trúc (S2.0, orchestrator):**
| Dữ liệu | Script / nguồn | Tier |
|---|---|---|
| Lợi suất UST mọi kỳ hạn (cuối ngày, sớm hơn FRED 1 ngày) | `scripts/fetch_ust.py` (home.treasury.gov Daily Par Yield Curve CSV) | A |
| UST, USD, dầu, S&P, claims, CPI/PCE/NFP… Mỹ | `scripts/fetch_fred.sh` (FRED CSV) | A |
| Giá USD Vietcombank theo ngày | `scripts/fetch_vn.py` → API vietcombank.com.vn | A |
| VN-Index, thanh khoản, khối ngoại ròng theo ngày | `scripts/fetch_vn.py` → API lịch sử CafeF (có tự kiểm tra tham chiếu/đóng cửa) | B |
| OMO, tín phiếu, liên NH VND/USD, tỷ giá trung tâm, hoán đổi | `scripts/fetch_vn.py` → bản tin tuần Thời báo Ngân hàng qua tag CafeF "thi-truong-mo" (đăng thứ Hai) | B |
| CPI, IIP, XNK, FDI, bán lẻ tháng | PDF Cục Thống kê (curl nso.gov.vn) | A |
| Bài báo CafeF | Ngày đăng = mã bài `188YYMMDD…` → kiểm tra năm không cần đọc nội dung | – |
Không truy cập được: sbv.gov.vn (chặn bot), bls.gov (403), WebFetch của subagent.
**Collector KHÔNG tìm lại các số đã có trong `vn_structured.md` / `02_raw_fred.md`.**

1. **Nguồn có cấu trúc trước** (do orchestrator lấy ở S2.0): FRED CSV `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES>&cosd=YYYY-MM-DD&coed=YYYY-MM-DD` (DGS2, DGS10, DTWEXBGS, DCOILBRENTEU, SP500, ICSA, CPIAUCSL, PAYEMS…); trang gốc BLS/DOL/Fed/NHNN/NSO.
2. WebSearch sau, chỉ khi bước 1 thất bại. Ghi rõ "chỉ có tóm tắt tìm kiếm" → mặc định Tier C.
3. Ghi kết quả WebFetch theo từng host (được / bị chặn) trong mục ghi chú.

## 3. Kiểm tra bắt buộc trước khi ghi một con số
- **Năm:** nguồn phải nêu rõ năm hiện tại (trong URL, tiêu đề hoặc nội dung). Không rõ năm → không dùng.
- **Thứ trong tuần:** ngày giao dịch phải là thứ Hai–thứ Sáu của đúng năm (ví dụ "5–9/11 là thứ Hai–thứ Sáu" chỉ đúng với năm 2018, không đúng 2026).
- **Biên hợp lý:** so với mức gần nhất đã biết (history.csv hoặc số đã xác nhận trong run). Lệch bất thường (tỷ giá lệch > 3%, VN-Index lệch > 10%, lợi suất lệch > 50 bp so với tuần trước) → nghi sai năm, cần nguồn thứ hai. **Biên hợp lý chỉ để nghi vấn, không để loại:** nếu nguồn ghi rõ năm 2026 ủng hộ con số, gắn ⚠️ và giải thích, không gắn ❌. (Bài học 16/11: UST 10Y 5,15% ngày 13/11 bị loại nhầm vì nằm ngoài biên.)
- **Bài nhận định ≠ số thực tế:** bài "nhận định/preview/dự báo" không dùng làm số đóng cửa.
- **Số liệu định kỳ hằng năm (XNK Trung Quốc, CPI tháng…):** đưa số kỳ trước của năm hiện tại vào truy vấn (ví dụ "after 35.2% October") để tránh kết quả cùng tháng năm trước; cẩn thận định dạng ngày "12/08" (tháng 8) vs "8/12".
- **Ngày giao dịch phải là ngày làm việc:** kiểm tra thứ trong tuần cho mọi ngày ghi vào `data/` (bài học 06/12: ngày hoán đổi ghi 14/11/2026 là thứ Bảy).
- **Infographic PDF:** khi đọc số từ infographic (ví dụ PDF Cục Thống kê), xác định số thuộc nhãn nào bằng tọa độ (`pdftotext -bbox`), không theo thứ tự dòng (bài học 06/12: IIP 11T đọc nhầm 11,6% thay vì 13,0%).
- **Kiến thức nền có thể lỗi thời:** tin số liệu tìm được có năm rõ ràng hơn trí nhớ; không "sửa" số theo trí nhớ.

## 4. Data Card chuẩn (thay thế bản cũ)
```
| Quốc gia | Chỉ số | Kỳ | Loại kỳ | Phạm vi | Đơn vị | Actual | Consensus | Previous | Revised prev. | Surprise | Nguồn 1 | Nguồn 2 | Số nguồn khớp | Tier | Ngày công bố |
```
- **Loại kỳ:** Tháng / Lũy kế (n tháng) / Quý / Tuần / Ngày. Với lũy kế, Previous = lũy kế cùng kỳ năm trước hoặc lũy kế tháng trước (ghi rõ).
- **Phạm vi:** `Trong tuần` (công bố trong cửa sổ) / `Bối cảnh` (công bố trước) / `Tuần sau` (chưa công bố – không tìm số).
- **Previous:** khi history.csv trống, được lấy từ nguồn của kỳ trước (ghi nguồn).
- **Consensus:** Mỹ – ưu tiên Reuters/Dow Jones/Bloomberg poll qua tin tức; lệch giữa nguồn thì ghi khoảng (ví dụ 0,2–0,3%). **Việt Nam: mặc định N/A, không tốn truy vấn.**
- **Số tự tính:** cho phép, gắn `[tự tính: công thức]`.

## 5. Ngân sách & ưu tiên
- Hoàn thành **ít nhất 70% ngân sách** trước khi kết luận "không tìm được" cho mục P1 (bài học 29/11: market-monitor dừng sau 6/25 lượt).
- Ngân sách mặc định: **25 lượt tool** mỗi collector (giới hạn hạn mức gói khi chạy 4 agent song song).
- Làm theo thứ tự **P1 → P2 → P3** do orchestrator ghi trong `01_scope.md`. Hết ngân sách thì dừng và liệt kê mục chưa làm.
- Một ngôn ngữ trước (tiếng Việt cho nguồn VN, tiếng Anh cho nguồn quốc tế); chỉ đổi ngôn ngữ khi truy vấn đầu thất bại.
- Ghi file đầu ra **sớm và cập nhật dần** (không đợi cuối) để không mất dữ liệu khi bị ngắt.
