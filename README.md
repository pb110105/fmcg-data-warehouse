# FMCG Retail Data Warehouse
Đề tài:
> **Xây dựng hệ thống kho dữ liệu bán lẻ FMCG phục vụ phân tích doanh số, giá bán và hiệu quả khuyến mãi**

| MSSV | Họ và tên |
|---|---|
| 23133006 | Phạm Trần Quốc Bảo |

## 1. Giới thiệu

Dự án sử dụng bộ dữ liệu dunnhumby – The Complete Journey từ gói R `completejourney`. Dữ liệu gồm các giao dịch bán lẻ, danh mục sản phẩm, thông tin trưng bày, quảng cáo, chiến dịch và sử dụng coupon.

Dữ liệu nguồn được đọc bằng Python và nạp vào PostgreSQL. Từ lớp Staging, hệ thống kiểm tra dữ liệu, xác định phạm vi sản phẩm FMCG và nạp vào các bảng Dimension, Bridge và Fact. Các view trong Data Mart tổng hợp dữ liệu phục vụ báo cáo Power BI.

Apache Airflow điều phối quá trình từ nạp Staging đến xây dựng Data Mart. Trạng thái xử lý và kết quả kiểm tra được lưu trong schema `audit` để theo dõi và đối soát khi cần.

## 2. Nội dung phân tích

Kho dữ liệu được xây dựng để trả lời các nhóm câu hỏi sau:

- Doanh số và sản lượng thay đổi như thế nào theo thời gian, ngành hàng, sản phẩm và cửa hàng?
- Giá trị bán bình quân trên đơn vị khác nhau như thế nào giữa các nhóm sản phẩm?
- Các khoản giảm giá nhà bán lẻ, coupon và hỗ trợ thêm theo coupon được ghi nhận ra sao?
- Kết quả bán hàng khác nhau như thế nào giữa các điều kiện trưng bày và quảng cáo?
- Có bao nhiêu hộ nhận chiến dịch và sử dụng coupon trong từng chiến dịch?

Phân tích bán hàng và giá trị bán trên đơn vị chỉ sử dụng sản phẩm thuộc phạm vi FMCG đã chọn. Phần chiến dịch và coupon sử dụng toàn bộ dữ liệu nguồn liên quan, vì bản ghi sử dụng coupon không cho biết sản phẩm thực tế đã mua.

Dự án không thực hiện dự báo, Machine Learning, RFM hoặc khai phá giỏ hàng. Do nguồn thiếu thông tin chi phí, báo cáo cũng không tính lợi nhuận hay ROI và không dùng kết quả so sánh để khẳng định tác động nhân quả của khuyến mãi.

## 3. Dữ liệu nguồn

Tám tệp nguồn được đặt trong `data/raw/complete_journey/`.

| Tệp | Số dòng | Nội dung |
|---|---:|---|
| `transactions.rds` | 1.469.307 | Giao dịch mua sản phẩm |
| `promotions.rds` | 20.940.529 | Thông tin trưng bày và quảng cáo |
| `products.rda` | 92.331 | Danh mục sản phẩm |
| `demographics.rda` | 801 | Thông tin nhân khẩu học của một phần hộ gia đình |
| `campaigns.rda` | 6.589 | Hộ gia đình nhận chiến dịch |
| `campaign_descriptions.rda` | 27 | Mô tả và thời gian chiến dịch |
| `coupons.rda` | 116.204 | Sản phẩm và chiến dịch áp dụng coupon |
| `coupon_redemptions.rda` | 2.102 | Bản ghi sử dụng coupon |

Đây là số dòng của dữ liệu nguồn, trước khi xác định phạm vi FMCG và xử lý để nạp vào kho dữ liệu.

Bảng giao dịch có 155.848 giỏ hàng, 2.469 hộ gia đình, 457 mã cửa hàng và 68.509 mã sản phẩm phân biệt. Ngày giao dịch nằm trong khoảng 01/01/2017 đến 31/12/2017 khi quy đổi theo `America/New_York`.

Múi giờ này được dùng thống nhất để xác định ngày bán hàng và đối chiếu tuần nguồn. Một số thời điểm thuộc ngày 01/01/2018 theo UTC vẫn thuộc ngày 31/12/2017 tại New York. Tuần nguồn có giá trị từ 1 đến 53 và khớp với cách tính `%W + 1` trên ngày giao dịch tại múi giờ đã chọn.

Nguồn tham khảo:

