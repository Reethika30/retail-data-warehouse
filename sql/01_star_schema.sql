-- ============================================================================
-- RETAIL DATA WAREHOUSE: STAR SCHEMA
-- Architecture: Denormalized dimension tables surrounding a central fact table
-- Optimized for: Fast analytical queries, BI reporting, OLAP workloads
-- ============================================================================

-- ============================================================================
-- DIMENSION TABLES
-- ============================================================================

CREATE TABLE IF NOT EXISTS dim_date (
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

-- Star Schema: Product dimension is FULLY DENORMALIZED
-- Category and subcategory info embedded directly in the product dimension
CREATE TABLE IF NOT EXISTS dim_product (
    product_key         INTEGER PRIMARY KEY,
    product_id          VARCHAR(20) NOT NULL,
    product_name        VARCHAR(200) NOT NULL,
    product_description TEXT,
    brand               VARCHAR(100),
    -- Denormalized category hierarchy
    category_name       VARCHAR(100) NOT NULL,
    category_description TEXT,
    subcategory_name    VARCHAR(100) NOT NULL,
    subcategory_description TEXT,
    -- Denormalized supplier info
    supplier_name       VARCHAR(200) NOT NULL,
    supplier_country    VARCHAR(100),
    supplier_region     VARCHAR(50),
    -- Product attributes
    unit_cost           DECIMAL(10,2) NOT NULL,
    unit_price          DECIMAL(10,2) NOT NULL,
    weight_kg           DECIMAL(8,3),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    launch_date         DATE,
    discontinue_date    DATE
);

-- Star Schema: Customer dimension is FULLY DENORMALIZED
-- Geographic hierarchy embedded directly
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key        INTEGER PRIMARY KEY,
    customer_id         VARCHAR(20) NOT NULL,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(200),
    phone               VARCHAR(30),
    -- Denormalized address/geography
    street_address      VARCHAR(300),
    city                VARCHAR(100) NOT NULL,
    state_province      VARCHAR(100) NOT NULL,
    postal_code         VARCHAR(20),
    country             VARCHAR(100) NOT NULL,
    region              VARCHAR(50) NOT NULL,
    -- Customer segmentation (denormalized)
    customer_segment    VARCHAR(50) NOT NULL,
    loyalty_tier        VARCHAR(20),
    acquisition_channel VARCHAR(50),
    registration_date   DATE NOT NULL,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_store (
    store_key           INTEGER PRIMARY KEY,
    store_id            VARCHAR(20) NOT NULL,
    store_name          VARCHAR(200) NOT NULL,
    store_type          VARCHAR(50) NOT NULL, -- 'Online', 'Physical', 'Warehouse'
    -- Denormalized geography
    city                VARCHAR(100),
    state_province      VARCHAR(100),
    country             VARCHAR(100) NOT NULL,
    region              VARCHAR(50) NOT NULL,
    -- Store attributes
    store_size_sqft     INTEGER,
    open_date           DATE NOT NULL,
    manager_name        VARCHAR(200),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_promotion (
    promotion_key       INTEGER PRIMARY KEY,
    promotion_id        VARCHAR(20) NOT NULL,
    promotion_name      VARCHAR(200) NOT NULL,
    promotion_type      VARCHAR(50) NOT NULL,  -- 'Discount', 'BOGO', 'Bundle', 'Clearance'
    discount_percent    DECIMAL(5,2),
    start_date          DATE NOT NULL,
    end_date            DATE NOT NULL,
    is_active           BOOLEAN NOT NULL
);

-- ============================================================================
-- FACT TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS fact_sales (
    sale_key            INTEGER PRIMARY KEY,
    -- Foreign keys to dimensions
    date_key            INTEGER NOT NULL REFERENCES dim_date(date_key),
    product_key         INTEGER NOT NULL REFERENCES dim_product(product_key),
    customer_key        INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    store_key           INTEGER NOT NULL REFERENCES dim_store(store_key),
    promotion_key       INTEGER REFERENCES dim_promotion(promotion_key),
    -- Degenerate dimension
    order_number        VARCHAR(30) NOT NULL,
    line_item_number    INTEGER NOT NULL,
    -- Measures
    quantity            INTEGER NOT NULL,
    unit_price          DECIMAL(10,2) NOT NULL,
    unit_cost           DECIMAL(10,2) NOT NULL,
    discount_amount     DECIMAL(10,2) NOT NULL DEFAULT 0,
    sales_amount        DECIMAL(12,2) NOT NULL,  -- quantity * unit_price - discount
    cost_amount         DECIMAL(12,2) NOT NULL,   -- quantity * unit_cost
    profit_amount       DECIMAL(12,2) NOT NULL,   -- sales_amount - cost_amount
    tax_amount          DECIMAL(10,2) NOT NULL DEFAULT 0,
    shipping_cost       DECIMAL(10,2) NOT NULL DEFAULT 0
);

-- ============================================================================
-- INDEXES for Star Schema query optimization
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_fact_sales_date ON fact_sales(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product ON fact_sales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer ON fact_sales(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_store ON fact_sales(store_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_promotion ON fact_sales(promotion_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_order ON fact_sales(order_number);

-- Composite indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_product ON fact_sales(date_key, product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_store ON fact_sales(date_key, store_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_date_customer ON fact_sales(date_key, customer_key);

-- Dimension table indexes for filtering
CREATE INDEX IF NOT EXISTS idx_dim_product_category ON dim_product(category_name);
CREATE INDEX IF NOT EXISTS idx_dim_product_brand ON dim_product(brand);
CREATE INDEX IF NOT EXISTS idx_dim_customer_segment ON dim_customer(customer_segment);
CREATE INDEX IF NOT EXISTS idx_dim_customer_region ON dim_customer(region);
CREATE INDEX IF NOT EXISTS idx_dim_store_type ON dim_store(store_type);
CREATE INDEX IF NOT EXISTS idx_dim_store_region ON dim_store(region);
CREATE INDEX IF NOT EXISTS idx_dim_date_year_month ON dim_date(year, month_number);
CREATE INDEX IF NOT EXISTS idx_dim_date_quarter ON dim_date(year, quarter);
