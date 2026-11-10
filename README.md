# FMCG Retail Data Warehouse

## 1. Giới thiệu

Tiểu luận chuyên ngành với đề tài:

> **Xây dựng hệ thống kho dữ liệu bán lẻ FMCG phục vụ phân tích doanh số, giá bán và hiệu quả khuyến mãi**

Dự án sử dụng bộ dữ liệu **dunnhumby – The Complete Journey**, theo phiên bản được phân phối trong dự án R `completejourney`.

Hệ thống đã tiếp nhận dữ liệu nguồn, kiểm tra chất lượng và thực hiện ETL vào kho dữ liệu PostgreSQL. Các bước tiếp theo gồm điều phối bằng Airflow, xây dựng Data Mart và dashboard Power BI.

Đề tài được thực hiện theo hình thức cá nhân.

| MSSV     | Họ và tên          |
| -------- | ------------------ |
| 23133006 | Phạm Trần Quốc Bảo |

## 2. Mục tiêu

* Khảo sát cấu trúc và chất lượng dữ liệu.
* Xác định phạm vi sản phẩm FMCG.
* Thiết kế kho dữ liệu phục vụ nhiều nghiệp vụ liên quan.
* Xây dựng ETL có khả năng chạy lại và đối soát.
* Phân tích doanh số, giá trị bán trên đơn vị và các khoản giảm giá.
* So sánh kết quả bán hàng theo trưng bày và quảng cáo.
* Thống kê hộ nhận chiến dịch và sử dụng coupon.
* Xây dựng dashboard Power BI.

## 3. Dữ liệu nguồn

Dữ liệu được lưu tại `data/raw/complete_journey/`.

| Tệp                         |    Số dòng | Nội dung                                  |
| --------------------------- | ---------: | ----------------------------------------- |
| `transactions.rds`          |  1.469.307 | Giao dịch mua sản phẩm                    |
| `promotions.rds`            | 20.940.529 | Trưng bày và quảng cáo                    |
| `products.rda`              |     92.331 | Danh mục sản phẩm                         |
| `demographics.rda`          |        801 | Nhân khẩu học của một phần hộ gia đình    |
| `campaigns.rda`             |      6.589 | Hộ gia đình nhận chiến dịch               |
| `campaign_descriptions.rda` |         27 | Mô tả chiến dịch                          |
| `coupons.rda`               |    116.204 | Coupon áp dụng cho sản phẩm và chiến dịch |
| `coupon_redemptions.rda`    |      2.102 | Ghi nhận sử dụng coupon                   |

Các số liệu trên là quy mô nguồn trước khi lọc FMCG và xử lý chất lượng.

Bảng giao dịch có:

* 155.848 giỏ hàng phân biệt.
* 2.469 hộ gia đình.
* 457 mã cửa hàng.
* 68.509 mã sản phẩm.
* Ngày giao dịch từ 01/01/2017 đến 31/12/2017 theo múi giờ America/New_York.
* Tuần nguồn có giá trị từ 1 đến 53, khớp quy tắc `%W + 1`
  khi tính trên ngày giao dịch theo múi giờ này.

Một số timestamp khi hiển thị theo UTC thuộc ngày 01/01/2018,
nhưng vẫn thuộc ngày 31/12/2017 tại America/New_York.
Hệ thống sử dụng ngày theo America/New_York để phân tích bán hàng.

Nguồn tham khảo:

