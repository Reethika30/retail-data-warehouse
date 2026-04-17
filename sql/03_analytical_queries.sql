-- ============================================================================
-- ANALYTICAL QUERIES: Star Schema vs Snowflake Schema
-- Side-by-side comparison demonstrating query complexity differences
-- ============================================================================

-- ============================================================================
-- QUERY 1: Monthly Revenue by Product Category
-- Business Question: "What is the monthly revenue trend per product category?"
-- ============================================================================

-- STAR SCHEMA (Simple - direct join, 2 tables)
-- Advantage: Single join path, category embedded in product dimension
SELECT
    d.year,
    d.month_name,
    d.month_number,
    p.category_name,
    SUM(f.sales_amount)     AS total_revenue,
    SUM(f.profit_amount)    AS total_profit,
    SUM(f.quantity)          AS units_sold,
    ROUND(AVG(f.sales_amount / NULLIF(f.quantity, 0)), 2) AS avg_selling_price
FROM fact_sales f
JOIN dim_date d     ON f.date_key = d.date_key
JOIN dim_product p  ON f.product_key = p.product_key
WHERE d.year = 2024
GROUP BY d.year, d.month_name, d.month_number, p.category_name
ORDER BY d.month_number, total_revenue DESC;


-- SNOWFLAKE SCHEMA (More complex - requires joining through subcategory to category)
-- Disadvantage: Extra join through normalized hierarchy
SELECT
    d.year,
    d.month_name,
    d.month_number,
    cat.category_name,
    SUM(f.sales_amount)     AS total_revenue,
    SUM(f.profit_amount)    AS total_profit,
    SUM(f.quantity)          AS units_sold,
    ROUND(AVG(f.sales_amount / NULLIF(f.quantity, 0)), 2) AS avg_selling_price
FROM fact_sales_sf f
JOIN dim_date_sf d          ON f.date_key = d.date_key
JOIN dim_product_sf p       ON f.product_key = p.product_key
JOIN dim_subcategory sub    ON p.subcategory_key = sub.subcategory_key
JOIN dim_category cat       ON sub.category_key = cat.category_key
WHERE d.year = 2024
GROUP BY d.year, d.month_name, d.month_number, cat.category_name
ORDER BY d.month_number, total_revenue DESC;


-- ============================================================================
-- QUERY 2: Top Customers by Region with Loyalty Analysis
-- Business Question: "Who are the top 20 customers by revenue per region?"
-- ============================================================================

-- STAR SCHEMA (Direct - geography denormalized in customer dim)
SELECT
    c.region,
    c.country,
    c.customer_segment,
    c.loyalty_tier,
    c.first_name || ' ' || c.last_name AS customer_name,
    COUNT(DISTINCT f.order_number) AS total_orders,
    SUM(f.sales_amount)             AS lifetime_revenue,
    SUM(f.profit_amount)            AS lifetime_profit,
    ROUND(SUM(f.sales_amount) / COUNT(DISTINCT f.order_number), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.region, c.country, c.customer_segment, c.loyalty_tier,
         c.first_name, c.last_name
ORDER BY lifetime_revenue DESC
LIMIT 20;


-- SNOWFLAKE SCHEMA (Complex - must traverse geography hierarchy)
SELECT
    r.region_name,
    co.country_name,
    seg.segment_name,
    lt.tier_name,
    c.first_name || ' ' || c.last_name AS customer_name,
    COUNT(DISTINCT f.order_number) AS total_orders,
    SUM(f.sales_amount)             AS lifetime_revenue,
    SUM(f.profit_amount)            AS lifetime_profit,
    ROUND(SUM(f.sales_amount) / COUNT(DISTINCT f.order_number), 2) AS avg_order_value
FROM fact_sales_sf f
JOIN dim_customer_sf c          ON f.customer_key = c.customer_key
JOIN dim_city ci                ON c.city_key = ci.city_key
JOIN dim_state_province sp      ON ci.state_province_key = sp.state_province_key
JOIN dim_country co             ON sp.country_key = co.country_key
JOIN dim_region r               ON co.region_key = r.region_key
JOIN dim_customer_segment seg   ON c.segment_key = seg.segment_key
LEFT JOIN dim_loyalty_tier lt   ON c.tier_key = lt.tier_key
GROUP BY r.region_name, co.country_name, seg.segment_name, lt.tier_name,
         c.first_name, c.last_name
ORDER BY lifetime_revenue DESC
LIMIT 20;


-- ============================================================================
-- QUERY 3: Store Performance Dashboard
-- Business Question: "Compare YoY store performance by region and type"
-- ============================================================================

-- STAR SCHEMA
SELECT
    s.region,
    s.store_type,
    s.store_name,
    d.year,
    d.quarter,
    SUM(f.sales_amount)                 AS quarterly_revenue,
    SUM(f.profit_amount)                AS quarterly_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                         AS profit_margin_pct,
    COUNT(DISTINCT f.order_number)      AS order_count,
    COUNT(DISTINCT f.customer_key)      AS unique_customers,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.customer_key), 0), 2)
                                         AS revenue_per_customer
