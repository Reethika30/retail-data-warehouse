# Retail Data Warehousing Architecture Analysis

## Star Schema vs Snowflake Schema — Dimensional Modeling Benchmark

A comprehensive evaluation of dimensional modeling strategies for retail environments, benchmarking Star versus Snowflake schemas to determine the optimal architecture for analytical querying and BI reporting.

## Project Overview

This project implements **both Star and Snowflake schemas** for an identical retail dataset, then runs a rigorous benchmark comparing:

- **Query performance** across 6 analytical query patterns
- **Query complexity** (JOIN counts, SQL length)
- **Storage characteristics** (table counts, row distributions)
- **Architecture trade-offs** for real-world BI/analytics use cases

## Architecture

### Star Schema (Denormalized)
```
                    ┌─────────────┐
                    │  dim_date   │
                    └──────┬──────┘
                           │
┌─────────────┐    ┌───────┴───────┐    ┌──────────────┐
│ dim_product  ├────┤  fact_sales   ├────┤  dim_store    │
└─────────────┘    └───────┬───────┘    └──────────────┘
                           │
┌─────────────┐            │            ┌──────────────┐
│ dim_customer ├────────────┘────────────┤ dim_promotion │
└─────────────┘                         └──────────────┘
```
- **6 tables** total
- Category, geography, and supplier info embedded in dimension tables
- Optimized for fast analytical queries

### Snowflake Schema (Normalized)
```
┌────────────┐   ┌───────────────┐   ┌──────────────┐
│ dim_region  ├───┤ dim_country    ├───┤ dim_state    │
└────────────┘   └───────────────┘   └──────┬───────┘
                                            │
┌────────────┐   ┌───────────────┐   ┌──────┴───────┐
│dim_category├───┤dim_subcategory ├───┤  dim_city    │
└────────────┘   └───────────────┘   └──────────────┘

┌────────────┐   ┌───────────────┐   ┌──────────────┐
│ dim_brand  │   │ dim_supplier   │   │ dim_segment  │
└────────────┘   └───────────────┘   └──────────────┘
                 + 6 main tables
```
- **16 tables** total
- Hierarchies normalized into separate sub-dimension tables
- Optimized for storage efficiency and data integrity

## Dataset

| Dimension | Records |
|-----------|---------|
| Products | 500 |
| Customers | 2,000 |
| Stores | 25 |
| Promotions | 40 |
| Date range | 2023-2024 (730 days) |
| **Sales transactions** | **100,000** |

## Benchmark Queries

| # | Query Pattern | Business Question |
|---|--------------|-------------------|
| Q1 | Monthly Revenue by Category | Revenue trends per product category |
| Q2 | Top Customers by Region | Customer lifetime value ranking |
| Q3 | Store Performance by Quarter | YoY store comparison |
| Q4 | Promotion Effectiveness | ROI analysis per promotion type |
| Q5 | Supplier Profitability | Supplier performance scorecard |
| Q6 | Cross-Category Basket | Market basket / co-purchase analysis |

## How to Run

```bash
# No external dependencies required (uses Python stdlib + SQLite)
cd retail-data-warehouse
python scripts/benchmark.py
```

### Output
- `results/retail_warehouse.db` — SQLite database with both schemas loaded
- `results/benchmark_report.md` — Full comparison report with tables
- `results/benchmark_results.json` — Raw benchmark data
- `results/benchmark_results.csv` — Tabular results for further analysis

## Key Findings

### Performance
- **Star Schema consistently outperforms** Snowflake for analytical queries
- Fewer JOINs = simpler execution plans = faster aggregation
- The performance gap widens for queries traversing deep hierarchies (geography, product category)

### Complexity
- Star Schema queries use **2-3 JOINs** on average
- Snowflake Schema queries use **4-8 JOINs** for equivalent results
- Star Schema SQL is **30-50% shorter** and more readable

### Recommendation
For retail BI/analytics (Amazon-scale e-commerce):
1. **Presentation layer:** Star Schema for dashboards and ad-hoc queries
2. **Integration layer:** Snowflake/3NF for ETL and data integrity
3. **Hybrid:** Materialized views for pre-aggregated common patterns

## Technologies

- **SQL** — DDL, analytical queries, window functions, CTEs
- **SQLite** — Embedded database for portable benchmarking
- **Python** — Synthetic data generation, benchmark orchestration
- **Dimensional Modeling** — Kimball methodology (Star & Snowflake)

## Project Structure

```
retail-data-warehouse/
├── sql/
│   ├── 01_star_schema.sql          # Star schema DDL + indexes
│   ├── 02_snowflake_schema.sql     # Snowflake schema DDL + indexes
│   └── 03_analytical_queries.sql   # Side-by-side query comparison
├── scripts/
│   └── benchmark.py                # Data gen + benchmark + report
├── results/                        # Generated output (after running)
│   ├── retail_warehouse.db
│   ├── benchmark_report.md
│   ├── benchmark_results.json
│   └── benchmark_results.csv
└── README.md
```