* [dunnhumby Source Files](https://www.dunnhumby.com/source-files/)
* [completejourney](https://bradleyboehmke.github.io/completejourney/)
* [User Guide](https://bradleyboehmke.github.io/completejourney/articles/completejourney.html)
* [Thư mục dữ liệu](https://github.com/bradleyboehmke/completejourney/tree/master/data)

## 4. Phạm vi

### Trong phạm vi

* Khảo sát nguồn và xây dựng Data Dictionary.
* Kiểm tra chất lượng, ánh xạ khóa và đối soát dữ liệu.
* Xác định các sản phẩm thuộc FMCG.
* Thiết kế Staging, Data Warehouse, Data Mart và audit.
* Phân tích bán hàng theo thời gian, sản phẩm và mã cửa hàng.
* Phân tích giá trị bán bình quân trên đơn vị và từng khoản giảm giá.
* So sánh bán hàng theo thông tin trưng bày, quảng cáo.
* Thống kê chiến dịch và sử dụng coupon.
* Xây dựng dashboard và đánh giá pipeline.

### Ngoài phạm vi

* Dự báo và Machine Learning.
* Khai phá giỏ hàng và RFM.
* Phân tích khách hàng cá nhân.
* Tính lợi nhuận hoặc ROI khi thiếu chi phí.
* Khẳng định tác động nhân quả của khuyến mãi.
* Phân tích địa lý cửa hàng khi chưa có dữ liệu bổ sung.
* Khái quát kết quả cho toàn bộ thị trường FMCG hoặc Việt Nam.

Bán hàng và giá được phân tích trong phạm vi FMCG đã chọn. Chỉ số chiến dịch–coupon hiện dùng toàn bộ nguồn liên quan và phải ghi rõ phạm vi, vì bản ghi sử dụng coupon không xác định sản phẩm thực tế đã mua.

## 5. Kiến trúc hệ thống

Các tệp RDA/RDS được đọc bằng Python và nạp vào PostgreSQL Staging. ETL thực hiện kiểm tra, chuẩn hóa, xác định phạm vi và ánh xạ khóa trước khi nạp Data Warehouse.

Đã triển khai luồng Raw → Staging → Data Warehouse;
schema `audit` lưu trạng thái và kết quả kiểm tra.

Apache Airflow, Data Mart và Power BI là các thành phần sẽ triển khai
ở giai đoạn tiếp theo. Schema `mart` đã được tạo nhưng chưa có
các bảng hoặc view phục vụ phân tích.

| Schema    | Vai trò                               |
| --------- | ------------------------------------- |
| `staging` | Dữ liệu gần nguồn và metadata lần nạp |
| `dw`      | Fact, Dimension và bảng liên kết      |
| `mart`    | Dữ liệu phục vụ các nhóm KPI          |
| `audit`   | Nhật ký, lỗi và kết quả đối soát      |

Chi tiết xem `docs/architecture/high_level_architecture.md`.

## 6. Mô hình kho dữ liệu

Mô hình gồm **3 bảng Fact, 7 bảng Dimension và 2 bảng Bridge**.
Các Fact dùng chung Dimension để phục vụ phân tích ở những mức chi tiết khác nhau.

### 6.1. Các bảng Fact

| Bảng | Một dòng biểu diễn |
|---|---|
| `fact_sales` | Một sản phẩm trong một giỏ hàng |
| `fact_promotion_weekly` | Thông tin trưng bày và quảng cáo của một sản phẩm tại một cửa hàng trong một tuần |
| `fact_coupon_redemption` | Một bản ghi sử dụng coupon theo hộ gia đình–coupon–chiến dịch–ngày |

`fact_sales` và `fact_promotion_weekly` chỉ chứa sản phẩm thuộc IN_SCOPE
theo phiên bản phân loại FMCG đã chọn.

`fact_coupon_redemption` giữ toàn bộ bản ghi sử dụng coupon nguồn.
Không tự xác định sản phẩm được mua từ danh sách sản phẩm đủ điều kiện dùng coupon.

### 6.2. Các bảng Dimension

| Bảng | Nội dung |
|---|---|
| `dim_product` | Sản phẩm, ngành hàng, quy cách và trạng thái phân loại FMCG |
| `dim_household` | Mã hộ gia đình và thông tin nhân khẩu học nếu có |
| `dim_store` | Mã cửa hàng |
| `dim_date` | Ngày và các thuộc tính lịch |
| `dim_week` | Tuần nguồn và khoảng ngày tương ứng |
| `dim_campaign` | Chiến dịch, loại chiến dịch và thời gian diễn ra |
| `dim_coupon` | Coupon được định danh bằng cặp campaign_id–coupon_upc |

### 6.3. Các bảng Bridge

| Bảng | Quan hệ |
|---|---|
| `bridge_campaign_household` | Chiến dịch–hộ gia đình nhận chiến dịch |
| `bridge_coupon_product` | Coupon–sản phẩm đủ điều kiện áp dụng |

Chiến dịch của coupon được xác định qua `dim_coupon.campaign_key`.

Không nối trực tiếp bảng Bridge vào Fact rồi cộng số đo nếu phép nối
làm nhân bản dữ liệu.

Thiết kế chi tiết được trình bày tại `docs/architecture/dimensional_model.md`.
## 7. Data Mart và dashboard

Các Data Mart dưới đây thuộc thiết kế dự kiến, chưa được triển khai.

| Data Mart                 | Nội dung                                           |
| ------------------------- | -------------------------------------------------- |
| `mart_sales_overview`     | Giá trị bán, giỏ hàng, hộ mua và đóng góp doanh số |
| `mart_price_analysis`     | Giá trị bán trên đơn vị và các khoản giảm giá      |
| `mart_promotion_analysis` | Mức bao phủ và so sánh trưng bày/quảng cáo         |
| `mart_campaign_coupon`    | Hộ nhận chiến dịch và sử dụng coupon               |

Dashboard Power BI sẽ được xây dựng sau khi hoàn thiện Data Mart.
Định nghĩa chi tiết nằm trong `docs/requirements/kpi_definitions.md`.

## 8. Công nghệ sử dụng và kế hoạch triển khai

| Công nghệ        | Vai trò                                  |
| ---------------- | ---------------------------------------- |
| Python, pandas   | Đọc, khảo sát và biến đổi dữ liệu        |
| pyreadr          | Đọc các tệp RDA/RDS                      |
| PostgreSQL       | Staging, kho dữ liệu, Data Mart và audit |
| Apache Airflow   | Điều phối ETL                            |
| Docker Compose   | Quản lý các dịch vụ cục bộ               |
| Power BI Desktop | Xây dựng báo cáo và dashboard            |
| Git, GitHub      | Quản lý phiên bản và tiến độ             |

Môi trường Python sử dụng `.venv`. Các thư viện được khai báo trong
`requirements.txt`; phiên bản môi trường đã cài được ghi trong
`requirements-lock.txt`. PostgreSQL được triển khai bằng Docker Compose.
Airflow và Power BI thuộc các giai đoạn tiếp theo.

## 9. Cấu trúc thư mục

| Đường dẫn                    | Nội dung                              |
| ---------------------------- | ------------------------------------- |
| `data/raw/complete_journey/` | Tám tệp nguồn nguyên bản              |
| `data/raw/README.md`         | Hướng dẫn chuẩn bị dữ liệu            |
| `data/landing/`              | Bản chuyển đổi trung gian nếu cần     |
| `docs/dataset/`              | Nguồn, kiểm kê, từ điển và chất lượng |
| `docs/requirements/`         | Phạm vi, câu hỏi nghiệp vụ và KPI     |
| `docs/architecture/`         | Kiến trúc hệ thống                    |
| `docs/project/`              | Kế hoạch và tiến độ                   |
| `src/`                       | Mã nguồn xử lý dữ liệu                |
| `sql/`                       | DDL, truy vấn và Data Mart            |
| `airflow/`                   | DAG và cấu hình liên quan             |
| `dashboard/`                 | Tệp Power BI và tài liệu dashboard    |

## 10. Chất lượng dữ liệu và giới hạn

Các vấn đề dưới đây đã được nhận diện. ETL đã áp dụng quy tắc
loại trùng, tổng hợp, giữ giá trị thiếu hoặc gắn cờ phù hợp;
các giới hạn của nguồn vẫn cần được xét khi phân tích.

* Giao dịch có số lượng hoặc giá trị bán bằng 0.
* Mã sản phẩm không khớp danh mục.
* Coupon trùng dòng.
* Nhiều dòng khuyến mãi trên cùng sản phẩm–cửa hàng–tuần.
* Thiếu quy cách và một số thuộc tính sản phẩm.
* Nhân khẩu học chỉ bao phủ một phần hộ.
* Phạm vi cửa hàng của giao dịch và khuyến mãi khác nhau.
* Công thức giá cần phân biệt giá trị nhà bán lẻ nhận và tiền khách trả.


Số liệu và hướng xử lý được quản lý tập trung trong `docs/dataset/data_quality_findings.md`.

## 11. Trạng thái hiện tại

Đã hoàn thành **Giai đoạn 4 – Xây dựng ETL và nạp kho dữ liệu**.
Chuẩn bị chuyển sang Giai đoạn 5 – Điều phối bằng Apache Airflow.

Các kết quả đã thực hiện:

- Khảo sát tám bảng nguồn Complete Journey.
- Phân loại FMCG theo quy tắc `1.3-cosmetics-and-exclusions`.
- Xác minh ngày giao dịch theo `America/New_York` và tuần nguồn.
- Hoàn thiện thiết kế, mapping và triển khai DDL trên PostgreSQL.
- Thiết lập môi trường Python và PostgreSQL bằng Docker Compose.
- Nạp đủ tám bảng Staging; đối soát số dòng và kiểm tra chạy lại.
- Nạp đủ 7 Dimension, 2 Bridge và 3 Fact.
- Đối soát DW: 89 kiểm tra PASS, không có kiểm tra thất bại.
- Kiểm tra chạy lại không nhân bản và giữ nguyên khóa Dimension.
- Kiểm thử rollback và thử lại sau lỗi chương trình giả lập.
- Chốt `dw_load_id=2`, nguồn `etl_batch_id=1`, trạng thái `SUCCESS`.

### Quy mô các bảng Fact

| Bảng | Số dòng | Phạm vi |
|---|---:|---|
| `fact_sales` | 1.271.042 | Sản phẩm IN_SCOPE |
| `fact_promotion_weekly` | 17.485.242 | Sản phẩm IN_SCOPE, tổng hợp theo sản phẩm–cửa hàng–tuần |
| `fact_coupon_redemption` | 2.102 | Toàn bộ nguồn sử dụng coupon |

Tổng `sales_value` trong Fact Sales là 3.419.948,46 USD.

Có 971.514 dòng bán hàng không khớp bản ghi khuyến mãi theo
sản phẩm–cửa hàng–tuần. Các dòng này phải được giữ ở nhóm
“Không có thông tin khuyến mãi khớp”, không tự coi là không khuyến mãi.

Kiểm thử phục hồi hiện bao gồm lỗi chương trình giả lập trước commit,
rollback và thử lại; chưa kiểm thử tắt Docker đột ngột hoặc mất điện.

Chưa triển khai:

- DAG Airflow điều phối pipeline.
- Data Mart và dashboard Power BI.
- Đánh giá, báo cáo và trình bày cuối kỳ.

Nhóm REVIEW tiếp tục nằm ngoài KPI FMCG.
Các công thức giá trước giảm, tiền khách thực trả và tỷ lệ giảm giá
kết hợp chưa xác minh tiếp tục nằm ngoài KPI chính thức.

## 12. Sử dụng và kiểm thử

Các lệnh `bat` chạy trong Windows CMD tại thư mục gốc project.
Các lệnh `sql` chạy trong psql.

Hướng dẫn áp dụng cho hệ thống đã có Staging và DW,
không phải quy trình dựng database từ đầu.

### 12.1. Chuẩn bị môi trường

Chỉ thực hiện khi chưa có `.venv`:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --index-url https://pypi.org/simple -r requirements-lock.txt
python -m pip check
```

Chuẩn bị `.env` theo `.env.example`, tám tệp nguồn trong
`data/raw/complete_journey/` và kết quả phân loại v1.3 gồm
`product_scope.csv`, `validation.json` trong
`data/landing/fmcg_classification_v1_3/`.

Không đưa `.env`, mật khẩu hoặc dữ liệu nguồn lên GitHub.

### 12.2. Khởi động

Mở Docker Desktop, sau đó chạy:

```bat
.venv\Scripts\activate.bat
docker compose up -d postgres
docker compose ps
```

### 12.3. Chạy lại ETL

Dùng lại batch nguồn `1` đã SUCCESS:

```bat
python src/dw_run.py start --batch-id 1 --force-rerun
```

Lấy `dw_load_id` trả về và thay số `id` trong tất cả lệnh dưới
bằng ID thực tế. Nếu có lần RUNNING cùng đầu vào, chương trình
dùng lại lần đó.

Chạy từng lệnh; dừng nếu một bước báo lỗi.

```bat
python src/check_dw_quality.py --dw-load-id `id`

python src/load_dim_date_week.py --dw-load-id `id`
python src/load_dim_product.py --dw-load-id `id`
python src/load_dim_household_store.py --dw-load-id `id`
python src/load_dim_campaign_coupon.py --dw-load-id `id`
python src/load_bridges.py --dw-load-id `id`

python src/load_fact_sales.py --dw-load-id `id`
python src/load_fact_promotion_weekly.py --dw-load-id `id`
python src/load_fact_coupon_redemption.py --dw-load-id `id`
```

Batch `1` là batch của môi trường hiện tại; môi trường khác
phải dùng batch hợp lệ tương ứng.

### 12.4. Đối soát và chốt lần chạy

```bat
python src/verify_dw.py --dw-load-id `id`
python src/test_dw_recovery.py --dw-load-id `id`
python src/dw_run.py finish --dw-load-id `id`
python src/dw_run.py status --dw-load-id `id`
```

Kết quả kỳ vọng:

- Dữ liệu không đổi: các loader Python báo INSERT=0,
  đối chiếu hai chiều có 0 khác biệt.
- Verify: 89 kiểm tra, 0 lỗi.
- Recovery: PASS.
- Trạng thái cuối: SUCCESS.

Recovery kiểm thử chạy lại và rollback transaction; cơ chế finish
hiện yêu cầu kết quả này đạt PASS. Chưa kiểm thử mất điện hoặc
tắt Docker đột ngột.

Nếu chạy loader sau verify, phải verify lại trước finish.
Không đổi lần SUCCESS về RUNNING hoặc xóa DW để chạy lại.

### 12.5. Xem dữ liệu và Audit

Mở psql từ CMD:

```bat
docker compose exec postgres psql -X -U fmcg_admin -d fmcg_dw
```

Xem bảng, cấu trúc và dữ liệu trong psql:

```sql
\pset pager off
\dt staging.*
\dt dw.*
\dt audit.*

\d dw.fact_sales

SELECT * FROM dw.fact_sales LIMIT 5;
SELECT * FROM dw.dim_product LIMIT 5;
```

Xem lịch sử các lần nạp:

```sql
SELECT dw_load_id, source_batch_id, status,
       started_at, finished_at, error_message
FROM audit.dw_load
ORDER BY dw_load_id DESC;
```

Xem kết quả kiểm tra và đối soát của ID cần kiểm tra
(ví dụ ID `3`):

```sql
SELECT rule_code, severity, status, affected_rows, checked_at
FROM audit.data_quality_result
WHERE dw_load_id = 3
ORDER BY checked_at, dq_result_id;

SELECT metric_name, source_value, target_value, status, checked_at
FROM audit.reconciliation_result
WHERE dw_load_id = 3
ORDER BY checked_at, metric_name;
```

Truy vấn hiển thị lịch sử; dùng `checked_at` để phân biệt các lần
kiểm tra.

Xem nhật ký nạp nguồn:

```sql
SELECT *
FROM audit.etl_file_load
WHERE etl_batch_id = 1;
```

Thoát psql:

```sql
\q
```

### 12.6. Khi gặp lỗi

Dừng và kiểm tra trạng thái:

```bat
python src/dw_run.py status --dw-load-id 3
```

- RUNNING: sửa nguyên nhân rồi chạy lại bước lỗi.
- FAILED: sửa nguyên nhân, tạo lần mới và dùng ID mới.
- SUCCESS: lần đã đóng; muốn chạy lại phải tạo lần mới.

Giữ nguyên dữ liệu đã commit và lịch sử các lần chạy.

## Tiến độ hiện tại — 10/11/2026

### 1. Kho dữ liệu và ETL

- Đã triển khai PostgreSQL bằng Docker Compose.
- Đã nạp dữ liệu nguồn vào Staging và thực hiện 57 kiểm tra chất lượng đầu vào.
- Đã triển khai quy tắc phân loại sản phẩm: IN_SCOPE, OUT_OF_SCOPE và REVIEW.
- Đã xây dựng và nạp các bảng dimension, bridge và fact.
- Đã bổ sung nhật ký xử lý, đối soát dữ liệu và kiểm thử khả năng phục hồi.

### 2. Data Mart

Đã xây dựng và đối soát thành công ba view:

| Data Mart | Số dòng |
|---|---:|
| mart.v_sales_daily | 1.249.442 |
| mart.v_sales_promotion_weekly | 1.160.824 |
| mart.v_campaign_coupon_summary | 27 |

Tổng doanh số FMCG trong Sales Mart là **3.419.948,46**, khớp với dữ liệu Fact Sales.

### 3. Điều phối bằng Apache Airflow

- Đã triển khai Airflow bằng Docker Compose.
- DAG `fmcg_check_environment` đã chạy thành công.
- DAG `fmcg_dw_pipeline` đã chạy thành công với `dw_load_id=9`.
- Pipeline gồm các bước kiểm tra dữ liệu, nạp dimension, bridge, fact, kiểm tra kho dữ liệu, kiểm thử phục hồi và xây dựng Data Mart.
- Lần chạy thành công được ghi nhận mất khoảng 24 phút 46 giây.

### 4. Dashboard Power BI

Đã kết nối Power BI với PostgreSQL và thiết lập quan hệ giữa các bảng phục vụ phân tích.

Các nội dung đã thực hiện:

- KPI tổng doanh số, tổng sản lượng và giá trị bán trên đơn vị.
- Biểu đồ doanh số theo ngày và ngành hàng.
- Bộ lọc ngày và ngành hàng.
- Biểu đồ Top 10 loại sản phẩm và Top 10 cửa hàng theo doanh số.
- Ba KPI riêng cho giảm giá nhà bán lẻ, giảm giá coupon và hỗ trợ thêm theo coupon.
- Biểu đồ các khoản giảm giá theo ngành hàng.
- Nạp Mart phân tích trưng bày, quảng cáo và liên kết với chiều sản phẩm, cửa hàng, tuần.
- Tạo bảng so sánh 5 điều kiện khuyến mãi theo doanh số, số nhóm sản phẩm–cửa hàng–tuần và doanh số bình quân mỗi nhóm.

**Điểm đang dừng:** Trang “Trưng bày và quảng cáo” đã có bảng so sánh; chưa hoàn thiện hai biểu đồ và bố cục trang.

### 5. Công việc tiếp theo

- Hoàn thiện trang Trưng bày và quảng cáo, bổ sung biểu đồ và bộ lọc tuần.
- Xây dựng trang Chiến dịch và coupon.
- Kiểm tra tính chính xác của các measure và tương tác bộ lọc.
- Thống nhất bố cục, màu sắc, tiêu đề và đơn vị hiển thị.
- Tổng hợp các nhận xét phân tích từ dashboard.

Các so sánh về khuyến mãi mang tính mô tả trong phạm vi dữ liệu, không khẳng định quan hệ nhân quả.

## Khởi động để tiếp tục làm việc

Mở Docker Desktop, sau đó chạy tại thư mục dự án:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml up -d