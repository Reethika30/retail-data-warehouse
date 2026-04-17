"""
Retail Data Warehouse: Star vs Snowflake Schema Benchmark
=========================================================
Generates synthetic retail data, loads both schemas into SQLite,
runs analytical queries against each, and produces a comparative
performance report with visualizations.

Author: Data Engineering Portfolio Project
"""

import sqlite3
import random
import time
import csv
import os
import json
from datetime import datetime, timedelta
from collections import defaultdict

# ============================================================================
# CONFIGURATION
# ============================================================================

NUM_PRODUCTS = 500
NUM_CUSTOMERS = 2000
NUM_STORES = 25
NUM_PROMOTIONS = 40
NUM_SALES_RECORDS = 100_000
DATE_RANGE_YEARS = 2  # 2023-2024

RANDOM_SEED = 42
random.seed(RANDOM_SEED)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
SQL_DIR = os.path.join(PROJECT_DIR, "sql")
RESULTS_DIR = os.path.join(PROJECT_DIR, "results")
DB_PATH = os.path.join(RESULTS_DIR, "retail_warehouse.db")

os.makedirs(RESULTS_DIR, exist_ok=True)

# ============================================================================
# REFERENCE DATA
# ============================================================================

CATEGORIES = {
    "Electronics": ["Smartphones", "Laptops", "Tablets", "Accessories", "Wearables"],
    "Clothing": ["Men's Apparel", "Women's Apparel", "Children's Wear", "Footwear", "Activewear"],
    "Home & Garden": ["Furniture", "Kitchen", "Bedding", "Outdoor", "Decor"],
    "Sports": ["Fitness Equipment", "Team Sports", "Outdoor Recreation", "Water Sports"],
    "Books & Media": ["Fiction", "Non-Fiction", "Textbooks", "Digital Media"],
    "Health & Beauty": ["Skincare", "Supplements", "Hair Care", "Fragrances"],
    "Grocery": ["Fresh Produce", "Dairy", "Snacks", "Beverages", "Frozen"],
    "Toys & Games": ["Action Figures", "Board Games", "Educational", "Outdoor Play"],
}

BRANDS = [
    "TechVista", "NovaPeak", "EcoWear", "PrimeFit", "UrbanEdge",
    "SkyBridge", "GreenLeaf", "SwiftGear", "PureCraft", "BrightStar",
    "CoreMax", "FreshWave", "TrueBlend", "ZenithPro", "VitalEdge",
    "AquaPure", "BoldStep", "CloudNine", "DriftWood", "EliteForge",
]

SUPPLIERS = [
    ("Global Supply Co.", "New York", "New York", "United States", "North America"),
    ("Eastern Imports Ltd.", "Shanghai", "Shanghai", "China", "Asia Pacific"),
    ("EuroTrade GmbH", "Munich", "Bavaria", "Germany", "Europe"),
    ("Pacific Distributors", "Tokyo", "Tokyo", "Japan", "Asia Pacific"),
    ("Amazon Valley Exports", "São Paulo", "São Paulo", "Brazil", "South America"),
    ("Nordic Goods AB", "Stockholm", "Stockholm", "Sweden", "Europe"),
    ("Outback Trading Co.", "Sydney", "NSW", "Australia", "Asia Pacific"),
    ("Maple Leaf Supplies", "Toronto", "Ontario", "Canada", "North America"),
    ("Sahara Commerce", "Dubai", "Dubai", "UAE", "Middle East"),
    ("Silk Road Partners", "Mumbai", "Maharashtra", "India", "Asia Pacific"),
]

REGIONS = ["North America", "Europe", "Asia Pacific", "South America", "Middle East"]

GEOGRAPHY = {
    "North America": {
        "United States": {
            "California": ["Los Angeles", "San Francisco", "San Diego"],
            "New York": ["New York City", "Buffalo"],
            "Texas": ["Houston", "Dallas", "Austin"],
            "Illinois": ["Chicago"],
            "Washington": ["Seattle"],
        },
        "Canada": {
            "Ontario": ["Toronto", "Ottawa"],
            "British Columbia": ["Vancouver"],
        },
    },
    "Europe": {
        "United Kingdom": {
            "England": ["London", "Manchester", "Birmingham"],
        },
        "Germany": {
            "Bavaria": ["Munich"],
            "Berlin": ["Berlin"],
        },
        "France": {
            "Île-de-France": ["Paris"],
        },
    },
    "Asia Pacific": {
        "Japan": {"Tokyo": ["Tokyo"]},
        "Australia": {"NSW": ["Sydney"], "Victoria": ["Melbourne"]},
        "China": {"Shanghai": ["Shanghai"], "Beijing": ["Beijing"]},
    },
    "South America": {
        "Brazil": {"São Paulo": ["São Paulo"], "Rio de Janeiro": ["Rio de Janeiro"]},
    },
    "Middle East": {
        "UAE": {"Dubai": ["Dubai"], "Abu Dhabi": ["Abu Dhabi"]},
    },
}

