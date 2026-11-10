from datetime import timedelta

import pendulum

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator


with DAG(
    dag_id="fmcg_check_environment",
    description="Kiểm tra Python ETL và kết nối kho dữ liệu",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Ho_Chi_Minh"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 0,
        "execution_timeout": timedelta(minutes=2),
    },
    tags=["fmcg", "check"],
) as dag:

    check_environment = BashOperator(
        task_id="check_environment",
        cwd="/opt/fmcg",
        do_xcom_push=False,
        bash_command=r'''
set -e
"$ETL_PYTHON" - <<'PY'
import sys
from pathlib import Path

import pandas
import pyreadr
import psycopg

sys.path.insert(0, "/opt/fmcg/src")

from load_staging import connect_db

required_paths = [
    "/opt/fmcg/src/dw_run.py",
    "/opt/fmcg/src/build_marts.py",
    "/opt/fmcg/sql/mart/01_create_views.sql",
    "/opt/fmcg/data/raw/complete_journey",
    "/opt/fmcg/data/landing/fmcg_classification_v1_3",
]

for item in required_paths:
    if not Path(item).exists():
        raise FileNotFoundError(item)

print("PASS | Thư viện và đường dẫn ETL")

with connect_db() as conn:
    # Chỉ đọc dữ liệu, không nạp hoặc cập nhật.
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")

        database = conn.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        latest = conn.execute(
            """
            SELECT dw_load_id, status
            FROM audit.dw_load
            ORDER BY dw_load_id DESC
            LIMIT 1
            """
        ).fetchone()

        views = conn.execute(
            """
            SELECT table_name
            FROM information_schema.views
            WHERE table_schema = 'mart'
              AND table_name IN (
                  'v_sales_daily',
                  'v_sales_promotion_weekly',
                  'v_campaign_coupon_summary'
              )
            ORDER BY table_name
            """
        ).fetchall()

        if len(views) != 3:
            raise ValueError("Chưa tìm thấy đủ ba view Data Mart.")

print(f"PASS | Kết nối database: {database}")
print(f"INFO | Lần chạy DW mới nhất: {latest}")
print("PASS | Đủ ba view Data Mart")
print("HOÀN TẤT | Môi trường sẵn sàng")
PY
''',
    )