- [dunnhumby Source Files](https://www.dunnhumby.com/source-files/)
- [completejourney](https://bradleyboehmke.github.io/completejourney/)
- [Hướng dẫn sử dụng completejourney](https://bradleyboehmke.github.io/completejourney/articles/completejourney.html)
- [Thư mục dữ liệu của completejourney](https://github.com/bradleyboehmke/completejourney/tree/master/data)

## 4. Kiến trúc hệ thống

Dữ liệu đi qua các lớp Raw, Staging, Data Warehouse và Data Mart trước khi được sử dụng trong Power BI. PostgreSQL lưu các lớp dữ liệu và nhật ký xử lý; Python thực hiện đọc tệp, kiểm tra và nạp dữ liệu, còn Airflow quản lý thứ tự chạy các tác vụ.

| Thành phần | Vai trò |
|---|---|
| Raw | Lưu các tệp RDA/RDS nguồn |
| `staging` | Lưu dữ liệu tiếp nhận từ nguồn và thông tin truy vết lần nạp |
| `dw` | Lưu các bảng Dimension, Bridge và Fact |
| `mart` | Cung cấp các view phục vụ phân tích |
| `audit` | Lưu lịch sử nạp, trạng thái xử lý và kết quả kiểm tra |
| Apache Airflow | Điều phối tác vụ từ nạp Staging đến xây dựng Data Mart |
| Power BI | Kết nối dữ liệu và trình bày báo cáo |

Staging giữ đầy đủ các dòng nguồn, chưa lọc sản phẩm FMCG hoặc loại trùng theo quy tắc nghiệp vụ. Khi nạp, chương trình chuyển dữ liệu sang kiểu phù hợp với PostgreSQL và bổ sung thông tin như mã batch, tên tệp và số thứ tự dòng nguồn.

Việc xác định phạm vi, tổng hợp và ánh xạ khóa được thực hiện ở các bước nạp kho dữ liệu. Power BI đọc các view trong schema `mart` và các bảng Dimension cần thiết.

## 5. Mô hình kho dữ liệu

Kho dữ liệu gồm 3 bảng Fact, 7 bảng Dimension và 2 bảng Bridge. Các Fact dùng chung Dimension để đối chiếu dữ liệu bán hàng, khuyến mãi và coupon.

### 5.1. Các bảng Fact

| Bảng | Mức chi tiết |
|---|---|
| `fact_sales` | Một dòng giao dịch sản phẩm được giữ lại trong phạm vi FMCG |
| `fact_promotion_weekly` | Một sản phẩm tại một cửa hàng trong một tuần |
| `fact_coupon_redemption` | Một bản ghi sử dụng coupon theo hộ gia đình, coupon, chiến dịch và ngày |

`fact_sales` và `fact_promotion_weekly` chỉ chứa sản phẩm thuộc nhóm `IN_SCOPE`. Bảng `fact_coupon_redemption` giữ toàn bộ bản ghi sử dụng coupon nguồn; danh sách sản phẩm đủ điều kiện áp dụng coupon không được dùng để suy ra sản phẩm thực tế đã mua.

### 5.2. Các bảng Dimension

| Bảng | Nội dung |
|---|---|
| `dim_product` | Sản phẩm, ngành hàng, quy cách và trạng thái phân loại FMCG |
| `dim_household` | Mã hộ gia đình và thông tin nhân khẩu học nếu có |
| `dim_store` | Mã cửa hàng |
| `dim_date` | Ngày và các thuộc tính lịch |
| `dim_week` | Tuần nguồn và khoảng ngày tương ứng |
| `dim_campaign` | Chiến dịch, loại chiến dịch và thời gian diễn ra |
| `dim_coupon` | Coupon được định danh theo cặp `campaign_id` và `coupon_upc` |

### 5.3. Các bảng Bridge

| Bảng | Quan hệ |
|---|---|
| `bridge_campaign_household` | Chiến dịch và hộ gia đình nhận chiến dịch |
| `bridge_coupon_product` | Coupon và sản phẩm đủ điều kiện áp dụng |

Chiến dịch của coupon được xác định qua `dim_coupon.campaign_key`. Khi sử dụng các bảng Bridge, cần kiểm tra mức chi tiết của phép nối để tránh nhân bản số dòng và cộng lặp doanh số.

## 6. Data Mart và Power BI

Ba view đã được xây dựng và đối soát:

| View | Số dòng | Nội dung |
|---|---:|---|
| `mart.v_sales_daily` | 1.249.442 | Bán hàng theo ngày |
| `mart.v_sales_promotion_weekly` | 1.160.824 | Bán hàng và điều kiện trưng bày, quảng cáo theo tuần |
| `mart.v_campaign_coupon_summary` | 27 | Tổng hợp chiến dịch và sử dụng coupon |

Tổng giá trị bán trong Sales Mart là **3.419.948,46 USD**, khớp với Fact Sales. Số dòng trên được ghi nhận với bộ dữ liệu và phiên bản phân loại hiện tại.

Power BI đã kết nối với PostgreSQL và thiết lập quan hệ giữa các bảng phục vụ phân tích. Các nội dung đã thực hiện gồm:

- KPI doanh số, sản lượng và giá trị bán trên đơn vị.
- Doanh số theo ngày, ngành hàng, loại sản phẩm và cửa hàng.
- Các khoản giảm giá nhà bán lẻ, coupon và hỗ trợ thêm theo coupon.
- Bộ lọc thời gian và ngành hàng.
- Bảng so sánh năm điều kiện khuyến mãi theo doanh số, số nhóm sản phẩm–cửa hàng–tuần và doanh số bình quân mỗi nhóm.


## 7. Công nghệ sử dụng

| Công nghệ | Vai trò |
|---|---|
| Python, pandas | Đọc, khảo sát và xử lý dữ liệu |
| pyreadr | Đọc tệp RDA/RDS |
| PostgreSQL | Lưu Staging, kho dữ liệu, Data Mart và audit |
| Apache Airflow | Điều phối và theo dõi ETL |
| Docker Compose | Khởi chạy các dịch vụ cục bộ |
| Power BI Desktop | Xây dựng báo cáo và dashboard |
| Git, GitHub | Quản lý phiên bản mã nguồn |

## 8. Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `data/raw/complete_journey/` | Tám tệp dữ liệu nguồn |
| `data/raw/README.md` | Hướng dẫn chuẩn bị dữ liệu nguồn |
| `data/landing/fmcg_classification_v1_3/` | Kết quả và thông tin xác minh phân loại FMCG |
| `src/common/` | Cấu hình và kết nối cơ sở dữ liệu dùng chung |
| `src/exploration/` | Khảo sát dữ liệu nguồn |
| `src/classification/` | Phân loại sản phẩm FMCG |
| `src/staging/` | Đọc tệp và nạp dữ liệu vào Staging |
| `src/quality/` | Kiểm tra đầu vào và đối soát kho dữ liệu |
| `src/warehouse/` | Nạp Dimension, Bridge và Fact |
| `src/pipeline/` | Quản lý trạng thái lần chạy kho dữ liệu |
| `src/marts/` | Xây dựng và đối soát Data Mart |
| `sql/ddl/` | Tạo schema và bảng |
| `sql/load/` | SQL phục vụ nạp dữ liệu |
| `sql/mart/` | SQL tạo các view phân tích |
| `airflow/dags/` | Các DAG Airflow |
| `tests/` | Kiểm thử chạy lại và phục hồi |
| `dashboard/` | Tệp Power BI và nội dung liên quan |

## 9. Quy tắc xử lý và giới hạn dữ liệu

Sản phẩm được phân loại theo phiên bản `1.3-cosmetics-and-exclusions`, gồm ba nhóm `IN_SCOPE`, `OUT_OF_SCOPE` và `REVIEW`. Chỉ nhóm `IN_SCOPE` được đưa vào các Fact bán hàng và khuyến mãi FMCG; nhóm `REVIEW` chưa được đưa vào KPI chính thức.

Một số đặc điểm của dữ liệu cần lưu ý:

- Giao dịch có thể có số lượng hoặc giá trị bán bằng 0. Phép tính giá trị bán trên đơn vị chỉ sử dụng dòng có `quantity > 0`.
- Một số mã sản phẩm giao dịch không có trong danh mục sản phẩm nguồn.
- Bảng coupon có dòng lặp và bảng khuyến mãi có nhiều dòng trên cùng sản phẩm–cửa hàng–tuần.
- Thông tin quy cách và thuộc tính sản phẩm có thể bị thiếu.
- Dữ liệu nhân khẩu học chỉ có cho một phần hộ gia đình.
- Danh sách cửa hàng trong giao dịch và khuyến mãi không hoàn toàn trùng nhau.

Có 971.514 dòng trong Fact Sales không tìm thấy thông tin khuyến mãi khớp theo sản phẩm–cửa hàng–tuần. Các dòng này được giữ trong nhóm “Không có thông tin khuyến mãi khớp”, tránh gộp chung với trường hợp đã xác định không trưng bày và không quảng cáo.

Các khoản giảm giá được phân tích riêng theo từng trường. Những công thức kết hợp để suy ra giá trước giảm hoặc tiền khách thực trả chưa được xác minh vẫn nằm ngoài KPI chính thức.

Kết quả phân tích phản ánh bộ dữ liệu và phạm vi sản phẩm đã chọn, không đại diện cho toàn bộ thị trường FMCG hoặc thị trường Việt Nam.

## 10. Kết quả triển khai

Hệ thống đã nạp đủ tám bảng Staging, 7 Dimension, 2 Bridge và 3 Fact. Các bước kiểm tra, đối soát và ghi nhận lịch sử xử lý đã được tích hợp vào pipeline.

| Bảng Fact | Số dòng | Phạm vi |
|---|---:|---|
| `fact_sales` | 1.271.042 | Sản phẩm `IN_SCOPE` |
| `fact_promotion_weekly` | 17.485.242 | Sản phẩm `IN_SCOPE`, tổng hợp theo sản phẩm–cửa hàng–tuần |
| `fact_coupon_redemption` | 2.102 | Toàn bộ bản ghi sử dụng coupon nguồn |

Tổng `sales_value` trong Fact Sales là **3.419.948,46 USD**. Lần đối soát kho dữ liệu đã ghi nhận 89 kiểm tra đạt và không có kiểm tra thất bại.

Hai DAG `fmcg_check_environment` và `fmcg_dw_pipeline` đã chạy thành công. Pipeline hiện có 15 tác vụ, bắt đầu từ `load_staging` và kết thúc ở `build_marts`.

Lần chạy ngày 30/11/2026 sau khi tổ chức lại mã nguồn đã hoàn tất với trạng thái `Success`. Lần này sử dụng lại dữ liệu đã nạp thành công, vì vậy thời gian chạy không được dùng để đánh giá tốc độ nạp mới toàn bộ dữ liệu.

Kiểm thử phục hồi hiện bao gồm chạy lại, lỗi chương trình giả lập trước commit, rollback và thử lại sau lỗi. Dự án chưa kiểm thử tình huống mất điện hoặc tắt Docker đột ngột.

## 11. Khởi động hệ thống

Các lệnh dưới đây chạy tại thư mục gốc dự án trên Windows. Hướng dẫn áp dụng cho môi trường đã được cấu hình và có cấu trúc cơ sở dữ liệu.

### 11.1. Chuẩn bị dữ liệu và cấu hình

Chuẩn bị các thành phần sau:

- File `.env` theo mẫu `.env.example`.
- Tám tệp nguồn trong `data/raw/complete_journey/`.
- Hai file `product_scope.csv` và `validation.json` trong `data/landing/fmcg_classification_v1_3/`.

Không đưa `.env`, mật khẩu hoặc dữ liệu nguồn lên GitHub.

Nếu cần chạy Python trực tiếp trên Windows, tạo môi trường bằng CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --index-url https://pypi.org/simple -r requirements-lock.txt
python -m pip check
```

### 11.2. Khởi động Docker và Airflow

Mở Docker Desktop rồi chạy:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml up -d
```

Kiểm tra các dịch vụ:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml ps
```

Kiểm tra lỗi import DAG:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml exec airflow airflow dags list-import-errors
```

Nếu kết quả là `No data found`, Airflow chưa ghi nhận lỗi import DAG tại thời điểm kiểm tra.

Mở giao diện Airflow:

```text
http://localhost:8080
```

### 11.3. Chạy pipeline trên Airflow

Trong giao diện Airflow, mở DAG `fmcg_dw_pipeline` và chọn **Trigger**. Với lần chạy thông thường, giữ `force_rerun = false`.

Tác vụ `load_staging` kiểm tra bộ tệp nguồn và trả về mã batch cho `initialize_dw`. Các bước sau sử dụng mã lần chạy kho dữ liệu để kiểm tra, nạp bảng, đối soát và xây dựng Data Mart.

Nếu bộ tệp nguồn đã được nạp thành công, bước Staging sử dụng lại batch tương ứng. Nếu đầu vào kho dữ liệu cũng đã có lần xử lý thành công, pipeline có thể sử dụng lại kết quả và bỏ qua các bước nạp đã hoàn tất.

Tham số `force_rerun` dùng khi cần tạo lần xử lý kho dữ liệu mới với cùng đầu vào. Tham số này không có nghĩa là luôn nạp lại toàn bộ Staging.

Theo dõi trạng thái từng tác vụ và mở tab **Logs** khi cần xem chi tiết. Trạng thái `Success` của toàn DAG cho biết các tác vụ đã hoàn tất theo logic hiện tại, nhưng cần đọc log để phân biệt bước thực sự nạp dữ liệu với bước sử dụng lại kết quả.

### 11.4. Kiểm tra module sau khi sửa mã nguồn

Ví dụ kiểm tra module quản lý lần chạy và module Data Mart:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml exec -T -w /opt/fmcg airflow /opt/airflow/etl-venv/bin/python -m src.pipeline.dw_run --help
```

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml exec -T -w /opt/fmcg airflow /opt/airflow/etl-venv/bin/python -m src.marts.build_marts --help
```

Các lệnh `--help` kiểm tra việc import và giao diện dòng lệnh, không thay thế cho kiểm thử nạp dữ liệu.

## 12. Xem dữ liệu và nhật ký xử lý

Có thể dùng DBeaver để xem các schema `staging`, `dw`, `mart` và `audit`, hoặc mở psql bằng lệnh:

```cmd
docker compose -f docker-compose.yml -f docker-compose.airflow.yml exec postgres psql -X -U fmcg_admin -d fmcg_dw
```

Các lệnh và truy vấn dưới đây chạy trong psql.

### 12.1. Xem bảng và view

```sql
\pset pager off

\dt staging.*
\dt dw.*
\dt audit.*
\dv mart.*

SELECT * FROM dw.fact_sales LIMIT 5;
SELECT * FROM dw.dim_product LIMIT 5;
```

### 12.2. Xem lịch sử nạp kho dữ liệu

```sql
SELECT
    dw_load_id,
    source_batch_id,
    status,
    started_at,
    finished_at,
    error_message
FROM audit.dw_load
ORDER BY dw_load_id DESC;
```

Mã `dw_load_id` phụ thuộc vào từng môi trường và lần chạy. Khi đối soát, cần chọn đúng ID từ lịch sử thay vì dùng cố định một giá trị.

### 12.3. Xem kết quả kiểm tra

Ví dụ với `dw_load_id = 9`; thay bằng ID cần kiểm tra trong môi trường đang sử dụng:

```sql
SELECT
    rule_code,
    severity,
    status,
    affected_rows,
    checked_at
FROM audit.data_quality_result
WHERE dw_load_id = 9
ORDER BY checked_at, dq_result_id;
```

```sql
SELECT
    metric_name,
    source_value,
    target_value,
    status,
    checked_at
FROM audit.reconciliation_result
WHERE dw_load_id = 9
ORDER BY checked_at, metric_name;
```

Các bảng lưu lịch sử kiểm tra. Có thể dùng `checked_at` để phân biệt kết quả giữa các lần thực hiện.

### 12.4. Xem nhật ký nạp nguồn

Ví dụ với batch nguồn `1`:

```sql
SELECT *
FROM audit.etl_file_load
WHERE etl_batch_id = 1;
```

Thoát psql:

```sql
\q
```

## 13. Khi pipeline gặp lỗi

Mở tác vụ đầu tiên báo lỗi và đọc phần cuối log để xác định nguyên nhân. Tác vụ phía sau có trạng thái lỗi do upstream chưa chắc là nơi phát sinh lỗi ban đầu.

Sau khi sửa, kiểm tra trạng thái trong `audit.dw_load` trước khi chạy lại:

| Trạng thái | Cách xử lý |
|---|---|
| `RUNNING` | Kiểm tra bước lỗi và chạy lại theo cơ chế tiếp tục của pipeline |
| `FAILED` | Sửa nguyên nhân rồi khởi tạo lại qua pipeline để nhận mã lần chạy phù hợp |
| `SUCCESS` | Giữ nguyên lần đã hoàn tất; khi cần xử lý lại, tạo lần mới bằng cơ chế được hỗ trợ |

Không sửa trực tiếp trạng thái `SUCCESS` thành `RUNNING` hoặc xoá dữ liệu kho để ép chạy lại. Dữ liệu đã commit và lịch sử xử lý cần được giữ để đối chiếu nguyên nhân và kết quả giữa các lần chạy.

## 14. Công việc còn lại

- Rà soát tính thống nhất giữa mã nguồn, số liệu và nội dung báo cáo.
- Cập nhật hình minh họa theo cấu trúc dự án và giao diện hiện tại.
- Hoàn thiện báo cáo và chuẩn bị nội dung trình bày cuối kỳ.