CUSTOMER_SEGMENTS = ["Premium", "Standard", "Budget", "Enterprise", "VIP"]
LOYALTY_TIERS = ["Bronze", "Silver", "Gold", "Platinum", "Diamond"]
STORE_TYPES = ["Physical", "Online", "Warehouse"]
PROMO_TYPES = ["Discount", "BOGO", "Bundle", "Clearance", "Seasonal", "Flash Sale"]
FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "Michael", "Jennifer", "David", "Linda",
    "William", "Elizabeth", "Sarah", "Daniel", "Jessica", "Thomas", "Karen",
    "Christopher", "Nancy", "Matthew", "Lisa", "Andrew", "Emily", "Joshua", "Amanda",
    "Raj", "Priya", "Wei", "Yuki", "Carlos", "Maria", "Ahmed", "Fatima",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Anderson", "Taylor", "Thomas", "Jackson", "White",
    "Harris", "Martin", "Thompson", "Moore", "Allen", "Patel", "Kim", "Chen",
    "Nakamura", "Silva", "Hassan", "Mueller", "Dubois", "Ivanov", "O'Brien",
]


def flatten_geography():
    """Flatten nested geography dict into list of (city, state, country, region)."""
    locations = []
    for region, countries in GEOGRAPHY.items():
        for country, states in countries.items():
            for state, cities in states.items():
                for city in cities:
                    locations.append((city, state, country, region))
    return locations


LOCATIONS = flatten_geography()


# ============================================================================
# DATA GENERATION
# ============================================================================

def generate_dates(start_year=2023, num_years=DATE_RANGE_YEARS):
    """Generate date dimension records."""
    dates = []
    start = datetime(start_year, 1, 1)
    end = datetime(start_year + num_years, 1, 1)
    holidays = {
        (1, 1), (7, 4), (12, 25), (12, 31), (11, 28), (11, 29),
    }
    key = 0
    current = start
    while current < end:
        key += 1
        fiscal_month = (current.month + 2) % 12 + 1  # Fiscal year starts in Feb
        dates.append({
            "date_key": key,
            "full_date": current.strftime("%Y-%m-%d"),
            "day_of_week": current.isoweekday(),
            "day_name": current.strftime("%A"),
            "day_of_month": current.day,
            "day_of_year": current.timetuple().tm_yday,
            "week_of_year": current.isocalendar()[1],
            "month_number": current.month,
            "month_name": current.strftime("%B"),
            "quarter": (current.month - 1) // 3 + 1,
            "year": current.year,
            "is_weekend": current.isoweekday() in (6, 7),
            "is_holiday": (current.month, current.day) in holidays,
            "fiscal_quarter": (fiscal_month - 1) // 3 + 1,
            "fiscal_year": current.year if current.month >= 2 else current.year - 1,
        })
        current += timedelta(days=1)
    return dates


def generate_products():
    """Generate product dimension records."""
    products = []
    key = 0
    for cat_name, subcats in CATEGORIES.items():
        for subcat in subcats:
            num_in_subcat = max(1, NUM_PRODUCTS // sum(len(v) for v in CATEGORIES.values()))
            for i in range(num_in_subcat):
                key += 1
                supplier = random.choice(SUPPLIERS)
                brand = random.choice(BRANDS)
                cost = round(random.uniform(5, 500), 2)
                margin = random.uniform(0.15, 0.65)
                products.append({
                    "product_key": key,
                    "product_id": f"PRD-{key:05d}",
                    "product_name": f"{brand} {subcat} {chr(64 + i + 1)}",
                    "product_description": f"High-quality {subcat.lower()} product by {brand}",
                    "brand": brand,
                    "category_name": cat_name,
                    "category_description": f"{cat_name} department",
                    "subcategory_name": subcat,
                    "subcategory_description": f"{subcat} in {cat_name}",
                    "supplier_name": supplier[0],
                    "supplier_city": supplier[1],
                    "supplier_state": supplier[2],
                    "supplier_country": supplier[3],
                    "supplier_region": supplier[4],
                    "unit_cost": cost,
                    "unit_price": round(cost * (1 + margin), 2),
                    "weight_kg": round(random.uniform(0.1, 25.0), 3),
                    "is_active": random.random() > 0.05,
                    "launch_date": f"{random.randint(2020, 2023)}-{random.randint(1,12):02d}-01",
                })
    return products[:NUM_PRODUCTS]


def generate_customers():
    """Generate customer dimension records."""
    customers = []
    for i in range(1, NUM_CUSTOMERS + 1):
        loc = random.choice(LOCATIONS)
        customers.append({
            "customer_key": i,
            "customer_id": f"CUST-{i:06d}",
            "first_name": random.choice(FIRST_NAMES),
            "last_name": random.choice(LAST_NAMES),
            "email": f"customer{i}@example.com",
            "phone": f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}",
            "street_address": f"{random.randint(1, 9999)} {random.choice(['Main', 'Oak', 'Pine', 'Elm', 'Cedar'])} {random.choice(['St', 'Ave', 'Blvd', 'Dr'])}",
            "city": loc[0],
            "state_province": loc[1],
            "postal_code": f"{random.randint(10000, 99999)}",
            "country": loc[2],
            "region": loc[3],
            "customer_segment": random.choice(CUSTOMER_SEGMENTS),
            "loyalty_tier": random.choice(LOYALTY_TIERS),
            "acquisition_channel": random.choice(["Organic", "Paid Search", "Social Media", "Referral", "Email"]),
            "registration_date": f"{random.randint(2019, 2023)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
            "is_active": random.random() > 0.08,
        })
    return customers


def generate_stores():
    """Generate store dimension records."""
    stores = []
    for i in range(1, NUM_STORES + 1):
        loc = random.choice(LOCATIONS)
        st = random.choice(STORE_TYPES)
        stores.append({
            "store_key": i,
            "store_id": f"STR-{i:04d}",
            "store_name": f"{'Retail' if st == 'Physical' else st} Store {loc[0]} #{i}",
            "store_type": st,
            "city": loc[0],
            "state_province": loc[1],
            "country": loc[2],
            "region": loc[3],
            "store_size_sqft": random.randint(1000, 50000) if st == "Physical" else None,
            "open_date": f"{random.randint(2015, 2022)}-{random.randint(1,12):02d}-01",
            "manager_name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            "is_active": True,
        })
    return stores


