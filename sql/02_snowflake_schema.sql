-- ============================================================================
-- RETAIL DATA WAREHOUSE: SNOWFLAKE SCHEMA
-- Architecture: Normalized dimension tables with sub-dimensions
-- Optimized for: Storage efficiency, data integrity, reduced redundancy
-- ============================================================================

-- ============================================================================
-- NORMALIZED SUB-DIMENSION TABLES
-- ============================================================================

-- Geography hierarchy (shared by customer, store)
CREATE TABLE IF NOT EXISTS dim_region (
    region_key          INTEGER PRIMARY KEY,
    region_name         VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_country (
    country_key         INTEGER PRIMARY KEY,
    country_name        VARCHAR(100) NOT NULL,
    region_key          INTEGER NOT NULL REFERENCES dim_region(region_key)
);

CREATE TABLE IF NOT EXISTS dim_state_province (
    state_province_key  INTEGER PRIMARY KEY,
    state_province_name VARCHAR(100) NOT NULL,
    country_key         INTEGER NOT NULL REFERENCES dim_country(country_key)
);

CREATE TABLE IF NOT EXISTS dim_city (
    city_key            INTEGER PRIMARY KEY,
    city_name           VARCHAR(100) NOT NULL,
    state_province_key  INTEGER NOT NULL REFERENCES dim_state_province(state_province_key)
);

-- Product hierarchy: Category -> Subcategory -> Product
CREATE TABLE IF NOT EXISTS dim_category (
    category_key        INTEGER PRIMARY KEY,
    category_name       VARCHAR(100) NOT NULL UNIQUE,
    category_description TEXT
);

CREATE TABLE IF NOT EXISTS dim_subcategory (
    subcategory_key     INTEGER PRIMARY KEY,
    subcategory_name    VARCHAR(100) NOT NULL,
    subcategory_description TEXT,
    category_key        INTEGER NOT NULL REFERENCES dim_category(category_key)
);

CREATE TABLE IF NOT EXISTS dim_supplier (
    supplier_key        INTEGER PRIMARY KEY,
    supplier_name       VARCHAR(200) NOT NULL,
    city_key            INTEGER REFERENCES dim_city(city_key)
);

CREATE TABLE IF NOT EXISTS dim_brand (
    brand_key           INTEGER PRIMARY KEY,
    brand_name          VARCHAR(100) NOT NULL UNIQUE
);

-- Customer segmentation normalized out
CREATE TABLE IF NOT EXISTS dim_customer_segment (
    segment_key         INTEGER PRIMARY KEY,
    segment_name        VARCHAR(50) NOT NULL UNIQUE,
    segment_description TEXT
);

CREATE TABLE IF NOT EXISTS dim_loyalty_tier (
    tier_key            INTEGER PRIMARY KEY,
    tier_name           VARCHAR(20) NOT NULL UNIQUE,
    min_points          INTEGER,
    max_points          INTEGER,
    benefits_description TEXT
);

-- ============================================================================
-- MAIN DIMENSION TABLES (Normalized - reference sub-dimensions via FK)
-- ============================================================================

CREATE TABLE IF NOT EXISTS dim_date_sf (
    date_key            INTEGER PRIMARY KEY,
    full_date           DATE NOT NULL,
    day_of_week         INTEGER NOT NULL,
    day_name            VARCHAR(10) NOT NULL,
    day_of_month        INTEGER NOT NULL,
    day_of_year         INTEGER NOT NULL,
    week_of_year        INTEGER NOT NULL,
    month_number        INTEGER NOT NULL,
    month_name          VARCHAR(10) NOT NULL,
    quarter             INTEGER NOT NULL,
    year                INTEGER NOT NULL,
    is_weekend          BOOLEAN NOT NULL,
    is_holiday          BOOLEAN NOT NULL,
    fiscal_quarter      INTEGER NOT NULL,
    fiscal_year         INTEGER NOT NULL
);

-- Snowflake Schema: Product dimension references normalized sub-dimensions
CREATE TABLE IF NOT EXISTS dim_product_sf (
    product_key         INTEGER PRIMARY KEY,
    product_id          VARCHAR(20) NOT NULL,
    product_name        VARCHAR(200) NOT NULL,
    product_description TEXT,
    -- Foreign keys to normalized sub-dimensions
    brand_key           INTEGER REFERENCES dim_brand(brand_key),
    subcategory_key     INTEGER NOT NULL REFERENCES dim_subcategory(subcategory_key),
    supplier_key        INTEGER REFERENCES dim_supplier(supplier_key),
    -- Product attributes
    unit_cost           DECIMAL(10,2) NOT NULL,
    unit_price          DECIMAL(10,2) NOT NULL,
    weight_kg           DECIMAL(8,3),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    launch_date         DATE,
    discontinue_date    DATE
);

-- Snowflake Schema: Customer dimension references normalized sub-dimensions
CREATE TABLE IF NOT EXISTS dim_customer_sf (
    customer_key        INTEGER PRIMARY KEY,
    customer_id         VARCHAR(20) NOT NULL,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(200),
    phone               VARCHAR(30),
    street_address      VARCHAR(300),
    postal_code         VARCHAR(20),
    -- Foreign keys to normalized geography
    city_key            INTEGER NOT NULL REFERENCES dim_city(city_key),
    -- Foreign keys to normalized segments
    segment_key         INTEGER NOT NULL REFERENCES dim_customer_segment(segment_key),
    tier_key            INTEGER REFERENCES dim_loyalty_tier(tier_key),
    acquisition_channel VARCHAR(50),
    registration_date   DATE NOT NULL,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_store_sf (
    store_key           INTEGER PRIMARY KEY,
    store_id            VARCHAR(20) NOT NULL,
    store_name          VARCHAR(200) NOT NULL,
    store_type          VARCHAR(50) NOT NULL,
    -- Foreign key to normalized geography
    city_key            INTEGER REFERENCES dim_city(city_key),
    -- Store attributes
    store_size_sqft     INTEGER,
    open_date           DATE NOT NULL,
    manager_name        VARCHAR(200),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_promotion_sf (
    promotion_key       INTEGER PRIMARY KEY,
    promotion_id        VARCHAR(20) NOT NULL,
    promotion_name      VARCHAR(200) NOT NULL,
    promotion_type      VARCHAR(50) NOT NULL,
    discount_percent    DECIMAL(5,2),
    start_date          DATE NOT NULL,
    end_date            DATE NOT NULL,
    is_active           BOOLEAN NOT NULL
);

-- ============================================================================
-- FACT TABLE (same grain as Star Schema)
-- ============================================================================

CREATE TABLE IF NOT EXISTS fact_sales_sf (
    sale_key            INTEGER PRIMARY KEY,
    date_key            INTEGER NOT NULL REFERENCES dim_date_sf(date_key),
    product_key         INTEGER NOT NULL REFERENCES dim_product_sf(product_key),
    customer_key        INTEGER NOT NULL REFERENCES dim_customer_sf(customer_key),
    store_key           INTEGER NOT NULL REFERENCES dim_store_sf(store_key),
    promotion_key       INTEGER REFERENCES dim_promotion_sf(promotion_key),
    order_number        VARCHAR(30) NOT NULL,
    line_item_number    INTEGER NOT NULL,
    quantity            INTEGER NOT NULL,
    unit_price          DECIMAL(10,2) NOT NULL,
    unit_cost           DECIMAL(10,2) NOT NULL,
    discount_amount     DECIMAL(10,2) NOT NULL DEFAULT 0,
    sales_amount        DECIMAL(12,2) NOT NULL,
    cost_amount         DECIMAL(12,2) NOT NULL,
    profit_amount       DECIMAL(12,2) NOT NULL,
    tax_amount          DECIMAL(10,2) NOT NULL DEFAULT 0,
    shipping_cost       DECIMAL(10,2) NOT NULL DEFAULT 0
);

-- ============================================================================
-- INDEXES for Snowflake Schema
-- ============================================================================

-- Fact table indexes (identical to star schema)
CREATE INDEX IF NOT EXISTS idx_fact_sf_date ON fact_sales_sf(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_sf_product ON fact_sales_sf(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sf_customer ON fact_sales_sf(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_sf_store ON fact_sales_sf(store_key);
CREATE INDEX IF NOT EXISTS idx_fact_sf_promotion ON fact_sales_sf(promotion_key);
CREATE INDEX IF NOT EXISTS idx_fact_sf_order ON fact_sales_sf(order_number);

-- Sub-dimension FK indexes (critical for snowflake join performance)
CREATE INDEX IF NOT EXISTS idx_country_region ON dim_country(region_key);
CREATE INDEX IF NOT EXISTS idx_state_country ON dim_state_province(country_key);
CREATE INDEX IF NOT EXISTS idx_city_state ON dim_city(state_province_key);
CREATE INDEX IF NOT EXISTS idx_subcategory_category ON dim_subcategory(category_key);
CREATE INDEX IF NOT EXISTS idx_supplier_city ON dim_supplier(city_key);
CREATE INDEX IF NOT EXISTS idx_product_sf_subcategory ON dim_product_sf(subcategory_key);
CREATE INDEX IF NOT EXISTS idx_product_sf_brand ON dim_product_sf(brand_key);
CREATE INDEX IF NOT EXISTS idx_product_sf_supplier ON dim_product_sf(supplier_key);
CREATE INDEX IF NOT EXISTS idx_customer_sf_city ON dim_customer_sf(city_key);
CREATE INDEX IF NOT EXISTS idx_customer_sf_segment ON dim_customer_sf(segment_key);
CREATE INDEX IF NOT EXISTS idx_customer_sf_tier ON dim_customer_sf(tier_key);
CREATE INDEX IF NOT EXISTS idx_store_sf_city ON dim_store_sf(city_key);