FROM fact_sales f
JOIN dim_date d     ON f.date_key = d.date_key
JOIN dim_store s    ON f.store_key = s.store_key
WHERE d.year IN (2023, 2024)
GROUP BY s.region, s.store_type, s.store_name, d.year, d.quarter
ORDER BY s.region, s.store_name, d.year, d.quarter;


-- SNOWFLAKE SCHEMA
SELECT
    r.region_name,
    s.store_type,
    s.store_name,
    d.year,
    d.quarter,
    SUM(f.sales_amount)                 AS quarterly_revenue,
    SUM(f.profit_amount)                AS quarterly_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                         AS profit_margin_pct,
    COUNT(DISTINCT f.order_number)      AS order_count,
    COUNT(DISTINCT f.customer_key)      AS unique_customers,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.customer_key), 0), 2)
                                         AS revenue_per_customer
FROM fact_sales_sf f
JOIN dim_date_sf d              ON f.date_key = d.date_key
JOIN dim_store_sf s             ON f.store_key = s.store_key
JOIN dim_city ci                ON s.city_key = ci.city_key
JOIN dim_state_province sp      ON ci.state_province_key = sp.state_province_key
JOIN dim_country co             ON sp.country_key = co.country_key
JOIN dim_region r               ON co.region_key = r.region_key
WHERE d.year IN (2023, 2024)
GROUP BY r.region_name, s.store_type, s.store_name, d.year, d.quarter
ORDER BY r.region_name, s.store_name, d.year, d.quarter;


-- ============================================================================
-- QUERY 4: Promotion Effectiveness Analysis
-- Business Question: "Which promotions drove the highest incremental revenue?"
-- ============================================================================

-- STAR SCHEMA
SELECT
    pr.promotion_name,
    pr.promotion_type,
    pr.discount_percent,
    p.category_name,
    COUNT(DISTINCT f.order_number)  AS promo_orders,
    SUM(f.quantity)                  AS promo_units,
    SUM(f.sales_amount)             AS promo_revenue,
    SUM(f.discount_amount)          AS total_discount_given,
    SUM(f.profit_amount)            AS promo_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                     AS profit_margin_pct
FROM fact_sales f
JOIN dim_promotion pr   ON f.promotion_key = pr.promotion_key
JOIN dim_product p      ON f.product_key = p.product_key
WHERE pr.is_active = TRUE
GROUP BY pr.promotion_name, pr.promotion_type, pr.discount_percent, p.category_name
ORDER BY promo_revenue DESC;


-- SNOWFLAKE SCHEMA
SELECT
    pr.promotion_name,
    pr.promotion_type,
    pr.discount_percent,
    cat.category_name,
    COUNT(DISTINCT f.order_number)  AS promo_orders,
    SUM(f.quantity)                  AS promo_units,
    SUM(f.sales_amount)             AS promo_revenue,
    SUM(f.discount_amount)          AS total_discount_given,
    SUM(f.profit_amount)            AS promo_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                     AS profit_margin_pct
FROM fact_sales_sf f
JOIN dim_promotion_sf pr        ON f.promotion_key = pr.promotion_key
JOIN dim_product_sf p           ON f.product_key = p.product_key
JOIN dim_subcategory sub        ON p.subcategory_key = sub.subcategory_key
JOIN dim_category cat           ON sub.category_key = cat.category_key
WHERE pr.is_active = TRUE
GROUP BY pr.promotion_name, pr.promotion_type, pr.discount_percent, cat.category_name
ORDER BY promo_revenue DESC;


