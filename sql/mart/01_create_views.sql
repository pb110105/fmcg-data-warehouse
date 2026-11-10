-- 1. Bán hàng theo ngày – sản phẩm – cửa hàng
CREATE OR REPLACE VIEW mart.v_sales_daily AS
SELECT
    s.date_key,
    s.product_key,
    s.store_key,
    COUNT(*) AS transaction_line_count,
    SUM(s.quantity) AS total_quantity,
    SUM(s.sales_value) AS total_sales_value,
    SUM(s.retail_disc) AS total_retail_disc,
    SUM(s.coupon_disc) AS total_coupon_disc,
    SUM(s.coupon_match_disc) AS total_coupon_match_disc
FROM dw.fact_sales s
GROUP BY
    s.date_key,
    s.product_key,
    s.store_key;


-- 2. Bán hàng theo tuần và điều kiện trưng bày/mailer
CREATE OR REPLACE VIEW mart.v_sales_promotion_weekly AS
WITH sales_weekly AS (
    SELECT
        week_key,
        product_key,
        store_key,
        COUNT(*) AS transaction_line_count,
        SUM(quantity) AS total_quantity,
        SUM(sales_value) AS total_sales_value,
        SUM(retail_disc) AS total_retail_disc,
        SUM(coupon_disc) AS total_coupon_disc,
        SUM(coupon_match_disc) AS total_coupon_match_disc
    FROM dw.fact_sales
    GROUP BY
        week_key,
        product_key,
        store_key
)
SELECT
    s.*,
    (p.promotion_weekly_key IS NOT NULL) AS promotion_matched,
    p.has_display,
    p.has_mailer,
    p.promotion_code_unknown_flag
FROM sales_weekly s
LEFT JOIN dw.fact_promotion_weekly p
    ON p.product_key = s.product_key
   AND p.store_key = s.store_key
   AND p.week_key = s.week_key;


-- 3. Thống kê chiến dịch và sử dụng coupon
CREATE OR REPLACE VIEW mart.v_campaign_coupon_summary AS
WITH recipients AS (
    SELECT
        campaign_key,
        COUNT(*) AS recipient_household_count
    FROM dw.bridge_campaign_household
    GROUP BY campaign_key
),
redemptions AS (
    SELECT
        campaign_key,
        COUNT(DISTINCT household_key)
            AS redeeming_household_count,
        SUM(redemption_record_count)
            AS redemption_record_count,
        COUNT(DISTINCT coupon_key)
            AS redeemed_coupon_count
    FROM dw.fact_coupon_redemption
    GROUP BY campaign_key
)
SELECT
    c.campaign_key,
    c.campaign_id,
    c.campaign_type,
    c.start_date,
    c.end_date,

    COALESCE(h.recipient_household_count, 0)
        AS recipient_household_count,

    COALESCE(r.redeeming_household_count, 0)
        AS redeeming_household_count,

    COALESCE(r.redemption_record_count, 0)
        AS redemption_record_count,

    COALESCE(r.redeemed_coupon_count, 0)
        AS redeemed_coupon_count,

    COALESCE(r.redeeming_household_count, 0)::numeric
        / NULLIF(h.recipient_household_count, 0)
        AS household_redemption_rate,

    COALESCE(r.redemption_record_count, 0)::numeric
        / NULLIF(r.redeeming_household_count, 0)
        AS records_per_redeeming_household

FROM dw.dim_campaign c
LEFT JOIN recipients h USING (campaign_key)
LEFT JOIN redemptions r USING (campaign_key);