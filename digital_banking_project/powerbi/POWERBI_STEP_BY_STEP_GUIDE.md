# Hướng dẫn làm Dashboard Power BI từ A–Z (Kèm giải thích nghiệp vụ)

Tài liệu này hướng dẫn bạn từng bước dựng file Power BI hoàn chỉnh (`.pbix`) cho **Project 1 – Digital Banking Growth & Unit Economics**, sử dụng sẵn bộ theme tím TPBank ([tpbank_theme.json](file:///d:/TTQT/TTQT/tpbank_digital_banking_project/powerbi/tpbank_theme.json)), Power Query ([01_power_query_m.pq](file:///d:/TTQT/TTQT/tpbank_digital_banking_project/powerbi/01_power_query_m.pq)), và bộ DAX ([02_dax_measures.dax](file:///d:/TTQT/TTQT/tpbank_digital_banking_project/powerbi/02_dax_measures.dax)).

---

## BƯỚC 1: Cài Theme tím TPBank (Tạo nhận diện thương hiệu ngay từ đầu)

* **Vì sao làm bước này?** Khi nhà tuyển dụng TPBank mở file `.pbix` hoặc xem ảnh chụp dashboard, tông màu **Tím (`#5B2D90`) – Cam (`#FF7A00`)** đồng bộ với thương hiệu TPBank tạo ấn tượng "đây là sản phẩm làm riêng cho ngân hàng" thay vì template xanh mặc định của Power BI.
* **Cách làm:**
  1. Mở Power BI Desktop → chọn **Blank report**.
  2. Vào tab **View** trên thanh công cụ → bấm mũi tên mở rộng mục **Themes** → chọn **Browse for themes**.
  3. Chọn file `d:\TTQT\TTQT\tpbank_digital_banking_project\powerbi\tpbank_theme.json` → bấm **Open**.
  4. Lưu file ngay thành `TPBank_Digital_Banking_Growth.pbix`.

---

## BƯỚC 2: Nạp 7 bảng dữ liệu & Dựng tầng Power Query

* **Vì sao làm bước này?** Thay vì chỉ load 1 file phẳng như sinh viên hay làm, ta load **2 bảng Dimension (`dim_channel`, `dim_month`)** và **5 bảng Fact/Mart** để thiết kế đúng chuẩn **Star Schema** trên Power BI.
* **Cách làm (Nhanh nhất bằng GUI, hoặc dùng file `.pq`):**
  * **Cách dễ nhất:**
    1. Vào **Home → Get data → Text/CSV**.
    2. Lần lượt nạp cả **7 file** trong `d:\TTQT\TTQT\tpbank_digital_banking_project\data\marts\`:
       - `dim_channel.csv`
       - `dim_month.csv`
       - `mart_customer_360.csv`
       - `mart_monthly_txn_summary.csv`
       - `mart_onboarding_funnel.csv`
       - `mart_cohort_retention.csv`
       - `mart_campaign_performance.csv`
    3. Bấm **Transform Data** để mở **Power Query Editor**.
    4. Trong Power Query Editor:
       - Chọn bảng `mart_customer_360` → vào tab **Add Column → Conditional Column** → đặt tên cột mới là `Aha_Status_Label`:
         - If `hit_aha_moment` equals `1` → `"Hit Aha! (>=3 QR/Bill 14d)"`
         - Else → `"Below Aha! (<3 txns)"`
       - Chọn bảng `mart_cohort_retention` → vào tab **Add Column → Custom Column** → đặt tên `MOB_Label`, công thức: `"M" & Text.From([month_number])`.
    5. Kiểm tra kiểu dữ liệu (số nguyên `Whole Number`, số thập phân `Decimal Number`, ngày `Date`) rồi bấm **Close & Apply**.
  * *(Tùy chọn nâng cao)*: Nếu muốn dùng tham số đường dẫn động (`pMartsFolder`), bạn tạo Parameter `pMartsFolder` trong Power Query rồi copy từng đoạn trong [01_power_query_m.pq](file:///d:/TTQT/TTQT/tpbank_digital_banking_project/powerbi/01_power_query_m.pq) vào **Advanced Editor**.

---

## BƯỚC 3: Thiết kế Star Schema trong Model View (Cực kỳ hay bị hỏi khi phỏng vấn!)

* **Vì sao làm bước này?** Nếu nối thẳng `mart_customer_360` với `mart_monthly_txn_summary` qua `acquisition_channel`, Power BI sẽ báo quan hệ **Many-to-Many (`*:*`)** — dễ gây sai số và chậm. Khi nối qua bảng trung gian `dim_channel` và `dim_month`, toàn bộ mô hình trở thành **One-to-Many (`1:*`) một chiều (Single filter direction)** chuẩn Best Practice.
* **Cách làm:**
  1. Chuyển sang **Model view** (biểu tượng 3 hình vuông nối nhau ở thanh bên trái).
  2. Kéo nối đúng **6 đường quan hệ `1:*` (Single)** sau:
     - `dim_channel[acquisition_channel]` ──(`1:*`)──▶ `mart_customer_360[acquisition_channel]`
     - `dim_channel[acquisition_channel]` ──(`1:*`)──▶ `mart_monthly_txn_summary[acquisition_channel]`
     - `dim_channel[acquisition_channel]` ──(`1:*`)──▶ `mart_onboarding_funnel[acquisition_channel]`
     - `dim_month[year_month]` ──(`1:*`)──▶ `mart_customer_360[cohort_month]`
     - `dim_month[year_month]` ──(`1:*`)──▶ `mart_monthly_txn_summary[txn_month]`
     - `dim_month[year_month]` ──(`1:*`)──▶ `mart_cohort_retention[cohort_month]`
  3. Để bảng `mart_campaign_performance` đứng độc lập (vì nó đã tổng hợp theo từng chiến dịch).
  4. **Chỉnh Sort Order (Rất quan trọng để biểu đồ không bị xếp lộn chữ cái):**
     - Qua **Table view** → chọn bảng `mart_onboarding_funnel` → click cột `funnel_step` → **Column tools → Sort by column → `step_order`**.
     - Chọn bảng `mart_cohort_retention` → click cột `MOB_Label` → **Column tools → Sort by column → `month_number`**.

---

## BƯỚC 4: Tạo bảng `_Measures` & Copy-Paste bộ công thức DAX

* **Vì sao làm bước này?** Gom toàn bộ DAX vào một bảng riêng `_Measures` giúp mô hình sạch sẽ, dễ bảo trì, và cho thấy tư duy tổ chức code chuyên nghiệp (DAX dùng `VAR ... RETURN` và `DIVIDE(..., 0)` tránh lỗi chia cho 0).
* **Cách làm:**
  1. Vào tab **Home → Enter Data** → đặt tên bảng là `_Measures` → bấm **Load**.
  2. Chuột phải vào bảng `_Measures` → **New measure** → mở file [02_dax_measures.dax](file:///d:/TTQT/TTQT/tpbank_digital_banking_project/powerbi/02_dax_measures.dax), copy lần lượt từng công thức vào thanh công thức và nhấn Enter.
  3. **Định dạng số (Format)** ngay khi tạo xong:
     - Các measure có đuôi `%`: chọn **Percentage**, `1` hoặc `2` chữ số thập phân.
     - Các measure tiền tệ (`Bn VND`, `M VND`): chọn **Decimal number**, `2` chữ số thập phân (hoặc `1` chữ số).
     - `Aha! LTV Lift (x)`: Format kiểu `0.0"x"` (sẽ hiển thị đẹp thành `4.9x`!).
  4. Sau khi tạo xong các measure, chuột phải vào `Column1` trong `_Measures` → **Hide** (lúc này icon bảng `_Measures` sẽ biến thành biểu tượng máy tính màu tím rất chuyên nghiệp).

---

## BƯỚC 5: Dựng 3 Trang Dashboard Chuẩn Storytelling

### TRANG 1: `Executive Growth & Channel Quality` (Tổng quan & Chất lượng kênh)
* **Câu chuyện muốn kể:** *"Đừng chỉ chạy theo số lượng user rẻ từ Digital Ads — kênh LiveBank 24/7 tuy ít user hơn nhưng mang lại Net LTV gấp 3,8 lần và tỷ lệ mở thẻ tín dụng cao nhất."*

* **Bố cục (Layout gợi ý trên khung 16:9):**
  1. **Header (Trên cùng):** Text box tiêu đề `"TPBank Digital Banking | Growth, Funnel & Channel Quality"` + 2 Slicer ngang (`dim_channel[channel_group]` và `mart_customer_360[city]`).
  2. **Hàng 5 KPI Cards (Dưới Header):**
     - `Total Users` (25K)
     - `KYC Pass Rate %` (90.5%)
     - `Activation Rate %` (79.8%)
     - `Successful GMV (Bn VND)`
     - `Total Net LTV (Bn VND)`
  3. **Bên trái (45% chiều ngang) — Funnel Chart:**
     - Visual: **Funnel**
     - Category: `mart_onboarding_funnel[funnel_step]`
     - Values: `[Funnel Users]`
     - *Giải thích:* Nhìn phát thấy ngay tỷ lệ rơi giữa `First Transaction` → `Hit Aha! Moment` → `Cross-sell Product` (đây chính là nút thắt tăng trưởng!).
  4. **Bên phải (55% chiều ngang) — Line and Clustered Column Chart (So sánh Lượng vs Chất):**
     - X-axis: `dim_channel[acquisition_channel]`
     - Column y-axis: `[Total Users]`
     - Line y-axis: `[Avg Net LTV (M VND)]`
     - *Giải thích:* Đường Line vọt lên cao nhất ở `LiveBank 24/7` (~3.00M VND) dù cột User thấp hơn hẳn `eKYC App` và `Digital Ads`.
  5. **Góc dưới bên phải — Clustered Bar Chart (Cross-sell theo kênh):**
     - Y-axis: `dim_channel[acquisition_channel]`
     - X-axis: `[Credit Card Penetration %]` và `[Online Savings Penetration %]`

---

### TRANG 2: `Aha! Moment, Retention & Unit Economics` (Giữ chân & Tối ưu ngân sách)
* **Câu chuyện muốn kể:** *"Nếu thúc đẩy user đạt 'Aha! Moment' ($\ge 3$ giao dịch QR/Hóa đơn trong 14 ngày đầu), Net LTV tăng gấp 4,9 lần. Ngược lại, nhóm Voucher Hunter đang làm thất thoát ~465 triệu VND ngân sách khuyến mãi."*

* **Bố cục:**
  1. **Hàng 4 KPI Cards:**
     - `Aha! Hit Rate %`
     - `Aha! LTV Lift (x)` *(hiển thị `4.9x`)*
     - `Voucher Hunter Share %` *(12.8%)*
     - `Voucher Hunter Promo Burn (M VND)` *(465.1M)*
  2. **Góc trên trái — Clustered Column Chart (Tác động của Aha! Moment):**
     - X-axis: `mart_customer_360[Aha_Status_Label]`
     - Y-axis: `[Active Last 60D %]`, `[Credit Card Penetration %]`, `[Online Savings Penetration %]`
     - *(Hoặc dùng 2 chart cạnh nhau: 1 chart so sánh tỷ lệ % giữ chân/cross-sell, 1 chart so sánh `[Avg Net LTV (M VND)]`)*.
  3. **Góc trên phải — Clustered Bar Chart (Unit Economics theo phân khúc):**
     - Y-axis: `mart_customer_360[customer_segment]`
     - X-axis: `[Gross Revenue (Bn VND)]` và `[Promo & Cashback Cost (Bn VND)]`
     - *Mẹo hay:* Tô màu nổi bật cho `Voucher Hunter (Negative ROI)` bằng Conditional Formatting để sếp thấy ngay cột chi phí khuyến mãi lấn át hoàn toàn cột doanh thu!
  4. **Nửa dưới (Full width) — Matrix (Cohort Retention Heatmap):**
     - Rows: `mart_cohort_retention[cohort_month]`
     - Columns: `mart_cohort_retention[MOB_Label]` (`M0` → `M6`)
     - Values: `[Cohort Retention Rate %]`
     - Bật **Conditional formatting → Background color** cho Values (từ Tím nhạt `#F4ECF7` đến Tím đậm `#5B2D90`) → bạn có ngay một **Cohort Heatmap chuẩn Product Analytics**!

---

### TRANG 3: `Operations Friction & Campaign ROI` (Vận hành & Hiệu quả chiến dịch)
* **Câu chuyện muốn kể:** *"Phát hiện kịp thời sự cố kỹ thuật làm tỷ lệ lỗi `BILL_PAYMENT` vọt lên 11,42% vào tháng 08/2026; đồng thời nhận diện các chiến dịch hút nhiều Voucher Hunter nhất để điều chỉnh thể lệ."*

* **Bố cục:**
  1. **Hàng 4 KPI Cards:**
     - `Total Txn Volume`
     - `Successful GMV (Bn VND)`
     - `Txn Failure Rate %`
     - `Bill Payment Failure Rate %`
  2. **Nửa trên trái — Line Chart (Giám sát lỗi vận hành theo tháng):**
     - X-axis: `dim_month[year_month]`
     - Legend: `mart_monthly_txn_summary[transaction_type]` *(lọc Top 3: `BILL_PAYMENT`, `QR_PAYMENT`, `TRANSFER_P2P`)*
     - Y-axis: `[Txn Failure Rate %]`
     - *Điểm nhấn:* Đường `BILL_PAYMENT` có một đỉnh nhọn vọt lên **11,42%** ở `2026-08` — thêm **Text Callout / Shape** khoanh tròn đỉnh này kèm ghi chú *"Q3 Operational Incident: Android Bill Pay Spike"*.
  3. **Nửa trên phải — Scatter Chart (Đánh giá Campaign ROI):**
     - Values: `mart_campaign_performance[campaign_name]`
     - X-axis: `mart_campaign_performance[voucher_hunter_share_pct]`
     - Y-axis: `mart_campaign_performance[avg_participant_net_ltv_vnd]`
     - Size: `mart_campaign_performance[reward_spent_m_vnd]`
     - Legend: `mart_campaign_performance[campaign_type]`
  4. **Nửa dưới — Table (Chi tiết hiệu quả 12 chiến dịch):**
     - Kéo các cột của `mart_campaign_performance`: `campaign_name`, `campaign_type`, `reached_users`, `rewarded_users`, `reward_spent_m_vnd`, `voucher_hunter_share_pct`, `avg_participant_net_ltv_vnd`.
     - Bật **Data bars** cho `reward_spent_m_vnd` và **Background color** (từ Xanh → Đỏ) cho `voucher_hunter_share_pct`.

---

## BƯỚC 6: Kiểm tra chéo số liệu (Self-QA trước khi xuất PDF / chụp ảnh Portfolio)

Trước khi coi là xong, hãy kiểm tra 4 con số sau trên dashboard của bạn có khớp với SQL gốc không:
1. Tổng user (`Total Users`) = **25.000** (không bị double-count).
2. `LiveBank 24/7` Avg Net LTV (all users) = **~3,00M VND** (hoặc **3,11M VND** nếu lọc `kyc_status = "Verified"`).
3. `Aha! LTV Lift (x)` (khi lọc Verified) = **~4,9x** (`3,44M / 0,70M`).
4. `Bill Payment Failure Rate %` tại tháng `2026-08` = **11,42%**.

Nếu cả 4 số khớp chính xác → **Model View và DAX của bạn đã chuẩn 100%!**