-- ============================================================================
-- QUERY 5: Market Basket / Cross-Category Analysis
-- Business Question: "Which product categories are frequently purchased together?"
-- ============================================================================

-- STAR SCHEMA (Elegant self-join)
SELECT
    p1.category_name AS category_a,
    p2.category_name AS category_b,
    COUNT(DISTINCT f1.order_number) AS co_occurrence_count,
    SUM(f1.sales_amount) + SUM(f2.sales_amount) AS combined_revenue
FROM fact_sales f1
JOIN fact_sales f2      ON f1.order_number = f2.order_number
                        AND f1.product_key < f2.product_key
JOIN dim_product p1     ON f1.product_key = p1.product_key
JOIN dim_product p2     ON f2.product_key = p2.product_key
WHERE p1.category_name <> p2.category_name
GROUP BY p1.category_name, p2.category_name
HAVING COUNT(DISTINCT f1.order_number) > 5
ORDER BY co_occurrence_count DESC
LIMIT 20;


-- SNOWFLAKE SCHEMA (Same concept, more joins for category access)
SELECT
    cat1.category_name AS category_a,
    cat2.category_name AS category_b,
    COUNT(DISTINCT f1.order_number) AS co_occurrence_count,
    SUM(f1.sales_amount) + SUM(f2.sales_amount) AS combined_revenue
FROM fact_sales_sf f1
JOIN fact_sales_sf f2       ON f1.order_number = f2.order_number
                            AND f1.product_key < f2.product_key
JOIN dim_product_sf p1      ON f1.product_key = p1.product_key
JOIN dim_subcategory sub1   ON p1.subcategory_key = sub1.subcategory_key
JOIN dim_category cat1      ON sub1.category_key = cat1.category_key
JOIN dim_product_sf p2      ON f2.product_key = p2.product_key
JOIN dim_subcategory sub2   ON p2.subcategory_key = sub2.subcategory_key
JOIN dim_category cat2      ON sub2.category_key = cat2.category_key
WHERE cat1.category_name <> cat2.category_name
GROUP BY cat1.category_name, cat2.category_name
HAVING COUNT(DISTINCT f1.order_number) > 5
ORDER BY co_occurrence_count DESC
LIMIT 20;


-- ============================================================================
-- QUERY 6: Supplier Performance Scorecard
-- Business Question: "Rank suppliers by profitability and delivery regions"
-- ============================================================================

-- STAR SCHEMA
SELECT
    p.supplier_name,
    p.supplier_country,
    p.supplier_region,
    COUNT(DISTINCT p.product_key) AS products_supplied,
    SUM(f.quantity)                AS total_units_sold,
    SUM(f.sales_amount)           AS total_revenue,
    SUM(f.cost_amount)            AS total_cost,
    SUM(f.profit_amount)          AS total_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                   AS profit_margin_pct,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT p.product_key), 0), 2)
                                   AS revenue_per_product
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.supplier_name, p.supplier_country, p.supplier_region
ORDER BY total_profit DESC;


-- SNOWFLAKE SCHEMA
SELECT
    sup.supplier_name,
    co.country_name     AS supplier_country,
    r.region_name       AS supplier_region,
    COUNT(DISTINCT p.product_key)  AS products_supplied,
    SUM(f.quantity)                 AS total_units_sold,
    SUM(f.sales_amount)            AS total_revenue,
    SUM(f.cost_amount)             AS total_cost,
    SUM(f.profit_amount)           AS total_profit,
    ROUND(SUM(f.profit_amount) * 100.0 / NULLIF(SUM(f.sales_amount), 0), 2)
                                    AS profit_margin_pct,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT p.product_key), 0), 2)
                                    AS revenue_per_product
FROM fact_sales_sf f
JOIN dim_product_sf p           ON f.product_key = p.product_key
JOIN dim_supplier sup           ON p.supplier_key = sup.supplier_key
LEFT JOIN dim_city ci           ON sup.city_key = ci.city_key
LEFT JOIN dim_state_province sp ON ci.state_province_key = sp.state_province_key
LEFT JOIN dim_country co        ON sp.country_key = co.country_key
LEFT JOIN dim_region r          ON co.region_key = r.region_key
GROUP BY sup.supplier_name, co.country_name, r.region_name
ORDER BY total_profit DESC;
