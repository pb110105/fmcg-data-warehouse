import argparse
from time import perf_counter
from src.common.database import connect_db
from src.pipeline.dw_run import acquire_lock, mark_failed, PIPELINE_VERSION
from src.warehouse.load_dim_household_store import print_load_result
CALENDAR_SQL = """
DO $$
DECLARE
    v_batch BIGINT :=
        current_setting('fmcg.source_batch_id')::BIGINT;

    v_calendar TEXT := 'CJ_2017';
    v_start DATE;
    v_end DATE;
    v_bad BIGINT;
    v_date_count BIGINT;
    v_week_count BIGINT;
BEGIN

    IF NOT EXISTS (
        SELECT 1
        FROM audit.etl_batch
        WHERE etl_batch_id = v_batch
        AND dataset_name = 'complete_journey'
        AND status = 'SUCCESS'
    ) THEN
        RAISE EXCEPTION
            'Batch % không phải Complete Journey SUCCESS', v_batch;
    END IF;

    IF (
        SELECT COUNT(*)
        FROM audit.etl_file_load
        WHERE etl_batch_id = v_batch
        AND status = 'SUCCESS'
        AND source_row_count = loaded_row_count
    ) <> 8 THEN
        RAISE EXCEPTION
            'Batch % chưa có đủ tám file đối soát thành công', v_batch;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM staging.stg_transactions
        WHERE etl_batch_id = v_batch
    ) THEN
        RAISE EXCEPTION 'Batch % không có giao dịch', v_batch;
    END IF;

    CREATE TEMP TABLE expected_weeks ON COMMIT DROP AS
    SELECT
        'CJ_2017'::TEXT AS source_calendar_id,
        n::SMALLINT AS source_week,
        DATE '2016-12-26' + 7 * (n - 1) AS week_start_date,
        DATE '2016-12-26' + 7 * (n - 1) + 6 AS week_end_date,
        GREATEST(
            DATE '2016-12-26' + 7 * (n - 1),
            DATE '2017-01-01'
        ) AS coverage_start_date,
        LEAST(
            DATE '2016-12-26' + 7 * (n - 1) + 6,
            DATE '2017-12-31'
        ) AS coverage_end_date
    FROM generate_series(1, 53) AS g(n);

    SELECT COUNT(*) INTO v_bad
    FROM staging.stg_transactions
    WHERE etl_batch_id = v_batch
    AND (
        transaction_timestamp IS NULL
        OR NOT isfinite(transaction_timestamp)
        OR week IS NULL
        OR week NOT BETWEEN 1 AND 53
    );

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % giao dịch thiếu/sai timestamp hoặc week', v_bad;
    END IF;

    SELECT COUNT(*) INTO v_bad
    FROM staging.stg_transactions t
    LEFT JOIN expected_weeks w
        ON w.source_week = t.week
    WHERE t.etl_batch_id = v_batch
    AND (
        w.source_week IS NULL
        OR (t.transaction_timestamp
            AT TIME ZONE 'America/New_York')::DATE
            NOT BETWEEN w.coverage_start_date
            AND w.coverage_end_date
    );

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % giao dịch không khớp ngày/tuần CJ_2017', v_bad;
    END IF;

    SELECT COUNT(*) INTO v_bad
    FROM staging.stg_promotions
    WHERE etl_batch_id = v_batch
    AND (week IS NULL OR week NOT BETWEEN 1 AND 53);

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % dòng promotions thiếu/sai week', v_bad;
    END IF;

    SELECT COUNT(*) INTO v_bad
    FROM staging.stg_campaign_descriptions
    WHERE etl_batch_id = v_batch
    AND (
        start_date IS NULL
        OR end_date IS NULL
        OR NOT isfinite(start_date)
        OR NOT isfinite(end_date)
        OR start_date > end_date
    );

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % chiến dịch có khoảng ngày không hợp lệ', v_bad;
    END IF;

    SELECT COUNT(*) INTO v_bad
    FROM staging.stg_coupon_redemptions
    WHERE etl_batch_id = v_batch
    AND (
        redemption_date IS NULL
        OR NOT isfinite(redemption_date)
    );

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % bản ghi đổi coupon có ngày không hợp lệ', v_bad;
    END IF;

    WITH bounds AS (
        SELECT
            MIN(
                (transaction_timestamp
                AT TIME ZONE 'America/New_York')::DATE
            ) AS first_date,
            MAX(
                (transaction_timestamp
                AT TIME ZONE 'America/New_York')::DATE
            ) AS last_date
        FROM staging.stg_transactions
        WHERE etl_batch_id = v_batch

        UNION ALL

        SELECT MIN(start_date), MAX(end_date)
        FROM staging.stg_campaign_descriptions
        WHERE etl_batch_id = v_batch

        UNION ALL

        SELECT MIN(redemption_date), MAX(redemption_date)
        FROM staging.stg_coupon_redemptions
        WHERE etl_batch_id = v_batch

        UNION ALL

        SELECT MIN(week_start_date), MAX(week_end_date)
        FROM expected_weeks
    )
    SELECT MIN(first_date), MAX(last_date)
    INTO v_start, v_end
    FROM bounds;

    IF v_start < DATE '0001-01-01'
    OR v_end > DATE '9999-12-31' THEN
        RAISE EXCEPTION 'Phạm vi ngày vượt giới hạn Dim_Date';
    END IF;

    INSERT INTO dw.dim_date (
        date_key,
        full_date,
        day_of_month,
        month_number,
        quarter_number,
        calendar_year,
        day_of_week
    )
    SELECT
        EXTRACT(YEAR FROM d)::INTEGER * 10000
            + EXTRACT(MONTH FROM d)::INTEGER * 100
            + EXTRACT(DAY FROM d)::INTEGER,
        d,
        EXTRACT(DAY FROM d)::SMALLINT,
        EXTRACT(MONTH FROM d)::SMALLINT,
        EXTRACT(QUARTER FROM d)::SMALLINT,
        EXTRACT(YEAR FROM d)::INTEGER,
        EXTRACT(ISODOW FROM d)::SMALLINT
    FROM (
        SELECT v_start + n AS d
        FROM generate_series(0, v_end - v_start) AS g(n)
    ) calendar
    ON CONFLICT (full_date) DO NOTHING;

    SELECT COUNT(*) INTO v_bad
    FROM dw.dim_week d
    JOIN expected_weeks e
    ON e.source_calendar_id = d.source_calendar_id
    AND e.source_week = d.source_week
    WHERE ROW(
        d.week_start_date,
        d.week_end_date,
        d.coverage_start_date,
        d.coverage_end_date,
        d.is_partial_coverage
    ) IS DISTINCT FROM ROW(
        e.week_start_date,
        e.week_end_date,
        e.coverage_start_date,
        e.coverage_end_date,
        (e.coverage_end_date - e.coverage_start_date + 1) < 7
    );

    IF v_bad > 0 THEN
        RAISE EXCEPTION
            'Có % tuần hiện tại mâu thuẫn mapping; dừng nạp', v_bad;
    END IF;

    INSERT INTO dw.dim_week (
        source_calendar_id,
        source_week,
        week_start_date,
        week_end_date,
        coverage_start_date,
        coverage_end_date,
        is_partial_coverage
    )
    SELECT
        source_calendar_id,
        source_week,
        week_start_date,
        week_end_date,
        coverage_start_date,
        coverage_end_date,
        (coverage_end_date - coverage_start_date + 1) < 7
    FROM expected_weeks
    ORDER BY source_week
    ON CONFLICT (source_calendar_id, source_week) DO NOTHING;


    SELECT COUNT(*) INTO v_date_count
    FROM dw.dim_date
    WHERE full_date BETWEEN v_start AND v_end;

    IF v_date_count <> v_end - v_start + 1 THEN
        RAISE EXCEPTION 'Dim_Date chưa liên tục hoặc chưa đủ ngày';
    END IF;

    SELECT COUNT(*) INTO v_week_count
    FROM dw.dim_week
    WHERE source_calendar_id = v_calendar;

    IF v_week_count <> 53 THEN
        RAISE EXCEPTION
            'Dim_Week có % dòng, kỳ vọng 53', v_week_count;
    END IF;

    INSERT INTO audit.data_quality_result (
        etl_batch_id,
        dw_load_id,
        table_name,
        rule_code,
        severity,
        status,
        affected_rows,
        details
    )
    VALUES (
        v_batch,
        current_setting('fmcg.dw_load_id')::BIGINT,
        'dw.dim_date,dw.dim_week',
        'CALENDAR_LOAD_V1',
        'INFO',
        'PASS',
        0,
        jsonb_build_object(
            'pipeline_version', 'calendar-1.0',
            'source_calendar_id', v_calendar,
            'source_timezone', 'America/New_York',
            'start_date', v_start,
            'end_date', v_end,
            'date_rows_in_range', v_date_count,
            'week_rows', v_week_count
        )
    );

    RAISE NOTICE 'PASS | Dim_Date | % đến % | % ngày',
        v_start, v_end, v_date_count;

    RAISE NOTICE 'PASS | Dim_Week | % | % tuần',
        v_calendar, v_week_count;
END;
$$;
"""
def format_duration(seconds):
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(int(minutes), 60)

    if hours:
        return f"{hours} giờ {minutes} phút {seconds:.1f} giây"
    if minutes:
        return f"{minutes} phút {seconds:.1f} giây"
    return f"{seconds:.1f} giây"