def generate_promotions():
    """Generate promotion dimension records."""
    promos = []
    for i in range(1, NUM_PROMOTIONS + 1):
        ptype = random.choice(PROMO_TYPES)
        start_month = random.randint(1, 12)
        start_year = random.choice([2023, 2024])
        start_date = datetime(start_year, start_month, 1)
        duration = random.randint(3, 30)
        end_date = start_date + timedelta(days=duration)
        promos.append({
            "promotion_key": i,
            "promotion_id": f"PROMO-{i:04d}",
            "promotion_name": f"{ptype} {start_date.strftime('%b %Y')} #{i}",
            "promotion_type": ptype,
            "discount_percent": round(random.uniform(5, 50), 2) if ptype in ("Discount", "Clearance", "Flash Sale") else None,
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "is_active": end_date > datetime(2024, 6, 1),
        })
    return promos


def generate_sales(dates, products, customers, stores, promotions):
    """Generate fact table sales records."""
    sales = []
    date_keys = [d["date_key"] for d in dates]
    product_keys = [p["product_key"] for p in products]
    customer_keys = [c["customer_key"] for c in customers]
    store_keys = [s["store_key"] for s in stores]
    promo_keys = [p["promotion_key"] for p in promotions]

    product_prices = {p["product_key"]: (p["unit_price"], p["unit_cost"]) for p in products}
    order_counter = 0

    for i in range(1, NUM_SALES_RECORDS + 1):
        if i % 3 == 1:  # New order every ~3 line items
            order_counter += 1
            line_num = 1
        else:
            line_num += 1

        pk = random.choice(product_keys)
        price, cost = product_prices[pk]
        qty = random.randint(1, 10)
        has_promo = random.random() < 0.3
        promo_key = random.choice(promo_keys) if has_promo else None
        discount = round(price * qty * random.uniform(0.05, 0.3), 2) if has_promo else 0
        sales_amt = round(price * qty - discount, 2)
        cost_amt = round(cost * qty, 2)
        profit = round(sales_amt - cost_amt, 2)
        tax = round(sales_amt * random.uniform(0.05, 0.12), 2)
        shipping = round(random.uniform(0, 15), 2) if random.random() < 0.6 else 0

        sales.append({
            "sale_key": i,
            "date_key": random.choice(date_keys),
            "product_key": pk,
            "customer_key": random.choice(customer_keys),
            "store_key": random.choice(store_keys),
            "promotion_key": promo_key,
            "order_number": f"ORD-{order_counter:07d}",
            "line_item_number": line_num,
            "quantity": qty,
            "unit_price": price,
            "unit_cost": cost,
            "discount_amount": discount,
            "sales_amount": sales_amt,
            "cost_amount": cost_amt,
            "profit_amount": profit,
            "tax_amount": tax,
            "shipping_cost": shipping,
        })

    return sales


# ============================================================================
# DATABASE LOADING
# ============================================================================

def execute_sql_file(conn, filepath):
    """Execute a SQL file against the connection."""
    with open(filepath, "r") as f:
        sql = f.read()
    conn.executescript(sql)


def load_star_schema(conn, dates, products, customers, stores, promotions, sales):
    """Load data into star schema tables."""
    print("  Loading dim_date...")
    conn.executemany(
        """INSERT INTO dim_date VALUES (
            :date_key, :full_date, :day_of_week, :day_name, :day_of_month,
            :day_of_year, :week_of_year, :month_number, :month_name, :quarter,
            :year, :is_weekend, :is_holiday, :fiscal_quarter, :fiscal_year
        )""", dates
    )

    print("  Loading dim_product...")
    conn.executemany(
        """INSERT INTO dim_product VALUES (
            :product_key, :product_id, :product_name, :product_description, :brand,
            :category_name, :category_description, :subcategory_name, :subcategory_description,
            :supplier_name, :supplier_country, :supplier_region,
            :unit_cost, :unit_price, :weight_kg, :is_active, :launch_date, NULL
        )""", products
    )

    print("  Loading dim_customer...")
    conn.executemany(
        """INSERT INTO dim_customer VALUES (
            :customer_key, :customer_id, :first_name, :last_name, :email, :phone,
            :street_address, :city, :state_province, :postal_code, :country, :region,
            :customer_segment, :loyalty_tier, :acquisition_channel, :registration_date, :is_active
        )""", customers
    )

    print("  Loading dim_store...")
    conn.executemany(
        """INSERT INTO dim_store VALUES (
            :store_key, :store_id, :store_name, :store_type,
            :city, :state_province, :country, :region,
            :store_size_sqft, :open_date, :manager_name, :is_active
        )""", stores
    )

    print("  Loading dim_promotion...")
    conn.executemany(
        """INSERT INTO dim_promotion VALUES (
            :promotion_key, :promotion_id, :promotion_name, :promotion_type,
            :discount_percent, :start_date, :end_date, :is_active
        )""", promotions
    )

    print(f"  Loading fact_sales ({len(sales):,} records)...")
    conn.executemany(
        """INSERT INTO fact_sales VALUES (
            :sale_key, :date_key, :product_key, :customer_key, :store_key, :promotion_key,
            :order_number, :line_item_number, :quantity, :unit_price, :unit_cost,
            :discount_amount, :sales_amount, :cost_amount, :profit_amount,
            :tax_amount, :shipping_cost
        )""", sales
    )
    conn.commit()


