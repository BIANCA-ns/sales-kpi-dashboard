# Metric dictionary

The SQL in [`sql/04_kpis.sql`](../sql/04_kpis.sql) is the reference. The DAX measures and the browser dashboard follow the same rules.

**Valid sale:** a sale line with status `Completed`. `Cancelled`, `Returned` and `Pending` lines are kept in the model for analysis but never counted.

| Metric | Formula | Notes |
|---|---|---|
| Net revenue | Sum of `net_amount` of valid sales | After discounts. Recognized on `sale_date`. List-price (gross) revenue is never mixed in |
| Target | Sum of `target_amount` | One row per region and month. Ignores manager, product and customer filters |
| Attainment % | Net revenue / Target | Ratio of totals. In November, averaging the three regional percentages would give 88.6% instead of 90.0% |
| Gap to target | Net revenue - Target | Negative means below target |
| Expected to date | Target x elapsed business days / business days in the month | Monday to Friday, excluding US federal holidays. Closed months count in full |
| Pace attainment % | Net revenue / Expected to date | The fair reading for a month in progress. Equals Attainment % for closed months |
| Change vs. prior period | Net revenue / prior net revenue - 1 | Prior = the same number of months immediately before. For December 1 to 21, prior = November 1 to 21 |
| Active customers | Distinct `customer_id` with at least one valid sale in the period | Sales with a missing customer count in revenue but not here. Monthly values cannot be added |
| Status | On target >= 100%, Watch 95% to 99.9%, Below target < 95% | Based on pace attainment. Thresholds are an assumption to confirm with the sales director |
| Region-months matched | Region-months whose revenue is within $1 of Finance / closed region-months | Three regions x 23 closed months = 69 |

## How to read the colors and symbols

The report keeps text off the screen. Details appear when you hover over a chart.

| On screen | Meaning |
|---|---|
| Green / orange on Overview | Pace attainment of 95% or more / below 95% |
| Light line on Overview | Monthly target |
| Green / orange bar on Team | Sold more / less than in the prior period |
| ✓, !, • on Data trust | Matches Finance / needs investigation / month not closed yet |
| Blue bar on Data trust | Source rows affected by each problem. The treatment is in the tooltip |

## Edge cases

| Situation | Rule |
|---|---|
| A manager, product or customer is filtered | Target stays at the region total and attainment is blank, because dividing part of the revenue by the whole target would mislead |
| A rep changes region | Each sale belongs to the region of the rep on the sale date |
| A sale is booked to a rep who has left | It stays in the rep's last region and is flagged |
| Unknown product or customer code | Revenue is kept under "Unknown", so totals still match Finance |
| Missing amount | The line is quarantined until Sales Ops completes it |
| No earlier period in the data | Change is blank, not 0% |

## Assumptions added to the case brief

Regions are North, South and West. Six sales managers were added, two per region. The business-day pace, the status thresholds and the 1-dollar reconciliation tolerance are also additions.