def read_calendar_sql():
    return CALENDAR_SQL.strip()

def calendar_counts(conn):
    date_rows = conn.execute(
        "SELECT COUNT(*) FROM dw.dim_date"
    ).fetchone()[0]

    week_rows = conn.execute(
        """
        SELECT COUNT(*)
        FROM dw.dim_week
        WHERE source_calendar_id = 'CJ_2017'
        """
    ).fetchone()[0]

    return date_rows, week_rows


def load_date_week(conn, run_id):
    started_at = perf_counter()
    calendar_sql = read_calendar_sql()

    print(
        f"ĐANG XỬ LÝ | Date và Week | dw_load_id={run_id}",
        flush=True,
    )

    with conn.transaction():
        conn.execute(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
        )

        run = conn.execute(
            """
            SELECT source_batch_id, pipeline_version, source_calendar_id, status
            FROM audit.dw_load
            WHERE dw_load_id = %s
            FOR UPDATE
            """,
            (run_id,),
        ).fetchone()

        if run is None or run[3] != "RUNNING":
            raise ValueError(
                "DW load phải tồn tại và đang RUNNING."
            )

        batch_id, version, calendar_id, _ = run

        if version != PIPELINE_VERSION:
            raise ValueError(
                "Pipeline version không khớp nhật ký DW."
            )

        if calendar_id != "CJ_2017":
            raise ValueError(
                "Bước tạo lịch hiện tại chỉ hỗ trợ CJ_2017."
            )

        conn.execute(
            """
            SELECT set_config(
                'fmcg.source_batch_id', %s, true
            )
            """,
            (str(batch_id),),
        )

        conn.execute(
            """
            SELECT set_config(
                'fmcg.dw_load_id', %s, true
            )
            """,
            (str(run_id),),
        )

        dates_before, weeks_before = calendar_counts(conn)

        conn.execute(calendar_sql, prepare=False)

        dates_after, weeks_after = calendar_counts(conn)

    print_load_result(
        "dim_date",
        dates_after,
        dates_after - dates_before,
        dates_before,
    )

    print_load_result(
        "dim_week",
        weeks_after,
        weeks_after - weeks_before,
        weeks_before,
    )

    print(
        f"HOÀN TẤT | Date và Week"
        f" | {format_duration(perf_counter() - started_at)}"
        f" | dw_load_id={run_id} vẫn RUNNING",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Nạp Date và Week theo lần chạy DW."
    )
    parser.add_argument(
        "--dw-load-id",
        type=int,
        required=True,
    )
    args = parser.parse_args()

    if args.dw_load_id <= 0:
        parser.error("--dw-load-id phải lớn hơn 0.")

    with connect_db() as conn:
        acquire_lock(conn)

        state = conn.execute(
            """
            SELECT status
            FROM audit.dw_load
            WHERE dw_load_id = %s
            """,
            (args.dw_load_id,),
        ).fetchone()

        if state is None or state[0] != "RUNNING":
            raise ValueError(
                "DW load phải tồn tại và đang RUNNING."
            )

        try:
            load_date_week(conn, args.dw_load_id)
        except Exception as exc:
            mark_failed(
                conn,
                args.dw_load_id,
                "load_dim_date_week",
                f"{type(exc).__name__}: {exc}",
            )
            raise


if __name__ == "__main__":
    main()