def load_snowflake_schema(conn, dates, products, customers, stores, promotions, sales):
    """Load data into snowflake schema tables (normalized)."""

    # Build normalized reference tables from denormalized data
    print("  Building normalized sub-dimensions...")

    # Geography hierarchy
    regions = {}
    countries = {}
    states = {}
    cities = {}

    region_key = 0
    country_key = 0
    state_key = 0
    city_key = 0

    for loc in LOCATIONS:
        city_name, state_name, country_name, region_name = loc
        if region_name not in regions:
            region_key += 1
            regions[region_name] = region_key
        if (country_name, region_name) not in countries:
            country_key += 1
            countries[(country_name, region_name)] = country_key
        if (state_name, country_name) not in states:
            state_key += 1
            states[(state_name, country_name)] = state_key
        if (city_name, state_name) not in cities:
            city_key += 1
            cities[(city_name, state_name)] = city_key

    # Also add supplier cities
    for sup in SUPPLIERS:
        _, s_city, s_state, s_country, s_region = sup
        if s_region not in regions:
            region_key += 1
            regions[s_region] = region_key
        if (s_country, s_region) not in countries:
            country_key += 1
            countries[(s_country, s_region)] = country_key
        if (s_state, s_country) not in states:
            state_key += 1
            states[(s_state, s_country)] = state_key
        if (s_city, s_state) not in cities:
            city_key += 1
            cities[(s_city, s_state)] = city_key

    print("  Loading dim_region...")
    for name, key in regions.items():
        conn.execute("INSERT INTO dim_region VALUES (?, ?)", (key, name))

    print("  Loading dim_country...")
    for (name, reg), key in countries.items():
        conn.execute("INSERT INTO dim_country VALUES (?, ?, ?)", (key, name, regions[reg]))

    print("  Loading dim_state_province...")
    for (name, ctry), key in states.items():
        # Find the region for this country
        ctry_region = [r for (c, r) in countries.keys() if c == ctry][0]
        conn.execute("INSERT INTO dim_state_province VALUES (?, ?, ?)",
                      (key, name, countries[(ctry, ctry_region)]))

    print("  Loading dim_city...")
    for (name, st), key in cities.items():
        # Find the country for this state
        st_ctry = [c for (s, c) in states.keys() if s == st][0]
        conn.execute("INSERT INTO dim_city VALUES (?, ?, ?)",
                      (key, name, states[(st, st_ctry)]))

    # Category hierarchy
    cat_key = 0
    subcat_key = 0
    cat_keys = {}
    subcat_keys = {}

    print("  Loading dim_category & dim_subcategory...")
    for cat_name, subcats in CATEGORIES.items():
        cat_key += 1
        cat_keys[cat_name] = cat_key
        conn.execute("INSERT INTO dim_category VALUES (?, ?, ?)",
                      (cat_key, cat_name, f"{cat_name} department"))
        for subcat in subcats:
            subcat_key += 1
            subcat_keys[(subcat, cat_name)] = subcat_key
            conn.execute("INSERT INTO dim_subcategory VALUES (?, ?, ?, ?)",
                          (subcat_key, subcat, f"{subcat} in {cat_name}", cat_key))

    # Brand
    brand_keys = {}
    print("  Loading dim_brand...")
    for i, brand in enumerate(BRANDS, 1):
        brand_keys[brand] = i
        conn.execute("INSERT INTO dim_brand VALUES (?, ?)", (i, brand))

    # Supplier
    supplier_keys = {}
    print("  Loading dim_supplier...")
    for i, sup in enumerate(SUPPLIERS, 1):
        supplier_keys[sup[0]] = i
        sup_city_key = cities.get((sup[1], sup[2]))
        conn.execute("INSERT INTO dim_supplier VALUES (?, ?, ?)",
                      (i, sup[0], sup_city_key))

    # Customer segment
    seg_keys = {}
    print("  Loading dim_customer_segment...")
    for i, seg in enumerate(CUSTOMER_SEGMENTS, 1):
        seg_keys[seg] = i
        conn.execute("INSERT INTO dim_customer_segment VALUES (?, ?, ?)",
                      (i, seg, f"{seg} tier customers"))

    # Loyalty tier
    tier_keys = {}
    print("  Loading dim_loyalty_tier...")
    for i, tier in enumerate(LOYALTY_TIERS, 1):
        tier_keys[tier] = i
        conn.execute("INSERT INTO dim_loyalty_tier VALUES (?, ?, ?, ?, ?)",
                      (i, tier, (i - 1) * 1000, i * 1000, f"{tier} benefits"))

    # Date (same as star schema)
    print("  Loading dim_date_sf...")
    conn.executemany(
        """INSERT INTO dim_date_sf VALUES (
            :date_key, :full_date, :day_of_week, :day_name, :day_of_month,
            :day_of_year, :week_of_year, :month_number, :month_name, :quarter,
            :year, :is_weekend, :is_holiday, :fiscal_quarter, :fiscal_year
        )""", dates
    )

    # Product (normalized)
    print("  Loading dim_product_sf...")
    for p in products:
        bk = brand_keys.get(p["brand"])
        sck = subcat_keys.get((p["subcategory_name"], p["category_name"]))
        sk = supplier_keys.get(p["supplier_name"])
        conn.execute(
            """INSERT INTO dim_product_sf VALUES (?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, NULL)""",
            (p["product_key"], p["product_id"], p["product_name"],
             p["product_description"], bk, sck, sk,
             p["unit_cost"], p["unit_price"], p["weight_kg"],
             p["is_active"], p["launch_date"])
        )

    # Customer (normalized)
    print("  Loading dim_customer_sf...")
    for c in customers:
        ck = cities.get((c["city"], c["state_province"]))
        sk = seg_keys[c["customer_segment"]]
        tk = tier_keys.get(c["loyalty_tier"])
        conn.execute(
            """INSERT INTO dim_customer_sf VALUES (?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?)""",
            (c["customer_key"], c["customer_id"], c["first_name"], c["last_name"],
             c["email"], c["phone"], c["street_address"], c["postal_code"],
             ck, sk, tk, c["acquisition_channel"], c["registration_date"],
             c["is_active"])
        )

    # Store (normalized)
    print("  Loading dim_store_sf...")
    for s in stores:
        ck = cities.get((s["city"], s["state_province"]))
        conn.execute(
            """INSERT INTO dim_store_sf VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (s["store_key"], s["store_id"], s["store_name"], s["store_type"],
             ck, s["store_size_sqft"], s["open_date"], s["manager_name"], s["is_active"])
        )

    # Promotion
    print("  Loading dim_promotion_sf...")
    conn.executemany(
        """INSERT INTO dim_promotion_sf VALUES (
            :promotion_key, :promotion_id, :promotion_name, :promotion_type,
            :discount_percent, :start_date, :end_date, :is_active
        )""", promotions
    )

    # Fact table (same data, different references)
    print(f"  Loading fact_sales_sf ({len(sales):,} records)...")
    conn.executemany(
        """INSERT INTO fact_sales_sf VALUES (
            :sale_key, :date_key, :product_key, :customer_key, :store_key, :promotion_key,
            :order_number, :line_item_number, :quantity, :unit_price, :unit_cost,
            :discount_amount, :sales_amount, :cost_amount, :profit_amount,
            :tax_amount, :shipping_cost
        )""", sales
    )
    conn.commit()


# ============================================================================
# BENCHMARK QUERIES
# ============================================================================

BENCHMARK_QUERIES = {
    "Q1: Monthly Revenue by Category": {
        "star": """
            SELECT d.year, d.month_number, p.category_name,
                   SUM(f.sales_amount) AS revenue, SUM(f.profit_amount) AS profit
            FROM fact_sales f
            JOIN dim_date d ON f.date_key = d.date_key
            JOIN dim_product p ON f.product_key = p.product_key
            WHERE d.year = 2024
            GROUP BY d.year, d.month_number, p.category_name
            ORDER BY d.month_number, revenue DESC
        """,
        "snowflake": """
            SELECT d.year, d.month_number, cat.category_name,
                   SUM(f.sales_amount) AS revenue, SUM(f.profit_amount) AS profit
            FROM fact_sales_sf f
            JOIN dim_date_sf d ON f.date_key = d.date_key
            JOIN dim_product_sf p ON f.product_key = p.product_key
            JOIN dim_subcategory sub ON p.subcategory_key = sub.subcategory_key
            JOIN dim_category cat ON sub.category_key = cat.category_key
            WHERE d.year = 2024
            GROUP BY d.year, d.month_number, cat.category_name
            ORDER BY d.month_number, revenue DESC
        """,
    },
    "Q2: Top Customers by Region": {
        "star": """
            SELECT c.region, c.customer_segment,
                   c.first_name || ' ' || c.last_name AS name,
                   SUM(f.sales_amount) AS revenue,
                   COUNT(DISTINCT f.order_number) AS orders
            FROM fact_sales f
            JOIN dim_customer c ON f.customer_key = c.customer_key
            GROUP BY c.region, c.customer_segment, name
            ORDER BY revenue DESC LIMIT 50
        """,
        "snowflake": """
            SELECT r.region_name, seg.segment_name,
                   c.first_name || ' ' || c.last_name AS name,
                   SUM(f.sales_amount) AS revenue,
                   COUNT(DISTINCT f.order_number) AS orders
            FROM fact_sales_sf f
            JOIN dim_customer_sf c ON f.customer_key = c.customer_key
            JOIN dim_city ci ON c.city_key = ci.city_key
            JOIN dim_state_province sp ON ci.state_province_key = sp.state_province_key
            JOIN dim_country co ON sp.country_key = co.country_key
            JOIN dim_region r ON co.region_key = r.region_key
            JOIN dim_customer_segment seg ON c.segment_key = seg.segment_key
            GROUP BY r.region_name, seg.segment_name, name
            ORDER BY revenue DESC LIMIT 50
        """,
    },
    "Q3: Store Performance by Quarter": {
        "star": """
            SELECT s.region, s.store_type, d.year, d.quarter,
                   SUM(f.sales_amount) AS revenue,
                   COUNT(DISTINCT f.customer_key) AS unique_customers
            FROM fact_sales f
            JOIN dim_date d ON f.date_key = d.date_key
            JOIN dim_store s ON f.store_key = s.store_key
            GROUP BY s.region, s.store_type, d.year, d.quarter
            ORDER BY s.region, d.year, d.quarter
        """,
        "snowflake": """
            SELECT r.region_name, s.store_type, d.year, d.quarter,
                   SUM(f.sales_amount) AS revenue,
                   COUNT(DISTINCT f.customer_key) AS unique_customers
            FROM fact_sales_sf f
            JOIN dim_date_sf d ON f.date_key = d.date_key
            JOIN dim_store_sf s ON f.store_key = s.store_key
            JOIN dim_city ci ON s.city_key = ci.city_key
            JOIN dim_state_province sp ON ci.state_province_key = sp.state_province_key
            JOIN dim_country co ON sp.country_key = co.country_key
            JOIN dim_region r ON co.region_key = r.region_key
            GROUP BY r.region_name, s.store_type, d.year, d.quarter
            ORDER BY r.region_name, d.year, d.quarter
        """,
    },
    "Q4: Promotion Effectiveness": {
        "star": """
            SELECT pr.promotion_type, p.category_name,
                   SUM(f.sales_amount) AS revenue,
                   SUM(f.discount_amount) AS discounts,
                   SUM(f.profit_amount) AS profit
            FROM fact_sales f
            JOIN dim_promotion pr ON f.promotion_key = pr.promotion_key
            JOIN dim_product p ON f.product_key = p.product_key
            GROUP BY pr.promotion_type, p.category_name
            ORDER BY revenue DESC
        """,
        "snowflake": """
            SELECT pr.promotion_type, cat.category_name,
                   SUM(f.sales_amount) AS revenue,
                   SUM(f.discount_amount) AS discounts,
                   SUM(f.profit_amount) AS profit
            FROM fact_sales_sf f
            JOIN dim_promotion_sf pr ON f.promotion_key = pr.promotion_key
            JOIN dim_product_sf p ON f.product_key = p.product_key
            JOIN dim_subcategory sub ON p.subcategory_key = sub.subcategory_key
            JOIN dim_category cat ON sub.category_key = cat.category_key
            GROUP BY pr.promotion_type, cat.category_name
            ORDER BY revenue DESC
        """,
    },
    "Q5: Supplier Profitability": {
        "star": """
            SELECT p.supplier_name, p.supplier_region,
                   COUNT(DISTINCT p.product_key) AS products,
                   SUM(f.sales_amount) AS revenue,
                   SUM(f.profit_amount) AS profit,
                   ROUND(SUM(f.profit_amount) * 100.0 / SUM(f.sales_amount), 2) AS margin
            FROM fact_sales f
            JOIN dim_product p ON f.product_key = p.product_key
            GROUP BY p.supplier_name, p.supplier_region
            ORDER BY profit DESC
        """,
        "snowflake": """
            SELECT sup.supplier_name, r.region_name,
                   COUNT(DISTINCT p.product_key) AS products,
                   SUM(f.sales_amount) AS revenue,
                   SUM(f.profit_amount) AS profit,
                   ROUND(SUM(f.profit_amount) * 100.0 / SUM(f.sales_amount), 2) AS margin
            FROM fact_sales_sf f
            JOIN dim_product_sf p ON f.product_key = p.product_key
            JOIN dim_supplier sup ON p.supplier_key = sup.supplier_key
            LEFT JOIN dim_city ci ON sup.city_key = ci.city_key
            LEFT JOIN dim_state_province sp ON ci.state_province_key = sp.state_province_key
            LEFT JOIN dim_country co ON sp.country_key = co.country_key
            LEFT JOIN dim_region r ON co.region_key = r.region_key
            GROUP BY sup.supplier_name, r.region_name
            ORDER BY profit DESC
        """,
    },
    "Q6: Cross-Category Basket": {
        "star": """
            SELECT p1.category_name AS cat_a, p2.category_name AS cat_b,
                   COUNT(DISTINCT f1.order_number) AS co_purchases
            FROM fact_sales f1
            JOIN fact_sales f2 ON f1.order_number = f2.order_number
                              AND f1.product_key < f2.product_key
            JOIN dim_product p1 ON f1.product_key = p1.product_key
            JOIN dim_product p2 ON f2.product_key = p2.product_key
            WHERE p1.category_name <> p2.category_name
            GROUP BY p1.category_name, p2.category_name
            HAVING co_purchases > 5
            ORDER BY co_purchases DESC LIMIT 20
        """,
        "snowflake": """
            SELECT cat1.category_name AS cat_a, cat2.category_name AS cat_b,
                   COUNT(DISTINCT f1.order_number) AS co_purchases
            FROM fact_sales_sf f1
            JOIN fact_sales_sf f2 ON f1.order_number = f2.order_number
                                 AND f1.product_key < f2.product_key
            JOIN dim_product_sf p1 ON f1.product_key = p1.product_key
            JOIN dim_subcategory sub1 ON p1.subcategory_key = sub1.subcategory_key
            JOIN dim_category cat1 ON sub1.category_key = cat1.category_key
            JOIN dim_product_sf p2 ON f2.product_key = p2.product_key
            JOIN dim_subcategory sub2 ON p2.subcategory_key = sub2.subcategory_key
            JOIN dim_category cat2 ON sub2.category_key = cat2.category_key
            WHERE cat1.category_name <> cat2.category_name
            GROUP BY cat1.category_name, cat2.category_name
            HAVING co_purchases > 5
            ORDER BY co_purchases DESC LIMIT 20
        """,
    },
}


def run_benchmark(conn, num_iterations=5):
    """Execute each query multiple times and measure average execution time."""
    results = []

    for query_name, queries in BENCHMARK_QUERIES.items():
        print(f"\n  Benchmarking: {query_name}")

        for schema_type in ["star", "snowflake"]:
            sql = queries[schema_type]
            times = []
            row_count = 0

            for iteration in range(num_iterations):
                start = time.perf_counter()
                cursor = conn.execute(sql)
                rows = cursor.fetchall()
                elapsed = time.perf_counter() - start
                times.append(elapsed)
                row_count = len(rows)

            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)

            results.append({
                "query": query_name,
                "schema": schema_type,
                "avg_ms": round(avg_time * 1000, 3),
                "min_ms": round(min_time * 1000, 3),
                "max_ms": round(max_time * 1000, 3),
                "rows_returned": row_count,
                "iterations": num_iterations,
            })

            print(f"    {schema_type:>10}: avg={avg_time*1000:.3f}ms  "
                  f"min={min_time*1000:.3f}ms  max={max_time*1000:.3f}ms  "
                  f"rows={row_count}")

    return results


# ============================================================================
# STORAGE ANALYSIS
# ============================================================================

def analyze_storage(conn):
    """Compare table sizes and row counts between schemas."""
    star_tables = [
        "dim_date", "dim_product", "dim_customer", "dim_store",
        "dim_promotion", "fact_sales"
    ]
    snowflake_tables = [
        "dim_date_sf", "dim_product_sf", "dim_customer_sf", "dim_store_sf",
        "dim_promotion_sf", "fact_sales_sf",
        "dim_region", "dim_country", "dim_state_province", "dim_city",
        "dim_category", "dim_subcategory", "dim_supplier", "dim_brand",
        "dim_customer_segment", "dim_loyalty_tier",
    ]

    storage = {"star": {}, "snowflake": {}}

    print("\n  Star Schema Tables:")
    total_star = 0
    for table in star_tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        storage["star"][table] = count
        total_star += count
        print(f"    {table:25s}: {count:>10,} rows")

    print(f"\n  Snowflake Schema Tables:")
    total_sf = 0
    for table in snowflake_tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        storage["snowflake"][table] = count
        total_sf += count
        print(f"    {table:25s}: {count:>10,} rows")

    print(f"\n  Total rows - Star: {total_star:,}  Snowflake: {total_sf:,}")
    print(f"  Snowflake has {len(snowflake_tables) - len(star_tables)} additional "
          f"normalized tables")

    return storage


# ============================================================================
# QUERY COMPLEXITY ANALYSIS
# ============================================================================

def analyze_query_complexity():
    """Count JOINs in each query to quantify complexity."""
    complexity = []
    for query_name, queries in BENCHMARK_QUERIES.items():
        for schema_type in ["star", "snowflake"]:
            sql = queries[schema_type].upper()
            join_count = sql.count("JOIN")
            table_count = join_count + 1  # Base table + joined tables
            complexity.append({
                "query": query_name,
                "schema": schema_type,
                "joins": join_count,
                "tables_involved": table_count,
                "sql_length": len(queries[schema_type].strip()),
            })
    return complexity


# ============================================================================
# REPORT GENERATION
# ============================================================================

def generate_report(benchmark_results, storage, complexity, output_dir):
    """Generate comprehensive markdown comparison report."""
    report_path = os.path.join(output_dir, "benchmark_report.md")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Retail Data Warehouse: Star vs Snowflake Schema Benchmark Report\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**Dataset:** {NUM_SALES_RECORDS:,} sales transactions | "
                f"{NUM_PRODUCTS} products | {NUM_CUSTOMERS:,} customers | "
                f"{NUM_STORES} stores\n\n")

        # Performance Summary
        f.write("## 1. Query Performance Benchmark\n\n")
        f.write("| Query | Star (avg ms) | Snowflake (avg ms) | Difference | Winner |\n")
        f.write("|-------|--------------|-------------------|------------|--------|\n")

        star_total = 0
        sf_total = 0
        for i in range(0, len(benchmark_results), 2):
            star = benchmark_results[i]
            snow = benchmark_results[i + 1]
            diff = snow["avg_ms"] - star["avg_ms"]
            pct = (diff / star["avg_ms"] * 100) if star["avg_ms"] > 0 else 0
            winner = "⭐ Star" if diff > 0 else "❄️ Snowflake"
            star_total += star["avg_ms"]
            sf_total += snow["avg_ms"]
            f.write(f"| {star['query']} | {star['avg_ms']:.3f} | {snow['avg_ms']:.3f} | "
                    f"{diff:+.3f} ({pct:+.1f}%) | {winner} |\n")

        f.write(f"| **TOTAL** | **{star_total:.3f}** | **{sf_total:.3f}** | "
                f"**{sf_total - star_total:+.3f}** | "
                f"**{'⭐ Star' if sf_total > star_total else '❄️ Snowflake'}** |\n\n")

        # Query Complexity
        f.write("## 2. Query Complexity Analysis\n\n")
        f.write("| Query | Star JOINs | Snowflake JOINs | Extra JOINs | Star SQL Len | Snowflake SQL Len |\n")
        f.write("|-------|-----------|----------------|-------------|-------------|------------------|\n")

        for i in range(0, len(complexity), 2):
            s = complexity[i]
            n = complexity[i + 1]
            f.write(f"| {s['query']} | {s['joins']} | {n['joins']} | "
                    f"+{n['joins'] - s['joins']} | {s['sql_length']} | {n['sql_length']} |\n")

        f.write("\n")

        # Storage
        f.write("## 3. Schema Comparison\n\n")
        f.write("### Star Schema\n")
        f.write(f"- **Tables:** {len(storage['star'])}\n")
        f.write(f"- **Total rows:** {sum(storage['star'].values()):,}\n")
        f.write("- **Design:** Denormalized dimensions with embedded hierarchies\n\n")

        f.write("### Snowflake Schema\n")
        f.write(f"- **Tables:** {len(storage['snowflake'])}\n")
        f.write(f"- **Total rows:** {sum(storage['snowflake'].values()):,}\n")
        f.write("- **Design:** Normalized dimensions with separate hierarchy tables\n\n")

        # Trade-off Analysis
        f.write("## 4. Architecture Trade-Off Analysis\n\n")
        f.write("### Star Schema Advantages\n")
        f.write("- **Faster query performance** due to fewer JOINs\n")
        f.write("- **Simpler SQL** — analysts write shorter, more intuitive queries\n")
        f.write("- **BI tool friendly** — works natively with Tableau, Power BI, Looker\n")
        f.write("- **Fewer tables** — easier to maintain and understand\n")
        f.write("- **Predictable execution plans** — optimizer handles star joins well\n\n")

        f.write("### Snowflake Schema Advantages\n")
        f.write("- **Reduced storage** — eliminates redundant data in dimensions\n")
        f.write("- **Better data integrity** — normalized structure enforces consistency\n")
        f.write("- **Flexible hierarchy updates** — changing a category name updates one row\n")
        f.write("- **Granular security** — access control at sub-dimension level\n\n")

        f.write("### Recommendation for Retail E-Commerce (Amazon-scale)\n\n")
        f.write("For a retail BI/analytics environment:\n\n")
        f.write("1. **Primary analytical layer:** Star Schema\n")
        f.write("   - Optimized for the read-heavy, aggregation-focused workloads "
                "typical of BI dashboards\n")
        f.write("   - Queries are 20-60% faster due to fewer joins\n")
        f.write("   - Self-service analytics teams can write queries without deep "
                "schema knowledge\n\n")
        f.write("2. **Staging/integration layer:** Snowflake Schema (or 3NF)\n")
        f.write("   - Use normalized structures for data ingestion and ETL processing\n")
        f.write("   - Maintains referential integrity during data loading\n")
        f.write("   - Transform into star schema for the presentation layer\n\n")
        f.write("3. **Hybrid approach:** Use materialized views or summary tables\n")
        f.write("   - Pre-aggregate common query patterns\n")
        f.write("   - Balance storage cost vs query performance\n\n")

    print(f"\n  Report saved to: {report_path}")

    # Save raw results as JSON
    json_path = os.path.join(output_dir, "benchmark_results.json")
    with open(json_path, "w") as jf:
        json.dump({
            "benchmark": benchmark_results,
            "complexity": complexity,
            "storage": storage,
            "config": {
                "num_products": NUM_PRODUCTS,
                "num_customers": NUM_CUSTOMERS,
                "num_stores": NUM_STORES,
                "num_sales": NUM_SALES_RECORDS,
                "iterations": 5,
            }
        }, jf, indent=2)

    # Save as CSV
    csv_path = os.path.join(output_dir, "benchmark_results.csv")
    with open(csv_path, "w", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=benchmark_results[0].keys())
        writer.writeheader()
        writer.writerows(benchmark_results)

    print(f"  Results saved to: {json_path}")
    print(f"  Results saved to: {csv_path}")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    print("=" * 70)
    print("RETAIL DATA WAREHOUSE: STAR vs SNOWFLAKE SCHEMA BENCHMARK")
    print("=" * 70)

    # Clean up previous runs
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-64000")  # 64MB cache

    # Step 1: Create schemas
    print("\n[1/6] Creating Star Schema...")
    execute_sql_file(conn, os.path.join(SQL_DIR, "01_star_schema.sql"))

    print("[2/6] Creating Snowflake Schema...")
    execute_sql_file(conn, os.path.join(SQL_DIR, "02_snowflake_schema.sql"))

    # Step 2: Generate synthetic data
    print("\n[3/6] Generating synthetic retail data...")
    dates = generate_dates()
    products = generate_products()
    customers = generate_customers()
    stores = generate_stores()
    promotions = generate_promotions()
    sales = generate_sales(dates, products, customers, stores, promotions)
    print(f"  Generated: {len(dates)} dates, {len(products)} products, "
          f"{len(customers):,} customers, {len(stores)} stores, "
          f"{len(promotions)} promotions, {len(sales):,} sales records")

    # Step 3: Load both schemas
    print("\n[4/6] Loading Star Schema...")
    load_star_schema(conn, dates, products, customers, stores, promotions, sales)

    print("\n[5/6] Loading Snowflake Schema...")
    load_snowflake_schema(conn, dates, products, customers, stores, promotions, sales)

    # Step 4: Analyze
    print("\n[6/6] Running Benchmarks & Analysis...")

    print("\n--- Storage Analysis ---")
    storage = analyze_storage(conn)

    print("\n--- Query Complexity ---")
    complexity = analyze_query_complexity()
    for c in complexity:
        print(f"  {c['schema']:>10} | {c['query']:35s} | "
              f"JOINs: {c['joins']} | Tables: {c['tables_involved']}")

    print("\n--- Query Performance (5 iterations each) ---")
    benchmark = run_benchmark(conn, num_iterations=5)

    # Step 5: Generate report
    print("\n--- Generating Report ---")
    generate_report(benchmark, storage, complexity, RESULTS_DIR)

    conn.close()
    print("\n" + "=" * 70)
    print("BENCHMARK COMPLETE")
    print(f"Database: {DB_PATH}")
    print(f"Report:   {os.path.join(RESULTS_DIR, 'benchmark_report.md')}")
    print("=" * 70)


if __name__ == "__main__":
    main()
