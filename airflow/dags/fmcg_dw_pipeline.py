import json
from datetime import timedelta

import pendulum

from airflow.sdk import DAG, Param
from airflow.providers.standard.operators.bash import BashOperator

STAGING_COMMAND = r'''
set -e
"$ETL_PYTHON" - <<'PY'
import sys

sys.path.insert(0, "/opt/fmcg/src")

from load_staging import ROOT, connect_db, run

folder = ROOT / "data/raw/complete_journey"

with connect_db() as conn:
    conn.execute("SET TIME ZONE 'UTC'")
    batch_id = run(conn, folder)

if batch_id is None:
    raise RuntimeError("Chương trình nạp Staging không trả về mã batch")

print(batch_id)
PY
'''
START_COMMAND = r'''
set -e
"$ETL_PYTHON" - <<'PY'
import os
import sys

sys.path.insert(0, "/opt/fmcg/src")

from load_staging import ROOT, connect_db
from dw_run import start_run

batch_id = int(os.environ["SOURCE_BATCH_ID"])
force_rerun = os.environ["FORCE_RERUN"].lower() == "true"

with connect_db() as conn:
    run_id, action, state = start_run(
        conn,
        batch_id,
        ROOT / "data/landing/fmcg_classification_v1_3",
        ROOT / "data/raw/complete_journey",
        force_rerun=force_rerun,
    )

print(f"INFO | {action} | dw_load_id={run_id} | {state}")

# Dòng cuối được đưa vào XCom để các task sau lấy ID.
print(run_id)
PY
'''


# Chạy một bước bằng môi trường Python ETL riêng.
STEP_COMMAND = r'''
set -e
"$ETL_PYTHON" - <<'PY'
import json
import os
import subprocess
import sys

sys.path.insert(0, "/opt/fmcg/src")

from load_staging import connect_db
from dw_run import mark_failed

run_id = int(os.environ["DW_LOAD_ID"])
step = os.environ["ETL_STEP"]
arguments = json.loads(os.environ["ETL_ARGUMENTS"])

with connect_db() as conn:
    row = conn.execute(
        "SELECT status FROM audit.dw_load WHERE dw_load_id = %s",
        (run_id,),
    ).fetchone()

if row is None:
    raise ValueError(f"Không tìm thấy dw_load_id={run_id}")

state = row[0]

# Khi DW đã SUCCESS, chỉ chạy bước Data Mart.
if state == "SUCCESS" and step != "build_marts":
    print(f"SKIP | {step} | dw_load_id={run_id} đã SUCCESS")
    sys.exit(0)

expected_state = "SUCCESS" if step == "build_marts" else "RUNNING"

if state != expected_state:
    raise ValueError(
        f"{step}: cần trạng thái {expected_state}, hiện là {state}"
    )

command = [
    sys.executable,
    *arguments,
    "--dw-load-id",
    str(run_id),
]

print(f"ĐANG CHẠY | {step} | dw_load_id={run_id}", flush=True)

result = subprocess.run(
    command,
    cwd="/opt/fmcg",
    check=False,
)

if result.returncode != 0:
    # Loader có thể đã tự đánh dấu FAILED.
    # Chỉ bổ sung xử lý nếu lần chạy vẫn RUNNING.
    with connect_db() as conn:
        current = conn.execute(
            "SELECT status FROM audit.dw_load WHERE dw_load_id = %s",
            (run_id,),
        ).fetchone()

        if current and current[0] == "RUNNING":
            mark_failed(
                conn,
                run_id,
                step,
                f"Chương trình kết thúc với mã lỗi {result.returncode}",
            )

    raise SystemExit(
        result.returncode if result.returncode > 0 else 1
    )

print(f"HOÀN TẤT | {step} | dw_load_id={run_id}", flush=True)
PY
'''


with DAG(
    dag_id="fmcg_dw_pipeline",
    description="Điều phối nạp Staging, kho dữ liệu và Data Mart",
    start_date=pendulum.datetime(
        2026, 1, 1, tz="Asia/Ho_Chi_Minh"
    ),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    default_args={
        "retries": 0,
        "execution_timeout": timedelta(hours=12),
    },
    params={
        "batch_id": Param(
            1,
            type="integer",
            minimum=1,
            description="Batch nguồn đã nạp Staging thành công",
        ),
        "force_rerun": Param(
            False,
            type="boolean",
            description="Tạo lần nạp mới dù cùng đầu vào đã SUCCESS",
        ),
    },
    tags=["fmcg", "dw", "etl"],
) as dag:
    load_staging = BashOperator(
        task_id="load_staging",
        cwd="/opt/fmcg",
        bash_command=STAGING_COMMAND,
        append_env=True,
        do_xcom_push=True,
    )

    initialize = BashOperator(
        task_id="initialize_dw",
        cwd="/opt/fmcg",
        bash_command=START_COMMAND,
        env={
            "SOURCE_BATCH_ID": (
                "{{ ti.xcom_pull(task_ids='load_staging') }}"
            ),
            "FORCE_RERUN": "{{ params.force_rerun }}",
        },
        append_env=True,
        do_xcom_push=True,
    )
    load_staging >> initialize

    steps = [
        ("check_quality", ["src/check_dw_quality.py"]),
        ("load_date_week", ["src/load_dim_date_week.py"]),
        ("load_product", ["src/load_dim_product.py"]),
        ("load_household_store", ["src/load_dim_household_store.py"]),
        ("load_campaign_coupon", ["src/load_dim_campaign_coupon.py"]),
        ("load_bridges", ["src/load_bridges.py"]),
        ("load_sales", ["src/load_fact_sales.py"]),
        ("load_promotion", ["src/load_fact_promotion_weekly.py"]),
        ("load_redemptions", ["src/load_fact_coupon_redemption.py"]),
        ("verify_dw", ["src/verify_dw.py"]),
        ("test_recovery", ["src/test_dw_recovery.py"]),
        ("finish_dw", ["src/dw_run.py", "finish"]),
        ("build_marts", ["src/build_marts.py"]),
    ]

    previous = initialize

    for step_name, arguments in steps:
        current = BashOperator(
            task_id=step_name,
            cwd="/opt/fmcg",
            bash_command=STEP_COMMAND,
            env={
                "DW_LOAD_ID": (
                    "{{ ti.xcom_pull(task_ids='initialize_dw') }}"
                ),
                "ETL_STEP": step_name,
                "ETL_ARGUMENTS": json.dumps(arguments),
            },
            append_env=True,
            do_xcom_push=False,
        )

        previous >> current
        previous = current