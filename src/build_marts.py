import argparse
from time import perf_counter

from load_staging import ROOT, connect_db
from dw_run import acquire_lock


SQL_FILE = ROOT / "sql" / "mart" / "01_create_views.sql"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_sales_mart(conn, view_name):
    source = conn.execute(
        """
        SELECT
            COUNT(*),
            COALESCE(SUM(quantity), 0),
            COALESCE(SUM(sales_value), 0),
            COALESCE(SUM(retail_disc), 0),
            COALESCE(SUM(coupon_disc), 0),
            COALESCE(SUM(coupon_match_disc), 0)
        FROM dw.fact_sales
        """
    ).fetchone()

    # view_name chỉ được truyền từ danh sách cố định bên dưới.
    target = conn.execute(
        f"""
        SELECT
            COALESCE(SUM(transaction_line_count), 0),
            COALESCE(SUM(total_quantity), 0),
            COALESCE(SUM(total_sales_value), 0),
            COALESCE(SUM(total_retail_disc), 0),
            COALESCE(SUM(total_coupon_disc), 0),
            COALESCE(SUM(total_coupon_match_disc), 0)
        FROM {view_name}
        """
    ).fetchone()

    require(source == target, f"{view_name}: tổng số liệu không khớp.")

    if view_name == "mart.v_sales_daily":
        keys = "date_key, product_key, store_key"
    else:
        keys = "week_key, product_key, store_key"

    duplicates = conn.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT {keys}
            FROM {view_name}
            GROUP BY {keys}
            HAVING COUNT(*) > 1
        ) duplicated
        """
    ).fetchone()[0]

    require(duplicates == 0, f"{view_name}: trùng mức chi tiết.")

    return conn.execute(
        f"SELECT COUNT(*) FROM {view_name}"
    ).fetchone()[0]


def verify_campaign_mart(conn):
    source = conn.execute(
        """
        SELECT
            (SELECT COUNT(*)
             FROM dw.bridge_campaign_household),
            (SELECT COALESCE(SUM(redemption_record_count), 0)
             FROM dw.fact_coupon_redemption),
            (SELECT COUNT(*)
             FROM dw.dim_campaign)
        """
    ).fetchone()

    target = conn.execute(
        """
        SELECT
            COALESCE(SUM(recipient_household_count), 0),
            COALESCE(SUM(redemption_record_count), 0),
            COUNT(*)
        FROM mart.v_campaign_coupon_summary
        """
    ).fetchone()

    require(
        source == target,
        "Campaign Mart: số hộ–chiến dịch, lượt dùng hoặc số chiến dịch lệch.",
    )

    invalid = conn.execute(
        """
        SELECT COUNT(*)
        FROM mart.v_campaign_coupon_summary
        WHERE redeeming_household_count > recipient_household_count
           OR redeeming_household_count > redemption_record_count
           OR redeemed_coupon_count > redemption_record_count
        """
    ).fetchone()[0]

    require(invalid == 0, "Campaign Mart: các chỉ số không hợp lệ.")

    duplicates = conn.execute(
        """
        SELECT COUNT(*)
        FROM (
            SELECT campaign_key
            FROM mart.v_campaign_coupon_summary
            GROUP BY campaign_key
            HAVING COUNT(*) > 1
        ) duplicated
        """
    ).fetchone()[0]

    require(duplicates == 0, "Campaign Mart: trùng chiến dịch.")

    return target[2]


def build_marts(run_id):
    started = perf_counter()
    statement = SQL_FILE.read_text(encoding="utf-8-sig")
    require(statement.strip(), "File SQL tạo Mart đang rỗng.")

    results = []

    with connect_db() as conn:
        acquire_lock(conn)

        with conn.transaction():
            conn.execute(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
            )

            run = conn.execute(
                """
                SELECT status
                FROM audit.dw_load
                WHERE dw_load_id = %s
                FOR SHARE
                """,
                (run_id,),
            ).fetchone()

            require(
                run is not None and run[0] == "SUCCESS",
                "Lần chạy DW phải tồn tại và đã SUCCESS.",
            )

            # Tránh chọn một lần SUCCESS cũ trong khi lần khác
            # đang cập nhật dữ liệu dùng chung.
            running = conn.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM audit.dw_load
                    WHERE status = 'RUNNING'
                )
                """
            ).fetchone()[0]

            require(
                not running,
                "Có lần nạp DW đang RUNNING; hãy hoàn tất trước.",
            )

            print("ĐANG XỬ LÝ | Tạo ba view Data Mart", flush=True)
            conn.execute(statement, prepare=False)

            for view in (
                "mart.v_sales_daily",
                "mart.v_sales_promotion_weekly",
            ):
                print(f"ĐANG ĐỐI SOÁT | {view}", flush=True)
                rows = verify_sales_mart(conn, view)
                results.append((view, rows))

            view = "mart.v_campaign_coupon_summary"
            print(f"ĐANG ĐỐI SOÁT | {view}", flush=True)
            rows = verify_campaign_mart(conn)
            results.append((view, rows))

        # Chỉ báo PASS khi transaction đã commit.
        for view, rows in results:
            print(
                f"PASS | {view} | {rows:,} dòng | Đối soát khớp",
                flush=True,
            )

    elapsed = perf_counter() - started
    minutes, seconds = divmod(elapsed, 60)

    print(
        f"HOÀN TẤT | Data Mart"
        f" | {int(minutes)} phút {seconds:.1f} giây",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Tạo và đối soát Data Mart sau khi DW SUCCESS."
    )
    parser.add_argument("--dw-load-id", type=int, required=True)
    args = parser.parse_args()

    try:
        build_marts(args.dw_load_id)
    except Exception as exc:
        print(f"FAILED | Data Mart | {exc}", flush=True)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()