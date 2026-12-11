# Digital Banking Growth, Unit Economics & Verified AI Analyst (TPBank DA Portfolio)

Dự án Data Analyst mô phỏng hệ sinh thái Ngân hàng số (lấy cảm hứng từ TPBank: eKYC App, LiveBank 24/7, QR Pay, ChatPay, Thẻ tín dụng, Tiết kiệm Online) với **>1,06 triệu dòng dữ liệu** trên **7 bảng liên kết**, áp dụng chuẩn **Star Schema**, **Automated Data Quality Checks**, **Unit Economics**, và **AI Text-to-SQL có lớp kiểm chứng (Verification Guardrails)**.

---

## 1. Cấu trúc thư mục dự án

```text
tpbank_digital_banking_project/
├── data/
│   ├── raw/                  # 7 file CSV dữ liệu thô (~1.06M dòng, có ~0.5% dữ liệu bẩn giả lập)
│   ├── warehouse/            # tpbank_dwh.db (SQLite Data Warehouse đã làm sạch & dựng Star Schema)
│   └── marts/                # 4 file CSV tổng hợp sẵn để kéo trực tiếp vào Power BI / Looker Studio
├── scripts/
│   ├── generate_data.py      # Script sinh dữ liệu giả lập chuẩn hành vi ngân hàng số Việt Nam
│   ├── build_warehouse.py    # Nạp CSV -> chạy Star Schema SQL -> chạy Data Quality Audit
│   └── export_bi_marts.py    # Chạy bộ câu hỏi kinh doanh & xuất dữ liệu cho Power BI
├── sql/
│   ├── 01_create_star_schema.sql      # Cleaning, Star Schema (Dim/Fact) & mart_customer_360
│   └── 02_business_analysis_queries.sql # 6 truy vấn phân tích Funnel, Aha! Moment, LTV, Cohort, Ops
└── app/
    └── verified_ai_analyst.py # Prototype AI Text-to-SQL tích hợp Guardrail & Sanity Checks
```

---

## 2. Mô tả 7 tệp dữ liệu đã tạo (`data/raw/`)

| Tệp dữ liệu | Số dòng | Mô tả nghiệp vụ |
| :--- | ---: | :--- |
| `raw_customers.csv` | 25,038 | Hồ sơ khách hàng, kênh mở TK (`eKYC App`, `LiveBank 24/7`, `Referral`, `Digital Ads`, `Partner Merchant QR`), thu nhập, trạng thái KYC. *(Có sẵn 38 dòng trùng lặp, 145 lỗi format thành phố, 25 năm sinh outlier để test Data Cleaning).* |
| `raw_campaigns.csv` | 12 | 12 chiến dịch Acquisition / Activation / Cross-sell / Retention kèm ngân sách & mức thưởng. |
| `raw_campaign_touches.csv` | 27,778 | Lịch sử khách hàng nhận/đổi thưởng từ từng chiến dịch. |
| `raw_app_events.csv` | 396,429 | Log sự kiện trên App/LiveBank (`app_open`, `ekyc_start`, `ekyc_complete`, `qr_scan`, `chatpay_open`...). |
| `raw_transactions.csv` | 576,484 | Giao dịch tài chính (`QR_PAYMENT`, `TRANSFER_P2P`, `CARD_SPEND`, `BILL_PAYMENT`, `CASH_IN_LIVEBANK`...). *(Có sẵn 250 giao dịch âm tiền & 1 sự cố tăng tỷ lệ lỗi `BILL_PAYMENT` tháng 08/2026).* |
| `raw_products_holdings.csv` | 32,582 | Danh mục sản phẩm nắm giữ (`CASA`, `ONLINE_SAVINGS`, `CREDIT_CARD`, `CONSUMER_LOAN`, `EGOLD_INVEST`) & biên lãi suất (spread). |
| `raw_customer_support_tickets.csv` | 4,348 | Ticket CSKH, thời gian xử lý và điểm hài lòng CSAT (1–5). |

---

## 3. Hướng dẫn từng bước thực hành & hoàn thiện Portfolio

### Bước 1: Kiểm tra lại Pipeline dữ liệu & Data Warehouse (Đã chạy sẵn)
Nếu bạn muốn tự chạy lại toàn bộ pipeline trên máy (dùng Python `C:\Users\nguye\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe`):

```powershell
cd d:\TTQT\TTQT\tpbank_digital_banking_project
$PY = "C:\Users\nguye\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe"

# 1. Sinh lại data (nếu muốn tùy chỉnh số lượng)
& $PY scripts\generate_data.py

# 2. Dựng Star Schema + chạy kiểm tra chất lượng dữ liệu (DQ Audit)
& $PY scripts\build_warehouse.py

# 3. Chạy truy vấn phân tích & xuất Mart cho Power BI
& $PY scripts\export_bi_marts.py
```

### Bước 2: Thiết kế Dashboard trên Power BI (3 Trang chuẩn Storytelling)
Bạn có thể nạp trực tiếp 4 file trong `data/marts/` (hoặc kết nối tới các bảng `dim_*`, `fact_*` để thể hiện **Data Modeling trực tiếp trong Power BI Model View**):

