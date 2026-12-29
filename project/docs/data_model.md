# Data model

```mermaid
erDiagram
  dim_date        ||--o{ fact_sales   : date
  dim_region      ||--o{ fact_sales   : region_key
  dim_salesperson ||--o{ fact_sales   : salesperson_key
  dim_product     ||--o{ fact_sales   : product_key
  dim_customer    ||--o{ fact_sales   : customer_key
  dim_date        ||--o{ fact_targets : month_start
  dim_region      ||--o{ fact_targets : region_key
  dim_date        ||--o{ fact_finance : month_start
  dim_region      ||--o{ fact_finance : region_key
```

| Table | One row is |
|---|---|
| `fact_sales` | One sale line |
| `fact_targets` | One region in one month |
| `fact_finance` | One region in one closed month, from the Finance ledger |
| `dim_date` | One calendar day, with US federal holidays |
| `dim_region` | One region |
| `dim_salesperson` | One assignment of a rep to a region |
| `dim_product`, `dim_customer` | One product, one customer. Key 0 is "Unknown" |

All relationships are one-to-many with a single filter direction, from dimension to fact.

## Two decisions that protect the numbers

**Targets are never joined to sales.** A target belongs to a region and a month, while a sale line is much finer. Joining them repeats the target on every line: the November target would become $157,500,000 instead of $1,000,000. The two facts meet only through the date and region dimensions.

**A transferred rep has two rows.** One rep moved from South to North in April 2026. Joining sales to people on `salesperson_id` alone counts that rep's sales twice and inflates total revenue from $21.4M to $22.6M. The SQL uses an `ASOF JOIN` to pick the assignment valid on the sale date, and the fact table stores that row's key.

Both mistakes are computed in [`data/results/modeling_traps.csv`](../data/results/modeling_traps.csv).