1. **Trang 1 – Executive Overview & Acquisition Funnel (Tổng quan & Chất lượng kênh):**
   * **KPI Cards:** Total Verified Users, Activation Rate, Total GMV (Tỷ VND), Net LTV, Credit Card Penetration.
   * **Funnel Chart:** `App Open` → `eKYC Start` → `eKYC Complete` → `First Txn` → `Hit Aha! Moment` → `Cross-sell Product`.
   * **Scatter / Combo Chart theo `acquisition_channel`:** So sánh *Số lượng user* vs *Avg Net LTV* (Làm nổi bật insight: `LiveBank 24/7` chỉ chiếm ~12% user nhưng Avg Net LTV đạt ~3.00M VND, gấp **3.8x** `Digital Ads`).
2. **Trang 2 – Retention, Aha! Moment & Unit Economics (Giữ chân & Tối ưu ngân sách):**
   * **Cohort Heatmap (từ `mart_cohort_retention.csv`):** Tỷ lệ giữ chân theo tháng `M0 -> M6`.
   * **So sánh Aha! Moment (`hit_aha_moment` = 1 vs 0):** User giao dịch $\ge 3$ lần QR/Hóa đơn trong 14 ngày đầu có tỷ lệ mở Thẻ tín dụng **39.76%** (gấp **3.6x** nhóm còn lại) và Avg Net LTV **3.44M VND** (gấp **4.9x**).
   * **Bar Chart `customer_segment` (Gross Revenue vs Promo Cost):** Vạch trần nhóm `Voucher Hunter (Negative ROI)` chiếm **12.81%** user (3,202 người), đốt **465.1 triệu VND** khuyến mãi nhưng mang lại Net LTV âm (**-435.2 triệu VND**).
3. **Trang 3 – Product Operations & Campaign ROI (Vận hành & Chiến dịch):**
   * **Line Chart Failure Rate theo `txn_month` & `transaction_type`:** Phát hiện điểm bất thường tháng **2026-08** khi `BILL_PAYMENT` nhảy vọt tỷ lệ lỗi lên **11.42%** (so với mức nền ~2.3–2.7% các tháng khác).
   * **Table Campaign Performance:** Xếp hạng 12 chiến dịch theo tỷ lệ hút Voucher Hunter và Avg Net LTV.

### Bước 3: Chạy & Demo "Verified AI Analyst" (Điểm nhấn JD)
Chạy chế độ demo (không cần API key) để thấy cách hệ thống AI sinh SQL và **tự động bắt lỗi AI**:

```powershell
& $PY app\verified_ai_analyst.py --demo
```

Hoặc kết nối với **Gemini API thật** (miễn phí lấy key tại Google AI Studio):
```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
& $PY app\verified_ai_analyst.py
```

**Cơ chế kiểm chứng AI (`verify_sql_guardrails` & `verify_result_sanity`) đã cài đặt:**
- Chặn mọi lệnh ghi/xóa (`DROP`, `DELETE`, `UPDATE`) — chỉ cho phép `SELECT`/`WITH`.
- Chặn AI truy vấn thẳng vào bảng `raw_*` chưa làm sạch (bắt buộc qua tầng Star Schema / Mart).
- **Bắt lỗi logic nghiệp vụ (Case 3 trong `--demo`):** Cảnh báo ngay nếu AI tính tổng GMV trên `fact_transactions` mà quên lọc `status = 'SUCCESS'`.
- Kiểm tra cỡ mẫu ($n < 30$) và giá trị `NULL` trước khi kết luận.

### Bước 4 (Khuyến nghị để ăn điểm Cloud): Đưa lên Google BigQuery + Looker Studio
1. Tạo 1 project miễn phí trên Google Cloud (BigQuery Sandbox — không cần thẻ tín dụng).
2. Upload 4 file trong `data/marts/` (hoặc các file `data/raw/`) lên BigQuery Dataset `tpbank_digital_banking`.
3. Chạy lại `sql/01_create_star_schema.sql` trên BigQuery (chỉ cần đổi `STRFTIME`/`JULIANDAY` sang `FORMAT_DATE`/`DATE_DIFF` của BigQuery).
4. Kết nối BigQuery sang Looker Studio để lấy link public gắn vào CV/GitHub.

---

## 4. Kết quả lượng hóa nổi bật (Dùng cho CV & Phỏng vấn)

* **Tăng trưởng chất lượng kênh:** Dù `Digital Ads` đem về 24% lượng user, nhóm `LiveBank 24/7` mới là kênh hiệu quả nhất với **Avg Net LTV ~3.00M VND** và tỷ lệ mở thẻ tín dụng **30.33%** (cao gấp 2.5–3.8x Digital Ads).
* **Đòn bẩy kích hoạt (Aha! Moment):** Khách hàng đạt mốc $\ge 3$ giao dịch `QR_PAYMENT`/`BILL_PAYMENT` trong 14 ngày đầu đạt tỷ lệ active sau 60 ngày là **74.32%** (vs 46.27%), tỷ lệ mở Tiết kiệm Online **34.61%** (vs 8.67%) và Net LTV gấp **4.9 lần**.
* **Đề xuất tiết kiệm chi phí khuyến mãi:** Cắt giảm hoặc đặt điều kiện giữ chân cho các chiến dịch thu hút `Voucher Hunter` (hiện chiếm 12.81% user và gây lỗ ròng **~435 triệu VND** trên tập mẫu 25K user) để tái phân bổ sang chiến dịch kích hoạt 14 ngày đầu (`CMP_005`, `CMP_006`).
* **Giám sát vận hành:** Phát hiện sớm sự cố tỷ lệ lỗi `BILL_PAYMENT` tăng bất thường lên **11.42%** trong tháng **08/2026** (gấp 4.5 lần mức nền) để phối hợp đội Product/IT xử lý kịp thời.
